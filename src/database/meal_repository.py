# log meal to DB without analysis - used when we want to log meal first and analyze later (e.g. with image upload flow)
import datetime
import logging
from database.base_repository import BaseRepository
from helpers.utils import impact_to_score, extract_foods


class MealRepository(BaseRepository):

    def get_recent_meals(self, user_id, limit=10):

        res = self.db.table("meals") \
            .select("id, meal_type, meal_time, meal_analysis(*)") \
            .eq("user_id", user_id) \
            .order("meal_time", desc=True) \
            .limit(limit) \
            .execute()

        return res.data if res.data else []


    def update_food_patterns(self, user_id, meal_text, analysis):
        logging.info("Updating food patterns for user %s based on meal: %r", user_id, meal_text)
        logging.debug("AI meal analysis for user %s: %s", user_id, analysis)

        foods = extract_foods(meal_text)
        score = impact_to_score(analysis.get("glycemicImpact"))

        if score is None:
            return

        for food in foods:

            # check if food already exists
            res = self.db.table("food_patterns") \
                .select("*") \
                .eq("user_id", user_id) \
                .eq("food_name", food) \
                .execute()

            if res.data:
                record = res.data[0]

                new_count = record["count"] + 1
                new_total = record["total_score"] + score
                new_avg = round(new_total / new_count, 2)

                self.db.table("food_patterns").update({
                    "count": new_count,
                    "total_score": new_total,
                    "avg_score": new_avg
                }).eq("id", record["id"]).execute()

            else:
                self.db.table("food_patterns").insert({
                    "user_id": user_id,
                    "food_name": food,
                    "count": 1,
                    "total_score": score,
                    "avg_score": score
                }).execute()


    def add_food_insights(self, user_id, meal_text):
        logging.debug("Extracting foods for insights from meal: %r", meal_text)

        foods = extract_foods(meal_text)

        good = []
        bad = []

        for food in foods:
            res = self.db.table("food_patterns") \
                .select("avg_score") \
                .eq("user_id", user_id) \
                .eq("food_name", food) \
                .execute()

            if res.data:
                score = res.data[0]["avg_score"]

                if score <= 1.5:
                    good.append(food)
                elif score >= 2:
                    bad.append(food)

        insights = []

        if good:
            insights.append(f"Previous meals with these foods had lower estimated impact: {', '.join(good)}")

        if bad:
            insights.append(f"Previous meals with these foods had moderate or higher estimated impact: {', '.join(bad)}")

        logging.info("Generated %d food insights for user %s", len(insights), user_id)
        logging.debug("Generated food insights: %s", insights)

        return insights


    def log_meal(self, request_payload):
        user_id = str(request_payload.userId)
        meal_text = request_payload.mealText
        meal_type = request_payload.mealType

        logging.info("Logging meal for user %s: %r (type: %r)", user_id, meal_text, meal_type)

        meal_insert = self.db.table("meals").insert({
            "user_id": user_id,
            "meal_text": meal_text,
            "meal_type": meal_type,
            "meal_time": datetime.datetime.utcnow().isoformat()
        }).execute()

        if not meal_insert.data:
                raise Exception("Failed to insert meal")

        logging.debug("Saved meal for user %s: %s", user_id, meal_insert.data)


    # Save meal to DB and return AI analysis based on meal text
    def save_meal(self, user_id, meal_text, meal_type) -> str:
        logging.info("Saving meal for user %s: %r (type: %r)", user_id, meal_text, meal_type)

        meal_insert = self.db.table("meals").insert({
            "user_id": user_id,
            "meal_text": meal_text,
            "meal_type": meal_type,
            "meal_time": datetime.datetime.utcnow().isoformat()
        }).execute()

        if not meal_insert.data:
                raise Exception("Failed to insert meal")

        meal = meal_insert.data[0]
        meal_id = meal["id"]

        logging.info("Saved meal %s for user %s", meal_id, user_id)
        logging.debug("Saved meal record: %s", meal_insert.data)

        return meal_id
