import logging
from shared_code.services.food_extractor import extract_foods
from supabase import create_client
import os

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

def add_food_insights(supabase, user_id, meal_text):
    logging.info(f"Extracting foods from meal text for food insights: {meal_text}")

    foods = extract_foods(meal_text)

    good = []
    bad = []

    for food in foods:
        res = supabase.table("food_patterns") \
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
        insights.append(f"These foods work well for you: {', '.join(good)}")

    if bad:
        insights.append(f"These foods tend to spike you: {', '.join(bad)}")

    logging.info(f"Generated food insights: {insights}")

    return insights


def generate_insights(ai_meal_analysis, database_meal_id):

    analysis_res = supabase.table("meal_analysis").insert({
            "meal_id": database_meal_id,
            "protein": ai_meal_analysis["macros"].get("protein"),
            "carbs": ai_meal_analysis["macros"].get("carbs"),
            "fat": ai_meal_analysis["macros"].get("fat"),
            "glycemic_impact": ai_meal_analysis.get("glycemicImpact"),
            "predicted_spike": ai_meal_analysis.get("predictedSpike"),
            "suggestions": ai_meal_analysis.get("suggestions", [])
        }).execute()

    if not analysis_res.data:
        raise Exception("Analysis insert failed")

    logging.info(f"Saved meal analysis for meal {database_meal_id}: {analysis_res.data}")


def generate_personalized_insights(user_id, meal_text, patterns, analysis, meal_type=None):

    insights = []

    impact = analysis.get("glycemicImpact")
    impact_map = {"low": 1, "medium": 2, "high": 3}
    current_score = impact_map.get(impact)

    avg = patterns.get("avgImpact")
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
    food_insights = add_food_insights(supabase, user_id, meal_text)

    insights.extend(food_insights)

    return insights

# def generate_personalized_insights(patterns, analysis):

#     insights = []

#     impact = analysis.get("glycemicImpact")
#     avg = patterns.get("avgImpactScore")

#     if avg is not None:
#         if impact == "high" and avg >= 2:
#             insights.append("This meal is worse than your usual pattern. High spike risk for you.")

#         elif impact == "low" and avg >= 2:
#             insights.append("Good choice. This is better than your recent meals.")

#     if patterns.get("highImpactCount", 0) > 3:
#         insights.append("You’ve had several high-impact meals recently. Consider stabilizing meals.")

#     if not insights:
#         insights.append("Meal looks stable based on your recent history.")

#     return insights

