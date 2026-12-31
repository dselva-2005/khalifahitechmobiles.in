
from django.urls import path, re_path

from . import views

app_name = "rewards"

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard.php", views.dashboard, name="dashboard"),
    path("logout.php", views.logout, name="logout"),
    re_path(r"^send_otp\.php$", views.send_otp, name="send_otp"),
    re_path(r"^verify_otp\.php$", views.verify_otp, name="verify_otp"),
]
