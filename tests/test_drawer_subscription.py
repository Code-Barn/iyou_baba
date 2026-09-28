"""
Tests for Catalog Drawer Subscriptions ("+ Add to Drawer" / "In Drawer").
Verifies anonymous 401 rejections, DID mismatch 403s, subscription lifecycle,
and context/badge rendering on catalog and detail views.
"""

from __future__ import annotations

import json

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from apps.stickers.models import StickerPack, UserPackSubscription


@pytest.mark.django_db
class TestDrawerSubscription:
    @pytest.fixture(autouse=True)
    def setup_seed_suite(self):
        call_command("seed_stickers")
    def test_anonymous_toggle_rejected(self):
        """Anonymous request to POST /api/v1/users/<did>/drawer/toggle/ returns HTTP 401."""
        client = Client()
        user_did = "did:key:z6Mkanonuser0001"
        pack = StickerPack.objects.get(slug="jolly-essentials")

        resp = client.post(
            f"/api/v1/users/{user_did}/drawer/toggle/",
            data=json.dumps({"slug": pack.slug, "pack_id": str(pack.id)}),
            content_type="application/json",
        )
        assert resp.status_code == 401
        data = resp.json()
        assert "error" in data
        assert data["error"] == "Authentication required"

    def test_authenticated_toggle_did_mismatch(self):
        """Authenticated user requesting a toggle for a different DID returns HTTP 403."""
        client = Client()
        user_a_did = "did:key:z6MkuserA0001"
        user_b_did = "did:key:z6MkuserB0002"
        user_a = User.objects.create_user(username=user_a_did)
        client.force_login(user_a)

        pack = StickerPack.objects.get(slug="jolly-essentials")
        resp = client.post(
            f"/api/v1/users/{user_b_did}/drawer/toggle/",
            data=json.dumps({"slug": pack.slug}),
            content_type="application/json",
        )
        assert resp.status_code == 403
        data = resp.json()
        assert "error" in data
        assert "DID mismatch" in data["error"]

    def test_authenticated_toggle_lifecycle(self):
        """
        POST valid pack payload creates a UserPackSubscription record and returns {"subscribed": true}.
        Sending the identical POST request toggles it off, deletes the record, and returns {"subscribed": false}.
        """
        client = Client()
        user_did = "did:key:z6Mklifecycleuser0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        pack = StickerPack.objects.get(slug="jolly-essentials")

        # 1. First POST -> create subscription
        resp1 = client.post(
            f"/api/v1/users/{user_did}/drawer/toggle/",
            data=json.dumps({"slug": pack.slug, "pack_id": str(pack.id)}),
            content_type="application/json",
        )
        assert resp1.status_code == 200
        data1 = resp1.json()
        assert data1["success"] is True
        assert data1["subscribed"] is True
        assert data1["pack_slug"] == pack.slug
        assert str(data1["pack_id"]) == str(pack.id)
        assert UserPackSubscription.objects.filter(user_did=user_did, pack=pack).exists() is True

        # 2. Identical second POST -> toggle off / delete record
        resp2 = client.post(
            f"/api/v1/users/{user_did}/drawer/toggle/",
            data=json.dumps({"slug": pack.slug, "pack_id": str(pack.id)}),
            content_type="application/json",
        )
        assert resp2.status_code == 200
        data2 = resp2.json()
        assert data2["success"] is True
        assert data2["subscribed"] is False
        assert UserPackSubscription.objects.filter(user_did=user_did, pack=pack).exists() is False

    def test_index_view_context_subscribed_pack_ids(self):
        """
        Confirms subscribed_pack_ids contains the expected pack primary key in view context.
        Confirms HTML renders the [ ✓ In Drawer ] badge and data-subscribed="true".
        """
        client = Client()
        user_did = "did:key:z6Mkindexviewtest0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        pack = StickerPack.objects.get(slug="jolly-essentials")
        UserPackSubscription.objects.create(subscriber_did=user_did, pack=pack)

        resp = client.get("/")
        assert resp.status_code == 200
        assert "subscribed_pack_ids" in resp.context
        assert pack.id in resp.context["subscribed_pack_ids"]

        content = resp.content.decode("utf-8")
        assert 'data-subscribed="true"' in content
        assert "In Drawer" in content

    def test_pack_detail_view_context_is_subscribed(self):
        """
        Confirms is_subscribed=True is passed and the detail header CTA renders with Subscribed in Drawer.
        """
        client = Client()
        user_did = "did:key:z6Mkdetailviewtest0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        pack = StickerPack.objects.get(slug="jolly-essentials")
        UserPackSubscription.objects.create(subscriber_did=user_did, pack=pack)

        resp = client.get(f"/pack/{pack.slug}/")
        assert resp.status_code == 200
        assert "is_subscribed" in resp.context
        assert resp.context["is_subscribed"] is True

        content = resp.content.decode("utf-8")
        assert "Subscribed in Drawer" in content
        assert 'data-subscribed="true"' in content
