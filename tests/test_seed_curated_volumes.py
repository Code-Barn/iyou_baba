"""
Tests for Curated Starter Asset Seeder & Thematic Preset Volumes.
Verifies seed_curated_volumes idempotency, pack attributes (is_public=True, is_canonical_default=False),
sanitized SVG markup, SHA-256 content addressing, and category tags.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest
from django.conf import settings
from django.core.management import call_command

from apps.stickers.fixtures.starter_volumes import STARTER_VOLUMES
from apps.stickers.models import PackItem, Sticker, StickerPack


@pytest.mark.django_db
class TestSeedCuratedVolumes:
    def test_seed_curated_volumes_idempotence(self):
        """
        Running call_command('seed_curated_volumes') creates exactly 3 packs
        (doodles-and-accents, pixel-creatures, expressive-reactions).
        Running it twice does not duplicate packs or stickers.
        """
        # Run 1st time
        call_command("seed_curated_volumes")

        expected_slugs = {"doodles-and-accents", "pixel-creatures", "expressive-reactions"}
        packs = StickerPack.objects.filter(slug__in=expected_slugs)
        assert packs.count() == 3
        pack_slugs = set(packs.values_list("slug", flat=True))
        assert pack_slugs == expected_slugs

        stickers_count_1 = Sticker.objects.count()
        pack_items_count_1 = PackItem.objects.filter(pack__slug__in=expected_slugs).count()
        assert pack_items_count_1 == 18

        # Run 2nd time (idempotency check)
        call_command("seed_curated_volumes")

        assert StickerPack.objects.filter(slug__in=expected_slugs).count() == 3
        assert Sticker.objects.count() == stickers_count_1
        assert PackItem.objects.filter(pack__slug__in=expected_slugs).count() == pack_items_count_1

    def test_starter_packs_attributes(self):
        """
        Asserts all 3 packs have is_public == True.
        Asserts all 3 packs have is_canonical_default == False.
        Asserts owner_did matches settings.JOLLY_BABA_DID (or first curator).
        """
        call_command("seed_curated_volumes")

        expected_owner = getattr(
            settings,
            "JOLLY_BABA_DID",
            "did:key:z6Mkjollybabacurator2026",
        ) or "did:key:z6Mkjollybabacurator2026"

        expected_slugs = ["doodles-and-accents", "pixel-creatures", "expressive-reactions"]
        for slug in expected_slugs:
            pack = StickerPack.objects.get(slug=slug)
            assert pack.is_public is True
            assert pack.is_canonical_default is False
            assert pack.owner_did == expected_owner

    def test_stickers_sanitized_and_hashed(self):
        """
        Asserts every created sticker has valid SHA-256 length (64 characters).
        Asserts fallback_svg_data is present, valid XML, and stripped of script tags.
        Asserts each pack has 6 items matching expected category tags.
        """
        call_command("seed_curated_volumes")

        expected_categories = {
            "doodles-and-accents": "doodles",
            "pixel-creatures": "gaming",
            "expressive-reactions": "reactions",
        }

        for vol in STARTER_VOLUMES:
            slug = vol["slug"]
            expected_cat = expected_categories[slug]

            pack = StickerPack.objects.get(slug=slug)
            items = PackItem.objects.filter(pack=pack).select_related("sticker").order_by("order")
            assert items.count() == 6

            for idx, item in enumerate(items):
                assert item.order == idx + 1
                assert item.category_tag == expected_cat

                sticker = item.sticker
                assert len(sticker.sha256) == 64
                assert int(sticker.sha256, 16) > 0  # Valid hex digest
                assert sticker.mime_type == "image/svg+xml"
                assert sticker.width == 512
                assert sticker.height == 512
                assert sticker.is_animated is False

                # Valid XML markup
                assert sticker.fallback_svg_data
                assert "<script" not in sticker.fallback_svg_data.lower()
                root = ET.fromstring(sticker.fallback_svg_data)
                assert root.tag.endswith("svg")
