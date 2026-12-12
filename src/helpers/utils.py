import azure.functions as func
import json
import logging
import re
from models.payload import FoodEstimate, MealAnalysis
from pydantic import ValidationError

NON_FOODS = {
    "and", "with", "of", "a", "the", "cup", "cups", "g", "gram", "grams", "kg",
    "ml", "oz", "tbsp", "tsp", "serving", "servings", "slice", "slices",
}


def extract_foods(meal_text, candidates):
    """Keep distinct food phrases supported by the input, without guessing scores."""
    if not isinstance(candidates, list):
        return []
    text = " ".join(meal_text.casefold().split())
    foods = {}
    for item in candidates:
        try:
            food = FoodEstimate.model_validate(item)
        except ValidationError:
            continue
        name = " ".join(food.name.casefold().split()).strip(" .,;:!?")
        if not any(c.isalpha() for c in name) or name in NON_FOODS:
            continue
        if not re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text):
            continue
        food.name = name
        if name in foods and (foods[name].glycemicImpact, foods[name].impactScore) != (food.glycemicImpact, food.impactScore):
            food.impactScore = None
            food.glycemicImpact = "unknown"
        foods[name] = food
    return list(foods.values())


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


def safe_parse_ai_output(raw_text: str, meal_text: str = ""):
    """
    1. Clean text
    2. Parse JSON
    3. Validate with Pydantic
    4. Fallback if anything fails
    """

    try:
        cleaned = extract_json(raw_text)
        data = json.loads(cleaned)
        data["foods"] = extract_foods(meal_text, data.get("foods"))

        # strict validation
        validated = MealAnalysis(**data)

        return validated.model_dump()

    except ValidationError as exc:
        logging.warning("Invalid analysis fields: %s", [err["loc"] for err in exc.errors()])
        return {"error": "invalid_fields"}
    except (ValueError, AttributeError, TypeError):
        return {"error": "invalid_json"}


def clean_json_response(content: str):
    # remove ```json ... ``` wrappers if they appear
    content = re.sub(r"```json|```", "", content).strip()

    return json.loads(content)


LEGACY_SCORES = {"low": 2, "medium": 5.5, "high": 9}
STORED_SCORES = {str(n): n for n in range(1, 11)}


def impact_to_score(impact):
    """Use band midpoints only when an older estimate has no numeric score."""
    if isinstance(impact, dict):
        score = impact.get("impactScore")
        if score is not None:
            return score if type(score) is int and 1 <= score <= 10 else None
        impact = impact.get("glycemicImpact")
    if isinstance(impact, str):
        return STORED_SCORES.get(impact, LEGACY_SCORES.get(impact))
    return None
