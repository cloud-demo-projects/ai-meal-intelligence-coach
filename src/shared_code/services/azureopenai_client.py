import datetime
import logging
import uuid

from openai import AzureOpenAI
import os
from shared_code.services.supabase_client import supabase
from shared_code.helpers.utils import safe_parse_ai_output

logging.basicConfig(level=logging.INFO)
client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"]
)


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

# log meal to DB without analysis - used when we want to log meal first and analyze later (e.g. with image upload flow)
def log_meal(request_payload):
    user_id = request_payload.userId
    meal_text = request_payload.mealText
    meal_type = request_payload.mealType

    logging.info(f"Logging meal for user {user_id}: {meal_text} (type: {meal_type})")

    meal_insert = supabase.table("meals").insert({
        "user_id": user_id,
        "meal_text": meal_text,
        "meal_type": meal_type,
        "meal_time": datetime.datetime.utcnow().isoformat()
    }).execute()

    if not meal_insert.data:
            raise Exception("Failed to insert meal")

    logging.info(f"Saved meal for user {user_id}: {meal_insert.data}")


# Save meal to DB and return AI analysis based on meal text
def save_meal(user_id, meal_text, meal_type) -> str:
    logging.info(f"Saving meal for user {user_id}: {meal_text} (type: {meal_type})")

    meal_insert = supabase.table("meals").insert({
        "user_id": user_id,
        "meal_text": meal_text,
        "meal_type": meal_type,
        "meal_time": datetime.datetime.utcnow().isoformat()
    }).execute()

    if not meal_insert.data:
            raise Exception("Failed to insert meal")

    meal = meal_insert.data[0]
    meal_id = meal["id"]

    logging.info(f"Saved meal for user {user_id}: {meal_insert.data}")

    return meal_id


# Save meal payload to DB and generate insights based on AI result
def analyze_meal(request_payload):

    # Database call to save meal - we want to have the meal saved regardless of AI result to ensure we have a record of what the user logged
    user_id = request_payload.userId
    meal_text = request_payload.mealText
    meal_type = request_payload.mealType
    meal_id = save_meal(user_id, meal_text, meal_type)  # Save meal with provided or generated user_id

    # AI call to analyze meal
    prompt = f"""
    You are a metabolic health AI.

    Return ONLY valid JSON.
    NO markdown.
    NO triple backticks.
    NO explanation.

    Meal: {request_payload.mealText}

    JSON schema:
    {{
      "macros": {{
        "protein": "string",
        "carbs": "string",
        "fat": "string"
      }},
      "glycemicImpact": "low | medium | high",
      "predictedSpike": "string",
      "suggestions": ["string"]
    }}
    """

    response = client.chat.completions.create(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        messages=[
            {"role": "system", "content": "You are a clinical-grade metabolic health assistant."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )

    raw = response.choices[0].message.content

    return safe_parse_ai_output(raw), meal_id