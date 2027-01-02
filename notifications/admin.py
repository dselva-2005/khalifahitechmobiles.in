
from django.contrib import admin, messages
from core.admin_site import admin_site
from django.db import transaction
from django.db.models import Count, Q
from django.utils.translation import ngettext

from notifications.models import (
    Notification,
    NotificationDelivery,
    PushSubscription,
)


class AllowlistedModelAdmin(admin.ModelAdmin):
    """
    Model permissions for users admitted by SecureAdminSite.
    Individual admins can restrict operations further.
    """

    def has_module_permission(self, request):
        return self.admin_site.has_permission(request)

    def has_view_permission(self, request, obj=None):
        return self.admin_site.has_permission(request)

    def has_add_permission(self, request):
        return self.admin_site.has_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.admin_site.has_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notification, site=admin_site)
class NotificationAdmin(AllowlistedModelAdmin):
    list_display = (
        "title",
        "status",
        "created_by",
        "created_at",
        "sent_at",
        "delivery_summary",
        "active_subscriptions",
    )

    list_filter = ("status", "created_at")
    search_fields = ("title", "body", "created_by")
    date_hierarchy = "created_at"

    readonly_fields = (
        "status",
        "created_by",
        "created_at",
        "sent_at",
    )

    actions = ("queue_notifications",)

    fieldsets = (
        ("Notification content", {
            "fields": (
                "title",
                "body",
                "target_url",
                "icon",
            ),
        }),
        ("Delivery information", {
            "fields": (
                "status",
                "created_by",
                "created_at",
                "sent_at",
            ),
        }),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        return queryset.annotate(
            sent_count=Count(
                "deliveries",
                filter=Q(
                    deliveries__status=NotificationDelivery.Status.SENT
                ),
            ),
            failed_count=Count(
                "deliveries",
                filter=Q(
                    deliveries__status=NotificationDelivery.Status.FAILED
                ),
            ),
            pending_count=Count(
                "deliveries",
                filter=Q(
                    deliveries__status=NotificationDelivery.Status.PENDING
                ),
            ),
        )

    @admin.display(description="Delivery progress")
    def delivery_summary(self, obj):
        return (
            f"Sent: {obj.sent_count} | "
            f"Failed: {obj.failed_count} | "
            f"Pending: {obj.pending_count}"
        )

    @admin.display(description="Active subscriptions")
    def active_subscriptions(self, obj):
        if not hasattr(self, "_active_subscription_count"):
            self._active_subscription_count = (
                PushSubscription.objects.filter(is_active=True).count()
            )

        return self._active_subscription_count

    def save_model(self, request, obj, form, change):
        if not change and not obj.created_by:
            obj.created_by = (
                request.user.email or request.user.get_username()
            )

        super().save_model(request, obj, form, change)

    @admin.action(description="Send selected draft notifications")
    def queue_notifications(self, request, queryset):
        queued = 0
        skipped = 0

        with transaction.atomic():
            for notification in queryset.select_for_update():
                if notification.status != Notification.Status.DRAFT:
                    skipped += 1
                    continue

                subscriptions = PushSubscription.objects.filter(
                    is_active=True
                )

                if not subscriptions.exists():
                    skipped += 1
                    continue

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

                notification.status = Notification.Status.QUEUED
                notification.save(update_fields=["status"])

                queued += 1

        if queued:
            self.message_user(
                request,
                f"{queued} notification(s) queued successfully. "
                "The background worker will send them.",
                messages.SUCCESS,
            )

        if skipped:
            self.message_user(
                request,
                f"{skipped} notification(s) skipped. "
                "They may not be drafts or there may be no active subscriptions.",
                messages.WARNING,
            )


@admin.register(PushSubscription, site=admin_site)
class PushSubscriptionAdmin(AllowlistedModelAdmin):

    actions = ("delete_inactive_subscriptions",)
    def has_add_permission(self, request):
        return False

    list_display = (
        "id",
        "endpoint_preview",
        "is_active",
        "created_at",
        "last_used_at",
    )

    list_filter = ("is_active", "created_at")
    search_fields = ("endpoint",)
    date_hierarchy = "created_at"

    readonly_fields = (
        "endpoint",
        "created_at",
        "updated_at",
        "last_used_at",
    )

    fields = (
        "endpoint",
        "is_active",
        "created_at",
        "updated_at",
        "last_used_at",
    )

    @admin.display(description="Push endpoint")
    def endpoint_preview(self, obj):
        return obj.endpoint[:65] + "..."

    @admin.action(description="Delete selected inactive subscriptions")
    def delete_inactive_subscriptions(self, request, queryset):
        deleted_count, _ = queryset.filter(is_active=False).delete()

        if deleted_count:
            self.message_user(
                request,
                ngettext(
                    "%(count)d inactive subscription and its related records deleted.",
                    "%(count)d inactive subscriptions and their related records deleted.",
                    deleted_count,
                ) % {"count": deleted_count},
                messages.SUCCESS,
            )
        else:
            self.message_user(
                request,
                "No inactive subscriptions were selected.",
                messages.WARNING,
            )


@admin.register(NotificationDelivery, site=admin_site)
class NotificationDeliveryAdmin(AllowlistedModelAdmin):

    def has_change_permission(self, request, obj=None):
        return False

    list_display = (
        "notification",
        "subscription",
        "status",
        "attempts",
        "created_at",
        "sent_at",
    )

    list_filter = ("status", "created_at")
    search_fields = (
        "notification__title",
        "subscription__endpoint",
        "last_error",
    )

    readonly_fields = (
        "notification",
        "subscription",
        "status",
        "attempts",
        "last_error",
        "created_at",
        "sent_at",
        "next_attempt_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
