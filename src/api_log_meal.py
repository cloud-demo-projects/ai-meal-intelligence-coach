import azure.functions as func
import logging
import json
import datetime
from shared_code.models.payload import MealLog
from shared_code.services.azureopenai_client import analyze_meal
from shared_code.services.food_pattern_engine import update_food_patterns
from shared_code.services.insight_engine import generate_insights
from shared_code.helpers.utils import validate_payload
from shared_code.services.history_service import get_recent_meals
from shared_code.services.pattern_engine import compute_user_patterns
from shared_code.services.insight_engine import generate_personalized_insights  

app =func.Blueprint()

@app.route(route="meals", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def log_meal(req: func.HttpRequest) -> func.HttpResponse:
    try:
        logging.info(f"Received log meal request: {req.get_body()}")

        # Payload validation
        request_payload, error = validate_payload(req, MealLog)

        if error:
            return func.HttpResponse(
                json.dumps({"error": error}),
                status_code=400,
                mimetype="application/json"
            )

        # Persist meal prompt and call AI
        ai_meal_analysis, database_meal_id = analyze_meal(request_payload)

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

        # =========================
        # After analysis and insights are generated, update food patterns with new meal data to ensure patterns evolve with each meal logged
        # =========================
        #
        update_food_patterns(request_payload.userId, request_payload.mealText, ai_meal_analysis)

        response = {
            "mealId": database_meal_id,
            "userId": request_payload.userId,
            "meal": request_payload.mealText,
            "analysis": ai_meal_analysis,
            "patterns": patterns,
            "insights": insights,
            "timestamp": datetime.datetime.utcnow().isoformat()
        }

        return func.HttpResponse(
            json.dumps(response),
            status_code=200,
            mimetype="application/json"
        )

    except Exception as e:
        return func.HttpResponse(
            json.dumps({"error": str(e)}),
            status_code=500,
            mimetype="application/json"
        )