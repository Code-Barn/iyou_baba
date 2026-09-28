"""
Frontend views for iyou_baba sticker index, pack details, and foundry sandbox.
"""

from __future__ import annotations

import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import (
    Http404,
    HttpRequest,
    HttpResponse,
    HttpResponseForbidden,
    JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods, require_POST

from apps.stickers.forms import StickerPackForm
from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription


def _is_curator(user) -> bool:
    """Helper to check if user has sovereign curator privileges."""
    if not user.is_authenticated:
        return False
    jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
    raw_curators = getattr(settings, "CURATOR_DIDS", [])
    curators = [d.strip() for d in raw_curators.split(",")] if isinstance(raw_curators, str) else list(raw_curators)
    return (
        user.is_superuser
        or user.is_staff
        or user.username == jolly_did
        or user.username in curators
        or user.has_perm("stickers.can_curate_canonical")
    )


def index(request: HttpRequest) -> HttpResponse:
    """
    Three-tier discovery catalog:
    1. Spotlight Canonical Pack (is_canonical_default=True)
    2. Official Curated Volumes (with category-tag filtering)
    3. Community Packs & Personal Vault
    """
    user_did = request.user.username if request.user.is_authenticated else None

    # Resolve curator DIDs
    jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
    raw_curators = getattr(settings, "CURATOR_DIDS", [])
    curator_list = [d.strip() for d in raw_curators.split(",")] if isinstance(raw_curators, str) else list(raw_curators)
    known_roots = ["did:key:z6Mkjollybabacurator2026", "did:key:z6Mkjollybabacanonicalcuratorrootkey0001"]
    curator_dids = list(set(([jolly_did] if jolly_did else []) + curator_list + known_roots))
    curator_dids = [d for d in curator_dids if d]

    # Tier 1: Canonical Spotlight Pack
    spotlight_pack = (
        StickerPack.objects.filter(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .first()
    )

    # Tier 2: Official Volumes (Public packs owned by curators, excluding canonical spotlight)
    official_volumes = list(
        StickerPack.objects.filter(
            is_public=True,
            owner_did__in=curator_dids
        ).exclude(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .order_by("-created_at")
    )

    # Community Verified Packs (Public packs owned by regular users)
    community_packs = list(
        StickerPack.objects.filter(
            is_public=True
        ).exclude(owner_did__in=curator_dids)
        .exclude(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .order_by("-created_at")
    )

    # Backward-compatibility list for all public packs
    packs = (
        StickerPack.objects.filter(is_public=True)
        .prefetch_related("items__sticker")
        .order_by("-is_canonical_default", "-created_at")
    )

    # Tier 3: Authenticated Vault & Subscriptions
    my_vault_packs = []
    my_subscribed_packs = []
    subscribed_pack_ids = set()

    if user_did:
        my_vault_packs = list(
            StickerPack.objects.filter(owner_did=user_did)
            .prefetch_related("items__sticker")
            .order_by("-updated_at")
        )
        subscribed_pack_ids = set(
            UserPackSubscription.objects.filter(
                subscriber_did=user_did
            ).values_list("pack_id", flat=True)
        )
        my_subscribed_packs = list(
            StickerPack.objects.filter(id__in=subscribed_pack_ids)
            .exclude(owner_did=user_did)
            .prefetch_related("items__sticker")
            .order_by("-created_at")
        )

    # Extract distinct category tags across official volumes
    category_tags = set()
    for volume in official_volumes:
        tags = PackItem.objects.filter(pack=volume).values_list("category_tag", flat=True).distinct()
        category_tags.update(t for t in tags if t)

    total_stickers = Sticker.objects.count()

    context = {
        "spotlight_pack": spotlight_pack,
        "canonical_pack": spotlight_pack,
        "official_volumes": official_volumes,
        "community_packs": community_packs,
        "packs": packs,
        "my_vault_packs": my_vault_packs,
        "my_subscribed_packs": my_subscribed_packs,
        "subscribed_pack_ids": subscribed_pack_ids,
        "user_subscriptions": subscribed_pack_ids,
        "category_tags": sorted(category_tags),
        "total_stickers": total_stickers,
        "is_curator": _is_curator(request.user),
    }
    return render(request, "stickers/index.html", context)


@login_required
def pack_create(request: HttpRequest) -> HttpResponse:
    """
    Allow authenticated sovereign users to forge a new StickerPack.
    Upon creation, redirect directly to pack_edit for multi-file upload.
    """
    if request.method == "POST":
        form = StickerPackForm(request.POST)
        if form.is_valid():
            pack = form.save(commit=False)
            pack.owner_did = request.user.username  # DID string anchored to auth
            pack.is_canonical_default = False       # Only elevated curators can toggle canonical
            pack.save()
            messages.success(request, f"Sticker pack '{pack.title}' forged successfully! Add your stickers below.")
            return redirect("stickers:pack_edit", slug=pack.slug)
    else:
        form = StickerPackForm()

    return render(request, "stickers/pack_create.html", {"form": form})


@login_required
@require_POST
def pack_fork(request: HttpRequest, slug: str) -> HttpResponse:
    """
    Fork an existing public pack into the authenticated user's sovereign vault.
    Duplicates all PackItem associations and redirects to pack_edit.
    """
    source_pack = get_object_or_404(StickerPack, slug=slug)

    # Permission check: must be public, or owned by requester, or requester is curator
    if not source_pack.is_public and source_pack.owner_did != request.user.username and not _is_curator(request.user):
        raise Http404("Sticker pack not found or access denied.")

    # Generate a unique slug
    base_slug = slugify(f"{source_pack.slug}-fork")
    candidate_slug = base_slug
    counter = 1
    while StickerPack.objects.filter(slug=candidate_slug).exists():
        counter += 1
        candidate_slug = f"{base_slug}-{counter}"

    # Create the forked pack instance
    forked_pack = StickerPack.objects.create(
        title=f"{source_pack.title} (Fork)",
        slug=candidate_slug,
        description=source_pack.description,
        owner_did=request.user.username,
        is_public=False,  # default to private draft until user publishes
        is_canonical_default=False,
    )

    # Bulk clone PackItem relationships
    source_items = PackItem.objects.filter(pack=source_pack).select_related("sticker")
    new_items = [
        PackItem(
            pack=forked_pack,
            sticker=item.sticker,
            order=item.order,
            category_tag=item.category_tag,
        )
        for item in source_items
    ]
    PackItem.objects.bulk_create(new_items)

    messages.success(
        request,
        f"Successfully forked '{source_pack.title}' into your vault as '{forked_pack.title}'. Customize your stickers below!",
    )
    return redirect("stickers:pack_edit", slug=forked_pack.slug)


def pack_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """
    Individual pack detail page: Masonry grid of stickers, category tags,
    JSON API link, and curation actions for elevated curators.
    """
    pack = get_object_or_404(
        StickerPack.objects.prefetch_related("items__sticker"),
        slug=slug,
    )
    items = pack.items.all().select_related("sticker")
    categories = sorted({item.category_tag for item in items if item.category_tag})

    is_subscribed = False
    if request.user.is_authenticated:
        is_subscribed = UserPackSubscription.objects.filter(
            subscriber_did=request.user.username,
            pack=pack,
        ).exists()

    context = {
        "pack": pack,
        "items": items,
        "categories": categories,
        "is_subscribed": is_subscribed,
        "is_curator": _is_curator(request.user),
    }
    return render(request, "stickers/pack_detail.html", context)


@require_POST
def api_drawer_toggle(request: HttpRequest, did: str) -> JsonResponse:
    """
    Toggle subscription for a pack in a user's personal drawer.
    Accepts JSON body: {"pack_id": <int/uuid>} or {"slug": "<str>"}
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=401)

    if request.user.username != did:
        return JsonResponse({"error": "Forbidden: DID mismatch"}, status=403)

    try:
        data = json.loads(request.body.decode("utf-8")) if request.body else {}
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    pack_id = data.get("pack_id")
    slug = data.get("slug") or data.get("pack_slug")

    if pack_id:
        try:
            pack = get_object_or_404(StickerPack, id=pack_id)
        except Exception:
            if slug:
                pack = get_object_or_404(StickerPack, slug=slug)
            else:
                raise
    elif slug:
        pack = get_object_or_404(StickerPack, slug=slug)
    else:
        return JsonResponse({"error": "pack_id or slug required"}, status=400)

    sub = UserPackSubscription.objects.filter(subscriber_did=did, pack=pack).first()
    if sub:
        sub.delete()
        subscribed = False
    else:
        UserPackSubscription.objects.create(subscriber_did=did, pack=pack)
        subscribed = True

    total_subscribers = UserPackSubscription.objects.filter(pack=pack).count()

    return JsonResponse({
        "success": True,
        "subscribed": subscribed,
        "pack_id": pack.id,
        "pack_slug": pack.slug,
        "total_subscribers": total_subscribers,
    })


def foundry(request: HttpRequest) -> HttpResponse:
    """
    Interactive Konva-based testing stage for stickers, scale/rotation transforms,
    and omggif animation scrubbing.
    """
    user_did = request.user.username if request.user.is_authenticated else None

    # 1. Fetch accessible packs
    canonical_pack = StickerPack.objects.filter(is_canonical_default=True).first()

    owned_packs = []
    subscribed_packs = []
    if user_did:
        owned_packs = list(StickerPack.objects.filter(owner_did=user_did))
        sub_pack_ids = UserPackSubscription.objects.filter(
            subscriber_did=user_did
        ).values_list("pack_id", flat=True)
        subscribed_packs = list(
            StickerPack.objects.filter(id__in=sub_pack_ids).exclude(owner_did=user_did)
        )

    public_packs = list(
        StickerPack.objects.filter(is_public=True)
        .exclude(is_canonical_default=True)
        .exclude(owner_did=user_did if user_did else "")
    )

    # 2. Resolve requested or default pack
    selected_slug = request.GET.get("pack")
    initial_pack = None
    if selected_slug:
        initial_pack = StickerPack.objects.filter(slug=selected_slug).first()
        # Verify access if private
        if (
            initial_pack
            and not initial_pack.is_public
            and initial_pack.owner_did != user_did
            and not _is_curator(request.user)
        ):
            initial_pack = None

    if not initial_pack:
        initial_pack = (
            canonical_pack
            or (owned_packs[0] if owned_packs else None)
            or (public_packs[0] if public_packs else None)
        )

    # 3. Pre-load initial pack stickers
    initial_stickers = []
    if initial_pack:
        items = (
            PackItem.objects.filter(pack=initial_pack)
            .select_related("sticker")
            .order_by("order")
        )
        initial_stickers = [item.sticker for item in items]

    context = {
        "canonical_pack": canonical_pack,
        "owned_packs": owned_packs,
        "subscribed_packs": subscribed_packs,
        "public_packs": public_packs,
        "initial_pack": initial_pack,
        "initial_stickers": initial_stickers,
    }
    return render(request, "stickers/foundry.html", context)


def pack_edit(request: HttpRequest, slug: str) -> HttpResponse:
    """
    Pack Curation Foundry: Batch drag & drop uploader, visual sequence reordering,
    sticker removal, and sovereign curator default promotion.
    """
    pack = get_object_or_404(
        StickerPack.objects.prefetch_related("items__sticker"),
        slug=slug,
    )
    user = request.user
    if not user.is_authenticated:
        return HttpResponseForbidden("Authentication required to access Pack Foundry.")

    is_owner = (user.username == pack.owner_did)
    is_curator = _is_curator(user)

    if not (is_owner or is_curator):
        return HttpResponseForbidden("Forbidden: Only pack owners or curators can edit this pack.")

    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        is_public = request.POST.get("is_public") == "on"
        if is_public and not is_curator and not pack.is_public:
            is_public = False
            messages.warning(
                request,
                "This pack is available via direct permalink. Global catalog discovery requires curator verification.",
            )
        if title:
            pack.title = title
        pack.description = description
        pack.is_public = is_public
        pack.save(update_fields=["title", "description", "is_public", "updated_at"])
        return redirect("stickers:pack_edit", slug=pack.slug)

    items = pack.items.all().select_related("sticker").order_by("order", "id")
    context = {
        "pack": pack,
        "items": items,
        "is_owner": is_owner,
        "is_curator": is_curator,
    }
    return render(request, "stickers/pack_edit.html", context)



def plugin_demo(request: HttpRequest) -> HttpResponse:
    """
    Interactive test harness and live sandbox for the universal BabaStickerDrawer egress plugin.
    Demonstrates satellite integration (e.g. for iyou_draw).
    """
    canonical_pack = (
        StickerPack.objects.filter(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .first()
    )
    return render(request, "stickers/plugin_demo.html", {"canonical_pack": canonical_pack})


@login_required
@require_POST
def pack_visibility_toggle(request: HttpRequest, slug: str) -> HttpResponse:
    """
    Toggle visibility of a pack between private draft (is_public=False)
    and public catalog listing (is_public=True).
    Restricted to pack owner (request.user.username) or elevated curators.
    Curators can publish globally (is_public=True).
    Non-curator owners can unpublish (is_public=False) or share via unlisted direct permalink.
    """
    pack = get_object_or_404(StickerPack, slug=slug)

    is_owner = (pack.owner_did == request.user.username)
    is_curator = _is_curator(request.user)

    if not (is_owner or is_curator):
        raise Http404("Sticker pack not found or access denied.")

    if not pack.is_public:
        # Attempting to publish
        if not is_curator:
            pack.is_public = False
            pack.save(update_fields=["is_public", "updated_at"])
            messages.warning(
                request,
                "This pack is available via direct permalink. Global catalog discovery requires curator verification.",
            )
        else:
            pack.is_public = True
            pack.save(update_fields=["is_public", "updated_at"])
            messages.success(request, f"Pack '{pack.title}' has been published to the public catalog.")
    else:
        # Currently public: allow owner or curator to unpublish back to private
        pack.is_public = False
        pack.save(update_fields=["is_public", "updated_at"])
        messages.success(request, f"Pack '{pack.title}' has been moved to your private drafts.")

    # Redirect back to referring page (edit desk or detail view)
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect("stickers:pack_edit", slug=pack.slug)


@login_required
@require_POST
def pack_item_remove(request: HttpRequest, slug: str, item_id: int) -> HttpResponse:
    """
    Remove an individual sticker from a pack.
    Permitted for pack owner or elevated curators.
    Does not delete the underlying Sticker entity.
    """
    pack = get_object_or_404(StickerPack, slug=slug)
    if pack.owner_did != request.user.username and not _is_curator(request.user):
        raise Http404("Access denied.")

    item = get_object_or_404(PackItem, id=item_id, pack=pack)
    item.delete()

    messages.success(request, "Sticker removed from pack.")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect("stickers:pack_edit", slug=pack.slug)


@login_required
@require_POST
def sticker_purge(request: HttpRequest, sha256: str) -> HttpResponse:
    """
    Nuclear purge of a sticker across the entire vault.
    Strictly restricted to elevated curators (Jolly Baba / CURATOR_DIDS).
    """
    if not _is_curator(request.user):
        raise Http404("Curator authority required.")

    sticker = get_object_or_404(Sticker, sha256=sha256)
    pack_count = PackItem.objects.filter(sticker=sticker).count()
    sticker.delete()  # Cascades to all PackItem associations

    messages.warning(
        request,
        f"Sticker {sha256[:12]}... was permanently purged from the vault and unlinked from {pack_count} packs.",
    )

    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect("stickers:index")


@require_http_methods(["GET", "OPTIONS", "HEAD"])
def api_user_drawer(request: HttpRequest, did: str) -> HttpResponse:
    """
    Public egress API returning all sticker packs currently bookmarked
    in a user's personal drawer (plus canonical default packs).
    Includes CORS and Private Network Access (PNA) headers.
    """
    if request.method == "OPTIONS":
        response = HttpResponse()
        response["Access-Control-Allow-Origin"] = "*"
        response["Access-Control-Allow-Methods"] = "GET, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
        response["Access-Control-Allow-Private-Network"] = "true"
        return response

    # 1. Fetch subscribed packs for this DID
    subscribed_pack_ids = UserPackSubscription.objects.filter(
        subscriber_did=did
    ).values_list("pack_id", flat=True)

    packs = list(StickerPack.objects.filter(id__in=subscribed_pack_ids))

    # If requester is not the owner or curator, exclude non-public packs
    is_owner = request.user.is_authenticated and request.user.username == did
    if not is_owner and not _is_curator(request.user):
        packs = [p for p in packs if p.is_public]

    # If the user has no explicit subscriptions, include the canonical default pack
    if not packs:
        canonical = StickerPack.objects.filter(is_canonical_default=True).first()
        if canonical:
            packs = [canonical]

    pack_data = []
    for pack in packs:
        items = PackItem.objects.filter(pack=pack).select_related("sticker").order_by("order")
        stickers = []
        for item in items:
            s = item.sticker
            stickers.append({
                "sha256": s.sha256,
                "mime_type": s.mime_type,
                "blossom_url": s.blossom_url,
                "fallback_svg": s.fallback_svg_data,
                "width": s.width,
                "height": s.height,
                "is_animated": s.is_animated,
                "frame_count": s.frame_count,
                "fps": s.fps,
                "category": item.category_tag,
            })
        pack_data.append({
            "id": str(pack.id),
            "title": pack.title,
            "slug": pack.slug,
            "description": pack.description,
            "owner_did": pack.owner_did,
            "is_canonical": pack.is_canonical_default,
            "sticker_count": len(stickers),
            "stickers": stickers,
        })

    response = JsonResponse({
        "did": did,
        "user_did": did,
        "total_packs": len(pack_data),
        "subscribed_packs_count": len(pack_data),
        "packs": pack_data,
    })
    response["Access-Control-Allow-Origin"] = "*"
    response["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
    response["Access-Control-Allow-Private-Network"] = "true"
    return response

