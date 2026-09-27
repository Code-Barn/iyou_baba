# iyou_baba (`baba.iyou.me`)

> **Sovereign Sticker Vault, Discovery Index, Curation Desk, and Headless Pack API**  
> Mesh Satellite • Local Dev Port: `8016` • Accent: `blue` (`#3B82F6` / `blue-500`)

`iyou_baba` is the foundational graphic asset and sticker repository for the Omni-Social Mesh, directly serving [`iyou_draw`](https://draw.iyou.me) and third-party decentralized canvas clients.

---

## 1. Architectural Invariants & Non-Negotiables

1. **Secretless Auth (PKCE S256):** Relying Party authenticates via `iyou_idp`. Never stores or accepts `client_secret`. Identity is anchored strictly to the `sub` claim (`did:key:z6Mk...`).
2. **Zero Usable Passwords:** Always calls `user.set_unusable_password()` on provisioned `auth.User` instances.
3. **Elevated Sovereign Curator (Jolly Baba Authority Pattern):**
   - Reads `JOLLY_BABA_DID` (str) and `CURATOR_DIDS` (list) from Django settings.
   - If authenticated `user.username` matches `JOLLY_BABA_DID`, elevates `is_staff = True`, `is_superuser = True`, and grants `can_curate_canonical` model permission.
   - If in `CURATOR_DIDS`, elevates `is_staff = True` and grants `can_curate_canonical`.
   - Never demotes existing credentials automatically; uses targeted field updates (`update_fields=['is_staff', 'is_superuser', 'password']`).
4. **Cookie Namespace Isolation:**
   - `SESSION_COOKIE_NAME = "baba_sessionid"`
   - `CSRF_COOKIE_NAME = "baba_csrftoken"`
5. **Database Role:** SQLite (dev) / PostgreSQL (prod). Relational database stores indexing, collections, and query caches. Primary assets are content-addressed via SHA-256 and hosted on Blossom BUD-01 (`cdn.iyou.me`).
6. **CORS & Private Network Access (PNA):** All `/api/v1/` endpoints consumed by `iyou_draw` emit `Access-Control-Allow-Origin: *`, `Access-Control-Allow-Methods: GET, POST, OPTIONS`, and `Access-Control-Allow-Private-Network: true` to support cross-satellite and loopback access.

---

## 2. API Contract & Headless Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/packs/canonical/` | Returns active `is_canonical_default=True` pack (`items__sticker` prefetched) |
| `GET` | `/api/v1/packs/` | Summary manifest of all public sticker packs |
| `GET` | `/api/v1/packs/<slug>/` | Full details, category breakdown, and stickers for `<slug>` |
| `POST` | `/api/v1/packs/<slug>/reorder/` | Reorder pack stickers; requires owner or elevated curator authority |
| `POST` | `/api/v1/packs/<slug>/remove-sticker/` | Remove a sticker from a pack without deleting the sovereign asset |
| `POST` | `/api/v1/packs/<slug>/set-canonical/` | Sets `<slug>` as global canonical default (requires curator/staff authority) |
| `POST` | `/api/v1/packs/<slug>/curate_default/` | Alias for `set-canonical/` |
| `GET` | `/api/v1/stickers/search/` | Filter stickers by query `q`, `animated` (true/false), and `category` |
| `GET` | `/api/v1/users/<did>/drawer/` | Active packs subscribed to by the given DID (falls back to canonical pack) |
| `POST` | `/api/v1/users/<did>/drawer/toggle/` | Subscribe / unsubscribe a pack from the user's personal drawer |
| `POST` | `/api/v1/stickers/upload/` | Multi-part upload (SVG, PNG, GIF, WebP). Sanitizes SVGs with `defusedxml` and inspects GIF FPS |

---

## 3. Quick Start & Execution

```bash
# 1. Sync virtual environment dependencies
uv sync

# 2. Run migrations
uv run python manage.py migrate

# 3. Seed foundational CC0 SVG stickers & Jolly Baba Essentials pack
uv run python manage.py seed_stickers

# 4. Run test suite
uv run pytest

# 5. Start development server
uv run python manage.py runserver 127.0.0.1:8016
```

---

## 4. UI Layer Hierarchy

- **Layer 0 (`templates/includes/_ecosystem_bar.html`):** Collapsed 4px hover-expand bar across all 19 Omni-Social satellites with active blue state on `baba`, domain scope preservation, and background enclave health probe (`http://127.0.0.1:9001/`).
- **Layer 1 (`templates/includes/_standard_header.html`):** Translucent backdrop blur, brand lockup (`iyou_baba`), authenticated DID badge with green pulsing dot, unauthenticated sovereign key prompt, and `_persona_enclave.html` switcher.
- **Layer 2:**
  - `templates/stickers/index.html`: Visual masonry showcase, hero banner, "Copy for iyou_draw" button, motion pause toggle, and Jolly Baba curator ribbon.
  - `templates/stickers/pack_detail.html`: Individual pack deep-dive with category filter, motion pause toggle, and edit pack shortcuts.
  - `templates/stickers/pack_edit.html`: Pack Curation Foundry with multi-asset drag-and-drop batch uploader, visual card sequencer (`[ ◀ ]` and `[ ▶ ]`), and one-click sovereign curator default promotion.
  - `templates/stickers/foundry.html`: Interactive Konva canvas sandbox for sticker rotation, scaling, dragging, stacking, and minting.
  - `templates/stickers/plugin_demo.html`: Live interactive test harness demonstrating downstream embedding of `BabaStickerDrawer` (`static/js/baba_plugin.js`).
