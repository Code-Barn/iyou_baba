"""
Tests for PKCEAuthenticationBackend and sovereign curator elevation (Jolly Baba Authority Pattern).
Verifies secretless PKCE, zero usable passwords, and DID authority mapping.
"""

import pytest
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model

from apps.core.auth_pkce import compute_code_challenge, generate_code_verifier


@pytest.mark.django_db
class TestSovereignAuthAndElevation:
    def test_pkce_crypto_helpers(self):
        verifier = generate_code_verifier(64)
        assert len(verifier) >= 43
        assert len(verifier) <= 128

        challenge = compute_code_challenge(verifier)
        assert len(challenge) > 0
        assert "=" not in challenge  # Trailing padding stripped per RFC 7636

    def test_jolly_baba_did_elevation(self):
        """
        Verify that authenticating with JOLLY_BABA_DID elevates the user to
        staff, superuser, with unusable password and can_curate_canonical permission.
        """
        jolly_did = settings.JOLLY_BABA_DID
        user = authenticate(None, sub=jolly_did)

        assert user is not None
        assert user.username == jolly_did
        assert user.is_staff is True
        assert user.is_superuser is True
        assert user.has_usable_password() is False
        assert user.has_perm("stickers.can_curate_canonical") is True

    def test_curator_did_elevation(self):
        """
        Verify that authenticating with a DID in CURATOR_DIDS elevates the user to
        staff with unusable password and can_curate_canonical permission, but NOT superuser.
        """
        curator_did = "did:key:z6Mksecondarycuratorkey0002"
        # Temporarily ensure curator_did is in settings.CURATOR_DIDS
        curators = list(settings.CURATOR_DIDS)
        if curator_did not in curators:
            curators.append(curator_did)
        settings.CURATOR_DIDS = curators

        user = authenticate(None, sub=curator_did)

        assert user is not None
        assert user.username == curator_did
        assert user.is_staff is True
        assert user.is_superuser is False
        assert user.has_usable_password() is False
        assert user.has_perm("stickers.can_curate_canonical") is True

    def test_regular_mesh_user_did(self):
        """
        Verify that authenticating with an ordinary DID creates a standard unprivileged user.
        """
        regular_did = "did:key:z6Mkordinarycitizen000000000001"
        user = authenticate(None, sub=regular_did)

        assert user is not None
        assert user.username == regular_did
        assert user.is_staff is False
        assert user.is_superuser is False
        assert user.has_usable_password() is False
        assert user.has_perm("stickers.can_curate_canonical") is False

    def test_no_automatic_demotion(self):
        """
        Verify that credentials are not automatically demoted if an existing user re-authenticates.
        """
        user_model = get_user_model()
        user = user_model.objects.create(
            username="did:key:z6Mkescalateduser0001",
            is_staff=True,
            is_superuser=True,
        )
        user.set_unusable_password()
        user.save()

        # Re-authenticate as regular DID
        re_authed = authenticate(None, sub="did:key:z6Mkescalateduser0001")
        assert re_authed.is_staff is True
        assert re_authed.is_superuser is True

    def test_oidc_init_url_and_proxy_ssl_header(self, client):
        """
        Verify that oidc_init constructs the redirect URL with:
        - client_id == 'iyou-baba-satellite-client'
        - redirect_uri uses https scheme when behind reverse proxy with X-Forwarded-Proto: https
        - scope == 'openid profile email'
        - trailing slash on callback url
        """
        from urllib.parse import parse_qs, urlparse

        assert settings.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
        assert settings.OIDC_RP_CLIENT_ID == "iyou-baba-satellite-client"

        response = client.get(
            "/oidc/init/",
            HTTP_HOST="baba.iyou.me",
            HTTP_X_FORWARDED_PROTO="https",
        )
        assert response.status_code == 302
        parsed_url = urlparse(response.url)
        params = parse_qs(parsed_url.query)

        assert params["client_id"] == ["iyou-baba-satellite-client"]
        assert params["scope"] == ["openid profile email"]
        assert params["redirect_uri"] == ["https://baba.iyou.me/oidc/callback/"]
        assert "code_challenge" in params
        assert "state" in params

