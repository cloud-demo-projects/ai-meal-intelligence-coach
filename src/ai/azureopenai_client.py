
from openai import AzureOpenAI
import os
from helpers.utils import safe_parse_ai_output
from database.meal_repository import MealRepository

client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"]
)

meal_repo = MealRepository()



# Save meal payload to DB and generate insights based on AI result
def analyze_meal(request_payload):

    # Database call to save meal - we want to have the meal saved regardless of AI result to ensure we have a record of what the user logged
    user_id = request_payload.userId
    meal_text = request_payload.mealText
    meal_type = request_payload.mealType
    meal_id = meal_repo.save_meal(user_id, meal_text, meal_type)  # Save meal with provided or generated user_id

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