from database.user_repository import UserRepository

user_repo = UserRepository()

def fetch_all_users():
    response = user_repo.fetch_all_users()
    return response


def create_user_account(request_payload):
    user = user_repo.create_user(request_payload)
    return {
        "email": user["email"],
        "Result": "User onboarded successfully"
    }
