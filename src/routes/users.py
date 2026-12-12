import azure.functions as func
import logging
import json
from helpers.utils import validate_payload
from models.payload import User
from database.user_repository import EmailAlreadyRegistered
from services.user_service import fetch_all_users, create_user_account

app =func.Blueprint()

@app.route(route="users", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def get_users(req: func.HttpRequest) -> func.HttpResponse:
    try:

        result = fetch_all_users()

        logging.info("Fetched %d users", len(result))
        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )

    except Exception as e:
        logging.error("User lookup failed (%s)", type(e).__name__)
        return func.HttpResponse(
            json.dumps({"error": "User lookup failed"}),
            status_code=500,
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
