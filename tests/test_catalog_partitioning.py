"""
Tests for Catalog Section Partitioning & Category Filtering.
Verifies the three-tier catalog architecture:
1. Canonical spotlight isolation.
2. Official curated volumes with unique category tags.
3. Authenticated personal vault drafts and subscriptions.
4. Anonymous visitor discovery access.
"""

from __future__ import annotations

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from apps.stickers.models import StickerPack, UserPackSubscription


@pytest.mark.django_db
class TestCatalogPartitioning:
    @pytest.fixture(autouse=True)
    def setup_data(self):
        call_command("seed_stickers")
        call_command("seed_curated_volumes")

    def test_index_query_partitioning(self):
        """
        Confirms spotlight_pack is isolated to is_canonical_default=True.
        Confirms official_volumes contains seeded volumes and excludes canonical spotlight.
        Confirms category_tags lists unique tags (doodles, gaming, reactions).
        """
        client = Client()
        resp = client.get("/")
        assert resp.status_code == 200

        # Tier 1: Canonical spotlight pack
        spotlight = resp.context["spotlight_pack"]
        assert spotlight is not None
        assert spotlight.is_canonical_default is True
        assert spotlight.slug == "jolly-essentials"

        # Tier 2: Official Curated Volumes
        official_volumes = resp.context["official_volumes"]
        assert len(official_volumes) >= 3
        official_slugs = [p.slug for p in official_volumes]

        # Excludes canonical spotlight
        assert "jolly-essentials" not in official_slugs

        # Contains all seeded preset volumes
        assert "doodles-and-accents" in official_slugs
        assert "pixel-creatures" in official_slugs
        assert "expressive-reactions" in official_slugs

        # Extracted unique category tags
        category_tags = resp.context["category_tags"]
        assert "doodles" in category_tags
        assert "gaming" in category_tags
        assert "reactions" in category_tags

    def test_index_authenticated_vault_partitioning(self):
        """
        Confirms authenticated users see their own drafts in my_vault_packs
        and bookmarked packs in my_subscribed_packs.
        """
        user_did = "did:key:z6Mkvaultuser0001"
        user = User.objects.create_user(username=user_did)

        # Create user-owned draft pack
        my_draft = StickerPack.objects.create(
            title="My Personal Draft",
            slug="my-personal-draft",
            owner_did=user_did,
            is_public=False,
        )

        # Subscribe user to an official volume
        bookmarked_vol = StickerPack.objects.get(slug="pixel-creatures")
        UserPackSubscription.objects.create(subscriber_did=user_did, pack=bookmarked_vol)

        client = Client()
        client.force_login(user)
        resp = client.get("/")
        assert resp.status_code == 200

        # My Vault packs
        vault_slugs = [p.slug for p in resp.context["my_vault_packs"]]
        assert my_draft.slug in vault_slugs

        # Subscribed in Drawer packs
        subscribed_slugs = [p.slug for p in resp.context["my_subscribed_packs"]]
        assert bookmarked_vol.slug in subscribed_slugs
        assert my_draft.slug not in subscribed_slugs

        # Subscribed pack IDs
        assert bookmarked_vol.id in resp.context["subscribed_pack_ids"]

    def test_anonymous_visitor_view(self):
        """
        Anonymous visitor receives 200 OK with empty vault and subscription sets,
        but full access to spotlight and official volumes.
        """
        client = Client()
        resp = client.get("/")
        assert resp.status_code == 200

        assert resp.context["my_vault_packs"] == []
        assert resp.context["my_subscribed_packs"] == []
        assert resp.context["subscribed_pack_ids"] == set()

        assert resp.context["spotlight_pack"] is not None
        assert len(resp.context["official_volumes"]) >= 3
        assert len(resp.context["category_tags"]) >= 3
