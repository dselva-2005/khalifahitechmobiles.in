
from functools import wraps

from django.http import JsonResponse


SESSION_AUTHENTICATED = "admin_authenticated"
SESSION_EMAIL = "admin_email"
SESSION_ACCESS_TOKEN = "admin_access_token"
SESSION_LOGIN_AT = "admin_login_at"


def login_admin(request, email, access_token):
    """Start an admin session after successful Supabase authentication."""
    request.session.cycle_key()

    request.session[SESSION_AUTHENTICATED] = True
    request.session[SESSION_EMAIL] = email
    request.session[SESSION_ACCESS_TOKEN] = access_token

    import time
    request.session[SESSION_LOGIN_AT] = int(time.time())


def logout_admin(request):
    """Clear the current session and rotate its session key."""
    request.session.flush()


def is_admin_authenticated(request):
    return request.session.get(SESSION_AUTHENTICATED) is True


def current_admin(request):
    if not is_admin_authenticated(request):
        return None

    return {
        "email": request.session.get(SESSION_EMAIL),
        "loginAt": request.session.get(SESSION_LOGIN_AT),
    }


def admin_required(view_func):
    """Protect an API view using the PHP-compatible admin session flag."""
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not is_admin_authenticated(request):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Unauthorized. Please log in again.",
                },
                status=401,
            )

        return view_func(request, *args, **kwargs)

    return wrapped
