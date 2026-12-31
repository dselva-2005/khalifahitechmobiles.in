from django.urls import path, re_path

from . import views, api

app_name = "storefront"

urlpatterns = [
    path("", views.home, name="home"),
    path("privacy/", views.privacy, name="privacy"),
    path("delete-account/", views.delete_account, name="delete_account"),
    path("product", views.product_detail, name="product_detail"),

    re_path(r"^api/products\.php$", api.products_api),
    re_path(r"^api/related-products\.php$", api.related_products_api),
]