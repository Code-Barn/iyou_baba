"""
Tests for Multi-Pack Foundry Testing Sandbox.
Verifies anonymous access context, authenticated vault and subscription packs,
deep-linking query parameter resolution, and private pack access fallback.
"""

from __future__ import annotations

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription


@pytest.mark.django_db
class TestFoundrySandbox:
    @pytest.fixture(autouse=True)
    def setup_seed_suite(self):
        call_command("seed_stickers")

    def test_foundry_anonymous_access(self):
        """
        Anonymous GET /foundry/ returns HTTP 200.
        Context includes canonical_pack and public_packs, but empty owned_packs and subscribed_packs.
        """
        # Create a secondary non-canonical public pack
        public_pack = StickerPack.objects.create(
            title="Public Community Pack",
            slug="public-community-pack",
            owner_did="did:key:z6Mkcommunity0001",
            is_public=True,
        )

        client = Client()
        resp = client.get("/foundry/")
        assert resp.status_code == 200
        assert resp.context["canonical_pack"] is not None
        assert resp.context["canonical_pack"].is_canonical_default is True
        assert len(resp.context["owned_packs"]) == 0
        assert len(resp.context["subscribed_packs"]) == 0
        assert any(p.slug == public_pack.slug for p in resp.context["public_packs"])
        assert resp.context["initial_pack"] == resp.context["canonical_pack"]
        assert len(resp.context["initial_stickers"]) > 0

    def test_foundry_authenticated_access(self):
        """
        Authenticated GET /foundry/ includes owned packs and packs in user's drawer subscriptions.
        """
        client = Client()
        user_did = "did:key:z6Mkfoundryuser0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        # Create an owned pack
        owned_pack = StickerPack.objects.create(
            title="My Personal Pack",
            slug="my-personal-pack",
            owner_did=user_did,
            is_public=False,
        )

        # Create another pack and subscribe to it
        other_pack = StickerPack.objects.create(
            title="Subscribed Pack",
            slug="subscribed-pack",
            owner_did="did:key:z6Mkotherowner0002",
            is_public=True,
        )
        UserPackSubscription.objects.create(subscriber_did=user_did, pack=other_pack)

        resp = client.get("/foundry/")
        assert resp.status_code == 200
        owned_packs = resp.context["owned_packs"]
        subscribed_packs = resp.context["subscribed_packs"]
        assert any(p.slug == owned_pack.slug for p in owned_packs)
        assert any(p.slug == other_pack.slug for p in subscribed_packs)

    def test_foundry_deep_link_query_param(self):
        """
        GET /foundry/?pack=<custom-slug> resolves initial_pack to the requested pack
        and pre-populates initial_stickers.
        """
        client = Client()
        custom_pack = StickerPack.objects.create(
            title="Custom Public Collection",
            slug="custom-public-collection",
            owner_did="did:key:z6Mkcreator0001",
            is_public=True,
        )
        st1 = Sticker.objects.create(
            title="Custom Star",
            sha256="abc1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcd",
            blossom_url="https://cdn.example.com/star.png",
            mime_type="image/png",
        )
        st2 = Sticker.objects.create(
            title="Custom Comet",
            sha256="def1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcd",
            blossom_url="https://cdn.example.com/comet.png",
            mime_type="image/png",
        )
        PackItem.objects.create(pack=custom_pack, sticker=st1, order=1)
        PackItem.objects.create(pack=custom_pack, sticker=st2, order=2)

        resp = client.get(f"/foundry/?pack={custom_pack.slug}")
        assert resp.status_code == 200
        assert resp.context["initial_pack"] == custom_pack
        stickers = resp.context["initial_stickers"]
        assert len(stickers) == 2
        assert [s.id for s in stickers] == [st1.id, st2.id]

    def test_foundry_private_pack_access_denied_fallback(self):
        """
        Requesting ?pack=<private-slug> by a non-owner falls back safely to the canonical pack
        without raising 404 or crashing.
        """
        client = Client()
        private_pack = StickerPack.objects.create(
            title="Top Secret Pack",
            slug="top-secret-pack",
            owner_did="did:key:z6Mksecretowner0001",
            is_public=False,
        )

        canonical_pack = StickerPack.objects.get(is_canonical_default=True)

        # 1. Anonymous request for private pack
        resp_anon = client.get(f"/foundry/?pack={private_pack.slug}")
        assert resp_anon.status_code == 200
        assert resp_anon.context["initial_pack"] == canonical_pack

        # 2. Authenticated non-owner request for private pack
        other_user = User.objects.create_user(username="did:key:z6Mknotowner0001")
        client.force_login(other_user)
        resp_auth = client.get(f"/foundry/?pack={private_pack.slug}")
        assert resp_auth.status_code == 200
        assert resp_auth.context["initial_pack"] == canonical_pack
