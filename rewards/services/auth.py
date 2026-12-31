
import hashlib
import os
import re
import secrets
from datetime import timedelta
from urllib.parse import quote, urlencode

from django.utils import timezone

from core.integrations.supabase import supabase


CUSTOMER_COOKIE = "khm_customer_token"
COOKIE_TTL = 30 * 24 * 60 * 60


def _table(name, default):
    return os.getenv(name, default)


def _rest_path(table, filters):
    query = urlencode(filters, safe=".,()")
    return f"{quote(table, safe='')}?{query}"


def _validator_hash(validator):
    return hashlib.sha256(validator.encode()).hexdigest()


def _set_customer_session(request, customer):
    request.session.cycle_key()
    request.session["customer_id"] = customer["id"]
    request.session["customer_name"] = customer["name"]
    request.session["customer_number"] = customer["customer_number"]


def login_customer(request, customer, remember=True):
    _set_customer_session(request, customer)

    if not remember:
        return

    selector = secrets.token_hex(16)
    validator = secrets.token_hex(32)
    expires_at = timezone.now() + timedelta(seconds=COOKIE_TTL)

    table = _table("SUPABASE_TABLE_CUSTOMER_TOKENS", "customer_tokens")
    result = supabase.request(
        "POST",
        quote(table, safe=""),
        payload={
            "customer_id": customer["id"],
            "selector": selector,
            "hashed_validator": _validator_hash(validator),
            "expires_at": expires_at.isoformat(),
        },
        prefer="return=minimal",
    )

    if result["ok"]:
        request._rewards_cookie_value = f"{selector}:{validator}"


def set_customer_cookie(response, request):
    value = getattr(request, "_rewards_cookie_value", None)
    if value:
        response.set_cookie(
            CUSTOMER_COOKIE,
            value,
            max_age=COOKIE_TTL,
            path="/rewards/",
            httponly=True,
            secure=request.is_secure(),
            samesite="Lax",
        )


def restore_customer(request):
    if request.session.get("customer_id"):
        return True

    cookie = request.COOKIES.get(CUSTOMER_COOKIE, "")
    if not re.fullmatch(r"[a-f0-9]{32}:[a-f0-9]{64}", cookie):
        return False

    selector, validator = cookie.split(":", 1)
    token_table = _table(
        "SUPABASE_TABLE_CUSTOMER_TOKENS", "customer_tokens"
    )
    customer_table = _table("SUPABASE_TABLE_CUSTOMERS", "customers")

    try:
        tokens = supabase.get(
            token_table,
            {
                "select": "id,customer_id,hashed_validator,expires_at",
                "selector": f"eq.{selector}",
                "expires_at": f"gte.{timezone.now().isoformat()}",
                "limit": "1",
            },
        )
    except Exception:
        return False

    if not tokens:
        return False

    token = tokens[0]
    if not secrets.compare_digest(
        token["hashed_validator"], _validator_hash(validator)
    ):
        supabase.request(
            "DELETE",
            _rest_path(token_table, {"selector": f"eq.{selector}"}),
            prefer="return=minimal",
        )
        request._rewards_clear_cookie = True
        return False

    try:
        customers = supabase.get(
            customer_table,
            {
                "select": "id,name,customer_number",
                "id": f"eq.{token['customer_id']}",
                "limit": "1",
            },
        )
    except Exception:
        return False

    if not customers:
        supabase.request(
            "DELETE",
            _rest_path(token_table, {"selector": f"eq.{selector}"}),
            prefer="return=minimal",
        )
        request._rewards_clear_cookie = True
        return False

    customer = customers[0]
    _set_customer_session(request, customer)

    # Rotate the persistent token after successful restoration.
    new_selector = secrets.token_hex(16)
    new_validator = secrets.token_hex(32)
    expires_at = timezone.now() + timedelta(seconds=COOKIE_TTL)

    result = supabase.request(
        "PATCH",
        _rest_path(token_table, {"selector": f"eq.{selector}"}),
        payload={
            "selector": new_selector,
            "hashed_validator": _validator_hash(new_validator),
            "expires_at": expires_at.isoformat(),
        },
        prefer="return=minimal",
    )

    if result["ok"]:
        request._rewards_cookie_value = (
            f"{new_selector}:{new_validator}"
        )

    return True


def logout_customer(request):
    cookie = request.COOKIES.get(CUSTOMER_COOKIE, "")
    if re.fullmatch(r"[a-f0-9]{32}:[a-f0-9]{64}", cookie):
        selector = cookie.split(":", 1)[0]
        token_table = _table(
            "SUPABASE_TABLE_CUSTOMER_TOKENS", "customer_tokens"
        )
        supabase.request(
            "DELETE",
            _rest_path(token_table, {"selector": f"eq.{selector}"}),
            prefer="return=minimal",
        )

    for key in ("customer_id", "customer_name", "customer_number"):
        request.session.pop(key, None)

    request._rewards_clear_cookie = True


def apply_customer_cookie(response, request):
    set_customer_cookie(response, request)

    if getattr(request, "_rewards_clear_cookie", False):
        response.delete_cookie(
            CUSTOMER_COOKIE,
            path="/rewards/",
            samesite="Lax",
        )

    return response

