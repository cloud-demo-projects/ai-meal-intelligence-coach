import datetime
import json
import logging

import httpx
from openai import OpenAIError
from postgrest.exceptions import APIError

from ai.azureopenai_client import analyze_meal, suggest_meal
from models.payload import impact_label
from helpers.utils import STORED_SCORES, impact_to_score
from helpers.pattern_engine import compute_user_patterns
from helpers.insight_engine import InsightEngine
from database.meal_repository import FoodPatternConflict, MealRepository
from database.analysis_repository import AnalysisRepository

meal_repo = MealRepository()
analysis_repo = AnalysisRepository()
insight_engine = InsightEngine()


def get_food_patterns(user_id):
    foods = []
    for row in meal_repo.get_food_patterns(user_id):
        score = row.get("avg_score")
        count = row.get("count")
        if not count or count < 1 or score is None or not 1 <= score <= 10:
            continue
        foods.append({
            "name": row["food_name"], "mealCount": count,
            "averageImpact": round(score, 2), "lastUpdated": row.get("last_updated"),
        })
    foods.sort(key=lambda food: (-food["mealCount"], food["name"]))
    return {"userId": user_id, "foods": foods}


def _latest(rows):
    return max(rows or [], key=lambda row: row.get("created_at") or "", default=None)


def _history_entry(row, user_id, window):
    stored = _latest(row.get("meal_analysis"))
    snapshot = _latest(row.get("insights"))
    review = {}
    if snapshot:
        try:
            data = json.loads(snapshot["insight_text"])
            if isinstance(data, dict):
                review = data
        except (ValueError, TypeError):
            logging.warning("Invalid review for meal %s", row["id"])
    analysis = None
    if stored:
        raw = stored.get("glycemic_impact")
        score = impact_to_score(raw)
        analysis = {
            "macros": {
                **{key: stored.get(key) for key in ("protein", "carbs", "fat")},
                "calories": review.get("calories"),
                "fibre": review.get("fibre"),
            },
            "impactScore": STORED_SCORES.get(raw),
            "glycemicImpact": impact_label(score) if score else "unknown",
            "predictedSpike": stored.get("predicted_spike"),
            "suggestions": stored["suggestions"] if isinstance(stored.get("suggestions"), list) else [],
            "foods": review.get("foods", []),
        }
    return {
        "mealId": row["id"], "userId": user_id, "meal": row["meal_text"],
        "mealType": row["meal_type"], "timestamp": row["meal_time"],
        "analysis": analysis, "coaching": review.get("coaching"),
        "insights": review.get("insights", []),
        "patterns": review.get("patterns") if review.get("scaleMax") == 10 else compute_user_patterns(window),
        "status": "completed" if analysis else "analysis_unavailable",
    }


def get_meal_history(user_id, limit, offset):
    # Nine older rows complete the ten-meal window for legacy entries.
    rows = meal_repo.get_history(user_id, offset, limit + 9)
    for row in rows:
        latest = _latest(row.get("meal_analysis"))
        row["meal_analysis"] = [latest] if latest else []
    return {
        "meals": [_history_entry(row, user_id, rows[i:i + 10])
                  for i, row in enumerate(rows[:limit])],
        "hasMore": len(rows) > limit,
    }


def process_meal(request_payload):
    user_id = str(request_payload.userId)
    text = request_payload.mealText
    meal_type = request_payload.mealType
    meal_id = meal_repo.save_meal(user_id, text, meal_type)
    result = {
        "mealId": meal_id,
        "userId": user_id,
        "meal": text,
        "mealType": meal_type,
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
        stage = "review_storage"
        meal_repo.save_review(user_id, meal_id, {
            "scaleMax": 10,
            "calories": analysis["macros"].get("calories"),
            "fibre": analysis["macros"].get("fibre"),
            "foods": analysis.get("foods", []), "coaching": result["coaching"],
            "patterns": result["patterns"], "insights": result["insights"],
        })
    except (APIError, httpx.TransportError, FoodPatternConflict) as exc:
        logging.error("Meal %s failed at %s (%s, code=%s)", meal_id, stage,
                      type(exc).__name__, getattr(exc, "code", None))
        return {**result, "status": "processing_incomplete", "issue": stage}

    return {**result, "status": "completed"}


def suggest_for_profile(user_id, request):
    meals = [{"type": row["meal_type"], "description": row["meal_text"][:300]}
             for row in meal_repo.get_history(user_id, 0, 30)]
    foods = [{"name": food["name"][:100], "mealCount": food["mealCount"]}
             for food in get_food_patterns(user_id)["foods"][:20]]
    suggestion = suggest_meal(request, meals, foods)
    return {"userId": user_id, "suggestion": suggestion,
            "mealCount": len(meals), "foodCount": len(foods)}
