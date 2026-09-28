"""
Tests for /api/v1/ endpoints consumed by iyou_draw and mesh satellites.
Verifies canonical pack discovery, CORS, Private Network Access (PNA), and drawer feeds.
"""

import io
import json

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client
from PIL import Image, ImageDraw

from apps.stickers.models import PackItem, Sticker, StickerPack


@pytest.mark.django_db
class TestApiIntegrationContract:
    @pytest.fixture(autouse=True)
    def setup_seed_suite(self):
        # Run seed command to populate canonical pack
        call_command("seed_stickers")

    def test_canonical_pack_endpoint_and_pna_headers(self):
        """
        Verify GET /api/v1/packs/canonical/ returns expected JSON structure,
        HTTP 200, and CORS/PNA headers (Access-Control-Allow-Origin: *, Access-Control-Allow-Private-Network: true).
        """
        client = Client()
        response = client.get("/api/v1/packs/canonical/")

        assert response.status_code == 200

        # Verify CORS & Private Network Access (PNA) headers (Architectural Invariant #6)
        assert response.headers.get("Access-Control-Allow-Origin") == "*"
        assert response.headers.get("Access-Control-Allow-Private-Network") == "true"
        assert "GET" in response.headers.get("Access-Control-Allow-Methods", "")

        data = response.json()
        assert data["version"] == "1.0"
        assert data["slug"] == "jolly-essentials"
        assert data["title"] == "Jolly Baba Essentials"
        assert data["is_canonical_default"] is True
        assert len(data["stickers"]) >= 12
        assert "Reactions" in data["categories"]

        # Validate sticker schema contract with iyou_draw
        sample_sticker = data["stickers"][0]
        assert "id" in sample_sticker
        assert "name" in sample_sticker
        assert "title" in sample_sticker
        assert "category" in sample_sticker
        assert "sha256" in sample_sticker
        assert "blossom_url" in sample_sticker
        assert "src" in sample_sticker
        assert "fallback_svg_data" in sample_sticker
        assert sample_sticker["fallback_svg_data"].startswith("<svg")

    def test_options_preflight_pna(self):
        """
        Verify OPTIONS preflight request against /api/v1/ returns 204 with PNA allowed.
        """
        client = Client()
        response = client.options("/api/v1/packs/canonical/")

        assert response.status_code == 204
        assert response.headers.get("Access-Control-Allow-Origin") == "*"
        assert response.headers.get("Access-Control-Allow-Private-Network") == "true"
        assert "OPTIONS" in response.headers.get("Access-Control-Allow-Methods", "")

    def test_list_and_detail_packs_api(self):
        client = Client()
        # List packs
        resp_list = client.get("/api/v1/packs/")
        assert resp_list.status_code == 200
        packs_data = resp_list.json()["packs"]
        assert len(packs_data) >= 1
        assert packs_data[0]["slug"] == "jolly-essentials"

        # Detail pack
        resp_detail = client.get("/api/v1/packs/jolly-essentials/")
        assert resp_detail.status_code == 200
        assert resp_detail.json()["slug"] == "jolly-essentials"

    def test_user_drawer_and_toggle_api(self):
        client = Client()
        user_did = "did:key:z6Mktestuser0001"
        user = User.objects.create_user(username=user_did)
        client.force_login(user)

        # Initially, if no subscriptions, returns canonical default pack
        resp_drawer = client.get(f"/api/v1/users/{user_did}/drawer/")
        assert resp_drawer.status_code == 200
        drawer_data = resp_drawer.json()
        assert drawer_data["user_did"] == user_did
        assert len(drawer_data["packs"]) >= 1

        # Toggle subscription off
        resp_toggle = client.post(
            f"/api/v1/users/{user_did}/drawer/toggle/",
            data=json.dumps({"pack_slug": "jolly-essentials"}),
            content_type="application/json",
        )
        assert resp_toggle.status_code == 200
        assert resp_toggle.json()["pack_slug"] == "jolly-essentials"

    def test_curate_default_pack_api(self):
        client = Client()
        # Create a new non-canonical pack
        new_pack = StickerPack.objects.create(
            slug="party-pack",
            title="Party Pack",
            owner_did="did:key:z6Mkcurator001",
            is_canonical_default=False,
        )

        # Unauthorized attempt without curator DID header
        resp_unauth = client.post(f"/api/v1/packs/{new_pack.slug}/curate_default/")
        assert resp_unauth.status_code == 403

        # Authorized attempt with Jolly Baba DID header
        resp_auth = client.post(
            f"/api/v1/packs/{new_pack.slug}/curate_default/",
            headers={"X-Sovereign-DID": "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"},
        )
        assert resp_auth.status_code == 200
        assert resp_auth.json()["success"] is True

        new_pack.refresh_from_db()
        assert new_pack.is_canonical_default is True

    def test_animated_gif_upload_detection(self):
        """
        Verify multi-frame GIF upload inspection: calculates is_animated=True,
        frame_count > 1, and fps > 0.
        """
        client = Client()

        # Build a 4-frame GIF in memory
        frames = []
        for r in [10, 20, 30, 40]:
            f = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
            d = ImageDraw.Draw(f)
            d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], outline=(59, 130, 246, 255), width=3)
            frames.append(f)

        buf = io.BytesIO()
        frames[0].save(
            buf,
            format="GIF",
            save_all=True,
            append_images=frames[1:],
            duration=100,  # 10 FPS (10 centiseconds)
            loop=0,
            disposal=2,
        )
        gif_bytes = buf.getvalue()

        uploaded = SimpleUploadedFile(
            name="pulsing_ring.gif",
            content=gif_bytes,
            content_type="image/gif",
        )

        resp = client.post(
            "/api/v1/stickers/upload/",
            {
                "file": uploaded,
                "title": "Pulsing Ring",
                "creator_did": "did:key:z6Mkcreator001",
            },
        )
        assert resp.status_code in (200, 201)
        data = resp.json()

        assert data["is_animated"] is True
        assert data["frame_count"] == 4
        assert data["fps"] == 10.0
        assert data["width"] == 128
        assert data["height"] == 128
        assert "gif" in data["mime_type"].lower()

    def test_static_png_upload_detection(self):
        """
        Verify static PNG upload inspection: is_animated=False and frame_count=1.
        """
        client = Client()

        img = Image.new("RGBA", (128, 128), (59, 130, 246, 255))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        png_bytes = buf.getvalue()

        uploaded = SimpleUploadedFile(
            name="static_logo.png",
            content=png_bytes,
            content_type="image/png",
        )

        resp = client.post(
            "/api/v1/stickers/upload/",
            {
                "file": uploaded,
                "title": "Static Logo",
                "creator_did": "did:key:z6Mkcreator001",
            },
        )
        assert resp.status_code in (200, 201)
        data = resp.json()

        assert data["is_animated"] is False
        assert data["frame_count"] == 1
        assert data["fps"] == 0.0

    def test_canonical_feed_animated_metadata(self):
        """
        Verify GET /api/v1/packs/canonical/ includes is_animated, frame_count,
        and fps on all sticker items, and that seeded animated GIFs are marked correctly.
        """
        client = Client()
        response = client.get("/api/v1/packs/canonical/")
        assert response.status_code == 200

        data = response.json()
        stickers = data["stickers"]
        assert len(stickers) >= 14

        animated_items = []
        for s in stickers:
            assert "is_animated" in s
            assert "frame_count" in s
            assert "fps" in s
            assert isinstance(s["is_animated"], bool)
            assert isinstance(s["frame_count"], int)
            assert isinstance(s["fps"], (int, float))
            if s["is_animated"]:
                animated_items.append(s)

        # Assert at least the two seeded animated stickers exist in canonical pack
        assert len(animated_items) >= 2
        titles = [a["title"] for a in animated_items]
        assert "Jolly Sparkle Radar" in titles
        assert "Baba Blinking Beacon" in titles

    def test_search_stickers_query(self):
        client = Client()
        # Query for 'sparkle'
        resp = client.get("/api/v1/stickers/search/?q=sparkle")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] >= 1
        titles = [r["title"] for r in data["results"]]
        assert any("Sparkle" in t for t in titles)

        # Query for non-existent string
        resp_empty = client.get("/api/v1/stickers/search/?q=xyznonexistentterm999")
        assert resp_empty.status_code == 200
        assert resp_empty.json()["count"] == 0

    def test_search_stickers_animated_filter(self):
        client = Client()
        # Filter animated=true
        resp_anim = client.get("/api/v1/stickers/search/?animated=true")
        assert resp_anim.status_code == 200
        data_anim = resp_anim.json()
        assert data_anim["count"] >= 2
        for r in data_anim["results"]:
            assert r["is_animated"] is True

        # Filter animated=false
        resp_static = client.get("/api/v1/stickers/search/?animated=false")
        assert resp_static.status_code == 200
        data_static = resp_static.json()
        assert data_static["count"] >= 12
        for r in data_static["results"]:
            assert r["is_animated"] is False

    def test_search_stickers_category_filter(self):
        client = Client()
        resp_cat = client.get("/api/v1/stickers/search/?category=Reactions")
        assert resp_cat.status_code == 200
        data = resp_cat.json()
        assert data["count"] >= 1

    def test_pack_reorder_permissions_and_execution(self):
        client = Client()
        pack = StickerPack.objects.get(slug="jolly-essentials")
        items = list(pack.items.order_by("order"))
        assert len(items) >= 2

        first_sticker_id = str(items[0].sticker.id)
        second_sticker_id = str(items[1].sticker.id)

        reorder_payload = json.dumps({
            "order": [
                {"sticker_id": first_sticker_id, "order": 99},
                {"sticker_id": second_sticker_id, "order": 100},
            ]
        })

        # 1. Anonymous attempt -> 401
        resp_anon = client.post(
            f"/api/v1/packs/{pack.slug}/reorder/",
            data=reorder_payload,
            content_type="application/json",
        )
        assert resp_anon.status_code == 401

        # 2. Unauthorized user attempt -> 403
        resp_unauth = client.post(
            f"/api/v1/packs/{pack.slug}/reorder/",
            data=reorder_payload,
            content_type="application/json",
            headers={"X-Sovereign-DID": "did:key:z6Mkunauthorizeduser000000000"},
        )
        assert resp_unauth.status_code == 403

        # 3. Authorized curator via X-Sovereign-DID -> 200
        resp_auth = client.post(
            f"/api/v1/packs/{pack.slug}/reorder/",
            data=reorder_payload,
            content_type="application/json",
            headers={"X-Sovereign-DID": "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"},
        )
        assert resp_auth.status_code == 200
        assert resp_auth.json()["success"] is True
        assert resp_auth.json()["updated_count"] == 2

        # Verify DB changes
        item1 = PackItem.objects.get(pack=pack, sticker_id=first_sticker_id)
        item2 = PackItem.objects.get(pack=pack, sticker_id=second_sticker_id)
        assert item1.order == 99
        assert item2.order == 100

    def test_pack_remove_sticker_permissions_and_execution(self):
        client = Client()
        pack = StickerPack.objects.get(slug="jolly-essentials")
        initial_count = pack.items.count()
        target_item = pack.items.first()
        target_sticker_id = str(target_item.sticker.id)

        # 1. Anonymous attempt -> 401
        resp_anon = client.post(
            f"/api/v1/packs/{pack.slug}/remove-sticker/",
            data=json.dumps({"sticker_id": target_sticker_id}),
            content_type="application/json",
        )
        assert resp_anon.status_code == 401

        # 2. Unauthorized user -> 403
        resp_unauth = client.post(
            f"/api/v1/packs/{pack.slug}/remove-sticker/",
            data=json.dumps({"sticker_id": target_sticker_id}),
            content_type="application/json",
            headers={"X-Sovereign-DID": "did:key:z6Mkunauthorizeduser000000000"},
        )
        assert resp_unauth.status_code == 403

        # 3. Authorized curator -> 200
        resp_auth = client.post(
            f"/api/v1/packs/{pack.slug}/remove-sticker/",
            data=json.dumps({"sticker_id": target_sticker_id}),
            content_type="application/json",
            headers={"X-Sovereign-DID": "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"},
        )
        assert resp_auth.status_code == 200
        assert resp_auth.json()["success"] is True
        assert resp_auth.json()["removed_count"] == 1

        assert pack.items.count() == initial_count - 1
        # Sticker still exists in vault (content addressable sovereign asset)
        assert Sticker.objects.filter(id=target_sticker_id).exists()

    def test_set_canonical_pack_endpoint(self):
        client = Client()
        new_pack = StickerPack.objects.create(
            slug="cyber-glow-pack",
            title="Cyber Glow Pack",
            owner_did="did:key:z6Mkcreator001",
            is_canonical_default=False,
        )

        resp = client.post(
            f"/api/v1/packs/{new_pack.slug}/set-canonical/",
            headers={"X-Sovereign-DID": "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"},
        )
        assert resp.status_code == 200
        assert resp.json()["success"] is True
        new_pack.refresh_from_db()
        assert new_pack.is_canonical_default is True

    def test_pack_edit_page_permissions(self):
        client = Client()
        # Anonymous -> 403
        resp_anon = client.get("/packs/jolly-essentials/edit/")
        assert resp_anon.status_code == 403

        # Authenticated Jolly Baba Curator -> 200
        curator_user = User.objects.create_user(
            username="did:key:z6Mkjollybabacanonicalcuratorrootkey0001",
            is_staff=True,
            is_superuser=True,
        )
        client.force_login(curator_user)
        resp_curator = client.get("/packs/jolly-essentials/edit/")
        assert resp_curator.status_code == 200
        assert "Pack Foundry & Sequencer" in resp_curator.content.decode("utf-8")

    def test_plugin_demo_page(self):
        client = Client()
        resp = client.get("/plugin-demo/")
        assert resp.status_code == 200
        content = resp.content.decode("utf-8")
        assert "BabaStickerDrawer" in content
        assert "baba_plugin.js" in content

