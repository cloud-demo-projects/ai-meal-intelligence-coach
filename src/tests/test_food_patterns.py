import json
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from database.meal_repository import MealRepository
from helpers.insight_engine import InsightEngine
from helpers.utils import safe_parse_ai_output


def analyze(text, foods):
    return safe_parse_ai_output(json.dumps({
        "macros": {"protein": "20g", "carbs": "50g", "fat": "10g"},
        "glycemicImpact": "high", "predictedSpike": "unknown", "suggestions": [],
        "foods": foods
    }), text)


class FoodPatternTests(unittest.TestCase):
    def setUp(self):
        with patch("database.base_repository.DatabaseClient.get_client"):
            self.repo = MealRepository()
        self.user = str(uuid4())
        self.table = self.repo.db.table.return_value
        self.read = self.table.select.return_value.eq.return_value.in_.return_value.execute
        self.read.return_value.data = []
        self.text = "2 cups of brown rice, chicken and brown rice"
        self.analysis = analyze(self.text, [
            {"name": "Brown  Rice", "glycemicImpact": "HIGH"},
            {"name": "chicken", "glycemicImpact": "low"},
            {"name": "brown rice", "glycemicImpact": "high"},
            {"name": "butter", "glycemicImpact": "medium"},
            {"name": "2", "glycemicImpact": "high"},
            {"name": "and", "glycemicImpact": "low"},
            {"name": "chick", "glycemicImpact": "low"},
            {"name": "cups", "glycemicImpact": "high"}, None
        ])

    def record(self):
        return self.repo.update_food_patterns(self.user, self.text, self.analysis)

    def test_dashboard_excludes_legacy_rows_across_pages(self):
        self.record()
        food = self.table.insert.call_args.args[0]
        self.table.reset_mock()
        query = self.table.select.return_value.eq.return_value
        after = query.gt.return_value
        query.order.return_value.limit.return_value.execute.return_value.data = [
            dict(food, id=str(uuid4()))]
        after.order.return_value.limit.return_value.execute.side_effect = [
            Mock(data=[food]), Mock(data=[])]
        self.assertEqual(list(self.repo.get_food_patterns(self.user)), [food])
        self.table.select.return_value.eq.assert_called_with("user_id", self.user)
        query.gt.assert_called_with("id", food["id"])
        self.table.insert.assert_not_called()

    def test_multiword_foods_have_independent_scores(self):
        self.assertEqual(self.record(), [])
        rows = [c.args[0] for c in self.table.insert.call_args_list]
        self.assertEqual([(r["food_name"], r["total_score"]) for r in rows],
                         [("brown rice", 9), ("chicken", 2)])
        self.assertTrue(all(r["count"] == 1 for r in rows))
        self.read.assert_called_once()
        self.table.select.return_value.eq.assert_called_once_with("user_id", self.user)

    def test_no_whole_meal_fallback(self):
        for foods in (None, [], "bad", [{"name": "chicken"}],
                      [{"name": "chicken", "glycemicImpact": level} for level in ("low", "high")]):
            self.analysis = analyze(self.text, foods)
            self.assertEqual(self.analysis["glycemicImpact"], "high")
            self.assertEqual(self.record(), [])
        self.repo.db.table.assert_not_called()

    def test_repeat_uses_prior_estimates_and_isolates_users(self):
        self.analysis["foods"] = self.analysis["foods"][:1]
        self.record()
        row = self.table.insert.call_args.args[0]
        self.read.return_value.data = [dict(row, count=2, total_score=4, avg_score=2)]
        previous = self.record()
        values = self.table.update.call_args.args[0]
        self.assertEqual((values["count"], values["total_score"], values["avg_score"]), (3, 13, 4.33))
        insights = InsightEngine().generate_personalized_insights(
            self.user, self.text, {}, self.analysis, food_history=previous)
        self.assertIn("brown rice: average estimated impact 2.0/10 across 2 previous meals.", insights)
        self.user = str(uuid4())
        self.read.return_value.data = []
        self.record()
        self.assertNotEqual(row["id"], self.table.insert.call_args.args[0]["id"])

    def test_concurrent_update_reloads_count(self):
        self.analysis["foods"] = self.analysis["foods"][:1]
        self.record()
        row = self.table.insert.call_args.args[0]
        self.read.side_effect = [Mock(data=[row]), Mock(data=[dict(row, count=2, total_score=6)])]
        save = self.table.update.return_value.eq.return_value.eq.return_value.eq.return_value.execute
        save.side_effect = [Mock(data=[]), Mock(data=[row])]
        self.record()
        self.assertEqual(self.table.update.call_args.args[0]["count"], 3)

    def test_merge_legacy_and_new_estimates_by_count(self):
        rows = [dict(id=self.repo._ingredient_id(self.user, "rice", version),
                     food_name="rice", count=count, total_score=total)
                for version, count, total in [(1, 2, 4), (2, 1, 7)]]
        combined, = self.repo._combined_patterns(self.user, rows)
        self.assertEqual((combined["count"], combined["avg_score"]), (3, 6))

    def test_numeric_meal_and_food_estimates(self):
        for score, label in [(1,"low"), (3,"low"), (4,"medium"), (7,"medium"), (8,"high"), (10,"high")]:
            result = analyze("rice", [{"name":"rice", "impactScore":score}])
            self.assertEqual(result["foods"][0]["glycemicImpact"], label)
            self.assertEqual(result["foods"][0]["impactScore"], score)
        for invalid in [0, 11, 5.5, True]:
            self.assertEqual(analyze("rice", [{"name":"rice","impactScore":invalid}])["foods"], [])
