
import logging

from shared_code.helpers.utils import impact_to_score
from shared_code.services.food_extractor import extract_foods
from supabase import create_client
import os

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))


def update_food_patterns(user_id, meal_text, analysis):
    logging.info(f"Updating food patterns for user {user_id} based on meal: {meal_text} with analysis: {analysis}")

    foods = extract_foods(meal_text)
    score = impact_to_score(analysis.get("glycemicImpact"))

    for food in foods:

        # check if food already exists
        res = supabase.table("food_patterns") \
            .select("*") \
            .eq("user_id", user_id) \
            .eq("food_name", food) \
            .execute()

        if res.data:
            record = res.data[0]

            new_count = record["count"] + 1
            new_total = record["total_score"] + score
            new_avg = round(new_total / new_count, 2)

            supabase.table("food_patterns").update({
                "count": new_count,
                "total_score": new_total,
                "avg_score": new_avg
            }).eq("id", record["id"]).execute()

        else:
            supabase.table("food_patterns").insert({
                "user_id": user_id,
                "food_name": food,
                "count": 1,
                "total_score": score,
                "avg_score": score
            }).execute()