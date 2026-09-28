# BABA Developer Guide

> Canonical architectural, API, and engineering reference for **`iyou_baba`**.

---

## 1. Project Identity

| Field | Value |
| :--- | :--- |
| **App** | `iyou_baba` (Sovereign Sticker Vault & Curation Foundry) |
| **Slug** | `baba` |
| **Accent** | `blue` — `#2563EB` (theme color / brand squircle baseline) |
| **Primary Domain** | `https://baba.iyou.me` |
| **Local Dev Port** | `8016` |
| **Client ID** | `iyou-baba-satellite-client` |
| **Protocol Order** | #20 of the Omni-Social Mesh (Layer 0 ecosystem stream) |
| **License** | `AGPL-3.0` |
| **Maintainer** | Byers Brands, LLC |

`iyou_baba` is the foundational graphic-asset and sticker repository for the
Omni-Social Stack. It serves `iyou_draw` and third-party decentralized canvas
clients as a headless, content-addressed sticker vault with a web curation
desk on top.

---

## 2. Core Architecture & Mental Model

### 2.1 The Sovereign Sticker Stack

The vault is a **decoupled index / asset separation** architecture:

- **SQLite (dev) / PostgreSQL (prod)** holds the *index* — relational records
  describing each sticker (`sha256`, dimensions, animation metadata) and its
  membership in curated packs. It never stores raw sticker binaries.
- **Primary assets are content-addressed** via **SHA-256** and hosted on a
  **Blossom BUD-01** server (`https://cdn.iyou.me/<sha256>.<ext>`).
- Every `Sticker` also carries a `fallback_svg_data` column holding a
  sanitized inline SVG that renders instantly in the browser without a network
  round-trip to Blossom — the offline-first rendering path.

This lets satellites render stickers from either an inline SVG string (`src`
from `fallback_svg_data`) or the canonical CDN URL (`src` from `blossom_url`),
with the SHA-256 digest acting as the deduplication and integrity anchor.

### 2.2 Dual-Engine Animation Pipeline

Animated stickers (GIF) are handled by two cooperating render engines:

1. **Native DOM engine** — the plain `<img>` tag renders the animated GIF
   natively (category filter grids, catalog cards, the egress plugin).
2. **Canvas frame-accurate engine** — in the interactive Foundry and plugin
   simulation surfaces, `omggif` (`GifReader`) decodes each GIF frame onto an
   offscreen `<canvas>`, and a persistent `requestAnimationFrame` loop advances
   frames and calls `layer.batchDraw()` on a **Konva** `Stage`. This enables
   frame-accurate scrubbing, motion-pause control, and compositing that a bare
   `<img>` cannot provide.

Animation metadata (`is_animated`, `frame_count`, `fps`) is derived server-side
with **Pillow** at upload/seed time (`n_frames`, frame `duration` →
`fps = round(1000 / duration, 2)`).

### 2.3 Secretless PKCE S256 Authentication

`iyou_baba` is an OIDC Relying Party of the **`iyou_idp`** identity provider:

- `apps/core/views.py` implements `oidc_init` / `oidc_callback` with an
  **S256 `code_challenge`** and a `code_verifier` stored in the session —
  **no `client_secret` is ever sent or stored**.
- Identity is anchored strictly to the `sub` claim (`did:key:z6Mk...`).
- Provisioned `auth.User` records use `set_unusable_password()` — zero usable
  passwords.
- Elevated **Sovereign Curator** posture ("Jolly Baba Authority Pattern"):
  matching `JOLLY_BABA_DID` elevates `is_staff` / `is_superuser` / grants the
  `stickers.can_curate_canonical` permission; members of `CURATOR_DIDS`
  receive staff + curator elevation.
- Reference implementation: `apps/core/auth_pkce.py` (shared with
  `docs/ecosystem_shared/auth_pkce.py`).

### 2.4 Cookie Namespace Isolation

- `SESSION_COOKIE_NAME = "baba_sessionid"`
- `CSRF_COOKIE_NAME = "baba_csrftoken"`

Cookie namespaces never leak across ecosystem satellites served from sibling
domains on the same apex (`*.iyou.me`).

### 2.5 CORS & Private Network Access (PNA)

`CorsAndPnaMiddleware` (`apps/core/middleware.py`) decorates every
`/api/v1/` response with:

```http
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET, POST, OPTIONS
Access-Control-Allow-Headers: Content-Type, Authorization, X-Requested-With, Origin, Accept
Access-Control-Allow-Private-Network: true
```

Preflight `OPTIONS` requests to API paths short-circuit with `204` plus the
same headers, allowing `iyou_draw` and loopback clients to consume the vault.

---

## 3. Data Models & Relational Schema

All models live in `apps/stickers/models.py` and use UUID primary keys.

### 3.1 `Sticker`

An individual content-addressed sticker asset.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | UUID pk | |
| `creator_did` | CharField(255, db_index) | Minting sovereign identity |
| `title` | CharField(120) | |
| `sha256` | CharField(64, db_index) | Content-address / dedupe anchor |
| `blossom_url` | URLField(500) | Canonical Blossom BUD-01 address |
| `fallback_svg_data` | TextField | Sanitized inline SVG for instant local render |
| `mime_type` | CharField(64) | `image/svg+xml`, `image/gif`, `image/png`, `image/webp` |
| `width` / `height` | PositiveIntegerField | |
| `is_animated` | BooleanField | |
| `frame_count` | PositiveIntegerField | Frames when animated |
| `fps` | FloatField | Frames-per-second when animated |
| `created_at` / `updated_at` | DateTimeField | Auto-managed |

Ordered by `-created_at`.

### 3.2 `StickerPack`

A curated collection of stickers.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | UUID pk | |
| `owner_did` | CharField(255, db_index) | Curation owner identity |
| `slug` | SlugField(140, unique) | Public route / API identifier |
| `title` / `description` | CharField / TextField | |
| `is_public` | BooleanField (default true) | |
| `is_canonical_default` | BooleanField | Exclusive; see `save()` below |
| `stickers` | M2M → `Sticker` (through `PackItem`) | |

Model permission: `stickers.can_curate_canonical`. **Canonical exclusivity** is
enforced atomically in `save()` — promoting one pack de-flags any other pack
with `is_canonical_default=True`. Ordered `-is_canonical_default, -created_at`.

### 3.3 `PackItem` (through model)

Sequences sticker membership in a pack.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `pack` | FK → `StickerPack` (CASCADE) | related_name `items` |
| `sticker` | FK → `Sticker` (CASCADE) | related_name `pack_items` |
| `order` | PositiveIntegerField | Drawer sequencing |
| `category_tag` | CharField(64) | e.g. `Reactions`, `Doodle Badges`, `Mascot Accents`, `legacy`, `animated` |
| `created_at` | DateTimeField | |

Constraint: `unique_pack_sticker` (`pack`, `sticker`). Ordered `order, created_at`.

### 3.4 `UserPackSubscription`

Personal drawer subscriptions powering `iyou_draw`'s "My Drawer" tab.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `user_did` | CharField(255, db_index) | Subscribing DID |
| `pack` | FK → `StickerPack` (CASCADE) | related_name `subscriptions` |
| `is_active_in_drawer` | BooleanField (default true) | Toggle target |
| `created_at` | DateTimeField | |

Constraint: `unique_user_pack_subscription` (`user_did`, `pack`).

---

## 4. API Contract & Headless Integration

All endpoints are under `/api/v1/`, emit CORS/PNA headers, and serialize packs
via `serialize_pack()` into versioned `{"version": "1.0", ...}` payloads.

### 4.1 Public Egress

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/packs/canonical/` | Active canonical default pack (falls back to newest public pack; 404 if none) |
| `GET` | `/api/v1/packs/` | Summary list of public packs |
| `GET` | `/api/v1/packs/<slug>/` | Full pack detail + sticker manifests |
| `GET` | `/api/v1/stickers/search/` | Filter by `q`, `animated`, `category` |

`GET /api/v1/packs/canonical/` response shape (consumed by `iyou_draw`):

```json
{
  "version": "1.0",
  "id": "<uuid>",
  "slug": "jolly-essentials",
  "title": "Jolly Baba Essentials",
  "description": "...",
  "owner_did": "did:key:z6Mk...",
  "is_canonical_default": true,
  "categories": ["Reactions", "Doodle Badges", "Mascot Accents"],
  "stickers": [
    {
      "id": "...",
      "slug": "baba-<sha256-8>",
      "title": "Heart Sparkle",
      "name": "Heart Sparkle",
      "category": "Reactions",
      "type": "svg",
      "sha256": "<64-hex>",
      "blossom_url": "https://cdn.iyou.me/<sha256>.svg",
      "src": "https://cdn.iyou.me/<sha256>.svg",
      "fallback_svg_data": "<sanitized svg>",
      "mime_type": "image/svg+xml",
      "width": 128,
      "height": 128,
      "is_animated": false,
      "frame_count": 1,
      "fps": 0,
      "order": 1
    }
  ],
  "total_count": 20
}
```

### 4.2 Drawer Subscriptions

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/users/<did>/drawer/` | All active packs for the DID; falls back to the canonical pack when no explicit subscriptions exist |
| `POST` | `/api/v1/users/<did>/drawer/toggle/` | Toggle a pack in the drawer. Payload: `{"pack_slug": "..."}` or `{"pack_id": "..."}` |

### 4.3 Curation (Owner / Curator Authority)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/packs/<slug>/reorder/` | Reorder stickers via `{"order": [{"sticker_id", "order"}, ...]}` |
| `POST` | `/api/v1/packs/<slug>/remove-sticker/` | Remove a sticker from a pack (asset persists) |
| `POST` | `/api/v1/packs/<slug>/set-canonical/` | Promote pack to canonical default (curator authority) |
| `POST` | `/api/v1/packs/<slug>/curate_default/` | Compatibility alias of `set-canonical/` |
| `POST` | `/api/v1/stickers/upload/` | Multipart upload (SVG/PNG/GIF/WebP); SHA-256 hashes, SVG-sanitizes, proxies to Blossom, persists `Sticker` |

Mutation endpoints gate on `owner_did == request.user.username`, staff/Jolly
Baba/curator elevation, or the `stickers.can_curate_canonical` permission, with
a programmatic `X-Sovereign-DID` header override for mesh clients.

### 4.4 `iyou_draw` Integration (Option C)

The Studio browser never calls `iyou_baba` directly. `iyou_draw`'s
`apps/canvas/baba.py` is a server-side proxy that:

- resolves the loopback address (`127.0.0.1`) host-side so dev access works for
  every visitor's browser;
- normalizes the upstream **snake_case** contract to the client's **camelCase**
  dialect in exactly one place;
- escapes untrusted upstream strings once, server-side;
- falls back to a bundled static manifest when the satellite is unreachable
  instead of raising a 500;
- respects both payload shapes (`src`/`fallback_svg_data` and the
  `{"packs": [{...stickers}]}` drawer shape) defensively.

**Client failover (Option C):** the drawer fetches `/api/v1/packs/canonical/`
(via the proxy), and when a user has explicit subscriptions the proxy composes
them into the "My Drawer" tab from `/api/v1/users/<did>/drawer/`; an
unreachable vault degrades to `drawer_manifest.json` static bundles.

### 4.5 Universal Egress Plugin — `baba_plugin.js`

`static/js/baba_plugin.js` exposes an embeddable `BabaStickerDrawer` factory
(UMD — AMD / CommonJS / global) that any satellite can load and mount with a
single `onSelectSticker` callback. It includes tab switching, search, category
filters, animated previews, and motion controls, proving that stickers can be
consumed by plain `<script>`/`<link>` or loaded from any `/api/v1` source.
An interactive harness lives at `templates/stickers/plugin_demo.html`
(`/plugin-demo/`).

---

## 5. Configuration & Environment Variables

Settings load through `django-environ` from `.env` at the repo root. All values
may also be mirrored as `BABA_*`-prefixed overrides.

| Variable | Settings Mapping | Purpose |
| :--- | :--- | :--- |
| `BABA_SECRET_KEY` (→ `SECRET_KEY`) | `SECRET_KEY` | Django secret. Never commit a real value |
| `BABA_DEBUG` (→ `DEBUG`) | `DEBUG` | Dev-only; enables simulated-DID login |
| `BABA_ALLOWED_HOSTS` (→ `ALLOWED_HOSTS`) | `ALLOWED_HOSTS` | `baba.iyou.me,127.0.0.1,localhost,testserver` |
| `DATABASE_URL` | `DATABASES["default"]` | `sqlite:///db.sqlite3` dev / PostgreSQL prod |
| `OIDC_RP_CLIENT_ID` | `OIDC_RP_CLIENT_ID` | `iyou-baba-satellite-client` |
| `OIDC_RP_SCOPES` | `OIDC_RP_SCOPES` | `openid profile email` |
| `IDP_AUTH_URL` | `IDP_AUTH_URL` | Authorize endpoint (`https://iyou.me/openid/authorize/`) |
| `IDP_TOKEN_URL` | `IDP_TOKEN_URL` | Token endpoint (`https://iyou.me/openid/token/`) |
| `IDP_USERINFO_URL` | `IDP_USERINFO_URL` | Userinfo endpoint (`https://iyou.me/openid/userinfo/`) |
| `BLOSSOM_CDN_URL` | `BLOSSOM_CDN_URL` | Blossom BUD-01 base (`https://cdn.iyou.me`) |
| `JOLLY_BABA_DID` | `JOLLY_BABA_DID` | Canonical curator DID (full elevation) |
| `ADMIN_DID` | `ADMIN_DID` | Defaults to `JOLLY_BABA_DID` |
| `CURATOR_DIDS` | `CURATOR_DIDS` | Comma-separated curator DID list |
| `SESSION_COOKIE_NAME` | `SESSION_COOKIE_NAME` | `baba_sessionid` |
| `CSRF_COOKIE_NAME` | `CSRF_COOKIE_NAME` | `baba_csrftoken` |
| `PORT` | — | Local dev port hint (`8016`) |

> **Ecosystem naming note.** Other satellites using `mozilla-django-oidc`
> express these IDP endpoints as `OIDC_OP_AUTHORIZATION_ENDPOINT`,
> `OIDC_OP_TOKEN_ENDPOINT`, and `OIDC_OP_USER_ENDPOINT`. `iyou_baba`
> implements its own secretless PKCE flow and reads the canonical
> **`IDP_AUTH_URL` / `IDP_TOKEN_URL` / `IDP_USERINFO_URL`** names instead (see
> `apps/core/views.py`). When porting config between satellites, translate
> accordingly.

Fixed behavior (non-configurable):

```python
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST    = True
AUTHENTICATION_BACKENDS = [PKCEAuthenticationBackend, ModelBackend]
```

---

## 6. Development, Testing & Verification

### 6.1 Prerequisites

- macOS / Linux shell
- `uv` (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- Python `>= 3.12` (project pins via `.python-version`)
- Node.js `>= 20` + Tailwind CLI (via `npm`, optional for CSS rebuilds)

### 6.2 Common Commands

```bash
# Environment & database
uv sync                                   # resolve + install locked deps
cp .env.example .env                      # then set BABA_SECRET_KEY
uv run python manage.py migrate          # apply migrations

# Seed the canonical CC0 suite: 12 foundation SVGs + 2 animated GIFs + 6 legacy SVGs
uv run python manage.py seed_stickers

# Serve locally (accent vault on 8016)
uv run python manage.py runserver 127.0.0.1:8016

# Verify
uv run python manage.py check            # Django system checks
uv run pytest                            # 36 tests / 5 modules — must stay green
uv run ruff check .                      # lint — must stay clean

# Rebuild static Tailwind (Rule 7 — precompiled, no runtime CDN compiler)
npm install
npm run build:css

# Regenerate canonical PWA brand assets (static/img/)
uv run python scripts/generate_pwa_assets.py

# Collect static for production (WhiteNoise manifest storage)
uv run python manage.py collectstatic --noinput
```

### 6.3 Production Containerization

The repo ships a **multi-stage `Dockerfile`**:

1. **Builder** (`python:3.12-slim`): installs `uv`, resolves the lockfile
   (`uv sync --frozen --no-dev --no-editable`), copies source, and runs
   `collectstatic --noinput` against a dummy key.
2. **Runtime** (slim, non-root `appuser`, uid `10001`): copies the venv + app +
   staticfiles, exposes `8000`, and boots
   `gunicorn baba.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 60`.

`docker-entrypoint.sh` runs `migrate --noinput` and `seed_stickers` (verifying
the canonical seed suite) before handing off to Gunicorn. Persistent SQLite
lives at `/app/data/db.sqlite3` (mounted volume).

### 6.4 K3s Helm Deployment Pipeline

Deployment to the mesh cluster is automated by
`k3s_vm/scripts/deploy-baba-remote.sh` (in the `k3s_vm` repository) as a
cross-VM pipeline: local stream → dc13 build VM → K3s image import → Helm
release. The `k3s_vm/apps/iyou-baba/` chart:

- serves `baba.iyou.me` via Traefik with `cert-manager` LetsEncrypt TLS;
- mounts `/app/data` onto hostPath `/var/lib/k3s-data/iyou-baba`;
- injects `django_secret_key`, `jolly_baba_did`, and curator DIDs from the
  `secret/data/mesh-infra/iyou-baba` Vault path.

### 6.5 Test Coverage Map

| Module | Focus |
| :--- | :--- |
| `tests/test_api.py` | Pack serialization, canonical fallback, drawer toggle, upload, reorder, auth gates |
| `tests/test_auth.py` | PKCE flow, simulated-DID debug login, identity anchoring |
| `tests/test_models.py` | Canonical exclusivity, constraints, model invariants |
| `tests/test_pack_creation.py` | `+ Forge New Pack` form + ownership anchoring |
| `tests/test_svg_sanitization.py` | `defusedxml` sanitizer rejection of script/event handlers |

---

## Documentation Map

| Document | Location | Purpose |
| :--- | :--- | :--- |
| This guide | `docs/BABA_DEVELOPER_GUIDE.md` | Architecture, API, env, engineering reference |
| Agent brief | `AGENT.md` | AI-agent invariants + repo operating rules |
| Project README | `README.md` | Identity, quickstart, features |
| Task tracker | `TODO.md` | Completed milestones + backlog |
| Ecosystem UI spec | `docs/ecosystem_shared/STANDARD_UI_SPECIFICATION.md` | Layers 0–3 UI, PWA & favicon contract |