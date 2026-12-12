import json
import unittest
from unittest.mock import patch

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
        query.limit.return_value.execute.return_value.data = []
        with self.assertLogs(level="INFO") as logs:
            response = get_users(func.HttpRequest(method="GET", url="/api/users", body=b""))
        self.assertEqual(json.loads(response.get_body()), [])
        self.assertIn("Fetched 0 users", logs.output[-1])
