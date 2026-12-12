import azure.functions as func
import logging
import json
from models.payload import MealLog
from services.meal_service import process_meal
from helpers.utils import validate_payload

app =func.Blueprint()

@app.route(route="meals", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def log_meal(req: func.HttpRequest) -> func.HttpResponse:
    try:
        logging.info("Received meal logging request")
        logging.debug("Meal request body: %r", req.get_body())

        request_payload, error = validate_payload(req, MealLog)

        if error:
            logging.warning("Meal logging rejected: invalid payload")
            return func.HttpResponse(
                json.dumps({"error": error}),
                status_code=400,
                mimetype="application/json"
            )

        result = process_meal(request_payload)
        logging.info("Meal processing completed for meal %s", result["mealId"])

        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )

    except Exception as e:
        logging.error("Meal processing failed (%s)", type(e).__name__)
        return func.HttpResponse(
            json.dumps({"error": "Meal processing failed"}),
            status_code=500,
            mimetype="application/json"
        )
