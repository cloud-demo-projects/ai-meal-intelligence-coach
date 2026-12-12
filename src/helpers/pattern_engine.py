from collections import defaultdict
from statistics import mean

from helpers.utils import impact_to_score


def compute_user_patterns(meals):
    """Meals arrive newest first. Ignore missing and unrecognized estimates."""
    scores = []
    by_type = defaultdict(list)
    for meal in meals:
        analyses = meal.get("meal_analysis")
        if not analyses:
            continue
        score = impact_to_score(analyses[0].get("glycemic_impact"))
        if score is None:
            continue
        scores.append(score)
        if meal.get("meal_type"):
            by_type[meal["meal_type"].strip().lower()].append(score)

    return {
        "avgImpactScore": round(mean(scores), 2) if scores else None,
        "highImpactCount": scores.count(3),
        "recentAvgImpact": round(mean(scores[:3]), 2) if len(scores) >= 3 else None,
        "mealTypeImpact": {key: round(mean(values), 2) for key, values in by_type.items()},
    }
