"""
Data models for iyou_baba sovereign sticker vault and pack index.
"""

from __future__ import annotations

import uuid

from django.db import models, transaction


class Sticker(models.Model):
    """
    Individual content-addressed sticker asset.
    Content is hashed via SHA-256 and hosted on Blossom BUD-01 or cached with inline fallback.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator_did = models.CharField(max_length=255, db_index=True)
    title = models.CharField(max_length=120)
    sha256 = models.CharField(max_length=64, db_index=True)
    blossom_url = models.URLField(max_length=500)
    fallback_svg_data = models.TextField(
        blank=True,
        help_text="Sanitized inline SVG for instant local rendering",
    )
    mime_type = models.CharField(max_length=64, default="image/svg+xml")
    width = models.PositiveIntegerField(default=128)
    height = models.PositiveIntegerField(default=128)
    is_animated = models.BooleanField(default=False)
    frame_count = models.PositiveIntegerField(default=1)
    fps = models.FloatField(default=0.0, help_text="Frames per second if animated")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Sticker"
        verbose_name_plural = "Stickers"

    def __str__(self) -> str:
        return f"{self.title} ({self.sha256[:8]})"


class StickerPack(models.Model):
    """
    Curated collection of stickers.
    Supports a single canonical default pack serving ecosystem satellites like iyou_draw.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner_did = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=140, unique=True)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=True)
    is_canonical_default = models.BooleanField(default=False)
    stickers = models.ManyToManyField(
        Sticker,
        through="PackItem",
        related_name="packs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_canonical_default", "-created_at"]
        verbose_name = "Sticker Pack"
        verbose_name_plural = "Sticker Packs"
        permissions = [
            ("can_curate_canonical", "Can curate canonical default pack"),
        ]

    def __str__(self) -> str:
        canonical_tag = " [CANONICAL]" if self.is_canonical_default else ""
        return f"{self.title} ({self.slug}){canonical_tag}"

    def save(self, *args, **kwargs):
        """
        Enforce canonical exclusivity: setting is_canonical_default=True atomically
        de-flags any existing canonical pack.
        """
        with transaction.atomic():
            if self.is_canonical_default:
                qs = StickerPack.objects.filter(is_canonical_default=True)
                if self.pk:
                    qs = qs.exclude(pk=self.pk)
                qs.update(is_canonical_default=False)
            super().save(*args, **kwargs)


class PackItem(models.Model):
    """
    Through-model joining StickerPack and Sticker with sorting and categories.
    """

    pack = models.ForeignKey(
        StickerPack,
        on_delete=models.CASCADE,
        related_name="items",
    )
    sticker = models.ForeignKey(
        Sticker,
        on_delete=models.CASCADE,
        related_name="pack_items",
    )
    order = models.PositiveIntegerField(default=0)
    category_tag = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["pack", "sticker"],
                name="unique_pack_sticker",
            )
        ]
        verbose_name = "Pack Item"
        verbose_name_plural = "Pack Items"

    def __str__(self) -> str:
        return f"{self.pack.slug} -> {self.sticker.title} (#{self.order})"

    @property
    def display_order(self) -> int:
        """Alias for order field to align with ecosystem sequencing terminology."""
        return self.order

    @display_order.setter
    def display_order(self, value: int) -> None:
        self.order = value


class UserPackSubscriptionQuerySet(models.QuerySet):
    def filter(self, *args, **kwargs):
        if "subscriber_did" in kwargs:
            kwargs["user_did"] = kwargs.pop("subscriber_did")
        return super().filter(*args, **kwargs)

    def create(self, **kwargs):
        if "subscriber_did" in kwargs and "user_did" not in kwargs:
            kwargs["user_did"] = kwargs.pop("subscriber_did")
        return super().create(**kwargs)


class UserPackSubscription(models.Model):
    """
    User drawer subscription tracking which packs are active in a sovereign user's drawer.
    """

    user_did = models.CharField(max_length=255, db_index=True)
    pack = models.ForeignKey(
        StickerPack,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    is_active_in_drawer = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserPackSubscriptionQuerySet.as_manager()

    def __init__(self, *args, **kwargs):
        if "subscriber_did" in kwargs and "user_did" not in kwargs:
            kwargs["user_did"] = kwargs.pop("subscriber_did")
        super().__init__(*args, **kwargs)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user_did", "pack"],
                name="unique_user_pack_subscription",
            )
        ]
        verbose_name = "User Pack Subscription"
        verbose_name_plural = "User Pack Subscriptions"

    def __str__(self) -> str:
        return f"{self.user_did} -> {self.pack.slug} (active={self.is_active_in_drawer})"

    @property
    def subscriber_did(self) -> str:
        """Alias for user_did to align with subscriber identity terminology."""
        return self.user_did

    @property
    def subscribed_at(self):
        """Alias for created_at representing the timestamp of pack subscription."""
        return self.created_at
