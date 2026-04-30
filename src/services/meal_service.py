import datetime
from ai.azureopenai_client import analyze_meal
from helpers.pattern_engine import compute_user_patterns
from helpers.insight_engine import InsightEngine
from database.meal_repository import MealRepository
from database.analysis_repository import AnalysisRepository

meal_repo = MealRepository()
analysis_repo = AnalysisRepository()
insight_repo = InsightEngine()

def process_meal(request_payload):

    # Persist meal prompt and call AI
    ai_meal_analysis, database_meal_id = analyze_meal(request_payload)

    # After analysis and insights are generated, update food patterns with new meal data to ensure patterns evolve with each meal logged
    meal_repo.update_food_patterns(request_payload.userId, request_payload.mealText, ai_meal_analysis)

    # Insight logic
    analysis_repo.generate_insights(ai_meal_analysis, database_meal_id)

    # Fetch User History
    # for pattern analysis - this can be used to identify trends in the user's meals and how they relate to the AI's analysis, allowing for more personalized insights and recommendations over time.
    history = meal_repo.get_recent_meals(request_payload.userId, limit=10) # Fetch recent meals for pattern analysis - adjust limit as needed

    # Compute User patterns
    # based on history and current meal - this can help identify trends in the user's meals and how they relate to the AI's analysis, allowing for more personalized insights and recommendations over time.
    patterns = compute_user_patterns(history) # Compute patterns based on recent meal history - this can include average glycemic impact, common meal types, etc.

    # Personalized Insight Generation 
    # this can provide more tailored feedback to the user based on their unique meal patterns and how the current meal fits into those patterns.
    insights = insight_repo.generate_personalized_insights(request_payload.userId, request_payload.mealText, patterns, ai_meal_analysis, request_payload.mealType) # Generate personalized insights based on patterns and current meal analysis - this can provide more tailored feedback to the user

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