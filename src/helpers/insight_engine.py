from database.meal_repository import MealRepository

meal_repo = MealRepository()

class InsightEngine:

    def generate_personalized_insights(self, user_id, meal_text, patterns, analysis, meal_type=None):

        insights = []

        impact = analysis.get("glycemicImpact")
        impact_map = {"low": 1, "medium": 2, "high": 3}
        current_score = impact_map.get(impact)

        avg = patterns.get("avgImpactScore")
        recent = patterns.get("recentAvgImpact")
        meal_type_avg = patterns.get("mealTypeImpact", {})

        # =========================
        # 1. Relative performance vs baseline
        # =========================
        if avg and current_score:
            if current_score > avg:
                insights.append("This meal is worse than your usual glucose response.")

            elif current_score < avg:
                insights.append("This meal performs better than your average—good choice.")

        # =========================
        # 2. Trend awareness (last 3 meals)
        # =========================
        if recent and current_score:
            if recent > avg:
                insights.append("Your recent meals have been spiking more than usual.")

            if current_score < recent:
                insights.append("This meal helps stabilize your recent spike trend.")

        # =========================
        # 3. Meal-type intelligence
        # =========================
        if meal_type and meal_type in meal_type_avg:
            mt_avg = meal_type_avg[meal_type]

            if current_score > mt_avg:
                insights.append(f"This {meal_type} is worse than your usual {meal_type} pattern.")

            elif current_score < mt_avg:
                insights.append(f"This is one of your better {meal_type} choices.")

        # =========================
        # 4. Risk detection
        # =========================
        if current_score == 3:
            insights.append("High spike risk. Consider adding fiber or reducing carbs.")

        elif current_score == 1:
            insights.append("Low spike meal. Supports stable glucose.")

        # =========================
        # 5. Behavioral pattern hint
        # =========================
        if avg and avg >= 2.3:
            insights.append("You seem generally spike-prone. Focus on consistent low-impact meals.")

        # =========================
        # 6. Fallback
        # =========================
        if not insights:
            insights.append("Meal is consistent with your metabolic pattern.")

        # =========================
        # 🔥 NEW: Food intelligence layer
        # =========================
        food_insights = meal_repo.add_food_insights(user_id, meal_text)

        insights.extend(food_insights)

        return insights

