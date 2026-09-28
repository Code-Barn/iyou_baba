"""
Tests for SVG Sanitization Gateway and Curator-Gated Catalog Publishing.
Verifies XML vector sanitization (<script>, event handlers, oversized payloads),
and trust-gated catalog publishing (non-curators held in draft / direct permalink, curators publish to global index).
"""

from __future__ import annotations

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client

from apps.stickers.models import StickerPack
from apps.stickers.sanitizer import sanitize_svg


class TestSvgSanitizer:
    def test_sanitize_strips_script_tags(self):
        """SVGs containing <script>alert(1)</script> have script tags and code removed."""
        svg_content = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
            <script>alert(1)</script>
            <circle cx="50" cy="50" r="40" fill="blue"/>
        </svg>"""
        cleaned = sanitize_svg(svg_content)
        assert "<script" not in cleaned
        assert "alert(1)" not in cleaned
        assert "<circle" in cleaned
        assert 'fill="blue"' in cleaned

    def test_sanitize_strips_event_handlers(self):
        """Elements with onload="..." or onclick="..." have event attributes purged."""
        svg_content = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
            <rect width="100" height="100" onload="alert('hack')" onclick="doEvil()" onmouseover="pwn()" fill="red"/>
        </svg>"""
        cleaned = sanitize_svg(svg_content)
        assert "onload" not in cleaned
        assert "onclick" not in cleaned
        assert "onmouseover" not in cleaned
        assert "alert(" not in cleaned
        assert "<rect" in cleaned
        assert 'fill="red"' in cleaned

    def test_sanitize_rejects_oversized_svg(self):
        """Files > 512KB raise ValidationError."""
        # 512 KB = 524,288 bytes. Generate ~550KB SVG payload
        large_body = "<circle cx='1' cy='1' r='1'/>" * 20000
        large_svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>{large_body}</svg>".encode()
        assert len(large_svg) > 512 * 1024

        with pytest.raises(ValidationError) as exc_info:
            sanitize_svg(large_svg)
        assert "512KB" in str(exc_info.value)


@pytest.mark.django_db
class TestCuratorGatedCatalogPublishing:
    @pytest.fixture(autouse=True)
    def setup_seed_suite(self):
        call_command("seed_stickers")

    def test_regular_user_cannot_publish_globally(self):
        """
        Authenticated non-curator toggling visibility is restricted to unlisted direct link
        and does not appear on / index.
        """
        client = Client()
        regular_did = "did:key:z6Mkregularcreator0001"
        user = User.objects.create_user(username=regular_did)
        client.force_login(user)

        pack = StickerPack.objects.create(
            title="Sovereign Direct Pack",
            slug="sovereign-direct-pack",
            owner_did=regular_did,
            is_public=False,
        )

        # Non-curator attempts to toggle visibility to public
        resp = client.post(f"/packs/{pack.slug}/visibility/")
        assert resp.status_code == 302
        pack.refresh_from_db()

        # Must remain is_public = False
        assert pack.is_public is False

        # Flashes warning regarding curator verification
        messages = list(resp.wsgi_request._messages)
        assert any("curator verification" in str(m) for m in messages)

        # Must NOT appear on public catalog index (/)
        index_resp = client.get("/")
        assert index_resp.status_code == 200
        catalog_slugs = [p.slug for p in index_resp.context["packs"]]
        assert pack.slug not in catalog_slugs

        # Must remain accessible via direct unlisted permalink (/pack/<slug>/)
        detail_resp = client.get(f"/pack/{pack.slug}/")
        assert detail_resp.status_code == 200
        assert detail_resp.context["pack"].slug == pack.slug

    def test_curator_can_publish_globally(self):
        """Curator DID toggle sets is_public = True and lists pack in the global catalog."""
        client = Client()
        curator_did = "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"
        curator = User.objects.create_user(username=curator_did)
        client.force_login(curator)

        pack = StickerPack.objects.create(
            title="Curator Verified Pack",
            slug="curator-verified-pack",
            owner_did=curator_did,
            is_public=False,
        )

        # Curator toggles visibility
        resp = client.post(f"/packs/{pack.slug}/visibility/")
        assert resp.status_code == 302
        pack.refresh_from_db()

        # Must become is_public = True
        assert pack.is_public is True

        # Must appear in the global public catalog index (/)
        index_resp = client.get("/")
        assert index_resp.status_code == 200
        catalog_slugs = [p.slug for p in index_resp.context["packs"]]
        assert pack.slug in catalog_slugs
