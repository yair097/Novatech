import json

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.test import APITestCase

from incidents.models import Incident

from .middleware import result_for_status

User = get_user_model()

TOKEN_URL = "/api/token/"
REFRESH_URL = "/api/token/refresh/"
LIST_URL = "/api/incidentes/"
PASSWORD = "Sample-Pass-2026!"
EVENT_KEYS = {
    "timestamp",
    "request_id",
    "actor",
    "method",
    "path",
    "object_id",
    "status_code",
    "result",
}


class ResultMappingTests(SimpleTestCase):
    def test_status_codes_map_to_results(self):
        cases = {
            200: "allowed",
            201: "allowed",
            204: "allowed",
            400: "error",
            401: "denied",
            403: "denied",
            404: "not_found",
            405: "error",
            500: "error",
        }
        for code, expected in cases.items():
            with self.subTest(code=code):
                self.assertEqual(result_for_status(code), expected)


class AuditEventTests(APITestCase):
    def setUp(self):
        self.employee = User.objects.create_user(
            username="sample31", password=PASSWORD, role=User.Role.EMPLOYEE
        )
        self.analyst = User.objects.create_user(
            username="sample32", password=PASSWORD, role=User.Role.ANALYST
        )
        self.incident = Incident.objects.create(
            title="Badge reader fault",
            description="Main entrance reader does not respond.",
            reporter=self.employee,
        )

    def obtain_tokens(self, user):
        response = self.client.post(
            TOKEN_URL,
            {"username": user.username, "password": PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data

    def use_access(self, user):
        access = self.obtain_tokens(user)["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return access

    def capture(self, send):
        with self.assertLogs("audit", level="INFO") as logs:
            response = send()
        self.assertEqual(len(logs.records), 1)
        output = logs.records[0].getMessage()
        return response, json.loads(output), output

    def test_authenticated_list_event(self):
        self.use_access(self.employee)
        response, event, _ = self.capture(lambda: self.client.get(LIST_URL))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(event), EVENT_KEYS)
        self.assertEqual(event["actor"], "sample31")
        self.assertEqual(event["method"], "GET")
        self.assertEqual(event["path"], LIST_URL)
        self.assertIsNone(event["object_id"])
        self.assertEqual(event["status_code"], 200)
        self.assertEqual(event["result"], "allowed")
        self.assertTrue(event["timestamp"].endswith("Z"))
        self.assertTrue(event["request_id"])

    def test_authenticated_detail_event_includes_object_id(self):
        self.use_access(self.employee)
        url = f"{LIST_URL}{self.incident.id}/"
        _, event, _ = self.capture(lambda: self.client.get(url))
        self.assertEqual(event["object_id"], self.incident.id)
        self.assertEqual(event["path"], url)
        self.assertEqual(event["actor"], "sample31")

    def test_request_ids_are_unique(self):
        self.use_access(self.employee)
        _, first, _ = self.capture(lambda: self.client.get(LIST_URL))
        _, second, _ = self.capture(lambda: self.client.get(LIST_URL))
        self.assertNotEqual(first["request_id"], second["request_id"])

    def test_anonymous_request_event(self):
        response, event, _ = self.capture(lambda: self.client.get(LIST_URL))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIsNone(event["actor"])
        self.assertEqual(event["status_code"], 401)
        self.assertEqual(event["result"], "denied")

    def test_invalid_bearer_has_no_actor(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-valid-token")
        _, event, output = self.capture(lambda: self.client.get(LIST_URL))
        self.assertIsNone(event["actor"])
        self.assertEqual(event["result"], "denied")
        self.assertNotIn("not-a-valid-token", output)

    def test_missing_incident_event_keeps_actor(self):
        self.use_access(self.analyst)
        missing_id = self.incident.id + 1000
        response, event, _ = self.capture(
            lambda: self.client.get(f"{LIST_URL}{missing_id}/")
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(event["actor"], "sample32")
        self.assertEqual(event["object_id"], missing_id)
        self.assertEqual(event["result"], "not_found")

    def test_unsupported_method_event_keeps_actor(self):
        self.use_access(self.analyst)
        url = f"{LIST_URL}{self.incident.id}/"
        response, event, _ = self.capture(lambda: self.client.delete(url))
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(event["actor"], "sample32")
        self.assertEqual(event["method"], "DELETE")
        self.assertEqual(event["result"], "error")

    def test_token_event_has_no_actor_or_secrets(self):
        response, event, output = self.capture(
            lambda: self.client.post(
                TOKEN_URL,
                {"username": "sample31", "password": PASSWORD},
                format="json",
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(event["actor"])
        self.assertEqual(event["path"], TOKEN_URL)
        self.assertEqual(event["result"], "allowed")
        self.assertNotIn(PASSWORD, output)
        self.assertNotIn(response.data["access"], output)
        self.assertNotIn(response.data["refresh"], output)

    def test_failed_login_does_not_log_credentials(self):
        wrong_password = "Wrong-Sample-Pass-2026!"
        response, event, output = self.capture(
            lambda: self.client.post(
                TOKEN_URL,
                {"username": "sample31", "password": wrong_password},
                format="json",
            )
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIsNone(event["actor"])
        self.assertEqual(event["result"], "denied")
        self.assertNotIn(wrong_password, output)
        self.assertNotIn("sample31", output)

    def test_refresh_event_has_no_actor_or_tokens(self):
        refresh = self.obtain_tokens(self.employee)["refresh"]
        response, event, output = self.capture(
            lambda: self.client.post(REFRESH_URL, {"refresh": refresh}, format="json")
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(event["actor"])
        self.assertEqual(event["path"], REFRESH_URL)
        self.assertNotIn(refresh, output)
        self.assertNotIn(response.data["access"], output)

    def test_authenticated_event_excludes_authorization_header(self):
        access = self.use_access(self.employee)
        _, _, output = self.capture(lambda: self.client.get(LIST_URL))
        self.assertNotIn(access, output)
        self.assertNotIn("Bearer", output)

    def test_update_event_excludes_body_content(self):
        self.use_access(self.analyst)
        note = "Synthetic follow-up note 7731"
        url = f"{LIST_URL}{self.incident.id}/"
        response, event, output = self.capture(
            lambda: self.client.patch(
                url, {"status": "IN_PROGRESS", "internal_notes": note}, format="json"
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(event["method"], "PATCH")
        self.assertEqual(event["actor"], "sample32")
        self.assertNotIn(note, output)
        self.assertNotIn("IN_PROGRESS", output)

    def test_path_excludes_query_string(self):
        self.use_access(self.employee)
        _, event, output = self.capture(
            lambda: self.client.get(LIST_URL, {"lookup": "query-value-5521"})
        )
        self.assertEqual(event["path"], LIST_URL)
        self.assertNotIn("query-value-5521", output)

    def test_unknown_api_path_is_recorded_without_actor(self):
        response, event, _ = self.capture(lambda: self.client.get("/api/unknown/"))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIsNone(event["actor"])
        self.assertEqual(event["result"], "not_found")

    def test_non_api_path_is_not_recorded(self):
        with self.assertNoLogs("audit", level="INFO"):
            self.client.get("/")

    def test_business_response_is_unchanged(self):
        self.use_access(self.employee)
        response = self.client.get(f"{LIST_URL}{self.incident.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("request_id", response.data)
        self.assertNotIn("X-Request-ID", response.headers)
