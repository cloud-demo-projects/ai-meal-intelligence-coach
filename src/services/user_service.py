from database.user_repository import UserRepository

user_repo = UserRepository()

def fetch_all_users(limit=20, offset=0, *, include_all=False):
    if not include_all:
        return user_repo.fetch_user_page(limit=limit, offset=offset)

    users = []
    # Supabase may cap a page below the requested size.
    while page := user_repo.fetch_user_page(limit=100, offset=len(users)):
        users.extend(page)
    return users


def create_user_account(request_payload):
    user = user_repo.create_user(request_payload)
    return {
        "email": user["email"],
        "Result": "User onboarded successfully"
    }
