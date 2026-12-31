
from django.urls import path

from core import auth_views


urlpatterns = [
    path("login.php", auth_views.login_view, name="admin-login"),
    path("session.php", auth_views.session_view, name="admin-session"),
    path("logout.php", auth_views.logout_view, name="admin-logout"),
]
