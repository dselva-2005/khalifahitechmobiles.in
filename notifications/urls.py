
from django.urls import path

from notifications import views


urlpatterns = [
    path("subscribe/", views.subscribe, name="push-subscribe"),
    path("config/", views.push_config, name="push-config"),
    path("unsubscribe/", views.unsubscribe, name="push-unsubscribe"),
    path("status/", views.subscription_status, name="push-status"),
    path("broadcast/", views.broadcast, name="push-broadcast"),
]

