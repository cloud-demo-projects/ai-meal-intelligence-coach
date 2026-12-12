import azure.functions as func
import logging
import json
import httpx
from postgrest.exceptions import APIError
from helpers.utils import validate_payload
from models.payload import User
from database.user_repository import EmailAlreadyRegistered
from services.user_service import fetch_all_users, create_user_account

app =func.Blueprint()

@app.route(route="users", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def get_users(req: func.HttpRequest) -> func.HttpResponse:
    mode = req.params.get("all", "false").lower()
    if mode not in ("true", "false") or (
        mode == "true" and ("limit" in req.params or "offset" in req.params)
    ):
        logging.warning("Invalid user retrieval mode")
        return func.HttpResponse(
            json.dumps({"error": "Use all=true alone or all=false with optional limit and offset"}),
            status_code=400,
            mimetype="application/json"
        )

    try:
        limit = int(req.params.get("limit", "20"))
        offset = int(req.params.get("offset", "0"))
        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError
    except ValueError:
        logging.warning("Invalid user pagination parameters")
        return func.HttpResponse(
            json.dumps({"error": "Use integers with limit from 1 to 100 and offset >= 0"}),
            status_code=400,
            mimetype="application/json"
        )

    try:
        result = fetch_all_users(limit=limit, offset=offset, include_all=mode == "true")

        logging.info("Fetched %d users", len(result))
        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )

    except Exception as e:
        code = str(e.code) if isinstance(e, APIError) else None
        unavailable = isinstance(e, httpx.TransportError) or (
            code is not None and len(code) == 3 and code.isdecimal() and code.startswith("5")
        )
        logging.error("User lookup failed (%s, code=%s, all=%s, limit=%d, offset=%d)",
                      type(e).__name__, code, mode, limit, offset)
        message = "User lookup temporarily unavailable" if unavailable else "User lookup failed"
        return func.HttpResponse(
            json.dumps({"error": message}),
            status_code=503 if unavailable else 500,
            mimetype="application/json"
        )



@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def create_users(req: func.HttpRequest) -> func.HttpResponse:
    try:
        logging.info("Received user registration request")
        logging.debug("Registration request body: %r", req.get_body())
        request_payload, error = validate_payload(req, User)

        if error:
            logging.warning("User registration rejected: invalid payload")
            return func.HttpResponse(
                json.dumps({"error": error}),
                status_code=400,
                mimetype="application/json"
            )

        result = create_user_account(request_payload)
        logging.info("User registration completed for %r", request_payload.email)

        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )

    except EmailAlreadyRegistered:
        logging.warning("User registration rejected: duplicate email")
        return func.HttpResponse(
            json.dumps({"error": "Email already registered"}),
            status_code=409,
            mimetype="application/json"
        )
    except Exception as exc:
        logging.error("User registration failed (%s)", type(exc).__name__)
        return func.HttpResponse(
            json.dumps({"error": "User registration failed"}),
            status_code=500,
            mimetype="application/json"
        )
