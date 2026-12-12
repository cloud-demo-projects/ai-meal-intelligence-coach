import datetime
import logging

import httpx
from openai import OpenAIError
from postgrest.exceptions import APIError

from ai.azureopenai_client import analyze_meal
from helpers.pattern_engine import compute_user_patterns
from helpers.insight_engine import InsightEngine
from database.meal_repository import FoodPatternConflict, MealRepository
from database.analysis_repository import AnalysisRepository

meal_repo = MealRepository()
analysis_repo = AnalysisRepository()
insight_engine = InsightEngine()


def process_meal(request_payload):
    user_id = str(request_payload.userId)
    text = request_payload.mealText
    meal_type = request_payload.mealType
    meal_id = meal_repo.save_meal(user_id, text, meal_type)
    result = {
        "mealId": meal_id,
        "userId": user_id,
        "meal": text,
        "analysis": None,
        "patterns": None,
        "insights": [],
        "coaching": None,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }

    try:
        analysis = analyze_meal(request_payload)
    except (OpenAIError, httpx.TransportError) as exc:
        status = getattr(exc, "status_code", None)
        logging.warning("AI request failed for meal %s (%s, HTTP %s, code=%s)",
                        meal_id, type(exc).__name__, status, getattr(exc, "code", None))
        return {**result, "status": "analysis_unavailable",
                "issue": "ai_rate_limit" if status == 429 else "ai_request"}

    if not analysis or "error" in analysis:
        logging.warning("Meal %s saved without valid analysis (%s)", meal_id,
                        (analysis or {}).get("error", "empty_response"))
        return {**result, "status": "analysis_unavailable", "issue": "ai_response"}

    result["analysis"] = analysis
    stage = "analysis_storage"
    try:
        analysis_repo.generate_insights(analysis, meal_id)
        stage = "meal_history"
        history = meal_repo.get_recent_meals(user_id, limit=11)
        previous = [meal for meal in history if meal.get("id") != meal_id][:10]
        result["patterns"] = compute_user_patterns(history[:10])
        stage = "food_patterns"
        food_history = meal_repo.update_food_patterns(user_id, text, analysis)
        result["coaching"] = insight_engine.build_coaching(
            previous, analysis, meal_type, food_history
        )
        result["insights"] = insight_engine.generate_personalized_insights(
            user_id, text, compute_user_patterns(previous), analysis, meal_type, food_history
        )
    except (APIError, httpx.TransportError, FoodPatternConflict) as exc:
        logging.error("Meal %s failed at %s (%s, code=%s)", meal_id, stage,
                      type(exc).__name__, getattr(exc, "code", None))
        return {**result, "status": "processing_incomplete", "issue": stage}

    return {**result, "status": "completed"}
