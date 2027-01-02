
from datetime import timedelta

import requests
from django.db.models import Q
from django.utils import timezone

from notifications.models import (
    Notification,
    NotificationDelivery,
    PushSubscription,
)
from notifications.services.push import PushDeliveryError, send_push


MAX_ATTEMPTS = 5
INITIAL_RETRY_DELAY = 30


def _finalize_notification(notification_id):
    """Mark a notification complete once all deliveries are terminal."""
    deliveries = NotificationDelivery.objects.filter(
        notification_id=notification_id
    )

    if deliveries.filter(status=NotificationDelivery.Status.PENDING).exists():
        return

    has_failures = deliveries.filter(
        status=NotificationDelivery.Status.FAILED
    ).exists()

    if has_failures:
        Notification.objects.filter(pk=notification_id).update(
            status=Notification.Status.FAILED,
        )
    else:
        Notification.objects.filter(pk=notification_id).update(
            status=Notification.Status.SENT,
            sent_at=timezone.now(),
        )


def _record_failure(delivery, error, permanent=False):
    """Record a failed attempt and schedule a retry when appropriate."""
    now = timezone.now()
    delivery.attempts += 1
    delivery.last_error = error

    if permanent or delivery.attempts >= MAX_ATTEMPTS:
        delivery.status = NotificationDelivery.Status.FAILED
        delivery.next_attempt_at = None
    else:
        delay = INITIAL_RETRY_DELAY * (2 ** (delivery.attempts - 1))
        delivery.next_attempt_at = now + timedelta(seconds=delay)

    delivery.save(
        update_fields=[
            "attempts",
            "last_error",
            "status",
            "next_attempt_at",
        ]
    )


def process_delivery(delivery):
    """Attempt to deliver one queued notification to one subscription."""
    if delivery.status != NotificationDelivery.Status.PENDING:
        return "skipped"

    notification = delivery.notification
    subscription = delivery.subscription

    payload = {
        "title": notification.title,
        "body": notification.body,
        "url": notification.target_url,
        "icon": notification.icon,
    }

    try:
        send_push(subscription, payload)

    except PushDeliveryError as exc:
        if exc.permanent:
            PushSubscription.objects.filter(pk=subscription.pk).update(
                is_active=False,
                updated_at=timezone.now(),
            )

        _record_failure(
            delivery,
            error=str(exc),
            permanent=exc.permanent,
        )

        _finalize_notification(notification.pk)
        return "failed"

    except requests.RequestException as exc:
        # Do not persist exception text: it may contain sensitive URLs.
        _record_failure(
            delivery,
            error=f"Push transport error: {type(exc).__name__}",
        )

        _finalize_notification(notification.pk)
        return "failed"

    now = timezone.now()

    delivery.attempts += 1
    delivery.status = NotificationDelivery.Status.SENT
    delivery.sent_at = now
    delivery.next_attempt_at = None
    delivery.last_error = ""

    delivery.save(
        update_fields=[
            "attempts",
            "status",
            "sent_at",
            "next_attempt_at",
            "last_error",
        ]
    )

    PushSubscription.objects.filter(pk=subscription.pk).update(
        last_used_at=now,
    )

    _finalize_notification(notification.pk)
    return "sent"


def process_pending_deliveries(batch_size=50):
    """Process currently eligible deliveries in a single worker."""
    now = timezone.now()

    deliveries = (
        NotificationDelivery.objects
        .filter(
            status=NotificationDelivery.Status.PENDING,
            subscription__is_active=True,
        )
        .filter(
            Q(next_attempt_at__isnull=True)
            | Q(next_attempt_at__lte=now)
        )
        .select_related("notification", "subscription")
        .order_by("created_at")[:batch_size]
    )

    results = {
        "sent": 0,
        "failed": 0,
        "skipped": 0,
    }

    for delivery in deliveries:
        result = process_delivery(delivery)
        results[result] += 1

    return results
