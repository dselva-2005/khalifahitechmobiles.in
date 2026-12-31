import base64
import json
from functools import lru_cache

from django.conf import settings
from py_vapid import Vapid
from pywebpush import WebPushException, webpush


class PushDeliveryError(Exception):
    """A failed Web Push attempt."""

    def __init__(self, message, status_code=None, permanent=False):
        super().__init__(message)
        self.status_code = status_code
        self.permanent = permanent


@lru_cache(maxsize=1)
def get_vapid_private_key():
    """Load and cache the application's VAPID private key."""

    encoded_key = settings.VAPID_PRIVATE_KEY_B64

    if not encoded_key:
        raise RuntimeError("VAPID private key is not configured.")

    try:
        private_pem = base64.b64decode(encoded_key, validate=True)
        return Vapid.from_pem(private_pem)
    except Exception as exc:
        raise RuntimeError("Unable to load VAPID private key.") from exc


def send_push(subscription, payload):
    """
    Send one push notification to one browser subscription.

    Returns the push service response on success.
    Raises PushDeliveryError on delivery failure.
    """

    if not settings.VAPID_CLAIMS_SUBJECT:
        raise RuntimeError("VAPID contact subject is not configured.")

    if not isinstance(payload, dict):
        raise ValueError("Push payload must be a dictionary.")

    subscription_info = {
        "endpoint": subscription.endpoint,
        "keys": {
            "p256dh": subscription.p256dh,
            "auth": subscription.auth,
        },
    }

    try:
        response = webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload, separators=(",", ":")),
            vapid_private_key=get_vapid_private_key(),
            vapid_claims={
                "sub": settings.VAPID_CLAIMS_SUBJECT,
            },
            ttl=86400,
            timeout=10,
        )

        return response

    except WebPushException as exc:
        status_code = exc.status_code

        permanent = status_code in (404, 410)

        raise PushDeliveryError(
            message=(
                f"Push subscription expired (HTTP {status_code})."
                if permanent
                else f"Push provider rejected delivery (HTTP {status_code})."
                if status_code is not None
                else "Push provider delivery failed."
            ),
            status_code=status_code,
            permanent=permanent,
        ) from exc
