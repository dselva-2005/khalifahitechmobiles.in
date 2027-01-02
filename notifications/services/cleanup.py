
from notifications.models import PushSubscription


def cleanup_inactive_subscriptions():
    """Delete subscriptions that have been marked inactive."""
    deleted_count, _ = PushSubscription.objects.filter(
        is_active=False
    ).delete()

    return deleted_count
