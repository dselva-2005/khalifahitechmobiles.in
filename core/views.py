
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.clickjacking import xframe_options_sameorigin


@ensure_csrf_cookie
def admin_dashboard(request):
    return render(request, "dashboard/index.html")


@ensure_csrf_cookie
@xframe_options_sameorigin
def admin_upload(request):
    return render(request, "dashboard/upload.html")


@ensure_csrf_cookie
@xframe_options_sameorigin
def admin_inventory(request):
    return render(request, "dashboard/inventory.html")


@ensure_csrf_cookie
@xframe_options_sameorigin
def admin_banners(request):
    return render(request, "dashboard/banners.html")
