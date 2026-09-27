"""
URL configuration for iyou_baba project.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic.base import RedirectView

urlpatterns = [
    path("favicon.ico", RedirectView.as_view(url="/static/img/favicon.ico", permanent=True)),
    path("admin/", admin.site.urls),
    path("oidc/", include("apps.core.urls")),
    path("", include("apps.stickers.urls")),
]
