import json
import logging
from uuid import UUID

import azure.functions as func
import httpx
from postgrest.exceptions import APIError
from pydantic import ValidationError

from database.glucose_repository import GlucoseRepository
from models.glucose import Reading

app = func.Blueprint()


def respond(body, status=200):
    return func.HttpResponse(json.dumps(body), status_code=status, mimetype="application/json",
                             headers={"Cache-Control": "private, no-store"})


def serialize(row):
    return {
        "id": row["id"], "mealId": row["meal_id"], "context": row["context"],
        "recordedAt": row["recorded_at"], "value": row["value"], "unit": "mg/dL",
    }


@app.route(route="users/{userId}/glucose-readings", methods=["GET", "POST"],
           auth_level=func.AuthLevel.FUNCTION)
def glucose_readings(req: func.HttpRequest) -> func.HttpResponse:
    try:
        user_id = str(UUID(req.route_params.get("userId", "")))
        if req.method == "POST":
            reading = Reading.model_validate(req.get_json())
            meal_id = str(reading.mealId) if reading.mealId else None
        else:
            meal_id = str(UUID(req.params["mealId"])) if "mealId" in req.params else None
            limit = int(req.params.get("limit", "20"))
            offset = int(req.params.get("offset", "0"))
            if not 1 <= limit <= 100 or offset < 0:
                raise ValueError
    except ValidationError:
        return respond({"error": "Check the reading, unit, context, meal link and measurement time."}, 400)
    except ValueError:
        return respond({"error": "Invalid JSON, profile ID, meal ID or page parameters."}, 400)

    try:
        repo = GlucoseRepository()
        if meal_id and not repo.meal_belongs_to(user_id, meal_id):
            return respond({"error": "Meal not found for this profile."}, 404)
        if req.method == "POST":
            row = repo.save(reading.to_record(user_id))
            if not row:
                return respond({"error": "Could not confirm the save. Check history before retrying."}, 502)
            logging.info("Saved reading %s for user %s, meal %s", row["id"], user_id, meal_id)
            return respond(serialize(row), 201)
        rows = repo.history(user_id, meal_id, limit, offset)
        logging.info("Fetched %d readings for user %s, offset %d", min(limit, len(rows)), user_id, offset)
        return respond({"userId": user_id, "readings": [serialize(r) for r in rows[:limit]],
                        "hasMore": len(rows) > limit})
    except (APIError, httpx.TransportError) as exc:
        logging.error("Glucose %s failed (%s, code=%s)", req.method, type(exc).__name__,
                      getattr(exc, "code", None))
        if getattr(exc, "code", None) == "23503":
            return respond({"error": "Profile or meal not found."}, 404)
        return respond({"error": "Glucose storage unavailable. Check history before retrying."}, 503)
