from collections import defaultdict
from statistics import mean

from helpers.utils import impact_to_score


def scored_meals(meals):
    """Yield valid estimates in the supplied newest-first order."""
    for meal in meals:
        analyses = meal.get("meal_analysis")
        if not analyses:
            continue
        score = impact_to_score(analyses[0].get("glycemic_impact"))
        if score is None:
            continue
        yield (meal.get("meal_type") or "").strip().lower(), score


def compute_user_patterns(meals):
    scores = []
    by_type = defaultdict(list)
    for category, score in scored_meals(meals):
        scores.append(score)
        if category:
            by_type[category].append(score)

    return {
        "avgImpactScore": round(mean(scores), 2) if scores else None,
        "highImpactCount": sum(score >= 8 for score in scores),
        "recentAvgImpact": round(mean(scores[:3]), 2) if len(scores) >= 3 else None,
        "mealTypeImpact": {key: round(mean(values), 2) for key, values in by_type.items()},
    }
