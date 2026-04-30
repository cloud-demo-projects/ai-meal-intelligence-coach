import azure.functions as func
import logging
from database.user_repository import UserRepository

user_repo = UserRepository()

def fetch_all_users():
    response = user_repo.fetch_all_users()
    return response


def create_user_account(request_payload):
    ai_result = user_repo.create_user(request_payload)

    if ai_result:
        logging.info(f"User created successfully: {request_payload.email}")
        response = {
            "email": {request_payload.email},
            "Result": "User onboarded successfully"
        }

    return response