import os
from openai import AzureOpenAI
from ai.base_ai_client import BaseAIClient
from shared_code.helpers.utils import safe_parse_ai_output


class AzureOpenAIClient(BaseAIClient):

    def __init__(self):
        self.client = AzureOpenAI(
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.environ["AZURE_OPENAI_API_VERSION"],
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"]
        )

    def analyze_meal(self, meal_text: str) -> dict:

        response = self.client.chat.completions.create(
            model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
            messages=[
                {"role": "system", "content": "You are a metabolic health AI. Return JSON only."},
                {"role": "user", "content": f"Analyze meal: {meal_text}"}
            ],
            temperature=0.2
        )

        raw = response.choices[0].message.content

        return safe_parse_ai_output(raw)