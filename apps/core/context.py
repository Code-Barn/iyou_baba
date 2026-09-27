"""
Context processors for iyou_baba templates.
Provides ecosystem metadata, active identity DIDs, and curator flags.
"""

from django.conf import settings


def baba_context_processor(request):
    """
    Exposes app metadata, DID identity details, and curator flags to templates.
    """
    user = getattr(request, "user", None)
    is_authenticated = bool(user and user.is_authenticated)

    jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
    raw_curators = getattr(settings, "CURATOR_DIDS", [])
    if isinstance(raw_curators, str):
        curator_dids = [d.strip() for d in raw_curators.split(",") if d.strip()]
    else:
        curator_dids = list(raw_curators)

    is_jolly = bool(is_authenticated and user.username == jolly_did)
    is_curator_list = bool(is_authenticated and user.username in curator_dids)
    has_curate_perm = bool(
        is_authenticated
        and (
            user.is_superuser
            or user.has_perm("stickers.can_curate_canonical")
            or is_jolly
            or is_curator_list
        )
    )

    return {
        "APP_SLUG": "baba",
        "APP_NAME": "iyou_baba",
        "APP_DOMAIN": "baba.iyou.me",
        "ACCENT_COLOR": "blue",
        "BLOSSOM_CDN_URL": getattr(settings, "BLOSSOM_CDN_URL", "https://cdn.iyou.me"),
        "JOLLY_BABA_DID": jolly_did,
        "CURATOR_DIDS": curator_dids,
        "is_jolly_baba": is_jolly,
        "is_curator": has_curate_perm,
        "current_session_did": user.username if is_authenticated else "",
        "user_display_label": user.username if is_authenticated else "",
    }
