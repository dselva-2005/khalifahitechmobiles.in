from django.template.response import TemplateResponse


def banner_management(request):
    from core.admin_site import admin_site

    context = {
        **admin_site.each_context(request),
        "title": "Banner Management",
    }

    return TemplateResponse(
        request,
        "admin/banners.html",
        context,
    )
