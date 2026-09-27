"""
Tests for Sticker, StickerPack, PackItem, and UserPackSubscription models.
Verifies canonical exclusivity, content addressability, and relational integrity.
"""

import uuid

import pytest
from django.db import IntegrityError

from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription


@pytest.mark.django_db
class TestStickerModels:
    def test_sticker_creation(self):
        sticker = Sticker.objects.create(
            creator_did="did:key:z6Mkjollybabacanonicalcuratorrootkey0001",
            title="Cosmic Star",
            sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            blossom_url="https://cdn.iyou.me/star.svg",
            fallback_svg_data="<svg><circle cx='64' cy='64' r='20'/></svg>",
            mime_type="image/svg+xml",
            width=128,
            height=128,
        )
        assert isinstance(sticker.id, uuid.UUID)
        assert sticker.title == "Cosmic Star"
        assert sticker.mime_type == "image/svg+xml"
        assert "Cosmic Star" in str(sticker)

    def test_canonical_exclusivity(self):
        """
        Verify canonical exclusivity: marking Pack B as canonical automatically
        sets Pack A is_canonical_default=False.
        """
        pack_a = StickerPack.objects.create(
            slug="pack-a",
            title="Pack Alpha",
            owner_did="did:key:z6MkcreatorA0001",
            is_canonical_default=True,
        )
        assert pack_a.is_canonical_default is True

        # Create Pack B as canonical default
        pack_b = StickerPack.objects.create(
            slug="pack-b",
            title="Pack Beta",
            owner_did="did:key:z6MkcreatorB0002",
            is_canonical_default=True,
        )

        pack_a.refresh_from_db()
        assert pack_a.is_canonical_default is False
        assert pack_b.is_canonical_default is True

        # Re-set Pack A as canonical default
        pack_a.is_canonical_default = True
        pack_a.save()

        pack_a.refresh_from_db()
        pack_b.refresh_from_db()
        assert pack_a.is_canonical_default is True
        assert pack_b.is_canonical_default is False

    def test_pack_item_through_model_and_constraints(self):
        pack = StickerPack.objects.create(
            slug="pack-items-test",
            title="Pack Items Test",
            owner_did="did:key:z6Mkowner001",
        )
        sticker = Sticker.objects.create(
            creator_did="did:key:z6Mkowner001",
            title="Item Sticker",
            sha256="abc123def4567890abc123def4567890abc123def4567890abc123def4567890",
            blossom_url="https://cdn.iyou.me/item.svg",
        )

        item = PackItem.objects.create(
            pack=pack,
            sticker=sticker,
            order=1,
            category_tag="Sparkles",
        )
        assert item.order == 1
        assert item.category_tag == "Sparkles"
        assert pack.stickers.count() == 1

        # Unique constraint on (pack, sticker)
        with pytest.raises(IntegrityError):
            PackItem.objects.create(
                pack=pack,
                sticker=sticker,
                order=2,
            )

    def test_user_pack_subscription(self):
        pack = StickerPack.objects.create(
            slug="sub-pack",
            title="Subscription Pack",
            owner_did="did:key:z6Mkowner001",
        )
        user_did = "did:key:z6Mksubscriber0001"

        sub = UserPackSubscription.objects.create(
            user_did=user_did,
            pack=pack,
            is_active_in_drawer=True,
        )
        assert sub.is_active_in_drawer is True

        # Unique constraint on (user_did, pack)
        with pytest.raises(IntegrityError):
            UserPackSubscription.objects.create(
                user_did=user_did,
                pack=pack,
                is_active_in_drawer=False,
            )
