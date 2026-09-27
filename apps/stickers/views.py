"""
Frontend views for iyou_baba sticker index, pack details, and foundry sandbox.
"""

from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from apps.stickers.forms import StickerPackForm
from apps.stickers.models import Sticker, StickerPack, UserPackSubscription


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
    Main landing page: Visual showcase of sticker packs, search & category filters,
    canonical banner, and quick-drawer activation.
    """
    canonical_pack = (
        StickerPack.objects.filter(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .first()
    )
    packs = (
        StickerPack.objects.filter(is_public=True)
        .prefetch_related("items__sticker")
        .order_by("-is_canonical_default", "-created_at")
    )
    total_stickers = Sticker.objects.count()

    user = request.user
    user_subscriptions = set()
    if user.is_authenticated:
        user_subscriptions = set(
            UserPackSubscription.objects.filter(
                user_did=user.username,
                is_active_in_drawer=True,
            ).values_list("pack_id", flat=True)
        )

    context = {
        "canonical_pack": canonical_pack,
        "packs": packs,
        "total_stickers": total_stickers,
        "user_subscriptions": user_subscriptions,
        "is_curator": _is_curator(user),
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
            user_did=request.user.username,
            pack=pack,
            is_active_in_drawer=True,
        ).exists()

    context = {
        "pack": pack,
        "items": items,
        "categories": categories,
        "is_subscribed": is_subscribed,
        "is_curator": _is_curator(request.user),
    }
    return render(request, "stickers/pack_detail.html", context)


def foundry(request: HttpRequest) -> HttpResponse:
    """
    The Sticker Foundry: Interactive Konva-powered scratchpad to test sticker drag,
    scale, and rotate, plus quick multi-format upload workbench.
    """
    canonical_pack = (
        StickerPack.objects.filter(is_canonical_default=True)
        .prefetch_related("items__sticker")
        .first()
    )
    recent_stickers = Sticker.objects.all().order_by("-created_at")[:24]

    context = {
        "canonical_pack": canonical_pack,
        "recent_stickers": recent_stickers,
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
        if title:
            pack.title = title
        pack.description = description
        pack.is_public = is_public
        pack.save(update_fields=["title", "description", "is_public"])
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
