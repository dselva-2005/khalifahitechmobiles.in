
from django.shortcuts import render


def home(request):
    return render(request, "storefront/home.html")


def privacy(request):
    return render(request, "storefront/privacy.html")


def delete_account(request):
    return render(request, "storefront/delete_account.html")


def product_detail(request):
    return render(request, "storefront/product_detail.html")
