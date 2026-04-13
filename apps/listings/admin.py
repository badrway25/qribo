from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Listing, ListingImage


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    fields = ("image", "alt_text", "order")
    extra = 1


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "title_en",
        "slug",
        "provider",
        "listing_type",
        "state",
        "provider_state",
        "updated_at",
        "created_at",
    )
    list_filter = (
        "state",
        "listing_type",
        "provider__verification_state",
        "created_at",
    )
    search_fields = (
        "title_en",
        "title_fr",
        "title_it",
        "title_ar",
        "title_es",
        "slug",
        "provider__business_name",
        "provider__user__email",
    )
    autocomplete_fields = ("provider",)
    filter_horizontal = ("events", "categories")
    inlines = [ListingImageInline]
    prepopulated_fields = {"slug": ("title_en",)}
    list_select_related = ("provider", "provider__user")
    list_per_page = 50
    save_on_top = True
    date_hierarchy = "created_at"
    actions = ("publish_listings", "archive_listings")

    fieldsets = (
        (None, {"fields": ("provider", "slug", "state", "listing_type")}),
        ("Title", {"fields": ("title_fr", "title_it", "title_ar", "title_en", "title_es")}),
        ("Description", {"fields": ("description_fr", "description_it", "description_ar", "description_en", "description_es")}),
        ("Pricing", {"fields": ("price_amount", "currency_code")}),
        ("Taxonomy", {"fields": ("events", "categories")}),
    )

    @admin.display(description="Provider state", ordering="provider__verification_state")
    def provider_state(self, obj: Listing) -> str:
        return obj.provider.verification_state

    @admin.action(description="Publish selected listings (enforces preconditions)")
    def publish_listings(self, request, queryset):
        self._bulk_transition(request, queryset, Listing.State.PUBLISHED)

    @admin.action(description="Archive selected listings")
    def archive_listings(self, request, queryset):
        self._bulk_transition(request, queryset, Listing.State.ARCHIVED)

    def _bulk_transition(self, request, queryset, new_state: str) -> None:
        ok = skipped = 0
        for listing in queryset:
            try:
                listing.transition_to(new_state)
            except ValidationError:
                skipped += 1
            else:
                ok += 1
        self.message_user(
            request,
            f"{ok} listing(s) transitioned to {new_state}. {skipped} skipped (invalid transition or preconditions).",
            level=messages.SUCCESS if ok else messages.WARNING,
        )


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ("listing", "alt_text", "order", "created_at")
    list_filter = ("listing__state",)
    search_fields = ("listing__title_en", "alt_text")
    autocomplete_fields = ("listing",)
    list_select_related = ("listing",)
    list_per_page = 50
