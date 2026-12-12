import logging
from helpers.utils import impact_to_score


class InsightEngine:
    def generate_personalized_insights(self, user_id, meal_text, patterns, analysis, meal_type=None, food_history=()):
        score = impact_to_score(analysis.get("glycemicImpact"))
        if score is None:
            return []

        insights = []
        avg = patterns.get("avgImpactScore")
        recent = patterns.get("recentAvgImpact")
        category = (meal_type or "").strip().lower()
        typical = patterns.get("mealTypeImpact", {}).get(category)

        if avg and score != avg:
            direction = "higher" if score > avg else "lower"
            insights.append(f"Estimated impact is {direction} than your previous meal average.")
        if recent and avg and recent > avg:
            insights.append("Your last three analyzed meals averaged a higher estimated impact than usual.")
        if typical and score != typical:
            direction = "higher" if score > typical else "lower"
            insights.append(f"Estimated impact is {direction} than your {category} average.")
        if not insights:
            insights.append(f"Estimated glycemic impact: {analysis['glycemicImpact']}.")

        logging.debug("Generating food insights from meal: %r", meal_text)
        food_insights = [
            f"{row['food_name']}: average estimated impact {row['avg_score']}/3 "
            f"across {row['count']} previous meals."
            for row in food_history if row["count"] >= 2
        ]
        logging.info("Generated %d food insights for user %s", len(food_insights), user_id)
        logging.debug("Generated food insights: %s", food_insights)
        insights.extend(food_insights)
        return insights
