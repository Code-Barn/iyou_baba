from django.urls import path

from apps.core import views

urlpatterns = [
    path("init/", views.oidc_init, name="oidc_authentication_init"),
    path("authenticate/", views.oidc_init, name="oidc_authenticate"),
    path("callback/", views.oidc_callback, name="oidc_callback"),
    path("callback/", views.oidc_callback, name="oidc_authentication_callback"),
    path("logout/", views.oidc_logout, name="oidc_logout"),
]
