from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def admin_dashboard(request):
    return render(request, "dashboard/index.html")


@ensure_csrf_cookie
def admin_upload(request):
    return render(request, "dashboard/upload.html")


@ensure_csrf_cookie
def admin_inventory(request):
    return render(request, "dashboard/inventory.html")


@ensure_csrf_cookie
def admin_banners(request):
    return render(request, "dashboard/banners.html")