"""
Management command: ingest_curated_pack
Ingests directories of open-source SVGs, animated GIFs, or PNGs into curated thematic packs.
"""

from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import models
from PIL import Image

from apps.stickers.models import PackItem, Sticker, StickerPack
from apps.stickers.sanitizer import sanitize_svg


class Command(BaseCommand):
    help = "Ingest directories of open-source SVGs, animated GIFs, or PNGs into curated thematic packs."

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--path",
            type=str,
            required=True,
            help="Directory path containing .svg, .gif, or .png asset files.",
        )
        parser.add_argument(
            "--slug",
            type=str,
            required=True,
            help="Unique slug identifier for the sticker pack.",
        )
        parser.add_argument(
            "--title",
            type=str,
            default="",
            help="Human-readable title of the sticker pack.",
        )
        parser.add_argument(
            "--description",
            type=str,
            default="",
            help="Description of the sticker pack collection.",
        )
        parser.add_argument(
            "--category-tag",
            dest="category_tag",
            type=str,
            default="General",
            help="Default category tag assigned to pack items.",
        )
        parser.add_argument(
            "--public",
            action=argparse.BooleanOptionalAction,
            default=True,
            help="Whether to publish the pack immediately to the public catalog (default: True).",
        )
        parser.add_argument(
            "--canonical",
            action=argparse.BooleanOptionalAction,
            default=False,
            help="Whether to set this pack as the default ecosystem spotlight (default: False).",
        )

    def handle(self, *args, **options) -> None:
        asset_dir = Path(options["path"]).resolve()
        if not asset_dir.exists() or not asset_dir.is_dir():
            raise CommandError(f"Directory not found or not a directory: {asset_dir}")

        slug = options["slug"].strip()
        if not slug:
            raise CommandError("A valid --slug must be provided.")

        raw_title = options.get("title", "")
        title = raw_title.strip() if raw_title else slug.replace("-", " ").replace("_", " ").title()
        description = options.get("description", "").strip()
        category_tag = options.get("category_tag", "General").strip() or "General"
        is_public = options.get("public")
        if is_public is None:
            is_public = True
        is_canonical = bool(options.get("canonical", False))

        jolly_did = getattr(settings, "JOLLY_BABA_DID", "did:key:z6Mkjollybabacanonicalcuratorrootkey0001")
        raw_curators = getattr(settings, "CURATOR_DIDS", [])
        curators = [d.strip() for d in raw_curators.split(",")] if isinstance(raw_curators, str) else list(raw_curators)
        owner_did = jolly_did or (curators[0] if curators else "did:key:z6Mkjollybabacanonicalcuratorrootkey0001")

        pack, created = StickerPack.objects.get_or_create(
            slug=slug,
            defaults={
                "title": title,
                "description": description,
                "owner_did": owner_did,
                "is_public": is_public,
                "is_canonical_default": is_canonical,
            },
        )
        if not created:
            if options.get("title"):
                pack.title = title
            if options.get("description"):
                pack.description = description
            if is_canonical:
                pack.is_canonical_default = True
            pack.save()

        valid_extensions = {".svg", ".gif", ".png", ".webp", ".jpg", ".jpeg"}
        asset_files = sorted(
            [f for f in asset_dir.iterdir() if f.is_file() and f.suffix.lower() in valid_extensions],
            key=lambda p: p.name,
        )

        if not asset_files:
            self.stdout.write(self.style.WARNING(f"No matching sticker assets found in {asset_dir}"))
            return

        cdn_base = getattr(settings, "BLOSSOM_CDN_URL", "https://cdn.iyou.me").rstrip("/")
        ingested_count = 0
        current_max_order = pack.items.aggregate(models.Max("order"))["order__max"] or 0

        for file_path in asset_files:
            try:
                raw_bytes = file_path.read_bytes()
                if not raw_bytes:
                    self.stdout.write(self.style.WARNING(f"Skipping empty file: {file_path.name}"))
                    continue

                ext = file_path.suffix.lower()
                is_svg = (ext == ".svg")

                width = 128
                height = 128
                is_animated = False
                frame_count = 1
                fps = 0.0
                fallback_svg_data = ""

                if is_svg:
                    mime_type = "image/svg+xml"
                    try:
                        sanitized_svg = sanitize_svg(raw_bytes)
                    except (ValidationError, Exception) as exc:
                        self.stdout.write(
                            self.style.WARNING(f"Skipping invalid SVG {file_path.name}: {exc}")
                        )
                        continue

                    fallback_svg_data = sanitized_svg
                    cleaned_bytes = sanitized_svg.encode("utf-8")
                    sha256_hash = hashlib.sha256(cleaned_bytes).hexdigest()
                    asset_ext = "svg"
                else:
                    try:
                        with Image.open(io.BytesIO(raw_bytes)) as img:
                            width, height = img.size
                            mime_type = Image.MIME.get(img.format, f"image/{ext.lstrip('.')}")
                            is_animated = bool(getattr(img, "is_animated", False) and getattr(img, "n_frames", 1) > 1)
                            frame_count = getattr(img, "n_frames", 1)
                            duration = img.info.get("duration", 100)
                            fps = round(1000.0 / duration, 2) if duration > 0 and is_animated else 0.0
                    except Exception as exc:
                        self.stdout.write(
                            self.style.WARNING(f"Skipping corrupt image {file_path.name}: {exc}")
                        )
                        continue

                    sha256_hash = hashlib.sha256(raw_bytes).hexdigest()
                    asset_ext = (
                        "png"
                        if "png" in mime_type
                        else ("gif" if "gif" in mime_type else ("webp" if "webp" in mime_type else ext.lstrip(".")))
                    )

                blossom_url = f"{cdn_base}/{sha256_hash}.{asset_ext}"
                sticker_title = file_path.stem.replace("_", " ").replace("-", " ").title()

                sticker, _ = Sticker.objects.get_or_create(
                    sha256=sha256_hash,
                    defaults={
                        "title": sticker_title,
                        "creator_did": owner_did,
                        "blossom_url": blossom_url,
                        "fallback_svg_data": fallback_svg_data,
                        "mime_type": mime_type,
                        "width": width,
                        "height": height,
                        "is_animated": is_animated,
                        "frame_count": frame_count,
                        "fps": fps,
                    },
                )

                current_max_order += 1
                PackItem.objects.get_or_create(
                    pack=pack,
                    sticker=sticker,
                    defaults={
                        "order": current_max_order,
                        "category_tag": category_tag,
                    },
                )
                ingested_count += 1
                self.stdout.write(f"  Ingested: {sticker.title} ({sha256_hash[:8]})")

            except Exception as exc:
                self.stdout.write(self.style.ERROR(f"Error processing {file_path.name}: {exc}"))

        self.stdout.write(
            self.style.SUCCESS(f"Successfully ingested {ingested_count} stickers into pack '{slug}'")
        )
