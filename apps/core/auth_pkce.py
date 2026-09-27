"""
auth_pkce.py — Sovereign Secretless PKCE (S256) Authentication Engine for iyou_baba.

Relying Party authenticates via iyou_idp without client_secret per RFC 7636.
Identity is anchored strictly to the 'sub' claim (did:key:z6Mk...).
Implements the Jolly Baba Authority Pattern for elevated sovereign curators.
"""

from __future__ import annotations

import base64
import hashlib
import logging
import secrets
from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.models import Permission

logger = logging.getLogger(__name__)


def generate_code_verifier(length: int = 64) -> str:
    """
    Return a cryptographically secure, URL-safe random string for PKCE code verifier.
    RFC 7636 section 4.1 mandates length between 43 and 128 characters.
    """
    if not (43 <= length <= 128):
        raise ValueError(f"code_verifier length must be between 43 and 128, got {length}")
    return secrets.token_urlsafe(length)


def compute_code_challenge(verifier: str) -> str:
    """
    BASE64URL(SHA256(verifier)) — RFC 7636 S256 code challenge computation.
    Trailing '=' padding is stripped.
    """
    digest = hashlib.sha256(verifier.encode("utf-8")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("utf-8")
    return challenge.rstrip("=")


class PKCEAuthenticationBackend(BaseBackend):
    """
    Secretless PKCE Authentication Backend anchoring identity to the DID 'sub' claim.
    Elevates sovereign curators according to the Jolly Baba Authority Pattern.
    """

    def authenticate(
        self,
        request: Any = None,
        id_token_claims: dict[str, Any] | None = None,
        sub: str | None = None,
        **kwargs: Any,
    ):
        """
        Authenticate user based on DID sub claim from verified ID token.
        Zero Usable Passwords: User instances always have unusable passwords.
        """
        did = sub or (id_token_claims.get("sub") if id_token_claims else None)
        if not did or not isinstance(did, str) or not did.strip():
            logger.warning("Authentication failed: No valid DID sub claim provided.")
            return None

        did = did.strip()
        user_model = get_user_model()

        user, created = user_model.objects.get_or_create(username=did)
        user.set_unusable_password()

        # Elevate sovereign curators based on Jolly Baba Authority Pattern
        jolly_did = getattr(settings, "JOLLY_BABA_DID", "")
        raw_curators = getattr(settings, "CURATOR_DIDS", [])
        if isinstance(raw_curators, str):
            curator_dids = [d.strip() for d in raw_curators.split(",") if d.strip()]
        else:
            curator_dids = list(raw_curators)

        is_jolly_baba = bool(jolly_did and did == jolly_did)
        is_curator = bool(did in curator_dids)

        fields_to_update = ["password"]

        if is_jolly_baba:
            user.is_staff = True
            user.is_superuser = True
            fields_to_update.extend(["is_staff", "is_superuser"])
        elif is_curator:
            user.is_staff = True
            fields_to_update.append("is_staff")

        # Save user: only update specific fields to avoid demoting existing credentials
        if created:
            user.save()
        else:
            user.save(update_fields=list(set(fields_to_update)))

        # Assign can_curate_canonical model permission for curators and Jolly Baba
        if is_jolly_baba or is_curator:
            self._assign_curator_permission(user)

        return user

    def _assign_curator_permission(self, user):
        """
        Assign can_curate_canonical permission to the elevated user.
        """
        try:
            perm = Permission.objects.filter(
                codename="can_curate_canonical",
                content_type__app_label="stickers",
            ).first()
            if not perm:
                perm = Permission.objects.filter(codename="can_curate_canonical").first()

            if perm and not user.user_permissions.filter(pk=perm.pk).exists():
                user.user_permissions.add(perm)
        except Exception as exc:
            logger.debug(f"Permission assignment deferred or failed: {exc}")

    def get_user(self, user_id):
        user_model = get_user_model()
        try:
            return user_model.objects.get(pk=user_id)
        except user_model.DoesNotExist:
            return None
