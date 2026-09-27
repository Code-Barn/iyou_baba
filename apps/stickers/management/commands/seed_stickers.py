"""
Management command: seed_stickers
Builds an offline-first CC0 Creative Commons seed suite of foundational SVGs
for Reactions, Doodle Badges, and Mascot Accents.
Creates the canonical default pack 'Jolly Baba Essentials' and links all stickers.
"""

import base64
import hashlib
import io
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw

from apps.stickers.models import PackItem, Sticker, StickerPack


def generate_sparkle_radar_gif() -> tuple[bytes, int, float]:
    """
    Generate a 128x128 4-frame GIF with a pulsing blue/gold circle radiating outward.
    """
    frames = []
    radii = [14, 28, 42, 56]
    for r in radii:
        img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Pulsing outer ring
        d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], outline=(59, 130, 246, 255), width=4)
        # Secondary echo ring
        if r > 20:
            d.ellipse([64 - (r - 14), 64 - (r - 14), 64 + (r - 14), 64 + (r - 14)], outline=(96, 165, 250, 180), width=2)
        # Golden core
        d.ellipse([56, 56, 72, 72], fill=(245, 158, 11, 255), outline=(254, 240, 138, 255), width=2)
        # Radiating cross points
        sp = r // 2
        d.line([64, 64 - sp - 6, 64, 64 + sp + 6], fill=(59, 130, 246, 220), width=2)
        d.line([64 - sp - 6, 64, 64 + sp + 6, 64], fill=(59, 130, 246, 220), width=2)
        frames.append(img)

    buf = io.BytesIO()
    frames[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=150,
        loop=0,
        disposal=2,
    )
    return buf.getvalue(), 4, 6.67


def generate_blinking_beacon_gif() -> tuple[bytes, int, float]:
    """
    Generate a 128x128 2-frame GIF of the Jolly Baba spectacles winking.
    """
    frames = []
    # Frame 1: Open spectacles with glowing pupils
    f1 = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(f1)
    d1.ellipse([16, 44, 56, 84], outline=(37, 99, 235, 255), width=5, fill=(96, 165, 250, 80))
    d1.ellipse([72, 44, 112, 84], outline=(37, 99, 235, 255), width=5, fill=(96, 165, 250, 80))
    d1.line([56, 64, 72, 64], fill=(37, 99, 235, 255), width=5)
    d1.ellipse([32, 60, 40, 68], fill=(30, 41, 59, 255))
    d1.ellipse([88, 60, 96, 68], fill=(30, 41, 59, 255))
    frames.append(f1)

    # Frame 2: Right eye winking with sparkle
    f2 = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(f2)
    d2.ellipse([16, 44, 56, 84], outline=(37, 99, 235, 255), width=5, fill=(96, 165, 250, 80))
    d2.ellipse([72, 44, 112, 84], outline=(37, 99, 235, 255), width=5, fill=(96, 165, 250, 80))
    d2.line([56, 64, 72, 64], fill=(37, 99, 235, 255), width=5)
    d2.ellipse([32, 60, 40, 68], fill=(30, 41, 59, 255))
    # Wink curve
    d2.arc([76, 56, 108, 76], start=0, end=180, fill=(37, 99, 235, 255), width=4)
    # Sparkle star
    d2.polygon([(114, 48), (116, 54), (122, 56), (116, 58), (114, 64), (112, 58), (106, 56), (112, 54)], fill=(245, 158, 11, 255))
    frames.append(f2)

    buf = io.BytesIO()
    frames[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=250,
        loop=0,
        disposal=2,
    )
    return buf.getvalue(), 2, 4.0

FOUNDATIONAL_STICKERS = [
    # 1. Reactions
    {
        "title": "Heart Sparkle",
        "category": "Reactions",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="heartGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FF3366"/>
      <stop offset="100%" stop-color="#BA0041"/>
    </linearGradient>
  </defs>
  <path d="M64 108 C20 76 10 52 10 32 C10 16 22 6 38 6 C49 6 58 12 64 22 C70 12 79 6 90 6 C106 6 118 16 118 32 C118 52 108 76 64 108 Z" fill="url(#heartGrad)" stroke="#FFF" stroke-width="4"/>
  <polygon points="102,18 106,28 116,32 106,36 102,46 98,36 88,32 98,28" fill="#FFD700" stroke="#FFF" stroke-width="2"/>
  <polygon points="30,22 32,28 38,30 32,32 30,38 28,32 22,30 28,28" fill="#FFF" opacity="0.9"/>
</svg>""",
    },
    {
        "title": "Fire",
        "category": "Reactions",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="fireOuter" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#DC2626"/>
      <stop offset="70%" stop-color="#EA580C"/>
      <stop offset="100%" stop-color="#F59E0B"/>
    </linearGradient>
    <linearGradient id="fireInner" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#F59E0B"/>
      <stop offset="100%" stop-color="#FEF08A"/>
    </linearGradient>
  </defs>
  <path d="M64 8 C68 32 94 44 94 72 C94 96 78 118 58 118 C38 118 24 102 24 82 C24 60 42 42 46 22 C52 38 66 42 66 54 C66 60 62 66 56 68 C72 60 74 36 64 8 Z" fill="url(#fireOuter)" stroke="#FFF" stroke-width="3"/>
  <path d="M58 114 C68 114 78 102 78 86 C78 72 68 62 62 52 C60 62 50 68 44 80 C40 88 44 114 58 114 Z" fill="url(#fireInner)"/>
</svg>""",
    },
    {
        "title": "Clapping Hands",
        "category": "Reactions",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="skin" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FBBF24"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
  </defs>
  <path d="M38 48 C42 40 52 38 60 44 L80 62 C84 66 84 72 80 76 L66 88 C62 92 56 92 52 88 L34 68 C30 64 30 54 38 48 Z" fill="url(#skin)" stroke="#78350F" stroke-width="3"/>
  <path d="M90 48 C86 40 76 38 68 44 L48 62 C44 66 44 72 48 76 L62 88 C66 92 72 92 76 88 L94 68 C98 64 98 54 90 48 Z" fill="url(#skin)" stroke="#78350F" stroke-width="3"/>
  <path d="M64 16 L64 28 M40 24 L48 34 M88 24 L80 34" stroke="#F59E0B" stroke-width="4" stroke-linecap="round"/>
</svg>""",
    },
    {
        "title": "Jolly Laugh",
        "category": "Reactions",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <circle cx="64" cy="64" r="54" fill="#FBBF24" stroke="#D97706" stroke-width="5"/>
  <path d="M34 50 Q48 38 60 50" fill="none" stroke="#78350F" stroke-width="5" stroke-linecap="round"/>
  <path d="M68 50 Q80 38 94 50" fill="none" stroke="#78350F" stroke-width="5" stroke-linecap="round"/>
  <path d="M34 66 Q64 104 94 66 Z" fill="#991B1B" stroke="#78350F" stroke-width="4"/>
  <path d="M48 84 Q64 74 80 84 Q64 96 48 84 Z" fill="#EF4444"/>
  <path d="M42 66 Q64 74 86 66" fill="#FFF"/>
</svg>""",
    },
    {
        "title": "Mind Blown",
        "category": "Reactions",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="cloudGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#EC4899"/>
      <stop offset="50%" stop-color="#8B5CF6"/>
      <stop offset="100%" stop-color="#3B82F6"/>
    </linearGradient>
  </defs>
  <path d="M32 46 C20 46 16 34 26 24 C22 10 38 4 48 12 C56 2 72 2 80 12 C90 4 106 10 102 24 C112 34 108 46 96 46 Z" fill="url(#cloudGrad)" stroke="#FFF" stroke-width="3"/>
  <path d="M34 50 C34 50 30 76 34 94 C38 112 50 120 64 120 C78 120 90 112 94 94 C98 76 94 50 94 50 Z" fill="#FBBF24" stroke="#D97706" stroke-width="4"/>
  <circle cx="48" cy="74" r="8" fill="#FFF" stroke="#78350F" stroke-width="2"/>
  <circle cx="48" cy="74" r="3" fill="#1E293B"/>
  <circle cx="80" cy="74" r="8" fill="#FFF" stroke="#78350F" stroke-width="2"/>
  <circle cx="80" cy="74" r="3" fill="#1E293B"/>
  <ellipse cx="64" cy="98" rx="10" ry="14" fill="#78350F"/>
</svg>""",
    },

    # 2. Doodle Badges
    {
        "title": "Verified Star",
        "category": "Doodle Badges",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="starBlue" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#3B82F6"/>
      <stop offset="100%" stop-color="#1D4ED8"/>
    </linearGradient>
  </defs>
  <path d="M64 8 L76 22 L94 18 L100 36 L118 42 L114 60 L124 76 L110 88 L110 106 L92 108 L82 122 L64 114 L46 122 L36 108 L18 106 L18 88 L4 76 L14 60 L10 42 L28 36 L34 18 L52 22 Z" fill="url(#starBlue)" stroke="#FFF" stroke-width="4"/>
  <path d="M42 66 L56 80 L88 48" fill="none" stroke="#FFF" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    },
    {
        "title": "Sovereign Key",
        "category": "Doodle Badges",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="goldKey" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FDE047"/>
      <stop offset="50%" stop-color="#EAB308"/>
      <stop offset="100%" stop-color="#A16207"/>
    </linearGradient>
  </defs>
  <polygon points="38,14 64,14 78,38 64,62 38,62 24,38" fill="url(#goldKey)" stroke="#78350F" stroke-width="4"/>
  <circle cx="51" cy="38" r="10" fill="#0F172A" stroke="#FFF" stroke-width="2"/>
  <path d="M51 62 L51 114 L68 114 L68 102 L59 102 L59 90 L72 90 L72 78 L59 78 L59 62" fill="url(#goldKey)" stroke="#78350F" stroke-width="4" stroke-linejoin="round"/>
</svg>""",
    },
    {
        "title": "Blossom Node",
        "category": "Doodle Badges",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <radialGradient id="nodeGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#10B981"/>
      <stop offset="80%" stop-color="#047857"/>
      <stop offset="100%" stop-color="#064E3B"/>
    </radialGradient>
  </defs>
  <ellipse cx="64" cy="30" rx="16" ry="24" fill="#34D399" opacity="0.85"/>
  <ellipse cx="64" cy="98" rx="16" ry="24" fill="#34D399" opacity="0.85"/>
  <ellipse cx="30" cy="64" rx="24" ry="16" fill="#34D399" opacity="0.85"/>
  <ellipse cx="98" cy="64" rx="24" ry="16" fill="#34D399" opacity="0.85"/>
  <circle cx="64" cy="64" r="26" fill="url(#nodeGlow)" stroke="#FFF" stroke-width="4"/>
  <circle cx="64" cy="64" r="8" fill="#A7F3D0"/>
</svg>""",
    },
    {
        "title": "Paint Palette",
        "category": "Doodle Badges",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <path d="M64 12 C32 12 10 34 10 66 C10 94 28 116 56 116 C68 116 74 108 74 100 C74 94 70 88 70 82 C70 74 76 68 84 68 C104 68 118 52 118 34 C118 20 94 12 64 12 Z" fill="#D97706" stroke="#78350F" stroke-width="4"/>
  <circle cx="36" cy="40" r="9" fill="#EF4444"/>
  <circle cx="62" cy="30" r="9" fill="#F59E0B"/>
  <circle cx="88" cy="38" r="9" fill="#10B981"/>
  <circle cx="32" cy="72" r="9" fill="#3B82F6"/>
  <circle cx="54" cy="92" r="9" fill="#8B5CF6"/>
  <circle cx="94" cy="88" r="10" fill="#0F172A" stroke="#78350F" stroke-width="3"/>
</svg>""",
    },

    # 3. Mascot Accents
    {
        "title": "Jolly Baba Hat",
        "category": "Mascot Accents",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="hatBlue" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#3B82F6"/>
      <stop offset="100%" stop-color="#1E3A8A"/>
    </linearGradient>
  </defs>
  <ellipse cx="64" cy="100" rx="54" ry="14" fill="#1E3A8A" stroke="#FFF" stroke-width="3"/>
  <path d="M30 96 C32 48 46 22 64 16 C82 22 96 48 98 96 Z" fill="url(#hatBlue)" stroke="#FFF" stroke-width="4"/>
  <path d="M29 88 C40 94 88 94 99 88 L98 98 C88 104 40 104 30 98 Z" fill="#F59E0B"/>
  <rect x="56" y="86" width="16" height="16" rx="3" fill="#FDE047" stroke="#78350F" stroke-width="2"/>
  <rect x="61" y="91" width="6" height="6" fill="#1E3A8A"/>
</svg>""",
    },
    {
        "title": "Baba Spectacles",
        "category": "Mascot Accents",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <circle cx="38" cy="64" r="26" fill="#60A5FA" fill-opacity="0.3" stroke="#2563EB" stroke-width="6"/>
  <path d="M22 56 Q30 46 44 50" fill="none" stroke="#FFF" stroke-width="3" stroke-linecap="round"/>
  <circle cx="90" cy="64" r="26" fill="#60A5FA" fill-opacity="0.3" stroke="#2563EB" stroke-width="6"/>
  <path d="M74 56 Q82 46 96 50" fill="none" stroke="#FFF" stroke-width="3" stroke-linecap="round"/>
  <path d="M62 60 Q64 54 66 60" fill="none" stroke="#2563EB" stroke-width="6" stroke-linecap="round"/>
  <path d="M12 60 L14 62" stroke="#2563EB" stroke-width="6" stroke-linecap="round"/>
  <path d="M114 62 L116 60" stroke="#2563EB" stroke-width="6" stroke-linecap="round"/>
</svg>""",
    },
    {
        "title": "Coffee Mug",
        "category": "Mascot Accents",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="mugGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#3B82F6"/>
      <stop offset="100%" stop-color="#1D4ED8"/>
    </linearGradient>
  </defs>
  <path d="M42 28 Q48 18 44 8" fill="none" stroke="#94A3B8" stroke-width="3" stroke-linecap="round"/>
  <path d="M58 24 Q64 14 60 4" fill="none" stroke="#94A3B8" stroke-width="3" stroke-linecap="round"/>
  <path d="M74 28 Q80 18 76 8" fill="none" stroke="#94A3B8" stroke-width="3" stroke-linecap="round"/>
  <path d="M84 46 C106 46 112 84 84 86" fill="none" stroke="#1D4ED8" stroke-width="8" stroke-linecap="round"/>
  <rect x="24" y="36" width="66" height="64" rx="12" fill="url(#mugGrad)" stroke="#FFF" stroke-width="4"/>
  <ellipse cx="57" cy="106" rx="38" ry="8" fill="#0F172A" opacity="0.3"/>
  <circle cx="57" cy="68" r="14" fill="#EFF6FF"/>
  <text x="57" y="73" font-size="14" font-family="sans-serif" font-weight="bold" fill="#1D4ED8" text-anchor="middle">B</text>
</svg>""",
    },
]

LEGACY_STICKERS = [
    {
        "title": "Hex Core",
        "category": "legacy",
        "width": 180,
        "height": 180,
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">
  <polygon points="90,7 167,49 167,131 90,173 13,131 13,49" fill="#0b0f19"/>
  <polygon points="90,7 167,49 167,131 90,173 13,131 13,49" fill="none" stroke="#22d3ee" stroke-width="5"/>
  <polygon points="90,34 149,64 149,116 90,146 31,116 31,64" fill="none" stroke="#22d3ee" stroke-width="1.5" opacity="0.55"/>
  <circle cx="90" cy="90" r="27" fill="#22d3ee"/>
  <circle cx="90" cy="90" r="10" fill="#eaf6ff"/>
  <path d="M31 64 L61 74 M149 64 L119 74 M31 116 L61 106 M149 116 L119 106" stroke="#22d3ee" stroke-width="2" opacity="0.8"/>
  <path d="M90 34 L90 51 M90 129 L90 146 M64 59 L74 70 M116 59 L106 70" stroke="#22d3ee" stroke-width="2" opacity="0.4"/>
</svg>
""",
    },
    {
        "title": "Caution",
        "category": "legacy",
        "width": 220,
        "height": 70,
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" width="220" height="70" viewBox="0 0 220 70">
  <rect width="220" height="70" fill="#14100b" rx="8"/>
  <defs>
    <pattern id="stripep" width="20" height="20" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="20" height="20" fill="#1a130a"/>
      <rect width="8" height="20" fill="#f5b400"/>
    </pattern>
  </defs>
  <rect width="220" height="70" fill="url(#stripep)" opacity="0.9" rx="8"/>
  <rect x="15" y="14" width="190" height="42" fill="#0d0d0d" rx="4"/>
  <rect x="15" y="14" width="190" height="42" fill="none" stroke="#f5b400" stroke-width="2" rx="4"/>
  <text x="110" y="44" font-family="Arial Black, Impact, sans-serif" font-size="22" font-weight="900" fill="#f5b400" text-anchor="middle" letter-spacing="3">CAUTION</text>
  <text x="112" y="45" font-family="Arial Black, Impact, sans-serif" font-size="22" font-weight="900" fill="#ff4d4d" text-anchor="middle" letter-spacing="3" opacity="0.6">CAUTION</text>
</svg>
""",
    },
    {
        "title": "Signal Lost",
        "category": "legacy",
        "width": 180,
        "height": 180,
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">
  <rect width="180" height="180" fill="#0b0f19" rx="10"/>
  <rect width="180" height="180" fill="none" stroke="#7c5cff" stroke-width="4" rx="10"/>
  <g fill="#7c5cff" opacity="0.7">
    <rect x="10" y="18" width="160" height="4"/>
    <rect x="10" y="30" width="108" height="4"/>
    <rect x="60" y="42" width="110" height="4"/>
    <rect x="20" y="54" width="135" height="4"/>
    <rect x="80" y="66" width="90" height="4"/>
    <rect x="10" y="78" width="70" height="4"/>
    <rect x="36" y="90" width="134" height="4"/>
    <rect x="10" y="102" width="100" height="4"/>
    <rect x="110" y="114" width="60" height="4"/>
    <rect x="20" y="126" width="125" height="4"/>
    <rect x="10" y="138" width="55" height="4"/>
    <rect x="80" y="150" width="90" height="4"/>
  </g>
  <rect x="20" y="72" width="140" height="36" fill="#0b0f19" rx="4"/>
  <text x="90" y="97" font-family="Arial Black, Impact, sans-serif" font-size="18" font-weight="900" fill="#7c5cff" text-anchor="middle" letter-spacing="2">SIGNAL LOST</text>
  <text x="92" y="99" font-family="Arial Black, Impact, sans-serif" font-size="18" font-weight="900" fill="#ff4d4d" text-anchor="middle" letter-spacing="2" opacity="0.6">SIGNAL LOST</text>
</svg>
""",
    },
    {
        "title": "Star Sparkle",
        "category": "legacy",
        "width": 160,
        "height": 160,
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160">
  <defs>
    <radialGradient id="sparkleGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#fdf4ff"/>
      <stop offset="70%" stop-color="#f472b6"/>
      <stop offset="100%" stop-color="#c026d3"/>
    </radialGradient>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feComposite in="SourceGraphic" in2="blur" operator="over"/>
    </filter>
  </defs>
  <path d="M80 0 Q80 80 0 80 Q80 80 80 160 Q80 80 160 80 Q80 80 80 0 Z" fill="url(#sparkleGrad)" filter="url(#glow)"/>
  <circle cx="80" cy="80" r="14" fill="#ffffff"/>
  <circle cx="128" cy="32" r="7" fill="#f472b6"/>
  <circle cx="32" cy="128" r="5" fill="#38bdf8"/>
</svg>
""",
    },
    {
        "title": "Pixel Heart",
        "category": "legacy",
        "width": 160,
        "height": 160,
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 16 16" shape-rendering="crispEdges">
  <path fill="#e11d48" d="M3 2h2v1H3zm6 0h2v1H9zM2 3h1v1H2zm4 0h2v1H6zm4 0h1v1h-1zM1 4h1v3H1zm5 0h1v1H6zm2 0h1v1H8zm5 0h1v3h-1zM1 7h1v1H1zm13 0h1v1h-1zM2 8h1v1H2zm11 0h1v1h-1zM3 9h1v1H3zm9 0h1v1h-1zM4 10h1v1H4zm7 0h1v1h-1zM5 11h1v1H5zm5 0h1v1h-1zM6 12h1v1H6zm3 0h1v1H9zM7 13h2v1H7z"/>
  <path fill="#f43f5e" d="M3 3h3v1H3zm6 0h3v1H9zM2 4h11v3H2zm1 3h9v1H3zm1 1h7v1H4zm1 1h5v1H5zm1 1h3v1H6zm1 1h1v1H7z"/>
  <rect x="3" y="4" width="2" height="2" fill="#fda4af"/>
</svg>
""",
    },
    {
        "title": "Neon Bolt",
        "category": "legacy",
        "width": 140,
        "height": 200,
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" width="140" height="200" viewBox="0 0 140 200">
  <defs>
    <filter id="boltGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feComposite in="SourceGraphic" in2="blur" operator="over"/>
    </filter>
  </defs>
  <polygon points="85,8 24,104 70,104 48,192 120,84 76,84" fill="#facc15" stroke="#fef08a" stroke-width="4" stroke-linejoin="round" filter="url(#boltGlow)"/>
  <polygon points="82,20 38,96 72,96 58,162 108,84 76,84" fill="#ffffff" opacity="0.65"/>
</svg>
""",
    },
]


class Command(BaseCommand):
    help = "Seed the database with 20 foundational CC0 and legacy stickers and the canonical Jolly Baba Essentials pack."

    def handle(self, *args, **options):
        curator_did = getattr(
            settings,
            "JOLLY_BABA_DID",
            "did:key:z6Mkjollybabacanonicalcuratorrootkey0001",
        )
        cdn_base = getattr(settings, "BLOSSOM_CDN_URL", "https://cdn.iyou.me").rstrip("/")

        self.stdout.write(self.style.NOTICE("Seeding foundational CC0 SVG stickers..."))

        created_stickers = []
        with transaction.atomic():
            for entry in FOUNDATIONAL_STICKERS:
                svg_data = entry["svg"].strip()
                svg_bytes = svg_data.encode("utf-8")
                sha256_hash = hashlib.sha256(svg_bytes).hexdigest()
                blossom_url = f"{cdn_base}/{sha256_hash}.svg"

                sticker, created = Sticker.objects.get_or_create(
                    sha256=sha256_hash,
                    defaults={
                        "creator_did": curator_did,
                        "title": entry["title"],
                        "blossom_url": blossom_url,
                        "fallback_svg_data": svg_data,
                        "mime_type": "image/svg+xml",
                        "width": 128,
                        "height": 128,
                        "is_animated": False,
                    },
                )
                if not created:
                    # Update fallback data and title
                    sticker.fallback_svg_data = svg_data
                    sticker.title = entry["title"]
                    sticker.save(update_fields=["fallback_svg_data", "title"])

                created_stickers.append((sticker, entry["category"]))
                action = "Created" if created else "Updated"
                self.stdout.write(f"  [{action}] {sticker.title} ({sha256_hash[:8]})")

            # Seed Foundational CC0 Animated Stickers
            self.stdout.write(self.style.NOTICE("Seeding foundational CC0 animated GIF stickers..."))
            animated_sources = [
                ("Jolly Sparkle Radar", "Reactions", generate_sparkle_radar_gif),
                ("Baba Blinking Beacon", "Mascot Accents", generate_blinking_beacon_gif),
            ]

            static_stickers_dir = Path(settings.BASE_DIR) / "static" / "stickers"
            static_stickers_dir.mkdir(parents=True, exist_ok=True)

            for title, category, gen_func in animated_sources:
                gif_bytes, frames_cnt, calculated_fps = gen_func()
                sha256_hash = hashlib.sha256(gif_bytes).hexdigest()
                blossom_url = f"{cdn_base}/{sha256_hash}.gif"

                # Persist locally in static for direct offline testing/serving
                local_gif_path = static_stickers_dir / f"{sha256_hash}.gif"
                local_gif_path.write_bytes(gif_bytes)

                b64_data = base64.b64encode(gif_bytes).decode("ascii")
                fallback_svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128"><image href="data:image/gif;base64,{b64_data}" width="128" height="128"/></svg>'

                sticker, created = Sticker.objects.get_or_create(
                    sha256=sha256_hash,
                    defaults={
                        "creator_did": curator_did,
                        "title": title,
                        "blossom_url": blossom_url,
                        "fallback_svg_data": fallback_svg,
                        "mime_type": "image/gif",
                        "width": 128,
                        "height": 128,
                        "is_animated": True,
                        "frame_count": frames_cnt,
                        "fps": calculated_fps,
                    },
                )
                if not created:
                    sticker.title = title
                    sticker.is_animated = True
                    sticker.frame_count = frames_cnt
                    sticker.fps = calculated_fps
                    sticker.fallback_svg_data = fallback_svg
                    sticker.save(update_fields=["title", "is_animated", "frame_count", "fps", "fallback_svg_data"])

                created_stickers.append((sticker, category))
                action = "Created" if created else "Updated"
                self.stdout.write(f"  [{action}] {sticker.title} ({sha256_hash[:8]} - animated {frames_cnt}f @ {calculated_fps}fps)")

            # Seed Legacy iyou_draw SVG Stickers
            self.stdout.write(self.style.NOTICE("Seeding legacy iyou_draw SVG stickers..."))
            for entry in LEGACY_STICKERS:
                svg_data = entry["svg"]
                svg_bytes = svg_data.encode("utf-8")
                sha256_hash = hashlib.sha256(svg_bytes).hexdigest()
                blossom_url = f"{cdn_base}/{sha256_hash}.svg"

                sticker, created = Sticker.objects.get_or_create(
                    sha256=sha256_hash,
                    defaults={
                        "creator_did": curator_did,
                        "title": entry["title"],
                        "blossom_url": blossom_url,
                        "fallback_svg_data": svg_data,
                        "mime_type": "image/svg+xml",
                        "width": entry.get("width", 128),
                        "height": entry.get("height", 128),
                        "is_animated": False,
                        "frame_count": 1,
                    },
                )
                if not created:
                    sticker.fallback_svg_data = svg_data
                    sticker.title = entry["title"]
                    sticker.is_animated = False
                    sticker.frame_count = 1
                    sticker.save(update_fields=["fallback_svg_data", "title", "is_animated", "frame_count"])

                created_stickers.append((sticker, entry["category"]))
                action = "Created" if created else "Updated"
                self.stdout.write(f"  [{action}] {sticker.title} ({sha256_hash[:8]})")

            # Create or update canonical default pack
            pack, _ = StickerPack.objects.get_or_create(
                slug="jolly-essentials",
                defaults={
                    "title": "Jolly Baba Essentials",
                    "owner_did": curator_did,
                    "description": "Foundational sovereign sticker collection for iyou_draw, chats, and decentralized canvas collage.",
                    "is_public": True,
                    "is_canonical_default": True,
                },
            )

            # Ensure it is marked as canonical default
            if not pack.is_canonical_default:
                pack.is_canonical_default = True
                pack.save()

            # Attach stickers via PackItem
            for idx, (sticker, category) in enumerate(created_stickers, start=1):
                item, item_created = PackItem.objects.get_or_create(
                    pack=pack,
                    sticker=sticker,
                    defaults={
                        "order": idx,
                        "category_tag": category,
                    },
                )
                if not item_created:
                    item.order = idx
                    item.category_tag = category
                    item.save(update_fields=["order", "category_tag"])

            # Clean up any stale pack items not in created_stickers
            pack.items.exclude(sticker__in=[s for s, _ in created_stickers]).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {len(created_stickers)} stickers into canonical pack 'Jolly Baba Essentials' ({pack.id})."
            )
        )
