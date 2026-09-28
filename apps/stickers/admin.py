from django.contrib import admin

from apps.stickers.models import PackItem, Sticker, StickerPack, UserPackSubscription


class PackItemInline(admin.TabularInline):
    model = PackItem
    extra = 1
    autocomplete_fields = ["sticker"]


@admin.register(Sticker)
class StickerAdmin(admin.ModelAdmin):
    list_display = ("sha256", "mime_type", "is_animated", "frame_count", "created_at")
    list_filter = ("is_animated", "mime_type", "created_at")
    search_fields = ("sha256", "creator_did")
    readonly_fields = ("sha256", "creator_did", "created_at", "updated_at")


@admin.register(StickerPack)
class StickerPackAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "owner_did", "is_public", "is_canonical_default", "created_at")
    list_filter = ("is_public", "is_canonical_default", "created_at")
    search_fields = ("title", "slug", "owner_did")
    readonly_fields = ("owner_did", "created_at", "updated_at")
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


@admin.register(PackItem)
class PackItemAdmin(admin.ModelAdmin):
    list_display = ("pack", "sticker", "display_order", "category_tag")
    list_filter = ("category_tag",)
    search_fields = ("pack__title", "sticker__sha256")


@admin.register(UserPackSubscription)
class UserPackSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("subscriber_did", "pack", "subscribed_at")
    search_fields = ("subscriber_did", "pack__title")
    readonly_fields = ("subscriber_did", "subscribed_at")

    def get_search_results(self, request, queryset, search_term):
        orig = self.search_fields
        try:
            self.search_fields = tuple("user_did" if f == "subscriber_did" else f for f in orig)
            return super().get_search_results(request, queryset, search_term)
        finally:
            self.search_fields = orig
