"""
Tests for SVG sanitization and upload pipeline.
Verifies defense-in-depth against XSS, script injection, and event handler vectors.
"""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from apps.stickers.sanitizer import sanitize_svg


@pytest.mark.django_db
class TestSvgSanitizationAndUpload:
    def test_strip_script_tags(self):
        malicious_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
            <script>alert('pwned');</script>
            <circle cx="50" cy="50" r="40" fill="red"/>
        </svg>"""

        sanitized = sanitize_svg(malicious_svg)
        assert "<script>" not in sanitized
        assert "alert(" not in sanitized
        assert "<circle" in sanitized
        assert 'fill="red"' in sanitized

    def test_strip_event_handlers_and_javascript_hrefs(self):
        malicious_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
            <rect width="100" height="100" onload="alert(1)" onclick="steal()" onmouseover="evil()" fill="blue"/>
            <a href="javascript:alert('xss')">
                <text x="10" y="20">Click me</text>
            </a>
        </svg>"""

        sanitized = sanitize_svg(malicious_svg)
        assert "onload" not in sanitized
        assert "onclick" not in sanitized
        assert "onmouseover" not in sanitized
        assert "javascript:" not in sanitized
        assert "<rect" in sanitized
        assert 'fill="blue"' in sanitized

    def test_preserve_valid_cc0_svg_constructs(self):
        valid_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
            <defs>
                <linearGradient id="g1">
                    <stop offset="0%" stop-color="#3B82F6"/>
                    <stop offset="100%" stop-color="#1D4ED8"/>
                </linearGradient>
            </defs>
            <path d="M10 10 H90 V90 H10 Z" fill="url(#g1)"/>
        </svg>"""

        sanitized = sanitize_svg(valid_svg)
        assert "<linearGradient" in sanitized
        assert "<path" in sanitized
        assert 'fill="url(#g1)"' in sanitized

    def test_multipart_svg_upload_endpoint(self):
        client = Client()
        dirty_svg = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
            <script>window.location='https://attacker.com'</script>
            <circle cx="64" cy="64" r="50" onload="pwn()" fill="#10B981"/>
        </svg>"""

        uploaded_file = SimpleUploadedFile(
            name="test_sticker.svg",
            content=dirty_svg,
            content_type="image/svg+xml",
        )

        resp = client.post(
            "/api/v1/stickers/upload/",
            {
                "file": uploaded_file,
                "title": "Clean Emerald",
                "creator_did": "did:key:z6Mkcurator0001",
            },
        )

        assert resp.status_code in (200, 201)
        data = resp.json()

        assert "id" in data
        assert "sha256" in data
        assert "blossom_url" in data
        assert data["mime_type"] == "image/svg+xml"

        # Assert sanitized in persisted fallback
        fallback = data["fallback_svg_data"]
        assert "<script>" not in fallback
        assert "onload" not in fallback
        assert "<circle" in fallback

    def test_multipart_raster_upload_endpoint(self):
        client = Client()
        img_buffer = io.BytesIO()
        img = Image.new("RGBA", (140, 140), color=(59, 130, 246, 255))
        img.save(img_buffer, format="PNG")
        png_bytes = img_buffer.getvalue()

        uploaded_file = SimpleUploadedFile(
            name="pixel_art.png",
            content=png_bytes,
            content_type="image/png",
        )

        resp = client.post(
            "/api/v1/stickers/upload/",
            {
                "file": uploaded_file,
                "title": "Pixel Square",
                "creator_did": "did:key:z6Mkcurator0001",
            },
        )

        assert resp.status_code in (200, 201)
        data = resp.json()
        assert data["width"] == 140
        assert data["height"] == 140
        assert "png" in data["mime_type"].lower()
