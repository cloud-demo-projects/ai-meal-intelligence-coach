import unittest

from helpers.insight_engine import InsightEngine


def coach(history, impact="medium", foods=(), suggestions=()):
    meals = [{"meal_type": kind, "meal_analysis": [{"glycemic_impact": rating}]}
             for kind, rating in history]
    return InsightEngine().build_coaching(
        meals, {"glycemicImpact": impact, "suggestions": suggestions}, "Lunch", foods
    )


class CoachingTests(unittest.TestCase):
    def test_first_meal(self):
        result = coach([("lunch", "unknown")])
        self.assertIsNone(result["baseline"]["average"])
        self.assertIsNone(result["trend"])
        self.assertIn("Log another", result["nextStep"])

    def test_compare_like_meals_when_available(self):
        result = coach([("dinner", "low"), (" Lunch ", "high"), ("lunch", "high")])
        self.assertEqual(result["baseline"], {
            "count": 2, "mealType": "lunch", "average": 9, "comparison": "lower"
        })
        self.assertIn("lunch", result["nextStep"])

    def test_sparse_category_uses_all_valid_meals(self):
        result = coach([("lunch", "low"), ("dinner", "medium")],
                       suggestions=["  ", "Try a different preparation."])
        self.assertIsNone(result["baseline"]["mealType"])
        self.assertEqual(result["baseline"]["average"], 3.75)
        self.assertEqual(result["nextStep"], "Try a different preparation.")

    def test_disjoint_trends_ignore_unscored_meals(self):
        rows = [("lunch", "low")] * 3 + [("snack", "unknown")] + [("dinner", "high")] * 3
        self.assertIsNone(coach(rows[:-1])["trend"])
        self.assertEqual(coach(rows)["trend"], {
            "recentAverage": 2, "earlierAverage": 9, "direction": "down"
        })
        self.assertEqual(coach(rows[::-1])["trend"]["direction"], "up")

    def test_repeated_food_context(self):
        food = {"food_name": "brown rice", "count": 1, "avg_score": 2}
        self.assertNotIn("brown rice", coach([], foods=[food])["nextStep"])
        food["count"] = 3
        result = coach([], foods=[food])
        self.assertIn("brown rice", result["nextStep"])
        self.assertIn("3 previous meals", result["reason"])

    def test_numeric_history_and_high_boundary(self):
        for score in [7, 8]:
            result = InsightEngine().build_coaching(
                [{"meal_analysis": [{"glycemic_impact": "10"}]}],
                {"impactScore": score}, "Lunch", [])
            self.assertEqual(result["baseline"]["average"], 10)
            self.assertEqual(result["nextStep"].startswith("Record portions"), score == 8)
            self.assertIn(f"{score}/10", result["reason"])
