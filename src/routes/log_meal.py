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
        logging.info(f"Received log meal request: {req.get_body()}")

        # Payload validation
        request_payload, error = validate_payload(req, MealLog)

        if error:
            return func.HttpResponse(
                json.dumps({"error": error}),
                status_code=400,
                mimetype="application/json"
            )

        result = process_meal(request_payload)

        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )

    except Exception as e:
        return func.HttpResponse(
            json.dumps({"error": str(e)}),
            status_code=500,
            mimetype="application/json"
        )