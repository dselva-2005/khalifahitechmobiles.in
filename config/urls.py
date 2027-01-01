"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from core.admin_site import admin_site
from django.urls import include, path, re_path

from storefront import views as storefront_views
from legacy_api import banner_views


urlpatterns = [
    path("admin/", admin_site.urls),
    # APIs
    path("api/auth/", include("core.auth_urls")),
    path("api/stock/", include("inventory.urls")),
    path("api/notifications/", include("notifications.urls")),
    re_path(r"^api/banners\.php$", banner_views.banners_api),
    # Public storefront
    path(
        "service-worker.js",
        storefront_views.service_worker,
        name="service-worker",
    ),
    path("", include("storefront.urls")),
    path("rewards/", include("rewards.urls")),
]
