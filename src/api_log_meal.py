import azure.functions as func
import logging
import json
import datetime
from shared_code.services.azureopenai_client import analyze_meal
from shared_code.services.insight_engine import generate_insights

app =func.Blueprint()

@app.route(route="log-meal", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def log_meal(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()

        user_id = body.get("userId")
        meal_text = body.get("mealText")
        image_url = body.get("imageUrl")
        timestamp = body.get("timestamp")

        if not meal_text:
            return func.HttpResponse(
                json.dumps({"error": "mealText is required"}),
                status_code=400,
                mimetype="application/json"
            )

        # AI call
        ai_result = analyze_meal(meal_text, image_url)

        # Insight logic
        insights = generate_insights(user_id, ai_result)

        response = {
            "meal": meal_text,
            "analysis": ai_result,
            "insights": insights,
            "timestamp": timestamp or datetime.datetime.utcnow().isoformat()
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