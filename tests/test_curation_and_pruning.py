"""
Tests for Curation Ingestion Engine and Curator Pruning/Purge Controls.
Verifies ingest_curated_pack management command, pack_item_remove authorization and persistence,
and sticker_purge nuclear cascading purge restricted strictly to elevated curators.
"""

from __future__ import annotations

import hashlib
import io
import tempfile
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client
from PIL import Image

from apps.stickers.models import PackItem, Sticker, StickerPack


@pytest.mark.django_db
class TestCuratedPackIngestion:
    def test_ingest_curated_pack_command(self):
        """
        Runs call_command('ingest_curated_pack', path=temp_dir, slug='test-vol', title='Test Vol').
        Confirms StickerPack and PackItem records are created.
        Confirms SVGs are sanitized and hashes match.
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            # 1. Create a clean SVG
            clean_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
                <circle cx="50" cy="50" r="40" fill="purple"/>
            </svg>"""
            (temp_path / "purple_circle.svg").write_text(clean_svg, encoding="utf-8")

            # 2. Create an SVG with dangerous script to verify sanitization
            dirty_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
                <script>alert('xss')</script>
                <rect width="80" height="80" fill="orange"/>
            </svg>"""
            (temp_path / "orange_rect.svg").write_text(dirty_svg, encoding="utf-8")

            # 3. Create a malformed invalid SVG to verify skipping
            (temp_path / "corrupt.svg").write_text("<svg><unclosed>", encoding="utf-8")

            # 4. Create a valid PNG file
            png_img = Image.new("RGBA", (64, 64), color=(255, 0, 0, 255))
            png_bytes = io.BytesIO()
            png_img.save(png_bytes, format="PNG")
            (temp_path / "red_dot.png").write_bytes(png_bytes.getvalue())

            # Run ingestion command
            call_command(
                "ingest_curated_pack",
                path=str(temp_path),
                slug="test-vol",
                title="Test Vol",
                category_tag="Shapes",
            )

            # Verify StickerPack creation
            pack = StickerPack.objects.get(slug="test-vol")
            assert pack.title == "Test Vol"
            assert pack.is_public is True

            # Verify PackItem count (should be 3: 2 valid SVGs and 1 PNG, corrupt SVG skipped)
            items = PackItem.objects.filter(pack=pack).select_related("sticker").order_by("order")
            assert items.count() == 3

            # Verify SVGs are sanitized and hashes match
            for item in items:
                sticker = item.sticker
                assert item.category_tag == "Shapes"
                if sticker.mime_type == "image/svg+xml":
                    assert "<script" not in sticker.fallback_svg_data
                    assert "alert('xss')" not in sticker.fallback_svg_data
                    expected_sha = hashlib.sha256(sticker.fallback_svg_data.encode("utf-8")).hexdigest()
                    assert sticker.sha256 == expected_sha
                else:
                    assert sticker.mime_type == "image/png"
                    assert sticker.width == 64
                    assert sticker.height == 64


@pytest.mark.django_db
class TestPackItemRemove:
    @pytest.fixture(autouse=True)
    def setup_data(self):
        self.owner_did = "did:key:z6Mkitemowner0001"
        self.owner_user = User.objects.create_user(username=self.owner_did)

        self.intruder_did = "did:key:z6Mknotowner0002"
        self.intruder_user = User.objects.create_user(username=self.intruder_did)

        self.curator_did = "did:key:z6Mkcurator0003"
        self.curator_user = User.objects.create_user(username=self.curator_did, is_staff=True)

        self.pack = StickerPack.objects.create(
            title="Removal Test Pack",
            slug="removal-test-pack",
            owner_did=self.owner_did,
            is_public=False,
        )

        self.sticker1 = Sticker.objects.create(
            title="Sticker One",
            sha256="1111111111111111111111111111111111111111111111111111111111111111",
            blossom_url="https://cdn.iyou.me/1111111111111111111111111111111111111111111111111111111111111111.svg",
            fallback_svg_data="<svg><circle/></svg>",
        )
        self.sticker2 = Sticker.objects.create(
            title="Sticker Two",
            sha256="2222222222222222222222222222222222222222222222222222222222222222",
            blossom_url="https://cdn.iyou.me/2222222222222222222222222222222222222222222222222222222222222222.svg",
            fallback_svg_data="<svg><rect/></svg>",
        )

        self.item1 = PackItem.objects.create(pack=self.pack, sticker=self.sticker1, order=1)
        self.item2 = PackItem.objects.create(pack=self.pack, sticker=self.sticker2, order=2)

    def test_anonymous_remove_redirects(self):
        """Unauthenticated POST redirects to login."""
        client = Client()
        resp = client.post(f"/packs/{self.pack.slug}/items/{self.item1.id}/remove/")
        assert resp.status_code == 302
        assert "/oidc/init/" in resp.url or "login" in resp.url

    def test_pack_item_remove_owner_and_curator(self):
        """
        Non-owner regular user gets HTTP 404 when attempting to remove an item.
        Owner successfully unlinks PackItem.
        Elevated curator successfully unlinks PackItem.
        Confirms underlying Sticker record still exists in the database.
        """
        client = Client()

        # 1. Non-owner regular user attempt -> 404
        client.force_login(self.intruder_user)
        resp = client.post(f"/packs/{self.pack.slug}/items/{self.item1.id}/remove/")
        assert resp.status_code == 404
        assert PackItem.objects.filter(id=self.item1.id).exists()

        # 2. Pack owner removes item1 -> 302 redirect
        client.force_login(self.owner_user)
        resp = client.post(f"/packs/{self.pack.slug}/items/{self.item1.id}/remove/")
        assert resp.status_code == 302
        assert not PackItem.objects.filter(id=self.item1.id).exists()
        # Verify underlying Sticker record is NOT deleted
        assert Sticker.objects.filter(id=self.sticker1.id).exists()

        # 3. Elevated curator removes item2 -> 302 redirect
        client.force_login(self.curator_user)
        resp = client.post(f"/packs/{self.pack.slug}/items/{self.item2.id}/remove/")
        assert resp.status_code == 302
        assert not PackItem.objects.filter(id=self.item2.id).exists()
        # Verify underlying Sticker record is NOT deleted
        assert Sticker.objects.filter(id=self.sticker2.id).exists()


@pytest.mark.django_db
class TestStickerPurge:
    @pytest.fixture(autouse=True)
    def setup_data(self):
        self.regular_user = User.objects.create_user(username="did:key:z6Mkregularuser0001")
        self.curator_did = getattr(settings, "JOLLY_BABA_DID", "did:key:z6Mkjollybabacanonicalcuratorrootkey0001")
        self.curator_user = User.objects.create_user(username=self.curator_did)

        self.pack_a = StickerPack.objects.create(
            title="Pack Alpha",
            slug="pack-alpha",
            owner_did="did:key:z6Mkalphadraft0001",
        )
        self.pack_b = StickerPack.objects.create(
            title="Pack Beta",
            slug="pack-beta",
            owner_did="did:key:z6Mkbetadraft0002",
        )

        self.bad_sticker = Sticker.objects.create(
            title="Offensive Asset",
            sha256="badbadbadbadbadbadbadbadbadbadbadbadbadbadbadbadbadbadbadbadbad1",
            blossom_url="https://cdn.iyou.me/bad.svg",
            fallback_svg_data="<svg><text>abusive</text></svg>",
        )

        self.item_a = PackItem.objects.create(pack=self.pack_a, sticker=self.bad_sticker, order=1)
        self.item_b = PackItem.objects.create(pack=self.pack_b, sticker=self.bad_sticker, order=1)

    def test_anonymous_purge_redirects(self):
        """Unauthenticated POST to purge redirects to login."""
        client = Client()
        resp = client.post(f"/stickers/{self.bad_sticker.sha256}/purge/")
        assert resp.status_code == 302
        assert "/oidc/init/" in resp.url or "login" in resp.url

    def test_sticker_purge_restricted_to_curators(self):
        """
        Regular user attempting POST /stickers/<sha256>/purge/ receives HTTP 404.
        Elevated curator deletes the Sticker record and cascades out all matching PackItem records across multiple packs.
        """
        client = Client()

        # 1. Regular non-curator attempt -> 404
        client.force_login(self.regular_user)
        resp = client.post(f"/stickers/{self.bad_sticker.sha256}/purge/")
        assert resp.status_code == 404
        assert Sticker.objects.filter(sha256=self.bad_sticker.sha256).exists()
        assert PackItem.objects.filter(sticker=self.bad_sticker).count() == 2

        # 2. Elevated curator executes purge -> 302 redirect
        client.force_login(self.curator_user)
        resp = client.post(
            f"/stickers/{self.bad_sticker.sha256}/purge/",
            {"next": "/packs/pack-alpha/"},
        )
        assert resp.status_code == 302
        assert resp.url == "/packs/pack-alpha/"

        # Confirms Sticker record is completely purged
        assert not Sticker.objects.filter(sha256=self.bad_sticker.sha256).exists()

        # Confirms cascading out across all packs
        assert PackItem.objects.filter(sticker_id=self.bad_sticker.id).count() == 0
        assert PackItem.objects.filter(pack=self.pack_a).count() == 0
        assert PackItem.objects.filter(pack=self.pack_b).count() == 0
