from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

TOKEN_URL = "/api/token/"
REFRESH_URL = "/api/token/refresh/"
PASSWORD = "Sample-Pass-2026!"


class UserModelTests(TestCase):
    def test_create_user_hashes_password(self):
        user = User.objects.create_user(username="sample01", password=PASSWORD)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertTrue(user.check_password(PASSWORD))

    def test_default_role_is_employee(self):
        user = User.objects.create_user(username="sample02", password=PASSWORD)
        self.assertEqual(user.role, User.Role.EMPLOYEE)

    def test_role_is_persisted(self):
        User.objects.create_user(
            username="sample03", password=PASSWORD, role=User.Role.ANALYST
        )
        self.assertEqual(
            User.objects.get(username="sample03").role, User.Role.ANALYST
        )

    def test_admin_role_has_no_django_privileges(self):
        user = User.objects.create_user(
            username="sample04", password=PASSWORD, role=User.Role.ADMIN
        )
        user.refresh_from_db()
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_unknown_role_fails_validation(self):
        user = User(username="sample05", role="OWNER")
        user.set_password(PASSWORD)
        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_role_choices(self):
        self.assertEqual(
            set(User.Role.values), {"EMPLOYEE", "ANALYST", "ADMIN"}
        )


class TokenTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="sample10", password=PASSWORD)

    def obtain(self, username="sample10", password=PASSWORD):
        return self.client.post(
            TOKEN_URL, {"username": username, "password": password}, format="json"
        )

    def test_login_returns_access_and_refresh(self):
        response = self.obtain()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertNotIn("password", response.data)

    def test_login_with_wrong_password(self):
        response = self.obtain(password="wrong-value")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_unknown_user(self):
        response = self.obtain(username="missing")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_inactive_user(self):
        self.user.is_active = False
        self.user.save()
        response = self.obtain()
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_with_missing_fields(self):
        response = self.client.post(TOKEN_URL, {"username": "sample10"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_response_has_no_password_hash(self):
        response = self.obtain()
        self.assertNotIn(self.user.password, response.content.decode())

    def test_refresh_returns_new_access(self):
        tokens = self.obtain().data
        response = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_refresh_with_invalid_token(self):
        response = self.client.post(
            REFRESH_URL, {"refresh": "not-a-valid-token"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_with_tampered_token(self):
        refresh = self.obtain().data["refresh"]
        tampered = refresh[:-4] + ("aaaa" if refresh[-4:] != "aaaa" else "bbbb")
        response = self.client.post(REFRESH_URL, {"refresh": tampered}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rejects_access_token(self):
        access = self.obtain().data["access"]
        response = self.client.post(REFRESH_URL, {"refresh": access}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_endpoint_rejects_get(self):
        response = self.client.get(TOKEN_URL)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
