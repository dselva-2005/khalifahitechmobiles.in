
from django.contrib.auth import get_user_model, login, logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.contrib.auth.hashers import make_password

from core.integrations.supabase import supabase
from core.services.auth import (
    current_admin,
    login_admin,
    logout_admin,
)


def _method_not_allowed():
    return JsonResponse(
        {
            "success": False,
            "error": "Method not allowed.",
        },
        status=405,
    )


def _post_string(request, key, default=None):
    value = request.POST.get(key)

    if not isinstance(value, str):
        return default

    value = value.strip()

    if not value or value.lower() == "null":
        return default

    return value


def _login_django_admin(request, email):
    """
    Establish Django authentication only for allowlisted administrators.

    Supabase remains the credential provider. Django stores only the
    administrative identity and never receives or stores the password.
    """
    email = email.strip().casefold()

    if email not in request_settings_admin_emails():
        return

    User = get_user_model()

    user, created = User.objects.get_or_create(
        username=email,
        defaults={
            "email": email,
            "password": make_password(None),
            "is_active": True,
            "is_staff": True,
        },
    )

    if not user.is_active:
        return

    if not user.is_staff:
        user.is_staff = True
        user.save(update_fields=["is_staff"])

    # Never grant superuser status through Supabase authentication.
    login(
        request,
        user,
        backend="django.contrib.auth.backends.ModelBackend",
    )


def request_settings_admin_emails():
    from django.conf import settings
    return settings.DJANGO_ADMIN_EMAILS


def login_view(request):
    if request.method != "POST":
        return _method_not_allowed()

    email = _post_string(request, "email")
    password = request.POST.get("password", "")

    if not email or not password:
        return JsonResponse(
            {
                "success": False,
                "message": "Email and password are required.",
            },
            status=400,
        )

    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse(
            {
                "success": False,
                "message": "Please enter a valid email address.",
            },
            status=400,
        )

    auth_result = supabase.authenticate(email, password)
    data = auth_result.get("data")

    access_token = (
        data.get("access_token")
        if isinstance(data, dict)
        else None
    )

    if not auth_result.get("ok") or not access_token:
        error = supabase.extract_error(
            auth_result,
            fallback="Invalid email or password.",
        )

        return JsonResponse(
            {
                "success": False,
                "message": error,
            },
            status=401,
        )

    # Clear any previous Django identity before processing this login.
    logout(request)

    # Preserve the existing authentication contract for legacy APIs.
    login_admin(request, email, access_token)

    # Establish Django staff authentication only for allowlisted emails.
    _login_django_admin(request, email)

    return JsonResponse(
        {
            "success": True,
            "admin_access": _has_django_admin_access(request),
            "message": "Login successful.",
            "user": {
                "email": email,
            },
        }
    )

def session_view(request):
    if request.method != "GET":
        return _method_not_allowed()

    user = current_admin(request)

    return JsonResponse(
        {
            "authenticated": user is not None,
            "admin_access": _has_django_admin_access(request),
            "user": user,
        }
    )

def logout_view(request):
    if request.method != "POST":
        return _method_not_allowed()

    logout_admin(request)

    return JsonResponse(
        {
            "success": True,
            "message": "Logged out successfully.",
        }
    )

def _has_django_admin_access(request):
    user = request.user

    if not user.is_authenticated or not user.is_active or not user.is_staff:
        return False

    email = (user.email or "").strip().casefold()

    return bool(email and email in request_settings_admin_emails())
