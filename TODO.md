# TODO — iyou_baba (Sovereign Sticker Vault & Curation Foundry)

**Orchestrated from:** `omni_social` (central hub)
**Last synced:** 2026-09-28

---

## Completed Milestones

- [x] **Phase 1 — Core Scaffolding, Models, PKCE Auth, Canonical Pack API:**
  `Sticker` / `StickerPack` / `PackItem` / `UserPackSubscription` models,
  UUID keys, canonical-exclusive packs, secretless S256 PKCE against
  `iyou_idp`, cookie isolation (`baba_sessionid` / `baba_csrftoken`), and the
  headless `/api/v1/packs/canonical/` egress contract with CORS + PNA headers.
- [x] **Phase 2 — Dual-Engine Animation Pipeline:** server-side GIF inspection
  via Pillow (`n_frames`, frame `duration` → `fps`); client-side frame-accurate
  scrubbing via `omggif` + `requestAnimationFrame` on Konva stages
  (`static/js/sandbox.js`); native `<img>` rendering for grids/egress.
- [x] **Phase 3 — Batch Foundry & Universal Egress Plugin:**
  drag-and-drop multi-asset batch uploader, visual pack sequencer, and the
  embeddable `BabaStickerDrawer` UMD plugin (`static/js/baba_plugin.js`) with an
  interactive `/plugin-demo/` harness.
- [x] **Phase 4 — Production Containerization & K3s Helm Deployment:**
  multi-stage Dockerfile (non-root `appuser`, `/app/data` SQLite persistence,
  Gunicorn 3 workers), `docker-entrypoint.sh` (migrate + seed + exec), and
  `k3s_vm/apps/iyou-baba/` Helm chart with `baba.iyou.me` Traefik TLS +
  Vault secret injection (`scripts/deploy-baba-remote.sh`).
- [x] **Phase 5 — Option C Integration with `iyou_draw`:**
  `iyou_draw/apps/canvas/baba.py` server-side proxy (loopback resolution,
  snake_case→camelCase normalization, static-manifest failover) consuming
  `/api/v1/packs/canonical/` and `/api/v1/users/<did>/drawer/`; 20-sticker
  canonical seed suite (`seed_stickers`).
- [x] **Phase 6 — UI Dual-Theme Stabilization:** Layer 2 sub-nav anchoring,
  Polly Pattern mascot footer, paired light/dark classes across catalog,
  pack detail, Foundry, and plugin demo per `STANDARD_UI_SPECIFICATION.md`.
- [x] **Phase 7 — "+ Forge New Pack" Creation Pipeline:** `pack_create` flow
  (`/packs/new/`) anchoring `owner_did = request.user.username`, redirect into
  the Foundry editor, auto-slug validation (`StickerPackForm`).
- [x] **Phase 8 — OIDC Client ID & Proxy SSL Header Alignment:**
  `iyou-baba-satellite-client` credential alignment and
  `SECURE_PROXY_SSL_HEADER` / `USE_X_FORWARDED_HOST` reverse-proxy posture.
- [x] **Phase 9 — Canonical PWA Packaging:** blue `#2563EB` squircle icon
  generator (`scripts/generate_pwa_assets.py`), web app manifest,
  `iyou-baba-v1` offline service worker, standard favicon/touch-icon `<head>`
  contract (§9 of the UI spec).

---

## Upcoming / Backlog

- [ ] **UI Drawer Subscriptions** — "+ Add to Drawer" button on catalog packs
  wired to `POST /api/v1/users/<did>/drawer/toggle/` for the authenticated
  session DID.
- [ ] **Pack Forking / Cloning workflow** — "Fork this Pack" duplicating a pack
  (items, order, categories) under a new owner-owned slug.
- [ ] **Real Blossom BUD-01/02 Ingress Signing** — sign tick uploads via the
  `iyou_home` desktop enclave (port 9001) instead of the current unauthenticated
  PUT proxy.
- [ ] **NIP-94 Social Broadcasts** — publish pack drops as NIP-94 kind:1063
  events to `wss://relay.iyou.me`, surfaced through `iyou_wun` feeds.
- [ ] **PostgreSQL Production Migration** — phase out SQLite on the cluster in
  favor of managed PostgreSQL with the content-address index unchanged.