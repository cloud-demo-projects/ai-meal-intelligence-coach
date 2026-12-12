import json
import os
import unittest
from unittest.mock import patch

import azure.functions as func
from database.database_client import DatabaseClient


class MealLoggingTests(unittest.TestCase):
    def setUp(self):
        database = self.enterContext(patch.object(DatabaseClient, "get_client"))
        self.enterContext(patch.dict(os.environ, AZURE_OPENAI_API_KEY="test",
            AZURE_OPENAI_API_VERSION="test", AZURE_OPENAI_ENDPOINT="https://example.com",
            AZURE_OPENAI_DEPLOYMENT="test"))
        ai = self.enterContext(patch("openai.AzureOpenAI"))
        from services import meal_service
        from ai import azureopenai_client
        for repo in (meal_service.meal_repo, meal_service.analysis_repo):
            self.enterContext(patch.object(repo, "db", database.return_value))
        self.enterContext(patch.object(azureopenai_client, "client", ai.return_value))
        from routes.log_meal import log_meal

        table = database.return_value.table.return_value
        table.insert.return_value.execute.return_value.data = [{"id": "meal-id"}]
        query = table.select.return_value.eq.return_value
        query.in_.return_value.execute.return_value.data = []
        query.order.return_value.limit.return_value.execute.return_value.data = [
            {"meal_analysis": [{"glycemic_impact": "high"}]},
            {"id": "meal-id", "meal_analysis": [{"glycemic_impact": "low"}]}
        ]
        reply = ai.return_value.chat.completions.create.return_value
        reply.choices[0].message.content = json.dumps({
            "macros": {"protein": "1", "carbs": "2", "fat": "3"},
            "glycemicImpact": "low", "predictedSpike": "private-estimate",
            "foods": [{"name": "private-meal", "glycemicImpact": "low"}],
            "suggestions": []
        })
        payload = {"userId": "550e8400-e29b-41d4-a716-446655440000", "mealText": "private-meal", "mealType": "lunch"}
        request = func.HttpRequest(method="POST", url="/api/meals",
                                   body=json.dumps(payload).encode())
        self.log_meal = log_meal
        self.request = request
        self.table = table
        self.create = ai.return_value.chat.completions.create
        self.reply = reply

    def test_meal_logs_retain_context_and_debug_analysis(self):
        with self.assertLogs(level="DEBUG") as logs:
            response = self.log_meal(self.request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.get_body())["status"], "completed")
        self.assertEqual(json.loads(response.get_body())["patterns"]["avgImpactScore"], 5.5)
        self.assertEqual(json.loads(response.get_body())["coaching"]["baseline"]["average"], 9)
        self.assertIn("lower than your previous meal average", json.loads(response.get_body())["insights"][0])
        output = "\n".join(logs.output)
        self.assertIn("Meal processing completed", output)
        self.assertIn("Saving meal for user 550e8400-e29b-41d4-a716-446655440000: 'private-meal' (type: 'lunch')", output)
        self.assertIn("Saved analysis for meal meal-id", output)
        self.assertIn("Meal request body:", output)
        self.assertIn("private-estimate", output)
        self.assertTrue(all(r.levelname == "DEBUG" for r in logs.records
                            if "private-estimate" in r.getMessage()))

    def test_invalid_requests_never_insert(self):
        for body in (b"{", b"[]", b'{"userId":"invalid","mealText":"rice"}',
                     b'{"userId":"550e8400-e29b-41d4-a716-446655440000","mealText":" "}'):
            with self.subTest(body=body), self.assertLogs(level="WARNING"):
                request = func.HttpRequest(method="POST", url="/api/meals", body=body)
                self.assertEqual(self.log_meal(request).status_code, 400)
        self.table.insert.assert_not_called()
        self.create.assert_not_called()

    def test_missing_user(self):
        from postgrest.exceptions import APIError
        self.table.insert.return_value.execute.side_effect = APIError({"code":"23503", "message":"fk"})
        with self.assertLogs(level="ERROR"):
            self.assertEqual(self.log_meal(self.request).status_code, 404)
        self.create.assert_not_called()

    def test_invalid_analysis_does_not_change_scores(self):
        self.reply.choices[0].message.content = "invalid"
        with self.assertLogs(level="WARNING"):
            response = self.log_meal(self.request)
        result = json.loads(response.get_body())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result["status"], "analysis_unavailable")
        self.assertEqual(result["issue"], "ai_response")
        self.assertEqual(result["mealId"], "meal-id")
        self.assertIsNone(result["analysis"])
        self.assertIsNone(result["coaching"])
        self.table.insert.assert_called_once()
        self.table.select.assert_not_called()

    def test_ai_failure_preserves_meal(self):
        from openai import OpenAIError
        self.create.side_effect = OpenAIError("offline")
        with self.assertLogs(level="WARNING"):
            result = json.loads(self.log_meal(self.request).get_body())
        self.assertEqual(result["status"], "analysis_unavailable")
        self.assertEqual(result["issue"], "ai_request")
        self.table.insert.assert_called_once()

    def test_interrupted_analysis_save_preserves_meal_id(self):
        import httpx
        from unittest.mock import Mock
        self.table.insert.return_value.execute.side_effect = [
            Mock(data=[{"id": "meal-id"}]), httpx.ConnectError("offline")]
        with self.assertLogs(level="ERROR"):
            result = json.loads(self.log_meal(self.request).get_body())
        self.assertEqual(result["status"], "processing_incomplete")
        self.assertEqual(result["issue"], "analysis_storage")
        self.assertEqual(result["mealId"], "meal-id")
        self.table.select.assert_not_called()

    def test_mixed_case_and_numeric_analysis(self):
        message = self.reply.choices[0].message
        data = json.loads(message.content)
        data.update(glycemicImpact=" Low ", predictedSpike=15)
        data["macros"]["protein"] = 20
        message.content = json.dumps(data)
        result = json.loads(self.log_meal(self.request).get_body())
        self.assertEqual(self.create.call_args.kwargs["response_format"], {"type": "json_object"})
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["analysis"]["glycemicImpact"], "low")
        self.assertEqual(result["analysis"]["macros"]["protein"], "20")

    def test_history_and_food_failures_keep_saved_analysis(self):
        import httpx
        from services.meal_service import meal_repo
        for method, stage in [("get_recent_meals", "meal_history"), ("update_food_patterns", "food_patterns")]:
            with self.subTest(stage=stage), self.assertLogs(level="ERROR"), patch.object(
                meal_repo, method, side_effect=httpx.ConnectError("offline")
            ):
                result = json.loads(self.log_meal(self.request).get_body())
                self.assertEqual(result["issue"], stage)
                self.assertEqual(result["analysis"]["glycemicImpact"], "low")

    def test_patterns_skip_unknown_and_group_meal_types(self):
        from helpers.pattern_engine import compute_user_patterns
        rows = [{"meal_type": kind, "meal_analysis": [{"glycemic_impact": impact}]}
                for kind, impact in [("Lunch", "high"), ("lunch", "unknown"), ("lunch", "low"),
                                     ("dinner", "high"), ("dinner", "low")]]
        self.assertEqual(compute_user_patterns(rows), {
            "avgImpactScore": 5.5, "recentAvgImpact": 6.67, "highImpactCount": 2,
            "mealTypeImpact": {"lunch": 5.5, "dinner": 5.5}
        })

    def history(self, **params):
        from routes.log_meal import list_meals
        return list_meals(func.HttpRequest(method="GET", url="/api/users/id/meals", body=b"",
            route_params={"userId": params.pop("user", "550e8400-e29b-41d4-a716-446655440000")},
            params=params))

    def test_history_restores_review_and_filters_by_profile(self):
        message = self.reply.choices[0].message
        payload = json.loads(message.content)
        payload["macros"].update(calories=420, fiber="6 g")
        payload.pop("glycemicImpact")
        payload["impactScore"] = 7
        payload["foods"] = [{"name": "private-meal", "impactScore": 4}]
        message.content = json.dumps(payload)
        logged = json.loads(self.log_meal(self.request).get_body())
        self.assertEqual(logged["coaching"]["currentScore"], 7)
        self.assertEqual(logged["coaching"]["scaleMax"], 10)
        saved = next(call.args[0] for call in self.table.insert.call_args_list if "glycemic_impact" in call.args[0])
        self.assertEqual(saved["glycemic_impact"], "7")
        snapshot = self.table.insert.call_args.args[0]
        self.assertEqual(snapshot["insight_type"], "meal_review_v1")
        self.table.reset_mock()
        query = self.table.select.return_value
        filtered = query.eq.return_value.eq.return_value.eq.return_value
        page = filtered.order.return_value.order.return_value.range
        row = dict(id="meal-id", meal_text="lunch", meal_time="2026-12-01", meal_type="lunch",
                   insights=[snapshot], meal_analysis=[saved])
        page.return_value.execute.return_value.data = [row, dict(row, id="older")]
        response = self.history(limit="1", offset="2")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.get_body())
        self.assertTrue(data["hasMore"])
        self.assertEqual(len(data["meals"]), 1)
        restored = data["meals"][0]
        for key in ("patterns", "insights", "coaching"):
            self.assertEqual(restored[key], logged[key])
        for entry in (logged, restored):
            self.assertEqual(entry["analysis"]["impactScore"], 7)
            self.assertEqual(entry["analysis"]["foods"][0]["impactScore"], 4)
            self.assertEqual(entry["analysis"]["macros"]["calories"], "420")
            self.assertEqual(entry["analysis"]["macros"]["fibre"], "6 g")
        self.assertEqual(restored["analysis"]["foods"], logged["analysis"]["foods"])
        query.eq.assert_called_once_with("user_id", logged["userId"])
        query.eq.return_value.eq.assert_called_once_with("insights.user_id", logged["userId"])
        page.assert_called_once_with(2, 11)
        self.table.insert.assert_not_called()
        self.create.assert_called_once()

    def test_history_validates_before_lookup(self):
        for params in ({"user":"bad"}, {"offset":"-1"}, {"limit":"0"}, {"limit":"101"}):
            self.assertEqual(self.history(**params).status_code, 400)
        self.table.select.assert_not_called()

    def test_legacy_meals_and_empty_history(self):
        from services.meal_service import meal_repo
        row = dict(id="old", meal_text="a", meal_time=None, meal_type=None, insights=[])
        with patch.object(meal_repo, "get_history", return_value=[
            dict(row, meal_analysis=[]),
            dict(row, id="older", meal_analysis=[{"glycemic_impact":"high"}])
        ]):
            data = json.loads(self.history().get_body())
            self.assertFalse(data["hasMore"])
            unscored, scored = data["meals"]
            self.assertIsNone(unscored["analysis"])
            self.assertEqual(scored["analysis"]["glycemicImpact"], "high")
            self.assertIsNone(scored["coaching"])
            self.assertEqual(scored["patterns"]["avgImpactScore"], 9)
        with patch.object(meal_repo, "get_history", return_value=[]):
            self.assertEqual(json.loads(self.history().get_body()), {"meals": [], "hasMore": False})
        self.create.assert_not_called()

    def test_food_dashboard_filters_invalid_scores_and_sorts(self):
        from routes.log_meal import list_food_patterns
        from services.meal_service import meal_repo
        user = "550e8400-e29b-41d4-a716-446655440000"
        request = func.HttpRequest(method="GET", url="/api/users/id/food-patterns",
                                   body=b"", route_params={"userId": user})
        rows = [dict(food_name="rice", count=1, avg_score=3),
                dict(food_name="apple", count=3, avg_score=1.33),
                dict(food_name="unknown", count=2, avg_score=None)]
        with patch.object(meal_repo, "get_food_patterns", return_value=rows) as lookup:
            response = list_food_patterns(request)
            lookup.assert_called_once_with(user)
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.get_body())
        self.assertEqual(result["userId"], user)
        self.assertEqual([food["name"] for food in result["foods"]], ["apple", "rice"])
        self.assertEqual(result["foods"][0]["mealCount"], 3)
        self.create.assert_not_called()

    def test_food_dashboard_errors(self):
        import httpx
        from routes.log_meal import list_food_patterns
        from services.meal_service import meal_repo
        def get(user):
            return list_food_patterns(func.HttpRequest(method="GET", url="/", body=b"",
                                      route_params={"userId": user}))
        with patch.object(meal_repo, "get_food_patterns", side_effect=httpx.ConnectError("offline")) as lookup:
            self.assertEqual(get("invalid").status_code, 400)
            lookup.assert_not_called()
            with self.assertLogs(level="ERROR"):
                self.assertEqual(get("550e8400-e29b-41d4-a716-446655440000").status_code, 503)
