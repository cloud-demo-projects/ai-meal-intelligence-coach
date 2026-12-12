import json
import unittest
from unittest.mock import patch

import azure.functions as func
import httpx

from routes.glucose import glucose_readings


USER = "550e8400-e29b-41d4-a716-446655440000"
MEAL = "550e8400-e29b-41d4-a716-446655440001"
BASE = {"context": "post-meal", "value": 5.5, "unit": "mmol/L",
        "recordedAt": "2025-01-03T11:15:00+01:00", "mealId": MEAL}


class GlucoseTests(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(patch("database.base_repository.DatabaseClient.get_client")).return_value
        self.table = self.db.table.return_value
        self.query = self.table.select.return_value.eq.return_value
        self.meals = self.query.eq.return_value.limit.return_value.execute
        self.meals.return_value.data = [{"id": MEAL}]
        self.table.insert.return_value.execute.return_value.data = [
            {"id":"reading", "meal_id":MEAL, "value":99, "context":"post-meal",
             "recorded_at":"2025-01-03T10:15:00+00:00"}]

    def request(self, method="POST", params=None, user=USER, **changes):
        return glucose_readings(func.HttpRequest(method=method, url="/api/users/id/glucose-readings",
            body=json.dumps({**BASE, **changes}).encode(), route_params={"userId":user}, params=params or {}))

    def test_convert_link_and_preserve_time(self):
        response = self.request()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(json.loads(response.get_body())["unit"], "mg/dL")
        self.table.select.return_value.eq.assert_called_once_with("user_id", USER)
        self.query.eq.assert_called_once_with("id", MEAL)
        self.table.insert.assert_called_once_with(dict(value=99, user_id=USER, meal_id=MEAL,
            context="post-meal", recorded_at="2025-01-03T10:15:00+00:00"))

    def test_standalone(self):
        self.request(value=88.5, unit="mg/dL", context="fasting", mealId=None)
        self.assertEqual(self.table.insert.call_args.args[0]["value"], 88.5)
        self.table.select.assert_not_called()

    def test_bad_values_never_reach_database(self):
        for changes in ({"value":0}, {"value":-1}, {"value":"NaN"}, {"value":True},
                        {"value":1.234}, {"unit":"mg"}, {"user":"bad"}, {"mealId":"bad"},
                        {"recordedAt":"2025-01-01T10:00"}, {"recordedAt":"2999-01-01T10:00Z"},
                        {"context":"fasting"}, {"context":"something"}, {"userId":USER}):
            with self.subTest(**changes):
                self.assertEqual(self.request(**changes).status_code, 400)
        self.db.table.assert_not_called()

    def test_meal_ownership(self):
        self.meals.return_value.data = []
        self.assertEqual(self.request().status_code, 404)
        self.assertEqual(self.request("GET", params={"mealId":MEAL}).status_code, 404)
        self.table.insert.assert_not_called()

    def test_history(self):
        page = self.query.order.return_value.order.return_value.range
        page.return_value.execute.return_value.data = self.table.insert.return_value.execute.return_value.data * 2
        response = self.request("GET", params={"limit":"1","offset":"3"})
        data = json.loads(response.get_body())
        self.assertTrue(data["hasMore"])
        self.assertEqual(len(data["readings"]), 1)
        self.assertEqual(data["userId"], USER)
        page.assert_called_once_with(3, 4)
        self.table.select.return_value.eq.assert_called_once_with("user_id", USER)
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_unavailable(self):
        self.db.table.side_effect = httpx.ConnectError("private")
        with self.assertLogs(level="ERROR"):
            response = self.request("GET")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private",response.get_body())
