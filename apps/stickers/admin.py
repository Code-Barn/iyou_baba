from django.contrib import admin

from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription


class PackItemInline(admin.TabularInline):
    model = PackItem
    extra = 1
    autocomplete_fields = ["sticker"]


@admin.register(Sticker)
class StickerAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "creator_did",
        "sha256_short",
        "mime_type",
        "is_animated",
        "frame_count",
        "fps",
        "created_at",
    )
    search_fields = ("title", "creator_did", "sha256")
    list_filter = ("mime_type", "is_animated", "created_at")

    @admin.display(description="SHA256")
    def sha256_short(self, obj):
        return f"{obj.sha256[:10]}..." if obj.sha256 else "-"


@admin.register(StickerPack)
class StickerPackAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "owner_did", "is_public", "is_canonical_default", "created_at")
    list_filter = ("is_public", "is_canonical_default", "created_at")
    search_fields = ("title", "slug", "owner_did")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PackItemInline]
    actions = ["mark_canonical"]

    @admin.action(description="Mark selected pack as canonical default")
    def mark_canonical(self, request, queryset):
        pack = queryset.first()
        if pack:
            pack.is_canonical_default = True
            pack.save()
            self.message_user(request, f"Pack '{pack.title}' set as canonical default.")


@admin.register(UserPackSubscription)
class UserPackSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user_did", "pack", "is_active_in_drawer", "created_at")
    search_fields = ("user_did", "pack__title", "pack__slug")
    list_filter = ("is_active_in_drawer", "created_at")
