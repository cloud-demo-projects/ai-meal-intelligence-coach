import datetime
from services.azureopenai_client import analyze_meal
from database.analysis_repository import generate_insights
from services.pattern_engine import compute_user_patterns
from services.insight_engine import generate_personalized_insights
from  database.meal_repository import update_food_patterns
from database.meal_repository import get_recent_meals


def process_meal(request_payload):

    # Persist meal prompt and call AI
    ai_meal_analysis, database_meal_id = analyze_meal(request_payload)

    # =========================
    # After analysis and insights are generated, update food patterns with new meal data to ensure patterns evolve with each meal logged
    # =========================
    update_food_patterns(request_payload.userId, request_payload.mealText, ai_meal_analysis)

    # Insight logic
    generate_insights(ai_meal_analysis, database_meal_id)

    # =========================
    # FETCH USER HISTORY
    # =========================
    history = get_recent_meals(request_payload.userId, limit=10) # Fetch recent meals for pattern analysis - adjust limit as needed

    # =========================
    # COMPUTE PATTERNS
    # =========================
    patterns = compute_user_patterns(history) # Compute patterns based on recent meal history - this can include average glycemic impact, common meal types, etc.

    # =========================
    # PERSONALIZED INSIGHTS
    # =========================
    insights = generate_personalized_insights(request_payload.userId, request_payload.mealText, patterns, ai_meal_analysis, request_payload.mealType) # Generate personalized insights based on patterns and current meal analysis - this can provide more tailored feedback to the user

    response = {
        "mealId": database_meal_id,
        "userId": request_payload.userId,
        "meal": request_payload.mealText,
        "analysis": ai_meal_analysis,
        "patterns": patterns,
        "insights": insights,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

    return response