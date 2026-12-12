import azure.functions as func
import json
import re
from models.payload import MealAnalysis
from pydantic import ValidationError

def extract_foods(meal_text: str):

    # VERY simple tokenizer (upgrade later)
    stop_words = {"with", "and", "the", "a", "of"}

    words = meal_text.lower().replace(",", "").split()

    foods = [w for w in words if w not in stop_words]

    return list(set(foods))  # unique foods


def validate_payload(req: func.HttpRequest, model_class):
    try:
        request_body = req.get_json()
        request_payload = model_class.model_validate(request_body)
        return request_payload, None

    except ValidationError as e:
        return None, f"Invalid JSON payload: {str(e)}"
    except ValueError:
        return None, "Invalid JSON body"


def extract_json(text: str) -> str:
    """
    Removes markdown wrappers and extracts JSON safely.
    """
    text = text.strip()

    # remove ```json and ```
    text = re.sub(r"```json|```", "", text).strip()

    return text


def safe_parse_ai_output(raw_text: str):
    """
    1. Clean text
    2. Parse JSON
    3. Validate with Pydantic
    4. Fallback if anything fails
    """

    try:
        cleaned = extract_json(raw_text)
        data = json.loads(cleaned)

        # strict validation
        validated = MealAnalysis(**data)

        return validated.model_dump()

    except Exception as e:
        # SAFE fallback (never crash API)
        return {
            "macros": {
                "protein": "unknown",
                "carbs": "unknown",
                "fat": "unknown"
            },
            "glycemicImpact": "unknown",
            "predictedSpike": "unknown",
            "suggestions": [
                "AI response could not be parsed",
                "Try logging meal again"
            ],
            "error": str(e)
        }


def clean_json_response(content: str):
    # remove ```json ... ``` wrappers if they appear
    content = re.sub(r"```json|```", "", content).strip()

    return json.loads(content)


def impact_to_score(impact: str):
    return {
        "low": 1,
        "medium": 2,
        "high": 3
    }.get(impact)