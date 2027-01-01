
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings


@override_settings(
    ALLOWED_HOSTS=["testserver"],
    DJANGO_ADMIN_EMAILS=frozenset({"admin@example.com"}),
)
class SecureAdminSiteTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="unused-password",
            is_staff=True,
            is_active=True,
        )

    def assert_admin_login_page(self, response):
        # Unauthorized access should redirect to the Admin login URL.
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/admin/login/"))

        # The login URL should render the dedicated Supabase login page.
        login_response = self.client.get(response.url)

        self.assertEqual(login_response.status_code, 200)
        self.assertTemplateUsed(login_response, "admin/login.html")

    def test_allowlisted_staff_can_access_admin(self):
        self.client.force_login(self.user)

        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)

    def test_removed_allowlist_email_is_denied_even_with_existing_session(self):
        self.client.force_login(self.user)

        with self.settings(DJANGO_ADMIN_EMAILS=frozenset()):
            response = self.client.get("/admin/")
            self.assert_admin_login_page(response)

    def test_admin_login_page_contains_csrf_token(self):
        response = self.client.get("/admin/login/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_non_staff_user_is_denied(self):
        self.user.is_staff = False
        self.user.save(update_fields=["is_staff"])
        self.client.force_login(self.user)

        response = self.client.get("/admin/")

        self.assert_admin_login_page(response)

    def test_non_allowlisted_staff_user_is_denied(self):
        self.user.email = "other@example.com"
        self.user.save(update_fields=["email"])
        self.client.force_login(self.user)

        response = self.client.get("/admin/")

        self.assert_admin_login_page(response)
