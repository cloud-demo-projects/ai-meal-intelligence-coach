import json
import os
import unittest
from unittest.mock import patch

import azure.functions as func
from database.database_client import DatabaseClient


class SuggestionTests(unittest.TestCase):
    uid = "550e8400-e29b-41d4-a716-446655440000"

    def setUp(self):
        self.enterContext(patch.object(DatabaseClient, "get_client"))
        self.enterContext(patch.dict(os.environ, AZURE_OPENAI_API_KEY="test",
            AZURE_OPENAI_API_VERSION="test", AZURE_OPENAI_ENDPOINT="https://example.com",
            AZURE_OPENAI_DEPLOYMENT="test"))
        self.enterContext(patch("openai.AzureOpenAI"))
        from routes.log_meal import meal_suggestions
        self.route = meal_suggestions
        self.repo = self.enterContext(patch("services.meal_service.meal_repo"))
        client = self.enterContext(patch("ai.azureopenai_client.client"))
        self.create = client.with_options.return_value.chat.completions.create
        self.choice = self.create.return_value.choices[0]
        self.choice.finish_reason = "stop"
        self.choice.message.content = json.dumps(dict(mealType="Lunch", meal="Tofu salad",
            preparation="Toss together.", reason="Fits your request."))
        self.repo.get_history.return_value = []
        self.repo.get_food_patterns.return_value = []

    def ask(self, text="suggest me low carb lunch rich in protien"):
        return self.route(func.HttpRequest(method="POST", url="/api/test",
            route_params={"userId": self.uid}, body=json.dumps({"request": text}).encode()))

    def test_scoped_context(self):
        self.repo.get_history.return_value = [dict(meal_text="Tofu soup", meal_type="lunch", id="private")]
        self.repo.get_food_patterns.return_value = [dict(food_name="tofu", count=4, avg_score=2)]
        response = self.ask()
        self.assertEqual(response.status_code, 200)
        self.repo.get_history.assert_called_once_with(self.uid, 0, 30)
        self.repo.get_food_patterns.assert_called_once_with(self.uid)
        content = self.create.call_args.kwargs["messages"][1]["content"]
        self.assertNotIn(self.uid, content)
        self.assertNotIn("private", content)
        data = json.loads(content)
        self.assertIn("protien", data["request"])
        self.assertEqual(data["recentMeals"][0]["description"], "Tofu soup")
        self.assertEqual(data["frequentFoods"], [{"name": "tofu", "mealCount": 4}])

    def test_empty_history(self):
        body = json.loads(self.ask().get_body())
        self.assertEqual(body["mealCount"], 0)
        self.assertEqual(body["suggestion"]["mealType"], "Lunch")

    def test_invalid_request(self):
        for text in ("  ", "x" * 501):
            self.assertEqual(self.ask(text).status_code, 400)
        self.repo.get_history.assert_not_called()
        self.create.assert_not_called()

    def test_malformed_result(self):
        self.choice.message.content = '{"meal":"incomplete"}'
        self.assertEqual(self.ask().status_code, 502)

    def test_variant_formats(self):
        for meal in ["Tofu salad", {"name": "Tofu salad"}]:
            self.choice.message.content = json.dumps(dict(
                mealType=" lunch ", meal=meal, ingredients=["150 g tofu", "greens"],
                preparation=["Cut tofu.", "Toss."], reason="Uses tofu.", calories=200))
            result = json.loads(self.ask().get_body())["suggestion"]
            self.assertEqual(result["mealType"], "Lunch")
            self.assertIn("150 g tofu", result["meal"])
            self.assertEqual(result["preparation"], "Cut tofu. Toss.")
            self.assertNotIn("calories", result)

    def test_retry_invalid_output(self):
        from unittest.mock import Mock
        invalid = Mock(finish_reason="stop")
        invalid.message.content = "invalid"
        self.create.side_effect = [Mock(choices=[invalid]), Mock(choices=[self.choice])]
        self.assertEqual(self.ask().status_code, 200)
        self.assertEqual(self.create.call_count, 2)

    def test_no_retry_filtered(self):
        self.choice.finish_reason = "content_filter"
        self.assertEqual(self.ask().status_code, 502)
        self.create.assert_called_once()
