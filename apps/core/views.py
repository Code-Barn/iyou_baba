"""
Authentication views for secretless PKCE OIDC and session management.
"""

from __future__ import annotations

import base64
import json
import logging
import secrets
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from apps.core.auth_pkce import compute_code_challenge, generate_code_verifier

logger = logging.getLogger(__name__)


def oidc_init(request: HttpRequest) -> HttpResponse:
    """
    Initiates Secretless PKCE authorization flow with iyou_idp.
    In debug mode, allows quick DID simulation for local development testing.
    """
    # Allow simulated DID login in DEBUG mode for local development
    simulated_did = request.GET.get("simulated_did")
    if settings.DEBUG and simulated_did:
        user = authenticate(request, sub=simulated_did)
        if user:
            login(request, user)
            next_url = request.GET.get("next", settings.LOGIN_REDIRECT_URL)
            return redirect(next_url)

    code_verifier = generate_code_verifier(64)
    code_challenge = compute_code_challenge(code_verifier)
    state = secrets.token_urlsafe(32)

    request.session["pkce_code_verifier"] = code_verifier
    request.session["oidc_state"] = state
    request.session["oidc_login_next"] = request.GET.get("next", settings.LOGIN_REDIRECT_URL)
    request.session.modified = True

    callback_name = getattr(settings, "OIDC_AUTHENTICATION_CALLBACK_URL", "oidc_callback")
    callback_url = request.build_absolute_uri(reverse(callback_name))

    params = {
        "client_id": settings.OIDC_RP_CLIENT_ID,
        "response_type": "code",
        "scope": getattr(settings, "OIDC_RP_SCOPES", "openid profile email"),
        "redirect_uri": callback_url,
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }

    auth_url = f"{settings.IDP_AUTH_URL}?{urlencode(params)}"
    return HttpResponseRedirect(auth_url)


def oidc_callback(request: HttpRequest) -> HttpResponse:
    """
    Handles authorization callback, exchanges code & verifier for tokens, and logs in user.
    """
    code = request.GET.get("code")
    error = request.GET.get("error")
    next_url = request.session.pop("oidc_login_next", settings.LOGIN_REDIRECT_URL)

    if error:
        logger.error(f"OIDC authorization failed with error: {error}")
        return redirect(settings.LOGIN_REDIRECT_URL)

    # Allow debug sub bypass if requested in development
    sub = request.GET.get("sub")
    if not code and sub and settings.DEBUG:
        user = authenticate(request, sub=sub)
        if user:
            login(request, user)
        return redirect(next_url)

    if not code:
        return redirect(settings.LOGIN_REDIRECT_URL)

    code_verifier = request.session.pop("pkce_code_verifier", None)
    callback_name = getattr(settings, "OIDC_AUTHENTICATION_CALLBACK_URL", "oidc_callback")
    callback_url = request.build_absolute_uri(reverse(callback_name))

    # Exchange code for tokens via PKCE without client_secret
    token_payload = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": callback_url,
        "client_id": settings.OIDC_RP_CLIENT_ID,
        "code_verifier": code_verifier,
    }

    try:
        token_resp = requests.post(
            settings.IDP_TOKEN_URL,
            data=token_payload,
            timeout=10,
            headers={"Accept": "application/json"},
        )
        if token_resp.status_code == 200:
            token_data = token_resp.json()
            id_token = token_data.get("id_token")
            extracted_sub = None

            # Attempt unverified JWT payload decode to extract 'sub' DID
            if id_token and "." in id_token:
                parts = id_token.split(".")
                if len(parts) >= 2:
                    payload_b64 = parts[1]
                    # Fix padding
                    payload_b64 += "=" * ((4 - len(payload_b64) % 4) % 4)
                    payload_json = base64.urlsafe_b64decode(payload_b64.encode("utf-8"))
                    claims = json.loads(payload_json)
                    extracted_sub = claims.get("sub")

            # Fallback to userinfo endpoint if sub not yet resolved
            access_token = token_data.get("access_token")
            if not extracted_sub and access_token:
                userinfo_resp = requests.get(
                    settings.IDP_USERINFO_URL,
                    headers={"Authorization": f"Bearer {access_token}"},
                    timeout=5,
                )
                if userinfo_resp.status_code == 200:
                    claims = userinfo_resp.json()
                    extracted_sub = claims.get("sub")

            if extracted_sub:
                user = authenticate(request, sub=extracted_sub)
                if user:
                    login(request, user)
    except Exception:
        logger.exception("Error exchanging PKCE code")

    return redirect(next_url)


@require_http_methods(["GET", "POST"])
def oidc_logout(request: HttpRequest) -> HttpResponse:
    """
    Logs out the user, flushes the isolated baba_sessionid session, and redirects to root.
    """
    logout(request)
    return redirect(getattr(settings, "LOGOUT_REDIRECT_URL", "/"))


def dashboard_redirect(request: HttpRequest) -> HttpResponseRedirect:
    """
    Omni-Social compatibility route for Layer 1 {% url 'dashboard' %}.
    Redirects the user to the sovereign profile and settings editor on iyou_wun.
    """
    wun_url = getattr(settings, "WUN_BASE_URL", "https://wun.iyou.me")
    return HttpResponseRedirect(f"{wun_url.rstrip('/')}/dashboard")


def health_check(request: HttpRequest) -> JsonResponse:
    """Lightweight unauthenticated probe for K3s liveness and readiness."""
    return JsonResponse({
        "status": "ok",
        "app": "baba",
        "service": "iyou_baba",
        "version": "1.0",
    })


