
from openai import AzureOpenAI
import os
from ai.meal_prompt import meal_prompt
from helpers.utils import safe_parse_ai_output


client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"]
)

def analyze_meal(request_payload):
    response = client.chat.completions.create(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        messages=[
            {"role": "system", "content": "You are a clinical-grade metabolic health assistant."},
            {"role": "user", "content": meal_prompt(request_payload.mealText)}
        ],
        temperature=0.3
    )

    raw = response.choices[0].message.content if response.choices else None

    return safe_parse_ai_output(raw, request_payload.mealText)
