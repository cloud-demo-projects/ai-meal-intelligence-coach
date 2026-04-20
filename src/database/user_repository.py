import logging
import uuid
from services.supabase_client import supabase


# Fetch all users from DB
def fetch_all_users():
    logging.info("Fetching users from database")

    response = supabase.table("users") \
    .select("*") \
    .order("created_at", desc=True) \
    .limit(20) \
    .execute()

    return response.data


# create user and save to DB
def create_user(request_payload):
    logging.info(f"Creating user with email: {request_payload.email} and display name: {request_payload.displayName}")
    email = request_payload.email
    display_name = request_payload.displayName
    user_id = str(uuid.uuid4())

    user_insert = supabase.table("users").insert({
        "id": user_id,
        "email": email,
        "display_name": display_name
    }).execute()

    if not user_insert.data:
        raise Exception("Failed to insert user")

    logging.info(f"Created user: {user_insert.data}")

    return {
        "email": email,
        "display_name": display_name
    }