def generate_insights(user_id, ai_result):

    glycemic = ai_result.get("glycemicImpact")

    if glycemic == "high":
        return "High spike risk. Add fiber or reduce carbs."

    if glycemic == "medium":
        return "Moderate impact. Consider balancing with protein/fiber."

    return "Stable meal. Good glucose control."