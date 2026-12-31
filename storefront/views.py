from django.conf import settings
from django.http import FileResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def home(request):
    return render(request, "storefront/home.html")


def privacy(request):
    return render(request, "storefront/privacy.html")


def delete_account(request):
    return render(request, "storefront/delete_account.html")


def product_detail(request):
    return render(request, "storefront/product_detail.html")

def service_worker(request):
    response = FileResponse(
        open(
            settings.BASE_DIR / "static" / "service-worker.js",
            "rb",
        ),
        content_type="application/javascript",
    )
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response
