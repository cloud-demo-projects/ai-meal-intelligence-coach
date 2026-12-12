def meal_prompt(meal_text: str) -> str:
    return f"""
    You are a metabolic health AI.

    Return ONLY valid JSON.
    NO markdown.
    NO triple backticks.
    NO explanation.

    Meal: {meal_text}

    List each explicitly named food once. Copy its name from the meal, keeping
    multi-word names like "brown rice" together. Omit portions, units and fillers.
    Do not infer hidden ingredients. Estimate each food's glycemic impact separately
    for its stated portion. Never assign the overall rating by default. Use
    "unknown" when uncertain and an empty list if no foods can be identified.

    JSON schema:
    {{
      "foods": [{{"name": "string", "glycemicImpact": "low | medium | high | unknown"}}],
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
