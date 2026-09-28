"""
Management command: seed_curated_volumes
Bootstraps iyou_baba with pristine, CC0 vector preset volumes (doodles, pixel arcade, reactions).
"""

from __future__ import annotations

import hashlib

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.stickers.fixtures.starter_volumes import STARTER_VOLUMES
from apps.stickers.models import PackItem, Sticker, StickerPack
from apps.stickers.sanitizer import sanitize_svg


class Command(BaseCommand):
    help = "Seed official curated starter sticker volumes (Doodles, Pixel Creatures, Expressive Reactions)."

    def handle(self, *args, **options) -> None:
        curator_did = getattr(
            settings,
            "JOLLY_BABA_DID",
            "did:key:z6Mkjollybabacurator2026",
        ) or "did:key:z6Mkjollybabacurator2026"

        cdn_base = getattr(settings, "BLOSSOM_CDN_URL", "https://cdn.iyou.me").rstrip("/")
        total_stickers = 0

        for volume in STARTER_VOLUMES:
            pack, created = StickerPack.objects.get_or_create(
                slug=volume["slug"],
                defaults={
                    "title": volume["title"],
                    "description": volume["description"],
                    "owner_did": curator_did,
                    "is_public": True,
                    "is_canonical_default": False,
                },
            )
            if not created:
                pack.title = volume["title"]
                pack.description = volume["description"]
                pack.owner_did = curator_did
                pack.is_public = True
                pack.is_canonical_default = False
                pack.save(
                    update_fields=[
                        "title",
                        "description",
                        "owner_did",
                        "is_public",
                        "is_canonical_default",
                        "updated_at",
                    ]
                )

            for idx, item in enumerate(volume["stickers"]):
                clean_svg = sanitize_svg(item["svg"])
                sha = hashlib.sha256(clean_svg.encode("utf-8")).hexdigest()
                sticker_title = item.get("title") or item["name"].replace("-", " ").title()
                blossom_url = f"{cdn_base}/{sha}.svg"

                sticker, _ = Sticker.objects.get_or_create(
                    sha256=sha,
                    defaults={
                        "title": sticker_title,
                        "creator_did": curator_did,
                        "mime_type": "image/svg+xml",
                        "fallback_svg_data": clean_svg,
                        "blossom_url": blossom_url,
                        "width": 512,
                        "height": 512,
                        "is_animated": False,
                        "frame_count": 1,
                        "fps": 0.0,
                    },
                )
                if not sticker.fallback_svg_data or not sticker.blossom_url:
                    sticker.fallback_svg_data = clean_svg
                    sticker.blossom_url = blossom_url
                    sticker.save(update_fields=["fallback_svg_data", "blossom_url", "updated_at"])

                pack_item, _ = PackItem.objects.get_or_create(
                    pack=pack,
                    sticker=sticker,
                    defaults={
                        "order": idx + 1,
                        "category_tag": volume["category_tag"],
                    },
                )
                if pack_item.category_tag != volume["category_tag"] or pack_item.order != idx + 1:
                    pack_item.category_tag = volume["category_tag"]
                    pack_item.order = idx + 1
                    pack_item.save(update_fields=["category_tag", "order"])

                total_stickers += 1

            self.stdout.write(f"  • Pack '{pack.slug}': {len(volume['stickers'])} stickers seeded.")

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {len(STARTER_VOLUMES)} official volumes ({total_stickers} total stickers)."
            )
        )
