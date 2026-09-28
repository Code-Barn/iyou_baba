"""
Tests for Pack Publish/Visibility Toggle and User Drawer Egress API.
Verifies anonymous login redirection, non-owner 404 security, owner publish/draft toggle lifecycle,
and public drawer egress JSON serialization with CORS / PNA headers.
"""

from __future__ import annotations

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription


@pytest.mark.django_db
class TestPackVisibilityAndDrawerEgress:
    @pytest.fixture(autouse=True)
    def setup_seed_suite(self):
        call_command("seed_stickers")

    def test_anonymous_visibility_toggle_redirects(self):
        """Unauthenticated POST to /packs/<slug>/visibility/ redirects to login (302)."""
        client = Client()
        pack = StickerPack.objects.get(slug="jolly-essentials")
        resp = client.post(f"/packs/{pack.slug}/visibility/")
        assert resp.status_code == 302
        assert "/oidc/init/" in resp.url or "login" in resp.url

    def test_non_owner_visibility_toggle_forbidden(self):
        """Non-owner user POST to /packs/<slug>/visibility/ raises HTTP 404."""
        client = Client()
        owner_did = "did:key:z6Mkpackowner0001"
        pack = StickerPack.objects.create(
            title="Sovereign Vault",
            slug="sovereign-vault",
            owner_did=owner_did,
            is_public=False,
        )

        intruder_did = "did:key:z6Mknotowner0002"
        intruder = User.objects.create_user(username=intruder_did)
        client.force_login(intruder)

        resp = client.post(f"/packs/{pack.slug}/visibility/")
        assert resp.status_code == 404

    def test_owner_visibility_toggle_lifecycle(self):
        """
        Owner POST toggles is_public from False to True.
        Subsequent POST toggles is_public from True to False.
        """
        client = Client()
        owner_did = "did:key:z6Mktoggleowner0001"
        owner = User.objects.create_user(username=owner_did, is_staff=True)
        client.force_login(owner)

        pack = StickerPack.objects.create(
            title="Draft Pack",
            slug="draft-pack",
            owner_did=owner_did,
            is_public=False,
        )

        # 1. First toggle: False -> True
        resp1 = client.post(f"/packs/{pack.slug}/visibility/")
        assert resp1.status_code == 302
        pack.refresh_from_db()
        assert pack.is_public is True

        # 2. Second toggle: True -> False
        resp2 = client.post(f"/packs/{pack.slug}/visibility/")
        assert resp2.status_code == 302
        pack.refresh_from_db()
        assert pack.is_public is False

    def test_api_user_drawer_returns_subscribed_packs(self):
        """
        User subscribes to Pack A and Pack B.
        Calling GET /api/v1/users/<did>/drawer/ returns JSON with total_packs == 2
        and accurate sticker lists with CORS and PNA headers.
        """
        client = Client()
        user_did = "did:key:z6Mkdraweruser0001"

        pack_a = StickerPack.objects.create(
            title="Pack Alpha",
            slug="pack-alpha",
            owner_did="did:key:z6Mkalphaowner0001",
            is_public=True,
        )
        pack_b = StickerPack.objects.create(
            title="Pack Beta",
            slug="pack-beta",
            owner_did="did:key:z6Mkbetaowner0002",
            is_public=True,
        )

        st1 = Sticker.objects.create(
            title="Alpha Sticker",
            sha256="1111111111111111111111111111111111111111111111111111111111111111",
            blossom_url="https://cdn.example.com/alpha.png",
            mime_type="image/png",
            width=256,
            height=256,
        )
        st2 = Sticker.objects.create(
            title="Beta Sticker",
            sha256="2222222222222222222222222222222222222222222222222222222222222222",
            blossom_url="https://cdn.example.com/beta.png",
            mime_type="image/png",
            width=128,
            height=128,
        )

        PackItem.objects.create(pack=pack_a, sticker=st1, order=1, category_tag="Icons")
        PackItem.objects.create(pack=pack_b, sticker=st2, order=1, category_tag="Badges")

        # Subscribe user to Pack A and Pack B
        UserPackSubscription.objects.create(subscriber_did=user_did, pack=pack_a)
        UserPackSubscription.objects.create(subscriber_did=user_did, pack=pack_b)

        resp = client.get(f"/api/v1/users/{user_did}/drawer/")
        assert resp.status_code == 200

        # Assert CORS and PNA headers
        assert resp.headers.get("Access-Control-Allow-Origin") == "*"
        assert "GET" in resp.headers.get("Access-Control-Allow-Methods", "")
        assert resp.headers.get("Access-Control-Allow-Private-Network") == "true"

        data = resp.json()
        assert data["did"] == user_did
        assert data["total_packs"] == 2

        slugs = [p["slug"] for p in data["packs"]]
        assert "pack-alpha" in slugs
        assert "pack-beta" in slugs

        # Assert accurate sticker contents
        alpha_entry = next(p for p in data["packs"] if p["slug"] == "pack-alpha")
        assert alpha_entry["sticker_count"] == 1
        assert alpha_entry["stickers"][0]["sha256"] == st1.sha256
        assert alpha_entry["stickers"][0]["category"] == "Icons"

        beta_entry = next(p for p in data["packs"] if p["slug"] == "pack-beta")
        assert beta_entry["sticker_count"] == 1
        assert beta_entry["stickers"][0]["sha256"] == st2.sha256
        assert beta_entry["stickers"][0]["category"] == "Badges"
