from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, Client
from django.urls import reverse


class RewardsOtpTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.send_url = reverse("rewards:send_otp")
        self.verify_url = reverse("rewards:verify_otp")

    def test_send_otp_rejects_invalid_mobile(self):
        response = self.client.get(
            self.send_url,
            {"mobile": "12345"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["status"], "error")

    @patch("rewards.views.supabase.get")
    def test_send_otp_rejects_unknown_customer(self, mock_get):
        mock_get.return_value = []

        response = self.client.get(
            self.send_url,
            {"mobile": "9876543210"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["status"], "error")

    @patch("rewards.views.SmsService.send_otp")
    @patch("rewards.views.supabase.request")
    @patch("rewards.views.supabase.get")
    def test_send_otp_success(
        self,
        mock_get,
        mock_request,
        mock_send_sms,
    ):
        mock_get.return_value = [{"id": 10}]
        mock_request.return_value = {"ok": True}
        mock_send_sms.return_value = True

        response = self.client.get(
            self.send_url,
            {"mobile": "9876543210"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")

        # Confirm OTP was stored before sending SMS.
        mock_request.assert_called_once()

        payload = mock_request.call_args.kwargs["payload"]

        self.assertEqual(payload["customer_number"], "9876543210")
        self.assertRegex(payload["otp_code"], r"^\d{4}$")
        self.assertEqual(payload["is_used"], 0)

        mock_send_sms.assert_called_once_with(
            "9876543210",
            payload["otp_code"],
        )

    @patch("rewards.views.SmsService.send_otp")
    @patch("rewards.views.supabase.request")
    @patch("rewards.views.supabase.get")
    def test_send_otp_reports_sms_failure(
        self,
        mock_get,
        mock_request,
        mock_send_sms,
    ):
        mock_get.return_value = [{"id": 10}]
        mock_request.return_value = {"ok": True}
        mock_send_sms.return_value = False

        response = self.client.get(
            self.send_url,
            {"mobile": "9876543210"},
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["status"], "error")

    def test_verify_otp_rejects_invalid_mobile(self):
        response = self.client.post(
            self.verify_url,
            {
                "mobile": "12345",
                "otp": "1234",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_verify_otp_rejects_invalid_otp_format(self):
        response = self.client.post(
            self.verify_url,
            {
                "mobile": "9876543210",
                "otp": "12",
            },
        )

        self.assertEqual(response.status_code, 400)

    @patch("rewards.views.supabase.get")
    def test_verify_otp_rejects_wrong_otp(self, mock_get):
        mock_get.return_value = [
            {
                "id": 10,
                "otp_code": "5678",
            }
        ]

        response = self.client.post(
            self.verify_url,
            {
                "mobile": "9876543210",
                "otp": "1234",
            },
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["status"], "error")

    @patch("rewards.views.supabase.request")
    @patch("rewards.views.login_customer")
    @patch("rewards.views.supabase.get")
    def test_verify_otp_success(
        self,
        mock_get,
        mock_login,
        mock_request,
    ):
        customer = {
            "id": 25,
            "name": "Test Customer",
            "customer_number": "9876543210",
        }

        mock_get.side_effect = [
            [
                {
                    "id": 10,
                    "otp_code": "1234",
                }
            ],
            [customer],
        ]

        mock_request.return_value = {"ok": True}

        def create_session(request, customer, remember=True):
            request.session["customer_id"] = customer["id"]
            request.session["customer_name"] = customer["name"]
            request.session["customer_number"] = customer["customer_number"]

        mock_login.side_effect = create_session

        response = self.client.post(
            self.verify_url,
            {
                "mobile": "9876543210",
                "otp": "1234",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")

        mock_login.assert_called_once()

        # Verify the OTP was marked as used.
        mock_request.assert_called_once()

        self.assertEqual(
            mock_request.call_args.args[0],
            "PATCH",
        )

        self.assertEqual(
            mock_request.call_args.kwargs["payload"],
            {"is_used": 1},
        )

        # Verify the Django session was created.
        session = self.client.session

        self.assertEqual(session["customer_id"], 25)
        self.assertEqual(session["customer_name"], "Test Customer")


class RewardsCsrfTests(SimpleTestCase):
    def test_verify_otp_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        # Obtain the CSRF cookie from the login page.
        with patch("rewards.views.restore_customer", return_value=False):
            response = client.get(reverse("rewards:home"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", client.cookies)

        # A POST without the CSRF header must be rejected.
        response = client.post(
            reverse("rewards:verify_otp"),
            {
                "mobile": "9876543210",
                "otp": "1234",
            },
        )

        self.assertEqual(response.status_code, 403)
