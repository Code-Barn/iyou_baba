# iyou_baba 🏷️

> **Sovereign Sticker Vault, Discovery Index & Curation Foundry** — protocol
> order **#20** of the Omni-Social Stack.
>
> ![Status](https://img.shields.io/badge/status-v1.0-blue?color=2563EB)
> ![License](https://img.shields.io/badge/license-AGPL--3.0-blue?color=2563EB)
> `baba.iyou.me` • Mesh Satellite • Accent `blue` `#2563EB`

`iyou_baba` is the foundational graphic-asset and sticker repository of the
mesh, serving [`iyou_draw`](https://draw.iyou.me) and third-party decentralized
canvas clients as a headless, content-addressed sticker vault — with a full web
discovery desk and curation Foundry on top.

---

## Features

- **Headless Pack API** — `/api/v1/packs/canonical/` + per-pack egress with SHA-256
  content addressing, CORS, and Private Network Access headers for cross-satellite
  consumption.
- **Dual-Engine Animation** — animated GIFs render natively via `<img>` or with
  frame-accurate `omggif` decoding scrubbed by `requestAnimationFrame` on Konva
  stages in the interactive Foundry.
- **Sovereign Curator Elevation** — the Jolly Baba Authority Pattern grants the
  `can_curate_canonical` permission to the canonical curator; packs auto-marked
  exclusive.
- **Batch Drop Foundry** — drag-and-drop multi-asset upload, visual sequence
  reordering, and one-click canonical pack promotion.
- **Universal Egress Plugin** — embeddable `BabaStickerDrawer`
  (`static/js/baba_plugin.js`) that any satellite can drop in with a single
  `onSelectSticker` callback.
- **Secretless PKCE Auth** — S256 OIDC relying party against `iyou_idp`. No
  passwords, no client secrets, cookie-isolated (`baba_sessionid` /
  `baba_csrftoken`).

---

## Quickstart (`uv`)

```bash
# 1. Sync the locked Python environment
uv sync

# 2. Configure environment
cp .env.example .env          # then set BABA_SECRET_KEY

# 3. Apply migrations
uv run python manage.py migrate

# 4. Seed the canonical CC0 suite (20 stickers → "Jolly Baba Essentials")
uv run python manage.py seed_stickers

# 5. Run the test suite + lint
uv run pytest
uv run ruff check .

# 6. Start the dev server (add a href badge to your browser bar 🏷️)
uv run python manage.py runserver 127.0.0.1:8016
```

Requires a running **iyou_idp** (OIDC provider). For local simulated-DID login
in debug mode, append `?simulated_did=did:key:z6Mk...` to `/oidc/init/`.

### Rebuild static CSS (Rule 7 — precompiled Tailwind)

```bash
npm install
npm run build:css
```

---

## Production (container)

```bash
# Build the multi-stage image
docker build -t iyou-baba .

# Run with a persistent data volume on the host loopback
docker run -d --name iyou-baba \
  -p 8016:8000 \
  -v baba_data:/app/data \
  -e BABA_SECRET_KEY="change-me" \
  -e BABA_ALLOWED_HOSTS="baba.iyou.me,127.0.0.1" \
  iyou-baba
```

The entrypoint runs `migrate` + `seed_stickers`, then boots
`gunicorn baba.wsgi:application` (3 workers). Cluster deployment flows through
the `k3s_vm` Helm chart (`apps/iyou-baba/`) via
`scripts/deploy-baba-remote.sh`.

---

## Documentation

| Document | Location |
| :--- | :--- |
| **Developer Guide** | [`docs/BABA_DEVELOPER_GUIDE.md`](docs/BABA_DEVELOPER_GUIDE.md) — architecture, data model, API contract, env vars, deployment |
| Agent Brief | [`AGENT.md`](AGENT.md) — AI-agent invariants + operating rules |
| Task Tracker | [`TODO.md`](TODO.md) — completed milestones + backlog |
| Ecosystem UI Spec | [`docs/ecosystem_shared/STANDARD_UI_SPECIFICATION.md`](docs/ecosystem_shared/STANDARD_UI_SPECIFICATION.md) |

---

## License

**AGPL-3.0** — Byers Brands, LLC. All seeded sticker assets are CC0
(No Rights Reserved) for free reuse across the mesh.