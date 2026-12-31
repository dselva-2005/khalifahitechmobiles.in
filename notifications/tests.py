
import json
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from notifications.models import (
    Notification,
    NotificationDelivery,
    PushSubscription,
)


class BroadcastTests(TestCase):
    def setUp(self):
        self.url = reverse("push-broadcast")

    def authenticate_admin(self):
        session = self.client.session
        session["admin_authenticated"] = True
        session["admin_email"] = "test-admin@example.com"
        session.save()

    def post_json(self, payload):
        return self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def create_subscription(self, endpoint, is_active=True):
        return PushSubscription.objects.create(
            endpoint=endpoint,
            p256dh="test-public-key",
            auth="test-auth-secret",
            is_active=is_active,
        )

    def test_unauthenticated_request_is_rejected(self):
        response = self.post_json({
            "title": "Test notification",
            "body": "Test message",
        })

        self.assertEqual(response.status_code, 401)
        self.assertEqual(Notification.objects.count(), 0)

    def test_invalid_payload_is_rejected(self):
        self.authenticate_admin()

        response = self.post_json({
            "title": "",
            "body": "Test message",
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Notification.objects.count(), 0)

    def test_broadcast_without_subscriptions_returns_conflict(self):
        self.authenticate_admin()

        response = self.post_json({
            "title": "Test notification",
            "body": "Test message",
        })

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Notification.objects.count(), 0)

    @patch("notifications.tasks.delivery.send_push")
    def test_valid_broadcast_creates_pending_deliveries_without_sending(
        self,
        mock_send_push,
    ):
        self.authenticate_admin()

        self.create_subscription(
            "https://push.example.com/subscription/1",
        )
        self.create_subscription(
            "https://push.example.com/subscription/2",
        )
        self.create_subscription(
            "https://push.example.com/subscription/3",
            is_active=False,
        )

        response = self.post_json({
            "title": "New offers available!",
            "body": "Check out our latest mobile offers.",
            "target_url": "/",
            "icon": "/static/assets/images/logo.png",
        })

        self.assertEqual(response.status_code, 201)

        notification = Notification.objects.get()

        self.assertEqual(
            notification.status,
            Notification.Status.QUEUED,
        )
        self.assertEqual(
            notification.created_by,
            "test-admin@example.com",
        )

        deliveries = NotificationDelivery.objects.filter(
            notification=notification,
        )

        self.assertEqual(deliveries.count(), 2)
        self.assertEqual(
            deliveries.filter(
                status=NotificationDelivery.Status.PENDING,
            ).count(),
            2,
        )

        self.assertEqual(response.json()["queued"], 2)
        mock_send_push.assert_not_called()



class PushConfigTests(TestCase):
    @override_settings(
        VAPID_PUBLIC_KEY="test-public-key",
        VAPID_PRIVATE_KEY_B64="test-private-key",
        VAPID_CLAIMS_SUBJECT="mailto:test@example.com",
    )
    def test_config_returns_only_public_key(self):
        response = self.client.get(
            reverse("push-config"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "success": True,
                "public_key": "test-public-key",
            },
        )
        self.assertNotIn("private", response.content.decode())
        self.assertNotIn("subject", response.content.decode())
        self.assertEqual(
            response["Cache-Control"],
            "no-store",
        )

    @override_settings(VAPID_PUBLIC_KEY="")
    def test_config_returns_503_when_public_key_missing(self):
        response = self.client.get(
            reverse("push-config"),
        )

        self.assertEqual(response.status_code, 503)
