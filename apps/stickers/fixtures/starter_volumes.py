"""
Pristine CC0 vector sticker fixtures for official starter volumes.
All assets use 512x512 viewboxes, responsive paths, and vivid palettes.
"""

from __future__ import annotations

STARTER_VOLUMES = [
    {
        "slug": "doodles-and-accents",
        "title": "Doodles & Accents",
        "description": "Essential markup stamps, energetic stars, sketch arrows, and speech bubbles for diagramming and annotations.",
        "category_tag": "doodles",
        "stickers": [
            {
                "name": "scribble-star",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M256 40 L310 180 L460 190 L345 290 L380 440 L256 360 L132 440 L167 290 L52 190 L202 180 Z" fill="#FBBF24" stroke="#D97706" stroke-width="20" stroke-linejoin="round"/>
  <circle cx="210" cy="220" r="16" fill="#1E293B"/>
  <circle cx="302" cy="220" r="16" fill="#1E293B"/>
  <path d="M220 280 Q256 310 292 280" fill="none" stroke="#1E293B" stroke-width="14" stroke-linecap="round"/>
</svg>""",
            },
            {
                "name": "curved-arrow",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M80 380 C120 200, 240 140, 360 160" fill="none" stroke="#2563EB" stroke-width="36" stroke-linecap="round"/>
  <path d="M320 100 L420 160 L330 230" fill="none" stroke="#2563EB" stroke-width="36" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
            },
            {
                "name": "speech-bubble",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M60 140 C60 80, 100 60, 256 60 C412 60, 452 80, 452 140 C452 260, 390 300, 280 300 L200 390 L210 300 C100 300, 60 260, 60 140 Z" fill="#38BDF8" stroke="#0284C7" stroke-width="20" stroke-linejoin="round"/>
  <circle cx="170" cy="180" r="18" fill="#FFFFFF"/>
  <circle cx="256" cy="180" r="18" fill="#FFFFFF"/>
  <circle cx="342" cy="180" r="18" fill="#FFFFFF"/>
</svg>""",
            },
            {
                "name": "sparkle-badge",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M256 30 Q280 180 430 256 Q280 332 256 482 Q232 332 82 256 Q232 180 256 30 Z" fill="#EC4899" stroke="#BE185D" stroke-width="18"/>
  <circle cx="256" cy="256" r="32" fill="#FDF2F8"/>
</svg>""",
            },
            {
                "name": "neon-heart",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M256 440 C140 330 60 240 60 150 C60 80 120 40 190 40 C230 40 250 65 256 80 C262 65 282 40 322 40 C392 40 452 80 452 150 C452 240 372 330 256 440 Z" fill="#F43F5E" stroke="#9F1239" stroke-width="24" stroke-linejoin="round"/>
  <ellipse cx="160" cy="110" rx="30" ry="15" transform="rotate(-30 160 110)" fill="#FDA4AF"/>
</svg>""",
            },
            {
                "name": "verified-stamp",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect x="76" y="76" width="360" height="360" rx="60" fill="#10B981" stroke="#047857" stroke-width="24"/>
  <path d="M160 260 L230 330 L350 180" fill="none" stroke="#FFFFFF" stroke-width="42" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
            },
        ],
    },
    {
        "slug": "pixel-creatures",
        "title": "Pixel Creatures & Arcade",
        "description": "Retro 8-bit sprites, gaming collectables, potions, and nostalgic arcade characters for playful creations.",
        "category_tag": "gaming",
        "stickers": [
            {
                "name": "pixel-ghost",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M128 96 H384 V384 H352 V416 H320 V384 H288 V416 H224 V384 H192 V416 H160 V384 H128 Z" fill="#A855F7"/>
  <path d="M160 64 H352 V96 H160 Z" fill="#A855F7"/>
  <path d="M160 160 H224 V224 H160 Z M288 160 H352 V224 H288 Z" fill="#FFFFFF"/>
  <path d="M160 192 H192 V224 H160 Z M288 192 H320 V224 H288 Z" fill="#1E1B4B"/>
</svg>""",
            },
            {
                "name": "arcade-coin",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <circle cx="256" cy="256" r="180" fill="#EAB308" stroke="#CA8A04" stroke-width="28"/>
  <circle cx="256" cy="256" r="130" fill="none" stroke="#FEF08A" stroke-width="16" stroke-dasharray="16 16"/>
  <rect x="230" y="160" width="52" height="192" rx="10" fill="#CA8A04"/>
</svg>""",
            },
            {
                "name": "pixel-heart-container",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M96 128 H224 V160 H288 V128 H416 V256 H384 V288 H352 V320 H320 V352 H288 V384 H256 V416 H224 V384 H192 V352 H160 V320 H128 V288 H96 V256 Z" fill="#EF4444"/>
  <path d="M128 160 H192 V224 H128 Z" fill="#FCA5A5"/>
  <path d="M64 128 H96 V256 H64 Z M416 128 H448 V256 H416 Z" fill="#7F1D1D"/>
</svg>""",
            },
            {
                "name": "health-potion",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect x="220" y="60" width="72" height="40" rx="8" fill="#D97706"/>
  <rect x="236" y="100" width="40" height="40" fill="#94A3B8"/>
  <path d="M160 180 C160 140 236 140 236 140 H276 C276 140 352 140 352 180 L380 390 C380 430 340 460 256 460 C172 460 132 430 132 390 Z" fill="#DC2626" stroke="#475569" stroke-width="18"/>
  <ellipse cx="210" cy="240" rx="30" ry="16" fill="#F87171"/>
</svg>""",
            },
            {
                "name": "pixel-sword",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M380 60 L452 132 L220 364 L148 292 Z" fill="#38BDF8"/>
  <path d="M416 96 L432 112 L236 308 L220 292 Z" fill="#E0F2FE"/>
  <path d="M148 292 L184 328 L140 372 L104 336 Z" fill="#D97706"/>
  <path d="M104 336 L176 408 L140 444 L68 372 Z" fill="#78350F"/>
</svg>""",
            },
            {
                "name": "space-invader",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M140 100 H180 V140 H140 Z M332 100 H372 V140 H332 Z" fill="#22C55E"/>
  <path d="M100 140 H412 V260 H372 V300 H332 V340 H292 V260 H220 V340 H180 V300 H140 V260 H100 Z" fill="#22C55E"/>
  <path d="M180 180 H220 V220 H180 Z M292 180 H332 V220 H292 Z" fill="#052E16"/>
  <path d="M60 220 H100 V340 H60 Z M412 220 H452 V340 H412 Z" fill="#22C55E"/>
</svg>""",
            },
        ],
    },
    {
        "slug": "expressive-reactions",
        "title": "Expressive Reactions",
        "description": "Bold emoji reactions, expressive character faces, and high-energy mood stamps.",
        "category_tag": "reactions",
        "stickers": [
            {
                "name": "star-eyes-smile",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <circle cx="256" cy="256" r="210" fill="#FACC15" stroke="#CA8A04" stroke-width="20"/>
  <polygon points="180,140 195,185 240,185 205,212 218,255 180,230 142,255 155,212 120,185 165,185" fill="#DC2626"/>
  <polygon points="332,140 347,185 392,185 357,212 370,255 332,230 294,255 307,212 272,185 317,185" fill="#DC2626"/>
  <path d="M150 290 Q256 420 362 290 Z" fill="#7C2D12"/>
  <path d="M190 355 Q256 415 322 355 Z" fill="#F43F5E"/>
</svg>""",
            },
            {
                "name": "cool-sunglasses",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <circle cx="256" cy="256" r="210" fill="#FACC15" stroke="#CA8A04" stroke-width="20"/>
  <path d="M100 190 H412 V240 C412 280, 360 300, 310 270 L256 240 L202 270 C152 300, 100 280, 100 240 Z" fill="#0F172A"/>
  <path d="M130 210 L190 270 M290 210 L350 270" stroke="#64748B" stroke-width="12" stroke-linecap="round"/>
  <path d="M180 340 Q256 390 332 340" fill="none" stroke="#7C2D12" stroke-width="16" stroke-linecap="round"/>
</svg>""",
            },
            {
                "name": "crying-laughing",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <circle cx="256" cy="256" r="210" fill="#FACC15" stroke="#CA8A04" stroke-width="20"/>
  <path d="M130 190 Q180 150 210 190 M302 190 Q332 150 382 190" fill="none" stroke="#7C2D12" stroke-width="18" stroke-linecap="round"/>
  <path d="M160 280 Q256 430 352 280 Z" fill="#7C2D12"/>
  <path d="M50 240 Q100 260 80 320 Q60 380 40 320 Z" fill="#38BDF8"/>
  <path d="M462 240 Q412 260 432 320 Q452 380 472 320 Z" fill="#38BDF8"/>
</svg>""",
            },
            {
                "name": "fire-emoji",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M256 40 C280 140 380 180 380 300 C380 400 320 470 256 470 C192 470 132 400 132 300 C132 210 200 130 256 40 Z" fill="#EA580C" stroke="#9A3412" stroke-width="20"/>
  <path d="M256 180 C270 230 330 260 330 330 C330 390 290 430 256 430 C222 430 182 390 182 330 C182 270 220 230 256 180 Z" fill="#FACC15"/>
</svg>""",
            },
            {
                "name": "surprised-face",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <circle cx="256" cy="256" r="210" fill="#FACC15" stroke="#CA8A04" stroke-width="20"/>
  <circle cx="170" cy="200" r="32" fill="#1E293B"/>
  <circle cx="342" cy="200" r="32" fill="#1E293B"/>
  <ellipse cx="256" cy="330" rx="45" ry="65" fill="#7C2D12"/>
</svg>""",
            },
            {
                "name": "mind-blown",
                "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <path d="M120 180 C90 140 120 70 190 70 C220 30 300 30 330 70 C390 70 430 130 390 180 Z" fill="#F97316" stroke="#C2410C" stroke-width="16"/>
  <circle cx="256" cy="310" r="160" fill="#FACC15" stroke="#CA8A04" stroke-width="20"/>
  <circle cx="190" cy="280" r="24" fill="#1E293B"/>
  <circle cx="322" cy="280" r="24" fill="#1E293B"/>
  <path d="M210 380 Q256 410 302 380" fill="none" stroke="#7C2D12" stroke-width="16" stroke-linecap="round"/>
</svg>""",
            },
        ],
    },
]
