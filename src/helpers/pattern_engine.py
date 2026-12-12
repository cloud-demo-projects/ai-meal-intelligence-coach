

def compute_user_patterns(meals):

    if not meals:
        return {
            "avgImpactScore": None,
            "highImpactCount": 0
        }

    total = 0
    count = 0
    high_count = 0

    for meal in meals:
        analysis_list = meal.get("meal_analysis", [])
        if not analysis_list:
            continue

        impact = analysis_list[0].get("glycemic_impact")

        if impact:
            count += 1

            if impact == "high":
                total += 3
                high_count += 1
            elif impact == "medium":
                total += 2
            else:
                total += 1

    avg = round(total / count, 2) if count > 0 else None

    return {
        "avgImpactScore": avg,
        "highImpactCount": high_count
    }
