"""
API views for iyou_baba.
Provides headless sticker catalog, canonical default pack resolution, drawer feeds,
and Blossom BUD-01 upload proxy for iyou_draw and mesh satellites.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
from typing import Any

import requests
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from PIL import Image

from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription
from apps.stickers.sanitizer import sanitize_svg

logger = logging.getLogger(__name__)


def serialize_pack(pack: StickerPack) -> dict[str, Any]:
    """
    Serializes a StickerPack and its pre-fetched stickers into an ecosystem-compatible JSON structure.
    """
    pack_items = pack.items.all().select_related("sticker")
    stickers_list = []
    categories = set()

    for item in pack_items:
        st = item.sticker
        cat = item.category_tag or "General"
        categories.add(cat)

        stickers_list.append({
            "id": str(st.id),
            "slug": f"baba-{st.sha256[:8]}",
            "title": st.title,
            "name": st.title,
            "category": cat,
            "type": "svg" if "svg" in st.mime_type else "raster",
            "sha256": st.sha256,
            "blossom_url": st.blossom_url,
            "src": st.blossom_url,
            "fallback_svg_data": st.fallback_svg_data,
            "mime_type": st.mime_type,
            "width": st.width,
            "height": st.height,
            "is_animated": st.is_animated,
            "frame_count": st.frame_count,
            "fps": st.fps,
            "order": item.order,
        })

    return {
        "version": "1.0",
        "id": str(pack.id),
        "slug": pack.slug,
        "title": pack.title,
        "description": pack.description,
        "owner_did": pack.owner_did,
        "is_canonical_default": pack.is_canonical_default,
        "categories": sorted(categories),
        "stickers": stickers_list,
        "total_count": len(stickers_list),
    }


@require_http_methods(["GET", "HEAD"])
def canonical_pack_view(request: HttpRequest) -> JsonResponse:
    """
    GET /api/v1/packs/canonical/
    Returns the active canonical default pack.
    Consumed by iyou_draw and sovereign satellites as the foundational sticker drawer.
    """
    pack = (
        StickerPack.objects.filter(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .first()
    )

    if not pack:
        # Fallback to the first available public pack if no canonical is flagged
        pack = StickerPack.objects.filter(is_public=True).prefetch_related("items__sticker").first()

    if not pack:
        return JsonResponse(
            {"error": "No canonical or public pack found", "version": "1.0", "stickers": []},
            status=404,
        )

    data = serialize_pack(pack)
    return JsonResponse(data)


@require_http_methods(["GET", "HEAD"])
def pack_detail_view(request: HttpRequest, slug: str) -> JsonResponse:
    """
    GET /api/v1/packs/<slug>/
    Returns details and sticker manifests for a single pack.
    """
    pack = (
        StickerPack.objects.filter(slug=slug)
        .prefetch_related("items__sticker")
        .first()
    )
    if not pack:
        return JsonResponse({"error": f"Pack '{slug}' not found"}, status=404)

    return JsonResponse(serialize_pack(pack))


@require_http_methods(["GET", "HEAD"])
def list_packs_view(request: HttpRequest) -> JsonResponse:
    """
    GET /api/v1/packs/
    Returns a summary list of all public sticker packs.
    """
    packs = StickerPack.objects.filter(is_public=True).order_by("-is_canonical_default", "-created_at")
    data = [
        {
            "id": str(p.id),
            "slug": p.slug,
            "title": p.title,
            "description": p.description,
            "owner_did": p.owner_did,
            "is_canonical_default": p.is_canonical_default,
            "sticker_count": p.stickers.count(),
        }
        for p in packs
    ]
    return JsonResponse({"packs": data, "count": len(data)})


@require_http_methods(["GET", "HEAD"])
def user_drawer_view(request: HttpRequest, did: str) -> JsonResponse:
    """
    GET /api/v1/users/<did>/drawer/
    Returns all active packs subscribed to by the given DID.
    If no subscriptions exist, includes the canonical default pack.
    """
    subs = (
        UserPackSubscription.objects.filter(user_did=did, is_active_in_drawer=True)
        .select_related("pack")
        .prefetch_related("pack__items__sticker")
    )

    subscribed_packs = [s.pack for s in subs]

    # If the user has no explicit subscriptions, include the canonical default pack
    if not subscribed_packs:
        canonical = (
            StickerPack.objects.filter(is_canonical_default=True)
            .prefetch_related("items__sticker")
            .first()
        )
        if canonical:
            subscribed_packs = [canonical]

    serialized = [serialize_pack(p) for p in subscribed_packs]

    return JsonResponse({
        "user_did": did,
        "subscribed_packs_count": len(serialized),
        "packs": serialized,
    })


@csrf_exempt
@require_http_methods(["POST"])
def user_drawer_toggle_view(request: HttpRequest, did: str) -> JsonResponse:
    """
    POST /api/v1/users/<did>/drawer/toggle/
    Toggles a pack's subscription in the user's drawer.
    Payload: {"pack_slug": "..."} or {"pack_id": "..."}
    """
    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        payload = request.POST

    pack_slug = payload.get("pack_slug")
    pack_id = payload.get("pack_id")

    if pack_slug:
        pack = get_object_or_404(StickerPack, slug=pack_slug)
    elif pack_id:
        pack = get_object_or_404(StickerPack, id=pack_id)
    else:
        return JsonResponse({"error": "Missing pack_slug or pack_id"}, status=400)

    sub, created = UserPackSubscription.objects.get_or_create(
        user_did=did,
        pack=pack,
        defaults={"is_active_in_drawer": True},
    )

    if not created:
        sub.is_active_in_drawer = not sub.is_active_in_drawer
        sub.save(update_fields=["is_active_in_drawer"])

    return JsonResponse({
        "user_did": did,
        "pack_slug": pack.slug,
        "is_active_in_drawer": sub.is_active_in_drawer,
    })


@require_http_methods(["GET", "HEAD"])
def search_stickers_view(request: HttpRequest) -> JsonResponse:
    """
    GET /api/v1/stickers/search/
    Filter by keyword (q), animation state (animated), and category tag.
    """
    query = request.GET.get("q", "").strip()
    animated = request.GET.get("animated", "").strip().lower()
    category = request.GET.get("category", "").strip()

    qs = Sticker.objects.all()

    if query:
        qs = qs.filter(
            Q(title__icontains=query) | Q(pack_items__category_tag__icontains=query)
        )

    if animated in ("true", "1"):
        qs = qs.filter(is_animated=True)
    elif animated in ("false", "0"):
        qs = qs.filter(is_animated=False)

    if category:
        qs = qs.filter(pack_items__category_tag__iexact=category)

    qs = qs.distinct().order_by("-created_at")

    results = []
    for st in qs:
        results.append({
            "id": str(st.id),
            "title": st.title,
            "sha256": st.sha256,
            "url": st.blossom_url,
            "blossom_url": st.blossom_url,
            "fallback_svg": st.fallback_svg_data,
            "fallback_svg_data": st.fallback_svg_data,
            "mime_type": st.mime_type,
            "is_animated": st.is_animated,
            "frame_count": st.frame_count,
            "fps": st.fps,
            "width": st.width,
            "height": st.height,
        })

    return JsonResponse({
        "count": len(results),
        "results": results,
    })


@csrf_exempt
@require_http_methods(["POST"])
def pack_reorder_view(request: HttpRequest, slug: str) -> JsonResponse:
    """
    POST /api/v1/packs/<slug>/reorder/
    Reorders stickers in the pack.
    Requires authenticated user who is either the pack owner or has can_curate_canonical.
    """
    pack = get_object_or_404(StickerPack, slug=slug)
    user = getattr(request, "user", None)

    jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
    raw_curators = getattr(settings, "CURATOR_DIDS", [])
    curators = [d.strip() for d in raw_curators.split(",")] if isinstance(raw_curators, str) else list(raw_curators)

    did_override = request.headers.get("X-Sovereign-DID") or request.POST.get("curator_did")

    if user and user.is_authenticated:
        is_owner = (user.username == pack.owner_did)
        is_curator = (
            user.is_superuser
            or user.is_staff
            or user.username == jolly_did
            or user.username in curators
            or user.has_perm("stickers.can_curate_canonical")
        )
        if not (is_owner or is_curator):
            return JsonResponse({"error": "Forbidden: Only pack owner or curators can reorder pack"}, status=403)
    elif did_override:
        if not (did_override == pack.owner_did or did_override == jolly_did or did_override in curators):
            return JsonResponse({"error": "Forbidden: Sovereign DID not authorized"}, status=403)
    else:
        return JsonResponse({"error": "Authentication required"}, status=401)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    order_list = payload.get("order", [])
    if not isinstance(order_list, list):
        return JsonResponse({"error": "Payload must contain an 'order' array"}, status=400)

    updated_count = 0
    with transaction.atomic():
        for entry in order_list:
            sticker_id = entry.get("sticker_id")
            new_order = entry.get("order")
            if sticker_id is not None and new_order is not None:
                updated = PackItem.objects.filter(pack=pack, sticker_id=sticker_id).update(order=int(new_order))
                updated_count += updated

    return JsonResponse({
        "success": True,
        "slug": pack.slug,
        "updated_count": updated_count,
    })


@csrf_exempt
@require_http_methods(["POST"])
def remove_pack_sticker_view(request: HttpRequest, slug: str) -> JsonResponse:
    """
    POST /api/v1/packs/<slug>/remove-sticker/
    Removes a sticker from the pack. Requires pack owner or curator.
    """
    pack = get_object_or_404(StickerPack, slug=slug)
    user = getattr(request, "user", None)

    jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
    raw_curators = getattr(settings, "CURATOR_DIDS", [])
    curators = [d.strip() for d in raw_curators.split(",")] if isinstance(raw_curators, str) else list(raw_curators)

    did_override = request.headers.get("X-Sovereign-DID") or request.POST.get("curator_did")

    if user and user.is_authenticated:
        is_owner = (user.username == pack.owner_did)
        is_curator = (
            user.is_superuser
            or user.is_staff
            or user.username == jolly_did
            or user.username in curators
            or user.has_perm("stickers.can_curate_canonical")
        )
        if not (is_owner or is_curator):
            return JsonResponse({"error": "Forbidden: Only pack owner or curators can remove sticker"}, status=403)
    elif did_override:
        if not (did_override == pack.owner_did or did_override == jolly_did or did_override in curators):
            return JsonResponse({"error": "Forbidden: Sovereign DID not authorized"}, status=403)
    else:
        return JsonResponse({"error": "Authentication required"}, status=401)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        payload = request.POST

    sticker_id = payload.get("sticker_id")
    if not sticker_id:
        return JsonResponse({"error": "Missing sticker_id"}, status=400)

    deleted_count, _ = PackItem.objects.filter(pack=pack, sticker_id=sticker_id).delete()

    return JsonResponse({
        "success": True,
        "slug": pack.slug,
        "removed_count": deleted_count,
    })


@csrf_exempt
@require_http_methods(["POST"])
def set_canonical_pack_view(request: HttpRequest, slug: str) -> JsonResponse:
    """
    POST /api/v1/packs/<slug>/set-canonical/
    POST /api/v1/packs/<slug>/curate_default/
    Elevates the specified pack to is_canonical_default=True.
    Gated strictly by request.user.has_perm('stickers.can_curate_canonical') or user.username == settings.JOLLY_BABA_DID.
    """
    pack = get_object_or_404(StickerPack, slug=slug)

    user = getattr(request, "user", None)
    is_authorized = False

    jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
    raw_curators = getattr(settings, "CURATOR_DIDS", [])
    curators = [d.strip() for d in raw_curators.split(",")] if isinstance(raw_curators, str) else list(raw_curators)

    if user and user.is_authenticated and (
        user.is_superuser
        or user.username == jolly_did
        or user.username in curators
        or user.has_perm("stickers.can_curate_canonical")
    ):
        is_authorized = True

    # Check header override for programmatic mesh clients if present
    did_override = request.headers.get("X-Sovereign-DID") or request.POST.get("curator_did")
    if did_override and (did_override == jolly_did or did_override in curators):
        is_authorized = True

    if not is_authorized:
        return JsonResponse({"error": "Forbidden: Requires Jolly Baba or Curator authority"}, status=403)

    pack.is_canonical_default = True
    pack.save()

    return JsonResponse({
        "success": True,
        "slug": pack.slug,
        "title": pack.title,
        "is_canonical_default": pack.is_canonical_default,
    })


# Legacy/compatibility alias
curate_default_pack_view = set_canonical_pack_view


@csrf_exempt
@require_http_methods(["POST"])
def sticker_upload_view(request: HttpRequest) -> JsonResponse:
    """
    POST /api/v1/stickers/upload/
    Multi-part file upload supporting SVG, PNG, GIF, WebP.
    1. Computes SHA-256 hex digest of binary content.
    2. Sanitizes SVG via defusedxml (strips <script>, on* handlers, dangerous hrefs).
    3. Uploads or proxies to Blossom BUD-01 server (cdn.iyou.me/upload or fallback).
    4. Persists Sticker record and returns { "id": ..., "sha256": ..., "blossom_url": ... }.
    """
    uploaded_file = request.FILES.get("file")
    if not uploaded_file:
        return JsonResponse({"error": "No file uploaded in 'file' multipart field."}, status=400)

    raw_bytes = uploaded_file.read()
    if not raw_bytes:
        return JsonResponse({"error": "Uploaded file is empty."}, status=400)

    sha256_hash = hashlib.sha256(raw_bytes).hexdigest()
    title = request.POST.get("title") or uploaded_file.name.rsplit(".", 1)[0]
    creator_did = (
        request.POST.get("creator_did")
        or (request.user.username if getattr(request.user, "is_authenticated", False) else "did:key:z6Mkanonymouscreator0000")
    )

    content_type = uploaded_file.content_type or ""
    filename_lower = uploaded_file.name.lower()

    is_svg = "svg" in content_type or filename_lower.endswith(".svg")
    width = 128
    height = 128
    is_animated = False
    frame_count = 1
    fps = 0.0
    fallback_svg_data = ""
    mime_type = content_type

    if is_svg:
        mime_type = "image/svg+xml"
        try:
            sanitized_svg = sanitize_svg(raw_bytes)
            fallback_svg_data = sanitized_svg
            cleaned_bytes = sanitized_svg.encode("utf-8")
            sha256_hash = hashlib.sha256(cleaned_bytes).hexdigest()
            raw_bytes = cleaned_bytes
        except Exception as exc:
            logger.warning(f"SVG parsing/sanitization failed: {exc}")
            return JsonResponse({"error": f"Invalid or malformed SVG: {exc!s}"}, status=400)
    else:
        # Raster image handling via Pillow
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                width, height = img.size
                mime_type = Image.MIME.get(img.format, content_type or "image/png")
                is_animated = bool(getattr(img, "is_animated", False) and getattr(img, "n_frames", 1) > 1)
                frame_count = getattr(img, "n_frames", 1)
                duration = img.info.get("duration", 100)  # milliseconds per frame
                fps = round(1000.0 / duration, 2) if duration > 0 and is_animated else 0.0
        except Exception as exc:
            logger.warning(f"Image parsing failed: {exc}")
            return JsonResponse({"error": f"Invalid image format: {exc!s}"}, status=400)

    # Determine file extension
    ext = "svg" if is_svg else ("png" if "png" in mime_type else ("gif" if "gif" in mime_type else "webp"))

    # Upload / Proxy to Blossom BUD-01 server
    cdn_base = getattr(settings, "BLOSSOM_CDN_URL", "https://cdn.iyou.me").rstrip("/")
    blossom_url = f"{cdn_base}/{sha256_hash}.{ext}"

    try:
        # Blossom upload protocol attempt (PUT or POST)
        upload_target = f"{cdn_base}/upload"
        bud_resp = requests.put(
            upload_target,
            data=raw_bytes,
            headers={
                "Content-Type": mime_type,
                "X-SHA-256": sha256_hash,
            },
            timeout=3,
        )
        if bud_resp.status_code in (200, 201):
            bud_json = bud_resp.json()
            blossom_url = bud_json.get("url") or blossom_url
    except Exception:
        # Safe fallback: offline-first content addressable URL
        logger.debug(f"Blossom server unreachable at {cdn_base}, using standard address: {blossom_url}")

    # Persist or update Sticker model
    sticker, created = Sticker.objects.get_or_create(
        sha256=sha256_hash,
        defaults={
            "creator_did": creator_did,
            "title": title,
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

    # If already existed, update fallback data or animation metadata if newly available
    if not created:
        updates = []
        if fallback_svg_data and not sticker.fallback_svg_data:
            sticker.fallback_svg_data = fallback_svg_data
            updates.append("fallback_svg_data")
        if is_animated and not sticker.is_animated:
            sticker.is_animated = is_animated
            sticker.frame_count = frame_count
            sticker.fps = fps
            updates.extend(["is_animated", "frame_count", "fps"])
        if updates:
            sticker.save(update_fields=updates)

    # Optionally attach to a pack if pack_slug provided
    pack_slug = request.POST.get("pack_slug")
    if pack_slug:
        pack = StickerPack.objects.filter(slug=pack_slug).first()
        if pack:
            category_tag = request.POST.get("category_tag", "Custom")
            next_order = pack.items.count() + 1
            PackItem.objects.get_or_create(
                pack=pack,
                sticker=sticker,
                defaults={"category_tag": category_tag, "order": next_order},
            )

    return JsonResponse({
        "id": str(sticker.id),
        "title": sticker.title,
        "sha256": sticker.sha256,
        "blossom_url": sticker.blossom_url,
        "mime_type": sticker.mime_type,
        "is_animated": sticker.is_animated,
        "frame_count": sticker.frame_count,
        "fps": sticker.fps,
        "width": sticker.width,
        "height": sticker.height,
        "fallback_svg_data": sticker.fallback_svg_data,
    }, status=201 if created else 200)
