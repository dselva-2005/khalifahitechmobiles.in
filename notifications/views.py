import json
from urllib.parse import urlparse
from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from core.services.auth import admin_required, current_admin
from notifications.models import (
    Notification,
    NotificationDelivery,
    PushSubscription,
)

MAX_REQUEST_SIZE = 16 * 1024


def _read_json(request):
    if len(request.body) > MAX_REQUEST_SIZE:
        return None, "Request body is too large."

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, "Invalid JSON."

    if not isinstance(data, dict):
        return None, "Expected a JSON object."

    return data, None


def _valid_endpoint(endpoint):
    if not isinstance(endpoint, str) or len(endpoint) > 4096:
        return False

    parsed = urlparse(endpoint)

    return (
        parsed.scheme == "https"
        and bool(parsed.netloc)
        and not parsed.username
        and not parsed.password
    )


@require_POST
def subscribe(request):
    data, error = _read_json(request)

    if error:
        return JsonResponse(
            {"success": False, "error": error},
            status=400,
        )

    subscription = data.get("subscription")

    if not isinstance(subscription, dict):
        return JsonResponse(
            {"success": False, "error": "Invalid subscription data."},
            status=400,
        )

    endpoint = subscription.get("endpoint")
    keys = subscription.get("keys")

    if not _valid_endpoint(endpoint):
        return JsonResponse(
            {"success": False, "error": "Invalid push endpoint."},
            status=400,
        )

    if not isinstance(keys, dict):
        return JsonResponse(
            {"success": False, "error": "Invalid subscription keys."},
            status=400,
        )

    p256dh = keys.get("p256dh")
    auth = keys.get("auth")

    if (
        not isinstance(p256dh, str)
        or not isinstance(auth, str)
        or not 1 <= len(p256dh) <= 255
        or not 1 <= len(auth) <= 255
    ):
        return JsonResponse(
            {"success": False, "error": "Invalid encryption keys."},
            status=400,
        )

    push_subscription, created = PushSubscription.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            "p256dh": p256dh,
            "auth": auth,
            "is_active": True,
        },
    )

    return JsonResponse({
        "success": True,
        "created": created,
        "message": "Subscription saved successfully.",
    })


@require_POST
def unsubscribe(request):
    data, error = _read_json(request)

    if error:
        return JsonResponse(
            {"success": False, "error": error},
            status=400,
        )

    endpoint = data.get("endpoint")

    if not _valid_endpoint(endpoint):
        return JsonResponse(
            {"success": False, "error": "Invalid push endpoint."},
            status=400,
        )

    updated = PushSubscription.objects.filter(
        endpoint=endpoint,
        is_active=True,
    ).update(
        is_active=False,
        updated_at=timezone.now(),
    )

    return JsonResponse({
        "success": True,
        "message": "Subscription deactivated.",
        "updated": bool(updated),
    })


@require_GET
def subscription_status(request):
    endpoint = request.GET.get("endpoint", "")

    if not _valid_endpoint(endpoint):
        return JsonResponse(
            {"success": False, "error": "Invalid push endpoint."},
            status=400,
        )

    is_subscribed = PushSubscription.objects.filter(
        endpoint=endpoint,
        is_active=True,
    ).exists()

    return JsonResponse({
        "success": True,
        "subscribed": is_subscribed,
    })

@require_POST
@admin_required
def broadcast(request):
    data, error = _read_json(request)

    if error:
        return JsonResponse(
            {"success": False, "error": error},
            status=400,
        )

    title = data.get("title")
    body = data.get("body")
    target_url = data.get("target_url", "")
    icon = data.get("icon", "")

    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
        return JsonResponse(
            {"success": False, "error": "Title must contain 1–200 characters."},
            status=400,
        )

    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 4000:
        return JsonResponse(
            {"success": False, "error": "Body must contain 1–4000 characters."},
            status=400,
        )

    if not isinstance(target_url, str) or len(target_url) > 2048:
        return JsonResponse(
            {"success": False, "error": "Invalid target URL."},
            status=400,
        )

    if not isinstance(icon, str) or len(icon) > 2048:
        return JsonResponse(
            {"success": False, "error": "Invalid icon URL."},
            status=400,
        )

    for value, field_name in (
        (target_url, "target URL"),
        (icon, "icon URL"),
    ):
        if not value:
            continue

        parsed = urlparse(value)

        is_relative = value.startswith("/") and not value.startswith("//")
        is_https = (
            parsed.scheme == "https"
            and bool(parsed.netloc)
            and not parsed.username
            and not parsed.password
        )

        if not (is_relative or is_https):
            return JsonResponse(
                {
                    "success": False,
                    "error": f"Invalid {field_name}. Use HTTPS or a site-relative path.",
                },
                status=400,
            )

    subscriptions = PushSubscription.objects.filter(is_active=True)
    subscription_count = subscriptions.count()

    if subscription_count == 0:
        return JsonResponse(
            {
                "success": False,
                "error": "There are no active push subscriptions.",
            },
            status=409,
        )

    admin = current_admin(request)

    with transaction.atomic():
        notification = Notification.objects.create(
            title=title.strip(),
            body=body.strip(),
            target_url=target_url,
            icon=icon,
            status=Notification.Status.QUEUED,
            created_by=admin["email"] or "",
        )

        NotificationDelivery.objects.bulk_create(
            [
                NotificationDelivery(
                    notification=notification,
                    subscription=subscription,
                )
                for subscription in subscriptions.iterator()
            ],
            batch_size=500,
        )

    return JsonResponse(
        {
            "success": True,
            "notification_id": notification.pk,
            "queued": subscription_count,
            "message": "Notification queued successfully.",
        },
        status=201,
    )

@require_GET
def push_config(request):
    if not settings.VAPID_PUBLIC_KEY:
        return JsonResponse(
            {
                "success": False,
                "error": "Push notifications are not configured.",
            },
            status=503,
        )

    response = JsonResponse({
        "success": True,
        "public_key": settings.VAPID_PUBLIC_KEY,
    })
    response["Cache-Control"] = "no-store"
    return response
