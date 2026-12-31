
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse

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

    login_admin(request, email, access_token)

    return JsonResponse(
        {
            "success": True,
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
