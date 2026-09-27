"""
URL configuration for iyou_baba project.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("oidc/", include("apps.core.urls")),
    path("", include("apps.stickers.urls")),
]
