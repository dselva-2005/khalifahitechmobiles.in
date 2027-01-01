
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings


@override_settings(
    ALLOWED_HOSTS=["testserver"],
    DJANGO_ADMIN_EMAILS=frozenset({"admin@example.com"}),
)
class SupabaseAdminAuthenticationTests(TestCase):

    def setUp(self):
        self.auth_result = {
            "ok": True,
            "data": {"access_token": "test-access-token"},
        }

    @patch("core.auth_views.supabase.authenticate")
    def test_allowlisted_user_gets_django_staff_access(self, mock_auth):
        mock_auth.return_value = self.auth_result

        response = self.client.post(
            "/api/auth/login.php",
            {
                "email": "admin@example.com",
                "password": "test-password",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])

        User = get_user_model()
        user = User.objects.get(username="admin@example.com")

        self.assertTrue(user.is_active)
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.has_usable_password())

        self.assertEqual(
            self.client.session["admin_authenticated"],
            True,
        )
        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(user.pk),
        )

    @patch("core.auth_views.supabase.authenticate")
    def test_non_allowlisted_user_does_not_get_django_staff_access(
        self,
        mock_auth,
    ):
        mock_auth.return_value = self.auth_result

        response = self.client.post(
            "/api/auth/login.php",
            {
                "email": "other@example.com",
                "password": "test-password",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])

        self.assertTrue(
            self.client.session["admin_authenticated"]
        )
        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

        self.assertFalse(
            get_user_model().objects.filter(
                username="other@example.com"
            ).exists()
        )

    @patch("core.auth_views.supabase.authenticate")
    def test_logout_clears_both_authentication_sessions(self, mock_auth):
        mock_auth.return_value = self.auth_result

        self.client.post(
            "/api/auth/login.php",
            {
                "email": "admin@example.com",
                "password": "test-password",
            },
        )

        response = self.client.post("/api/auth/logout.php")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            "admin_authenticated",
            self.client.session,
        )
        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

