"""
Management command: ingest_draw_stickers
Ingests legacy stickers from iyou_draw into iyou_baba.
"""

import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.stickers.models import PackItem, Sticker, StickerPack


class Command(BaseCommand):
    help = "Ingest legacy stickers from iyou_draw into iyou_baba"

    def handle(self, *args, **options):
        draw_baba_path = Path(settings.BASE_DIR).parent / "iyou_draw" / "static" / "stickers" / "baba"
        manifest_file = draw_baba_path / "manifest.json"

        if not manifest_file.exists():
            self.stderr.write(f"Cannot find manifest at {manifest_file}")
            return

        with open(manifest_file, "r") as f:
            data = json.load(f)

        canonical_pack, _ = StickerPack.objects.get_or_create(
            slug="jolly-essentials",
            defaults={"title": "Jolly Baba Essentials", "is_canonical_default": True},
        )

        for item in data.get("stickers", []):
            # Clean up leading static slashes to resolve relative file path
            rel_src = item["src"].replace("/static/stickers/baba/", "")
            file_path = draw_baba_path / rel_src

            if not file_path.exists():
                self.stdout.write(f"Skipping missing asset: {file_path}")
                continue

            content = file_path.read_bytes()
            sha256 = hashlib.sha256(content).hexdigest()
            svg_text = content.decode("utf-8")

            sticker, _created = Sticker.objects.get_or_create(
                sha256=sha256,
                defaults={
                    "title": item.get("name", "Legacy Sticker"),
                    "creator_did": "did:key:z6Mkjollybabacanonicalcuratorrootkey0001",
                    "blossom_url": f"{settings.BLOSSOM_CDN_URL}/{sha256}.svg",
                    "fallback_svg_data": svg_text,
                    "mime_type": "image/svg+xml",
                    "width": item.get("width", 128),
                    "height": item.get("height", 128),
                },
            )

            PackItem.objects.get_or_create(
                pack=canonical_pack,
                sticker=sticker,
                defaults={"order": 50, "category_tag": item.get("category", "legacy")},
            )

            self.stdout.write(f"Ingested: {sticker.title} ({sha256[:8]})")
