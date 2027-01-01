from django.conf import settings
from django.contrib.admin import AdminSite
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path


class SecureAdminSite(AdminSite):
    site_header = "Khalifahi Tech Mobiles Administration"
    site_title = "Khalifahi Admin"
    index_title = "Administration"

    def has_permission(self, request):
        user = request.user

        if not user.is_authenticated or not user.is_active or not user.is_staff:
            return False

        email = (user.email or "").strip().casefold()
        return bool(email and email in settings.DJANGO_ADMIN_EMAILS)

    def login(self, request, extra_context=None):
        return TemplateResponse(
            request,
            "admin/login.html",
            {
                "title": "Administrator Login",
                "site_header": self.site_header,
            },
        )

    def get_urls(self):
        from inventory.admin_views import inventory_list
        from inventory.admin_create import product_create
        from inventory.admin_edit import product_edit

        custom_urls = [
            path(
                "inventory/",
                self.admin_view(inventory_list),
                name="inventory",
            ),
            path(
                "add-product/",
                self.admin_view(product_create),
                name="product-create",
            ),
            path(
                "edit-product/<str:product_id>/",
                self.admin_view(product_edit),
                name="product-edit",
            ),
        ]
        return custom_urls + super().get_urls()

    def each_context(self, request):
        context = super().each_context(request)
        context["product_create_admin_url"] = "/admin/add-product/"
        return context


admin_site = SecureAdminSite(name="secure_admin")
