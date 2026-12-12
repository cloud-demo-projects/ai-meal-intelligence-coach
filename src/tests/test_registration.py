import json
import httpx
import unittest
from unittest.mock import call, patch

import azure.functions as func
from postgrest.exceptions import APIError

from database.database_client import DatabaseClient

with patch.object(DatabaseClient, "get_client"):
    from routes.users import create_users, get_users
    from services.user_service import user_repo


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        database = patch.object(user_repo, "db")
        self.addCleanup(database.stop)
        self.db = database.start()
        self.insert = self.db.table.return_value.insert
        self.execute = self.insert.return_value.execute

    def post(self, payload):
        request = func.HttpRequest(
            method="POST", url="/api/users", body=json.dumps(payload).encode()
        )
        return create_users(request)

    def test_registration_returns_json_after_single_insert(self):
        email = "test@example.com"
        self.execute.return_value.data = [{"email": email}]
        with self.assertLogs(level="DEBUG") as logs:
            response = self.post({"email": email, "displayName": "Test"})
        output = "\n".join(logs.output)
        self.assertIn("User registration completed", output)
        self.assertIn("Registration request body:", output)
        self.assertIn("Created user:", output)
        self.assertIn("Creating user with email 'test@example.com' and display name 'Test'", output)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.get_body()), {
            "email": email, "Result": "User onboarded successfully"
        })
        self.db.table.assert_called_once_with("users")
        self.execute.assert_called_once_with()
        row = self.insert.call_args.args[0]
        self.assertEqual(row["email"], email)
        self.assertEqual(row["display_name"], "Test")

    def test_duplicate_email(self):
        self.execute.side_effect = APIError({
            "code": "23505", "message": 'duplicate key violates unique constraint "users_email_key"'
        })
        self.assertEqual(self.post({"email": "test@example.com"}).status_code, 409)

    def test_missing_email(self):
        self.assertEqual(self.post({}).status_code, 400)
        self.db.table.assert_not_called()

    def test_failed_insert(self):
        self.execute.return_value.data = []
        with self.assertLogs(level="ERROR") as logs:
            self.assertEqual(self.post({"email": "test@example.com"}).status_code, 500)
        self.assertIn("User registration failed", logs.output[0])

    def test_empty_user_list_logs_count(self):
        query = self.db.table.return_value.select.return_value.order.return_value
        query.order.return_value.range.return_value.execute.return_value.data = []
        with self.assertLogs(level="INFO") as logs:
            response = get_users(func.HttpRequest(method="GET", url="/api/users", body=b""))
        self.assertEqual(json.loads(response.get_body()), [])
        self.assertIn("Fetched 0 users", logs.output[-1])
        query.order.return_value.range.assert_called_once_with(0, 19)

    def test_user_page(self):
        query = self.db.table.return_value.select.return_value
        page = query.order.return_value.order.return_value.range
        rows = [{"id": "abc", "display_name": None}]
        page.return_value.execute.return_value.data = rows
        response = get_users(func.HttpRequest(method="GET", url="/api/users", body=b"",
                                              params={"limit": "5", "offset": "10"}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.get_body()), rows)
        query.order.assert_called_once_with("created_at", desc=True)
        query.order.return_value.order.assert_called_once_with("id", desc=True)
        page.assert_called_once_with(10, 14)

    def test_all_users_collects_short_pages(self):
        rows = [{"id": str(i)} for i in range(25)]
        request = func.HttpRequest(method="GET", url="/api/users", body=b"", params={"all": "true"})
        with patch.object(user_repo, "fetch_user_page", side_effect=[rows[:20], rows[20:], []]) as page:
            response = get_users(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.get_body()), rows)
        self.assertEqual(page.call_args_list, [call(limit=100, offset=i) for i in (0, 20, 25)])

    def test_all_users_empty(self):
        with patch.object(user_repo, "fetch_user_page", return_value=[]):
            response = get_users(func.HttpRequest(method="GET", url="/api/users", body=b"",
                                                  params={"all": "true"}))
        self.assertEqual(json.loads(response.get_body()), [])

    def test_invalid_all_parameters(self):
        for params in [{"all": "yes"}, {"all": "true", "limit": "1"}, {"all": "true", "offset": "1"}]:
            with self.subTest(params=params), self.assertLogs(level="WARNING"):
                request = func.HttpRequest(method="GET", url="/api/users", body=b"", params=params)
                self.assertEqual(get_users(request).status_code, 400)
        self.db.table.assert_not_called()

    def test_invalid_page(self):
        for params in [{"limit": "0"}, {"limit": "101"}, {"offset": "-1"}, {"limit": "abc"}]:
            with self.subTest(params=params), self.assertLogs(level="WARNING"):
                request = func.HttpRequest(method="GET", url="/api/users", body=b"", params=params)
                self.assertEqual(get_users(request).status_code, 400)
        self.db.table.assert_not_called()

    def test_lookup_failures(self):
        for error, status in [(httpx.ConnectError("private"), 503),
                              (APIError({"code": 521, "message": "private"}), 503),
                              (RuntimeError("private"), 500)]:
            with self.subTest(error=error), self.assertLogs(level="ERROR"):
                self.db.table.side_effect = error
                response = get_users(func.HttpRequest(method="GET", url="/api/users", body=b""))
                self.assertEqual(response.status_code, status)
                self.assertNotIn(b"private", response.get_body())
