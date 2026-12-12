import json
import os
import unittest
from unittest.mock import patch

import azure.functions as func
from database.database_client import DatabaseClient


class MealLoggingTests(unittest.TestCase):
    def test_meal_logs_retain_context_and_debug_analysis(self):
        with patch.object(DatabaseClient, "get_client") as database, patch.dict(
            os.environ, AZURE_OPENAI_API_KEY="test", AZURE_OPENAI_API_VERSION="test",
            AZURE_OPENAI_ENDPOINT="https://example.com", AZURE_OPENAI_DEPLOYMENT="test"
        ), patch("openai.AzureOpenAI") as ai:
            from routes.log_meal import log_meal

            table = database.return_value.table.return_value
            table.insert.return_value.execute.return_value.data = [{"id": "meal-id"}]
            query = table.select.return_value.eq.return_value
            query.eq.return_value.execute.return_value.data = []
            query.order.return_value.limit.return_value.execute.return_value.data = [
                {"meal_analysis": [{"glycemic_impact": "high"}]},
                {"meal_analysis": [{"glycemic_impact": "low"}]}
            ]
            reply = ai.return_value.chat.completions.create.return_value
            reply.choices[0].message.content = json.dumps({
                "macros": {"protein": "1", "carbs": "2", "fat": "3"},
                "glycemicImpact": "low", "predictedSpike": "private-estimate",
                "suggestions": []
            })
            payload = {"userId": "private-user", "mealText": "private-meal", "mealType": "lunch"}
            request = func.HttpRequest(method="POST", url="/api/meals",
                                       body=json.dumps(payload).encode())
            with self.assertLogs(level="DEBUG") as logs:
                response = log_meal(request)
            self.assertEqual(response.status_code, 200)
            self.assertIn("better than your average", json.loads(response.get_body())["insights"][0])
            output = "\n".join(logs.output)
            self.assertIn("Meal processing completed", output)
            self.assertIn("Saving meal for user private-user: 'private-meal' (type: 'lunch')", output)
            self.assertIn("Saved analysis for meal meal-id", output)
            self.assertIn("Meal request body:", output)
            self.assertIn("private-estimate", output)
            self.assertTrue(all(r.levelname == "DEBUG" for r in logs.records
                                if "private-estimate" in r.getMessage()))
