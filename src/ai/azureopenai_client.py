
import base64
import json
from openai import AzureOpenAI
import os
from ai.meal_prompt import PHOTO_PROMPT, meal_prompt
from helpers.utils import extract_json, safe_parse_ai_output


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
        response_format={"type": "json_object"},
        temperature=0.3
    )

    if not response.choices:
        return {"error": "empty_response"}
    choice = response.choices[0]
    if choice.finish_reason in ("content_filter", "length"):
        return {"error": choice.finish_reason}
    raw = choice.message.content

    return safe_parse_ai_output(raw, request_payload.mealText)


def analyze_photo(image: bytes):
    """Return a reviewable estimate without inserting a meal or changing scores."""
    data = base64.b64encode(image).decode("ascii")
    response = client.with_options(timeout=60, max_retries=0).chat.completions.create(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        messages=[
            {"role": "system", "content": PHOTO_PROMPT},
            {"role": "user", "content": [
                {"type": "text", "text": "Analyze this meal image and return the requested JSON."},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + data}},
            ]},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    if not response.choices or response.choices[0].finish_reason != "stop":
        return {"error": "incomplete_response"}
    raw = response.choices[0].message.content
    try:
        payload = json.loads(extract_json(raw or ""))
        if not isinstance(payload, dict):
            return {"error": "invalid_response"}
        description = payload.get("mealText")
        if "mealText" not in payload and isinstance(payload.get("foods"), list):
            description = ", ".join(item["name"] for item in payload["foods"]
                                    if isinstance(item, dict) and isinstance(item.get("name"), str))
    except (ValueError, KeyError, TypeError):
        return {"error": "invalid_response"}
    if description is None:
        return None
    if not isinstance(description, str) or not description.strip():
        return {"error": "invalid_description"}
    analysis = safe_parse_ai_output(json.dumps(payload.get("analysis", payload)), description)
    if "error" in analysis:
        return analysis
    return {"mealText": description.strip(), "analysis": analysis}
