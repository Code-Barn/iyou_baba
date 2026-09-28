#!/usr/bin/env python
"""Generate the canonical iyou_baba PWA icon set into static/img/.

Renders the brand squircle (blue #2563EB baseline, #3B82F6 inner highlight,
white geometric star glyph) at every size required by
docs/ecosystem_shared/STANDARD_UI_SPECIFICATION.md section 9.1.

Usage:
    uv run python scripts/generate_pwa_assets.py
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_IMG = BASE_DIR / "static" / "img"

BRAND_BLUE = "#2563EB"
BRAND_BLUE_LIGHT = "#3B82F6"
BRAND_GLYPH = "#FFFFFF"

SUPERSAMPLE = 4

ASSETS = (
    (64, "logo_square_sm.png"),
    (192, "icon-192.png"),
    (512, "icon-512.png"),
    (512, "logo_square.png"),
)


def _star_points(size: int, center: float) -> list[tuple[float, float]]:
    r_outer = size * 0.28
    r_inner = size * 0.12
    points = []
    for i in range(10):
        r = r_outer if i % 2 == 0 else r_inner
        angle = i * math.pi / 5 - math.pi / 2
        points.append((center + r * math.cos(angle), center + r * math.sin(angle)))
    return points


def create_brand_icon(size: int, output_path: Path) -> None:
    s = size * SUPERSAMPLE
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    corner_radius = int(s * 0.22)
    draw.rounded_rectangle(
        [(0, 0), (s - 1, s - 1)],
        radius=corner_radius,
        fill=BRAND_BLUE,
    )
    draw.rounded_rectangle(
        [(0, 0), (s - 1, s - 1)],
        radius=corner_radius,
        outline=BRAND_BLUE_LIGHT,
        width=max(1, int(s * 0.02)),
    )
    draw.polygon(_star_points(s, s / 2), fill=BRAND_GLYPH)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.resize((size, size), Image.LANCZOS).save(output_path, "PNG")
    print(f"Generated: {output_path.relative_to(BASE_DIR)} ({size}x{size})")


def main() -> None:
    for size, filename in ASSETS:
        create_brand_icon(size, STATIC_IMG / filename)


if __name__ == "__main__":
    main()
