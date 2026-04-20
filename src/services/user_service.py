import azure.functions as func
import logging
from database.user_repository import create_user, fetch_all_users

def fetch_all_users():
    response = fetch_all_users()

    return response


def create_user(request_payload):
    ai_result = create_user(request_payload)

    if ai_result:
        logging.info(f"User created successfully: {request_payload.email}")
        response = {
            "email": {request_payload.email},
            "Result": "User onboarded successfully"
        }

    return response