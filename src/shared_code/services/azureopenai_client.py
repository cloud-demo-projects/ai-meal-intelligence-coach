from openai import AzureOpenAI
import os
from shared_code.helpers.utils import clean_json_response, safe_parse_ai_output

client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"]
)

def analyze_meal(meal_text, image_url=None):

    prompt = f"""
    You are a metabolic health AI.

    Return ONLY valid JSON.
    NO markdown.
    NO triple backticks.
    NO explanation.

    Meal: {meal_text}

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
    return safe_parse_ai_output(raw)