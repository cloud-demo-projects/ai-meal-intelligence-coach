import logging
import uuid
from database.base_repository import BaseRepository
from postgrest.exceptions import APIError


class EmailAlreadyRegistered(Exception):
    pass

class UserRepository(BaseRepository):

    # Fetch all users from DB
    def fetch_all_users(self):
        logging.info("Fetching users from database")

        response = self.db.table("users") \
        .select("*") \
        .order("created_at", desc=True) \
        .limit(20) \
        .execute()

        return response.data


    # create user and save to DB
    def create_user(self, request_payload):
        email = request_payload.email
        display_name = request_payload.displayName
        user_id = str(uuid.uuid4())
        logging.info("Creating user with email %r and display name %r", email, display_name)

        try:
            user_insert = self.db.table("users").insert({
                "id": user_id,
                "email": email,
                "display_name": display_name
            }).execute()
        except APIError as exc:
            if exc.code == "23505" and "users_email_key" in exc.message:
                raise EmailAlreadyRegistered() from exc
            raise

        if not user_insert.data:
            raise Exception("Failed to insert user")

        logging.info("Saved user %s", user_id)
        logging.debug("Created user: %s", user_insert.data)
        return {
            "email": email,
            "display_name": display_name
        }
