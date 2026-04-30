import azure.functions as func
import logging
import json
from helpers.utils import validate_payload
from models.payload import User
from services.user_service import fetch_all_users, create_user_account

app =func.Blueprint()

@app.route(route="users", methods=["GET"], auth_level=func.AuthLevel.FUNCTION)
def get_users(req: func.HttpRequest) -> func.HttpResponse:
    try:

        result = fetch_all_users()

        if result:
            logging.info(f"Users fetched successfully")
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

        result = create_user_account(request_payload)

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