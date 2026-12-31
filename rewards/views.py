
import os
import re
import secrets
from datetime import timedelta
from urllib.parse import quote

from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from core.integrations.supabase import supabase
from .services.auth import (
    apply_customer_cookie,
    login_customer,
    logout_customer,
    restore_customer,
)
from .services.sms import SmsService


def _table(env_name, default):
    return os.getenv(env_name, default)


def _json_error(message, status):
    return JsonResponse(
        {"status": "error", "message": message},
        status=status,
    )


@ensure_csrf_cookie
def home(request):
    if restore_customer(request):
        response = redirect("rewards:dashboard")
        return apply_customer_cookie(response, request)

    response = render(request, "rewards/login.html")
    return apply_customer_cookie(response, request)


@require_GET
def send_otp(request):
    mobile = request.GET.get("mobile", "").strip()

    if not re.fullmatch(r"\d{10}", mobile):
        return _json_error("Please enter a valid 10-digit mobile number.", 400)

    customers_table = _table(
        "SUPABASE_TABLE_CUSTOMERS", "customers"
    )
    otp_table = _table(
        "SUPABASE_TABLE_OTP_VERIFICATIONS", "otp_verifications"
    )

    try:
        customers = supabase.get(
            customers_table,
            {
                "select": "id",
                "customer_number": f"eq.{mobile}",
                "limit": "1",
            },
        )
    except Exception:
        return _json_error("Unable to verify the mobile number. Please try again.", 500)

    if not customers:
        return _json_error(
            "Reward points are not available for this number. "
            "Please check the number you entered.",
            404,
        )

    otp = str(secrets.randbelow(9000) + 1000)
    expires_at = timezone.now() + timedelta(minutes=10)

    result = supabase.request(
        "POST",
        quote(otp_table, safe=""),
        payload={
            "customer_number": mobile,
            "otp_code": otp,
            "points_to_redeem": 0,
            "expires_at": expires_at.isoformat(),
            "is_used": 0,
        },
        prefer="return=minimal",
    )

    if not result["ok"]:
        return _json_error("Unable to create OTP. Please try again.", 500)

    if not SmsService.send_otp(mobile, otp):
        return _json_error("Failed to send OTP. Please try again.", 502)

    return JsonResponse({
        "status": "success",
        "message": "OTP has been sent to your mobile number.",
    })


@require_POST
def verify_otp(request):
    mobile = request.POST.get("mobile", "").strip()
    otp = request.POST.get("otp", "").strip()

    if not re.fullmatch(r"\d{10}", mobile):
        return _json_error("Please enter a valid 10-digit mobile number.", 400)

    if not re.fullmatch(r"\d{4}", otp):
        return _json_error("Please enter a valid 4-digit OTP.", 400)

    otp_table = _table(
        "SUPABASE_TABLE_OTP_VERIFICATIONS", "otp_verifications"
    )
    customers_table = _table(
        "SUPABASE_TABLE_CUSTOMERS", "customers"
    )

    try:
        records = supabase.get(
            otp_table,
            {
                "select": "id,otp_code",
                "customer_number": f"eq.{mobile}",
                "is_used": "eq.0",
                "expires_at": f"gt.{timezone.now().isoformat()}",
                "order": "id.desc",
                "limit": "1",
            },
        )
    except Exception:
        return _json_error("Unable to verify OTP. Please try again.", 500)

    if not records or not secrets.compare_digest(
        str(records[0]["otp_code"]), otp
    ):
        return _json_error("Invalid or expired OTP.", 401)

    otp_update = supabase.request(
        "PATCH",
        f"{quote(otp_table, safe='')}?id=eq.{records[0]['id']}",
        payload={"is_used": 1},
        prefer="return=minimal",
    )

    if not otp_update["ok"]:
        return _json_error("Unable to verify OTP. Please try again.", 500)

    try:
        customers = supabase.get(
            customers_table,
            {
                "select": "id,name,customer_number",
                "customer_number": f"eq.{mobile}",
                "limit": "1",
            },
        )
    except Exception:
        return _json_error("Unable to load customer details.", 500)

    if not customers:
        return _json_error("Customer account was not found.", 404)

    login_customer(request, customers[0], remember=True)

    response = JsonResponse({
        "status": "success",
        "message": "Login successful!",
    })
    return apply_customer_cookie(response, request)


def dashboard(request):
    if not restore_customer(request):
        response = redirect("rewards:home")
        return apply_customer_cookie(response, request)

    customer_id = request.session["customer_id"]
    customers_table = _table(
        "SUPABASE_TABLE_CUSTOMERS", "customers"
    )
    coupons_table = _table(
        "SUPABASE_TABLE_COUPONS", "coupons"
    )

    try:
        customers = supabase.get(
            customers_table,
            {
                "select": "name,customer_number,total_reward_points",
                "id": f"eq.{customer_id}",
                "limit": "1",
            },
        )
    except Exception:
        customers = []

    if not customers:
        logout_customer(request)
        response = redirect("rewards:home")
        return apply_customer_cookie(response, request)

    customer = customers[0]

    try:
        coupons = supabase.get(
            coupons_table,
            {
                "select": (
                    "id,coupon_type,unique_qr_string,expiry_date,status"
                ),
                "customer_id": f"eq.{customer_id}",
                "status": "eq.Active",
                "expiry_date": f"gte.{timezone.localdate().isoformat()}",
                "order": "expiry_date.asc",
            },
        )
    except Exception:
        coupons = []

    coupon_types = {
        "1000_Cashback": {
            "image": "rewards/admin/assets/c1.jpg",
            "amount": "₹1,000",
            "minimum": "Buy ₹10k-25k",
        },
        "1500_Cashback": {
            "image": "rewards/admin/assets/c2.jpg",
            "amount": "₹1,500",
            "minimum": "Buy ₹25k-40k",
        },
        "2000_Cashback": {
            "image": "rewards/admin/assets/c3.jpg",
            "amount": "₹2,000",
            "minimum": "Buy > ₹40k",
        },
        "Complimentary_Headset": {
            "image": "rewards/admin/assets/comcoupon.jpg",
            "amount": "Gift",
            "minimum": "Referral Reward",
        },
    }

    for coupon in coupons:
        coupon["display"] = coupon_types.get(
            coupon["coupon_type"],
            {
                "image": "rewards/admin/assets/c3.jpg",
                "amount": "Offer",
                "minimum": "In-Store",
            },
        )

    response = render(
        request,
        "rewards/dashboard.html",
        {
            "customer": customer,
            "coupons": coupons,
        },
    )
    return apply_customer_cookie(response, request)


def logout(request):
    logout_customer(request)
    request.session.flush()

    response = redirect("rewards:home")
    return apply_customer_cookie(response, request)
