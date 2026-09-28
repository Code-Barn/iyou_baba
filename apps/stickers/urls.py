from django.urls import path

from apps.stickers import api_views, views

app_name = "stickers"

urlpatterns = [
    # UI Pages
    path("", views.index, name="index"),
    path("foundry/", views.foundry, name="foundry"),
    path("pack/<slug:slug>/", views.pack_detail, name="pack_detail"),

    # REST / Headless API Endpoints (CORS & PNA enabled)
    path("api/v1/stickers/search/", api_views.search_stickers_view, name="api_stickers_search"),
    path("api/v1/stickers/upload/", api_views.sticker_upload_view, name="api_sticker_upload"),
    path("api/v1/packs/canonical/", api_views.canonical_pack_view, name="api_canonical_pack"),
    path("api/v1/packs/", api_views.list_packs_view, name="api_list_packs"),
    path("api/v1/packs/<slug:slug>/", api_views.pack_detail_view, name="api_pack_detail"),
    path("api/v1/packs/<slug:slug>/reorder/", api_views.pack_reorder_view, name="api_pack_reorder"),
    path("api/v1/packs/<slug:slug>/set-canonical/", api_views.set_canonical_pack_view, name="api_set_canonical_pack"),
    path("api/v1/packs/<slug:slug>/curate_default/", api_views.curate_default_pack_view, name="api_curate_default_pack"),
    path("api/v1/packs/<slug:slug>/remove-sticker/", api_views.remove_pack_sticker_view, name="api_remove_pack_sticker"),
    path("api/v1/users/<str:did>/drawer/", views.api_user_drawer, name="api_user_drawer"),
    path("api/v1/users/<str:did>/drawer/toggle/", views.api_drawer_toggle, name="api_drawer_toggle"),

    # UI Pages & Workbenches
    path("packs/new/", views.pack_create, name="pack_create"),
    path("packs/<slug:slug>/fork/", views.pack_fork, name="pack_fork"),
    path("packs/<slug:slug>/visibility/", views.pack_visibility_toggle, name="pack_visibility_toggle"),
    path("packs/<slug:slug>/items/<int:item_id>/remove/", views.pack_item_remove, name="pack_item_remove"),
    path("stickers/<str:sha256>/purge/", views.sticker_purge, name="sticker_purge"),
    path("packs/<slug:slug>/edit/", views.pack_edit, name="pack_edit"),
    path("pack/<slug:slug>/edit/", views.pack_edit, name="pack_edit_alias"),
    path("plugin-demo/", views.plugin_demo, name="plugin_demo"),
]
