from database.meal_repository import MealRepository
from helpers.utils import impact_to_score

meal_repo = MealRepository()


class InsightEngine:
    def generate_personalized_insights(self, user_id, meal_text, patterns, analysis, meal_type=None):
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

        insights.extend(meal_repo.add_food_insights(user_id, meal_text))
        return insights
