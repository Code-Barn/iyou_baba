"""
Tests for Forge New Pack creation flow (StickerPackForm, pack_create view, slug generation, and access control).
"""

from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.stickers.models import StickerPack

User = get_user_model()


@pytest.fixture
def auth_user():
    user = User.objects.create(username="did:key:z6Mksomeuserdid123456789")
    user.set_unusable_password()
    user.save()
    return user


@pytest.mark.django_db
def test_pack_create_requires_auth(client):
    """Anonymous request to GET /packs/new/ redirects to login (/oidc/init/ or LOGIN_URL)."""
    url = reverse("stickers:pack_create")
    response = client.get(url)
    assert response.status_code == 302
    assert "/oidc/init/" in response.url or "/login/" in response.url


@pytest.mark.django_db
def test_pack_create_success(client, auth_user):
    """Authenticated user posting valid title, slug, description creates a StickerPack with owner_did == user.username, and redirects to /packs/<slug>/edit/."""
    client.force_login(auth_user)
    url = reverse("stickers:pack_create")
    data = {
        "title": "Cyber Vibes 2026",
        "slug": "cyber-vibes",
        "description": "Futuristic stickers for the mesh.",
        "is_public": "on",
    }
    response = client.post(url, data=data)
    assert response.status_code == 302
    assert response.url == reverse("stickers:pack_edit", kwargs={"slug": "cyber-vibes"})

    pack = StickerPack.objects.get(slug="cyber-vibes")
    assert pack.title == "Cyber Vibes 2026"
    assert pack.owner_did == auth_user.username
    assert pack.description == "Futuristic stickers for the mesh."
    assert pack.is_public is True
    assert pack.is_canonical_default is False


@pytest.mark.django_db
def test_pack_create_auto_slug(client, auth_user):
    """Omitting the slug auto-slugifies the title."""
    client.force_login(auth_user)
    url = reverse("stickers:pack_create")
    data = {
        "title": "Neon Dreams!",
        "slug": "",
        "description": "Cool neon graphics",
    }
    response = client.post(url, data=data)
    assert response.status_code == 302
    assert response.url == reverse("stickers:pack_edit", kwargs={"slug": "neon-dreams"})

    pack = StickerPack.objects.get(slug="neon-dreams")
    assert pack.title == "Neon Dreams!"
    assert pack.slug == "neon-dreams"
    assert pack.owner_did == auth_user.username


@pytest.mark.django_db
def test_pack_create_duplicate_slug_rejected(client, auth_user):
    """Posting a slug that already exists raises a form validation error and does not duplicate records."""
    StickerPack.objects.create(
        title="Existing Pack",
        slug="existing-pack",
        owner_did="did:key:z6Mkotheruser",
    )
    client.force_login(auth_user)
    url = reverse("stickers:pack_create")
    data = {
        "title": "New Pack With Duplicate Slug",
        "slug": "existing-pack",
        "description": "Should fail",
    }
    response = client.post(url, data=data)
    assert response.status_code == 200
    assert "form" in response.context
    form = response.context["form"]
    assert not form.is_valid()
    assert "slug" in form.errors
    assert "already taken" in form.errors["slug"][0]
    assert StickerPack.objects.filter(slug="existing-pack").count() == 1


@pytest.mark.django_db
def test_pack_create_canonical_always_false(client, auth_user):
    """Setting is_canonical_default through the create form is ignored/blocked for regular users."""
    client.force_login(auth_user)
    url = reverse("stickers:pack_create")
    data = {
        "title": "Attempted Canonical Pack",
        "slug": "attempted-canonical",
        "description": "Attempt to hijack canonical default",
        "is_canonical_default": "on",
    }
    response = client.post(url, data=data)
    assert response.status_code == 302
    pack = StickerPack.objects.get(slug="attempted-canonical")
    assert pack.is_canonical_default is False
