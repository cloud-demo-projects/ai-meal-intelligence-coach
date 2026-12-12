import azure.functions as func
import logging
import json
from uuid import UUID
import httpx
from postgrest.exceptions import APIError
from models.payload import MealLog, SuggestionRequest
from openai import OpenAIError
from services.meal_service import get_food_patterns, get_meal_history, process_meal, suggest_for_profile
from helpers.utils import validate_payload

app =func.Blueprint()


def respond(body, status):
    return func.HttpResponse(json.dumps(body), status_code=status, mimetype="application/json",
                             headers={"Cache-Control": "private, no-store"})


@app.route(route="users/{userId}/food-patterns", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def list_food_patterns(req: func.HttpRequest) -> func.HttpResponse:
    try:
        user_id = str(UUID(req.route_params.get("userId", "")))
    except ValueError:
        return respond({"error": "Use a valid user UUID."}, 400)
    try:
        result = get_food_patterns(user_id)
        logging.info("Fetched %d food patterns for user %s", len(result["foods"]), user_id)
        return respond(result, 200)
    except (APIError, httpx.TransportError) as exc:
        logging.error("Food lookup failed for user %s (%s, code=%s)", user_id,
                      type(exc).__name__, getattr(exc, "code", None))
        return respond({"error": "Food patterns are unavailable."}, 503)


@app.route(route="users/{userId}/meals", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def list_meals(req: func.HttpRequest) -> func.HttpResponse:
    try:
        user_id = str(UUID(req.route_params.get("userId", "")))
        limit = int(req.params.get("limit", "20"))
        offset = int(req.params.get("offset", "0"))
        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError
    except ValueError:
        return respond({"error": "Use a valid user UUID, limit 1–100 and offset >= 0."}, 400)

    try:
        result = get_meal_history(user_id, limit, offset)
        logging.info("Fetched %d meals for user %s at offset %d", len(result["meals"]), user_id, offset)
        return respond(result, 200)
    except (APIError, httpx.TransportError) as exc:
        logging.error("History lookup failed for user %s (%s, code=%s)", user_id,
                      type(exc).__name__, getattr(exc, "code", None))
        return respond({"error": "Meal history is unavailable."}, 503)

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
        logging.info("Meal processing %s for meal %s", result["status"], result["mealId"])

        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )

    except (APIError, httpx.TransportError) as exc:
        code = str(getattr(exc, "code", ""))
        logging.error("Meal insert failed for user %s (%s, code=%s)",
                      request_payload.userId, type(exc).__name__, code)
        if code == "23503":
            status, message = 404, "User not found"
        elif isinstance(exc, httpx.TransportError) or (len(code) == 3 and code.startswith("5")):
            status, message = 503, "Meal storage temporarily unavailable"
        else:
            status, message = 500, "Meal storage failed"
        return func.HttpResponse(json.dumps({"error": message}), status_code=status,
                                 mimetype="application/json")
    except Exception as e:
        logging.error("Meal processing failed (%s)", type(e).__name__)
        return func.HttpResponse(
            json.dumps({"error": "Meal processing failed"}),
            status_code=500,
            mimetype="application/json"
        )


@app.route(route="users/{userId}/meal-suggestions", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def meal_suggestions(req: func.HttpRequest) -> func.HttpResponse:
    try:
        user_id = str(UUID(req.route_params.get("userId", "")))
        payload = SuggestionRequest.model_validate_json(req.get_body())
    except ValueError:
        return respond({"error": "Select a profile and enter a request of 1–500 characters."}, 400)
    try:
        return respond(suggest_for_profile(user_id, payload.request), 200)
    except (APIError, httpx.TransportError, OpenAIError):
        return respond({"error": "Meal suggestions are temporarily unavailable. Please retry."}, 503)
    except ValueError:
        return respond({"error": "The meal service returned an incomplete suggestion. Please try again."}, 502)
