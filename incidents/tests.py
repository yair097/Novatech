from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db.models import ProtectedError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .management.commands.seed_lab import SEED_INCIDENTS, SEED_USERS
from .models import Incident

User = get_user_model()

TOKEN_URL = "/api/token/"
REFRESH_URL = "/api/token/refresh/"
LIST_URL = "/api/incidentes/"
PASSWORD = "Sample-Pass-2026!"


def detail_url(incident_id):
    return f"{LIST_URL}{incident_id}/"


class IncidentModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="sample20", password=PASSWORD)

    def test_defaults(self):
        incident = Incident.objects.create(
            title="Printer offline", description="Floor 2 printer.", reporter=self.user
        )
        self.assertEqual(incident.status, Incident.Status.OPEN)
        self.assertEqual(incident.severity, Incident.Severity.LOW)
        self.assertEqual(incident.internal_notes, "")
        self.assertIsNotNone(incident.created_at)
        self.assertIsNotNone(incident.updated_at)

    def test_reporter_is_protected(self):
        Incident.objects.create(
            title="VPN drop", description="Connection lost.", reporter=self.user
        )
        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_default_ordering_by_id(self):
        first = Incident.objects.create(
            title="B", description="b", reporter=self.user
        )
        second = Incident.objects.create(
            title="A", description="a", reporter=self.user
        )
        self.assertEqual(list(Incident.objects.all()), [first, second])

    def test_choices(self):
        self.assertEqual(
            set(Incident.Status.values), {"OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"}
        )
        self.assertEqual(
            set(Incident.Severity.values), {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
        )


class IncidentApiTestCase(APITestCase):
    def setUp(self):
        self.employee = User.objects.create_user(
            username="sample21", password=PASSWORD, role=User.Role.EMPLOYEE
        )
        self.analyst = User.objects.create_user(
            username="sample22", password=PASSWORD, role=User.Role.ANALYST
        )
        self.admin = User.objects.create_user(
            username="sample23", password=PASSWORD, role=User.Role.ADMIN
        )
        self.incident = Incident.objects.create(
            title="Phishing email",
            description="Suspicious message received.",
            reporter=self.employee,
        )

    def login(self, user):
        response = self.client.post(
            TOKEN_URL, {"username": user.username, "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response.data


class AuthenticationTests(IncidentApiTestCase):
    def test_anonymous_list_is_rejected(self):
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_detail_is_rejected(self):
        response = self.client.get(detail_url(self.incident.id))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_create_is_rejected(self):
        response = self.client.post(
            LIST_URL, {"title": "x", "description": "y"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Incident.objects.count(), 1)

    def test_invalid_bearer_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-valid-token")
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_is_not_accepted_as_access(self):
        tokens = self.login(self.employee)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['refresh']}")
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_valid_access_token_is_accepted(self):
        self.login(self.employee)
        response = self.client.get(detail_url(self.incident.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_refreshed_access_token_is_accepted(self):
        tokens = self.login(self.employee)
        self.client.credentials()
        refreshed = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(refreshed.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refreshed.data['access']}")
        response = self.client.get(detail_url(self.incident.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_expired_access_token_is_rejected(self):
        token = AccessToken.for_user(self.employee)
        token.set_exp(lifetime=-timedelta(minutes=1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_refresh_token_is_rejected(self):
        token = RefreshToken.for_user(self.employee)
        token.set_exp(lifetime=-timedelta(minutes=1))
        response = self.client.post(REFRESH_URL, {"refresh": str(token)}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_token_is_rejected(self):
        tokens = self.login(self.employee)
        self.employee.is_active = False
        self.employee.save()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class IncidentCreateTests(IncidentApiTestCase):
    def setUp(self):
        super().setUp()
        self.login(self.employee)

    def test_create_incident(self):
        response = self.client.post(
            LIST_URL,
            {"title": "Laptop stolen", "description": "Left at the airport."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["title"], "Laptop stolen")
        self.assertEqual(response.data["reporter"], self.employee.username)
        self.assertEqual(response.data["status"], Incident.Status.OPEN)
        self.assertEqual(response.data["severity"], Incident.Severity.LOW)
        created = Incident.objects.get(id=response.data["id"])
        self.assertEqual(created.reporter, self.employee)
        self.assertEqual(created.internal_notes, "")

    def test_create_ignores_server_managed_fields(self):
        response = self.client.post(
            LIST_URL,
            {
                "id": 999,
                "title": "Badge lost",
                "description": "Access badge missing.",
                "reporter": self.analyst.username,
                "status": Incident.Status.CLOSED,
                "severity": Incident.Severity.CRITICAL,
                "internal_notes": "Sample note",
                "created_at": "2020-01-01T00:00:00Z",
                "role": User.Role.ADMIN,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Incident.objects.get(id=response.data["id"])
        self.assertNotEqual(created.id, 999)
        self.assertEqual(created.reporter, self.employee)
        self.assertEqual(created.status, Incident.Status.OPEN)
        self.assertEqual(created.severity, Incident.Severity.LOW)
        self.assertEqual(created.internal_notes, "")
        self.assertNotEqual(created.created_at.year, 2020)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.role, User.Role.EMPLOYEE)

    def test_create_requires_title_and_description(self):
        response = self.client.post(LIST_URL, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)
        self.assertIn("description", response.data)

    def test_create_rejects_blank_values(self):
        response = self.client.post(
            LIST_URL, {"title": "   ", "description": ""}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)
        self.assertIn("description", response.data)

    def test_create_rejects_long_title(self):
        response = self.client.post(
            LIST_URL, {"title": "x" * 151, "description": "ok"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)

    def test_create_rejects_long_description(self):
        response = self.client.post(
            LIST_URL, {"title": "ok", "description": "x" * 3001}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("description", response.data)

    def test_create_accepts_limits(self):
        response = self.client.post(
            LIST_URL, {"title": "x" * 150, "description": "y" * 3000}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class IncidentReadTests(IncidentApiTestCase):
    def test_reporter_reads_own_incident(self):
        self.login(self.employee)
        response = self.client.get(detail_url(self.incident.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.incident.id)
        self.assertEqual(response.data["title"], self.incident.title)
        self.assertEqual(response.data["reporter"], self.employee.username)
        self.assertNotIn("password", response.content.decode())

    def test_reporter_lists_own_incident(self):
        self.login(self.employee)
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertIn(self.incident.id, [item["id"] for item in response.data])

    def test_analyst_list_is_ordered_by_id(self):
        Incident.objects.create(title="C", description="c", reporter=self.analyst)
        Incident.objects.create(title="D", description="d", reporter=self.employee)
        self.login(self.analyst)
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(ids), 3)

    def test_timestamps_are_iso_8601(self):
        self.login(self.employee)
        response = self.client.get(detail_url(self.incident.id))
        self.assertRegex(response.data["created_at"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertRegex(response.data["updated_at"], r"^\d{4}-\d{2}-\d{2}T")

    def test_missing_incident_returns_404(self):
        self.login(self.employee)
        response = self.client.get(detail_url(self.incident.id + 1000))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class IncidentManagementTests(IncidentApiTestCase):
    def setUp(self):
        super().setUp()
        self.login(self.analyst)

    def test_analyst_updates_management_fields(self):
        response = self.client.patch(
            detail_url(self.incident.id),
            {
                "status": Incident.Status.IN_PROGRESS,
                "severity": Incident.Severity.HIGH,
                "internal_notes": "Mailbox quarantined.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.IN_PROGRESS)
        self.assertEqual(self.incident.severity, Incident.Severity.HIGH)
        self.assertEqual(self.incident.internal_notes, "Mailbox quarantined.")

    def test_admin_updates_status(self):
        self.login(self.admin)
        response = self.client.patch(
            detail_url(self.incident.id),
            {"status": Incident.Status.RESOLVED},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)

    def test_any_status_value_is_accepted(self):
        for value in Incident.Status.values:
            response = self.client.patch(
                detail_url(self.incident.id), {"status": value}, format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_partial_update_keeps_other_fields(self):
        response = self.client.patch(
            detail_url(self.incident.id),
            {"severity": Incident.Severity.MEDIUM},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.OPEN)
        self.assertEqual(self.incident.severity, Incident.Severity.MEDIUM)

    def test_immutable_fields_are_not_changed(self):
        original_created_at = self.incident.created_at
        response = self.client.patch(
            detail_url(self.incident.id),
            {
                "id": 999,
                "title": "Changed title",
                "description": "Changed description",
                "reporter": self.analyst.username,
                "created_at": "2020-01-01T00:00:00Z",
                "status": Incident.Status.IN_PROGRESS,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.title, "Phishing email")
        self.assertEqual(self.incident.description, "Suspicious message received.")
        self.assertEqual(self.incident.reporter, self.employee)
        self.assertEqual(self.incident.created_at, original_created_at)
        self.assertFalse(Incident.objects.filter(id=999).exists())

    def test_update_does_not_change_user_role(self):
        response = self.client.patch(
            detail_url(self.incident.id),
            {"severity": Incident.Severity.HIGH, "role": User.Role.ADMIN},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("role", response.data)
        self.employee.refresh_from_db()
        self.analyst.refresh_from_db()
        self.assertEqual(self.employee.role, User.Role.EMPLOYEE)
        self.assertEqual(self.analyst.role, User.Role.ANALYST)

    def test_invalid_status_is_rejected(self):
        response = self.client.patch(
            detail_url(self.incident.id), {"status": "ARCHIVED"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("status", response.data)

    def test_invalid_severity_is_rejected(self):
        response = self.client.patch(
            detail_url(self.incident.id), {"severity": "URGENT"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("severity", response.data)

    def test_long_internal_notes_are_rejected(self):
        response = self.client.patch(
            detail_url(self.incident.id),
            {"internal_notes": "x" * 3001},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("internal_notes", response.data)

    def test_update_missing_incident_returns_404(self):
        response = self.client.patch(
            detail_url(self.incident.id + 1000),
            {"status": Incident.Status.CLOSED},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class IncidentMethodTests(IncidentApiTestCase):
    def setUp(self):
        super().setUp()
        self.login(self.analyst)

    def test_put_is_not_allowed(self):
        response = self.client.put(
            detail_url(self.incident.id),
            {"title": "x", "description": "y"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_is_not_allowed(self):
        response = self.client.delete(detail_url(self.incident.id))
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(Incident.objects.filter(id=self.incident.id).exists())

    def test_post_on_detail_is_not_allowed(self):
        response = self.client.post(detail_url(self.incident.id), {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_patch_on_list_is_not_allowed(self):
        response = self.client.patch(LIST_URL, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_on_list_is_not_allowed(self):
        response = self.client.delete(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_options_is_available(self):
        response = self.client.options(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_head_is_available(self):
        response = self.client.head(detail_url(self.incident.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class SeedLabCommandTests(APITestCase):
    def seed(self):
        call_command("seed_lab", stdout=StringIO())

    def test_creates_accounts_with_roles(self):
        self.seed()
        expected = {
            "employee01": User.Role.EMPLOYEE,
            "employee02": User.Role.EMPLOYEE,
            "analyst01": User.Role.ANALYST,
            "admin01": User.Role.ADMIN,
        }
        self.assertEqual(
            dict(User.objects.values_list("username", "role")), expected
        )
        for user in User.objects.all():
            self.assertTrue(user.is_active)
            self.assertFalse(user.is_staff)
            self.assertFalse(user.is_superuser)

    def test_passwords_are_hashed(self):
        self.seed()
        for data in SEED_USERS:
            user = User.objects.get(username=data["username"])
            self.assertNotEqual(user.password, data["password"])
            self.assertTrue(user.check_password(data["password"]))

    def test_accounts_can_obtain_tokens(self):
        self.seed()
        for data in SEED_USERS:
            response = self.client.post(
                TOKEN_URL,
                {"username": data["username"], "password": data["password"]},
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIn("access", response.data)

    def test_creates_incidents_per_employee(self):
        self.seed()
        self.assertEqual(Incident.objects.count(), 10)
        for username in ("employee01", "employee02"):
            self.assertEqual(
                Incident.objects.filter(reporter__username=username).count(), 5
            )
        titles = list(Incident.objects.values_list("title", flat=True))
        self.assertEqual(len(titles), len(set(titles)))
        self.assertGreater(len(set(Incident.objects.values_list("status", flat=True))), 1)
        self.assertGreater(
            len(set(Incident.objects.values_list("severity", flat=True))), 1
        )
        for username in ("employee01", "employee02"):
            self.assertTrue(
                Incident.objects.filter(reporter__username=username)
                .exclude(internal_notes="")
                .exists()
            )

    def test_second_run_does_not_duplicate(self):
        self.seed()
        self.seed()
        self.assertEqual(User.objects.count(), len(SEED_USERS))
        self.assertEqual(Incident.objects.count(), len(SEED_INCIDENTS))

    def test_second_run_preserves_changes(self):
        self.seed()
        user = User.objects.get(username="employee01")
        user.set_password("Changed-Pass-2026!")
        user.save()
        incident = Incident.objects.filter(reporter=user).first()
        incident.status = Incident.Status.CLOSED
        incident.severity = Incident.Severity.CRITICAL
        incident.internal_notes = "Updated note."
        incident.save()
        extra = Incident.objects.create(
            title="Additional report", description="Created later.", reporter=user
        )

        self.seed()

        user.refresh_from_db()
        incident.refresh_from_db()
        self.assertTrue(user.check_password("Changed-Pass-2026!"))
        self.assertEqual(incident.status, Incident.Status.CLOSED)
        self.assertEqual(incident.severity, Incident.Severity.CRITICAL)
        self.assertEqual(incident.internal_notes, "Updated note.")
        self.assertTrue(Incident.objects.filter(id=extra.id).exists())
        self.assertEqual(Incident.objects.count(), len(SEED_INCIDENTS) + 1)

    def test_keeps_existing_account(self):
        User.objects.create_user(
            username="analyst01", password="Other-Pass-2026!", role=User.Role.ANALYST
        )
        self.seed()
        user = User.objects.get(username="analyst01")
        self.assertTrue(user.check_password("Other-Pass-2026!"))
        self.assertEqual(User.objects.count(), len(SEED_USERS))
