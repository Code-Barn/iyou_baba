"""
Tests for Pack Forking ("🍴 Fork Pack") Pipeline.
Verifies anonymous login redirection, private pack 404 security,
successful pack and item cloning, and slug collision resolution.
"""

from __future__ import annotations

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from apps.stickers.models import PackItem, Sticker, StickerPack


@pytest.mark.django_db
class TestPackFork:
    @pytest.fixture(autouse=True)
    def setup_seed_suite(self):
        call_command("seed_stickers")

    def test_anonymous_fork_redirects_to_login(self):
        """Anonymous POST to /packs/<slug>/fork/ redirects to login (302)."""
        client = Client()
        pack = StickerPack.objects.get(slug="jolly-essentials")
        resp = client.post(f"/packs/{pack.slug}/fork/")
        assert resp.status_code == 302
        assert "/oidc/init/" in resp.url or "login" in resp.url

    def test_fork_private_pack_forbidden(self):
        """Attempting to fork another user's private pack raises HTTP 404."""
        client = Client()
        requester_did = "did:key:z6Mkrequester0001"
        requester = User.objects.create_user(username=requester_did)
        client.force_login(requester)

        other_did = "did:key:z6Mkotherowner0001"
        private_pack = StickerPack.objects.create(
            title="Secret Vault",
            slug="secret-vault",
            owner_did=other_did,
            is_public=False,
        )

        resp = client.post(f"/packs/{private_pack.slug}/fork/")
        assert resp.status_code == 404

    def test_fork_public_pack_success(self):
        """
        Authenticated user POSTs to fork a public pack with 5 stickers.
        Confirms a new StickerPack is created with owner_did == user.username,
        is_public == False, and is_canonical_default == False.
        Confirms all 5 PackItem entries are copied with matching sticker, display_order, and category_tag.
        Asserts response redirects to stickers:pack_edit with slug=forked_pack.slug.
        """
        client = Client()
        user_did = "did:key:z6Mkforker0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        source_pack = StickerPack.objects.create(
            title="Design Kit",
            slug="design-kit",
            description="Foundational vector components",
            owner_did="did:key:z6Mkoriginalcreator0001",
            is_public=True,
            is_canonical_default=False,
        )

        stickers = list(Sticker.objects.all()[:5])
        assert len(stickers) == 5
        categories = ["Icons", "Badges", "Accents", "Reactions", "Misc"]
        for idx, (sticker, cat) in enumerate(zip(stickers, categories)):
            PackItem.objects.create(
                pack=source_pack,
                sticker=sticker,
                order=idx + 1,
                category_tag=cat,
            )

        resp = client.post(f"/packs/{source_pack.slug}/fork/")
        assert resp.status_code == 302

        forked_slug = f"{source_pack.slug}-fork"
        expected_redirect = reverse("stickers:pack_edit", kwargs={"slug": forked_slug})
        assert resp.url == expected_redirect

        forked_pack = StickerPack.objects.get(slug=forked_slug)
        assert forked_pack.owner_did == user.username
        assert forked_pack.is_public is False
        assert forked_pack.is_canonical_default is False
        assert forked_pack.title == f"{source_pack.title} (Fork)"
        assert forked_pack.description == source_pack.description

        # Verify cloned PackItems
        source_items = list(source_pack.items.order_by("order"))
        forked_items = list(forked_pack.items.order_by("order"))
        assert len(forked_items) == 5

        for orig, forked in zip(source_items, forked_items):
            assert forked.sticker_id == orig.sticker_id
            assert forked.display_order == orig.display_order
            assert forked.order == orig.order
            assert forked.category_tag == orig.category_tag

    def test_fork_slug_collision_resolution(self):
        """
        Forking a pack that already has <slug>-fork creates <slug>-fork-2.
        Subsequent fork creates <slug>-fork-3.
        """
        client = Client()
        user_did = "did:key:z6Mkcollisionserialuser0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        source_pack = StickerPack.objects.create(
            title="Collision Pack",
            slug="collision-pack",
            owner_did="did:key:z6Mksource0001",
            is_public=True,
        )

        # 1. First fork -> collision-pack-fork
        resp1 = client.post(f"/packs/{source_pack.slug}/fork/")
        assert resp1.status_code == 302
        assert resp1.url == reverse("stickers:pack_edit", kwargs={"slug": "collision-pack-fork"})
        assert StickerPack.objects.filter(slug="collision-pack-fork").exists() is True

        # 2. Second fork -> collision-pack-fork-2
        resp2 = client.post(f"/packs/{source_pack.slug}/fork/")
        assert resp2.status_code == 302
        assert resp2.url == reverse("stickers:pack_edit", kwargs={"slug": "collision-pack-fork-2"})
        assert StickerPack.objects.filter(slug="collision-pack-fork-2").exists() is True

        # 3. Third fork -> collision-pack-fork-3
        resp3 = client.post(f"/packs/{source_pack.slug}/fork/")
        assert resp3.status_code == 302
        assert resp3.url == reverse("stickers:pack_edit", kwargs={"slug": "collision-pack-fork-3"})
        assert StickerPack.objects.filter(slug="collision-pack-fork-3").exists() is True
