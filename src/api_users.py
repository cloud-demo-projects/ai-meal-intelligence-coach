import azure.functions as func
import logging
import json
from shared_code.helpers.utils import validate_payload
from shared_code.models.payload import User
from shared_code.services.azureopenai_client import  create_user, fetch_all_users

app =func.Blueprint()

@app.route(route="users", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def get_users(req: func.HttpRequest) -> func.HttpResponse:
    try:

        # AI call
        response = fetch_all_users()

        if response:
            logging.info(f"Users fetched successfully")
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



@app.route(route="users", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def create_users(req: func.HttpRequest) -> func.HttpResponse:
    try:
        logging.info(f"Received log meal request: {req.get_body()}")

        # Payload validation
        request_payload, error = validate_payload(req, User)

        if error:
            return func.HttpResponse(
                json.dumps({"error": error}),
                status_code=400,
                mimetype="application/json"
            )

        # AI call
        ai_result = create_user(request_payload)

        if ai_result:
            logging.info(f"User created successfully: {request_payload.email}")
            response = {
                "email": {request_payload.email},
                "Result": "User onboarded successfully"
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