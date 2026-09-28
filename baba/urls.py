"""
URL configuration for iyou_baba project.
"""

from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path
from django.views.generic.base import RedirectView

from apps.core.views import dashboard_redirect, health_check


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /oidc/",
        "Disallow: /packs/new/",
        "Allow: /",
        "Allow: /packs/",
        "Allow: /api/v1/",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


urlpatterns = [
    path("robots.txt", robots_txt, name="robots_txt"),
    path("health/", health_check, name="health_check"),
    path("favicon.ico", RedirectView.as_view(url="/static/img/favicon.ico", permanent=True)),
    path("admin/", admin.site.urls),
    path("dashboard/", dashboard_redirect, name="dashboard"),
    path("oidc/", include("apps.core.urls")),
    path("", include("apps.stickers.urls")),
]

