import logging
from statistics import mean

from helpers.pattern_engine import scored_meals
from helpers.utils import impact_to_score


class InsightEngine:
    def build_coaching(self, previous, analysis, meal_type, food_history):
        """Choose one next step using only evidence available before this meal."""
        score = impact_to_score(analysis.get("glycemicImpact"))
        if score is None:
            return None

        category = (meal_type or "").strip().lower()
        history = list(scored_meals(previous))
        scores = [value for _, value in history]
        matched = [value for kind, value in history if category and kind == category]
        use_type = len(matched) >= 2
        baseline = matched if use_type else scores
        average = round(mean(baseline), 2) if baseline else None
        scope = category if use_type else "meal"
        count = len(baseline)
        comparison = None
        if count:
            comparison = "higher" if score > average else "lower" if score < average else "similar"
            label = f"{scope} entries" if use_type else "meals"
            reason = (f"Estimated impact is {score}/3. Your previous {count} {label} "
                      f"averaged {average:g}/3.")
            if count == 1:
                reason = f"Estimated impact is {score}/3. Your one previous scored meal was {average:g}/3."
        else:
            reason = f"Estimated impact is {score}/3. This is your first scored meal in recent history."

        # Compare disjoint windows so no meal contributes to both sides of the trend.
        trend = None
        if len(scores) >= 6:
            recent, earlier = mean(scores[:3]), mean(scores[3:6])
            trend = {"recentAverage": round(recent, 2), "earlierAverage": round(earlier, 2),
                     "direction": "up" if recent > earlier else "down" if recent < earlier else "steady"}

        repeated = [row for row in food_history if row["count"] >= 2]
        food = max(repeated, key=lambda row: (row["count"], row["food_name"]), default=None)
        suggestions = [tip.strip() for tip in analysis.get("suggestions", []) if tip.strip()]
        if food:
            name = food["food_name"]
            reason += (f" {name} averaged {food['avg_score']:g}/3 across "
                       f"{food['count']} previous meals.")

        if food and (score == 3 or comparison == "higher"):
            action = f"Compare the portion of {name} with your last serving and note any difference in preparation."
        elif count >= 2 and comparison == "lower":
            action = f"Note what was different about this {scope} so you can repeat it if you liked it."
        elif trend and trend["direction"] == "up":
            action = "Compare the portions and ingredients in your last three meals with the three before them."
        elif food:
            action = f"Next time you log {name}, include its portion and preparation so you can compare estimates."
        elif score == 3 or comparison == "higher":
            action = suggestions[0] if suggestions else "Record portions next time so you can compare similar meals."
        elif not count:
            action = "Log another meal of the same type with portions to start a comparison."
        else:
            action = suggestions[0] if suggestions else "Include portions and preparation in your next meal log."

        return {
            "reason": reason, "nextStep": action, "currentScore": score,
            "baseline": {"mealType": category if use_type else None, "count": count,
                         "average": average, "comparison": comparison},
            "trend": trend,
            "disclaimer": "AI estimates use a 1–3 scale. No glucose measurements are used.",
        }

    def generate_personalized_insights(self, user_id, meal_text, patterns, analysis, meal_type=None, food_history=()):
        score = impact_to_score(analysis.get("glycemicImpact"))
        if score is None:
            return []

        insights = []
        avg = patterns.get("avgImpactScore")
        category = (meal_type or "").strip().lower()
        typical = patterns.get("mealTypeImpact", {}).get(category)

        if avg and score != avg:
            direction = "higher" if score > avg else "lower"
            insights.append(f"Estimated impact is {direction} than your previous meal average.")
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
