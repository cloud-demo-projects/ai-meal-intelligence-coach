import azure.functions as func
import logging
import json
import datetime
from shared_code.models.payload import MealLog
from shared_code.services.azureopenai_client import analyze_meal
from shared_code.services.insight_engine import generate_insights
from shared_code.helpers.utils import validate_payload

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
        insights = generate_insights(ai_meal_analysis, database_meal_id)

        response = {
            "mealId": database_meal_id,
            "userId": request_payload.userId,
            "meal": request_payload.mealText,
            "analysis": ai_meal_analysis,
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