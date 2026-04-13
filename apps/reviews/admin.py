from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "rating",
        "status",
        "customer",
        "provider",
        "listing",
        "created_at",
    )
    list_filter = ("status", "rating", "created_at", "provider__verification_state")
    search_fields = (
        "customer__email",
        "provider__business_name",
        "listing__title_en",
        "listing__slug",
        "body",
    )
    autocomplete_fields = ("customer", "provider", "listing")
    list_select_related = ("customer", "provider", "listing")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    list_per_page = 50
    save_on_top = True
    actions = ("publish_reviews", "hide_reviews")

    fieldsets = (
        (None, {"fields": ("customer", "provider", "listing", "status")}),
        ("Content", {"fields": ("rating", "body")}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )

    @admin.action(description="Publish selected reviews")
    def publish_reviews(self, request, queryset):
        self._bulk_transition(request, queryset, Review.Status.PUBLISHED)

    @admin.action(description="Hide selected reviews")
    def hide_reviews(self, request, queryset):
        self._bulk_transition(request, queryset, Review.Status.HIDDEN)

    def _bulk_transition(self, request, queryset, new_state: str) -> None:
        ok = skipped = 0
        for review in queryset:
            try:
                changed = review.transition_to(new_state)
            except ValidationError:
                skipped += 1
            else:
                ok += int(changed)
                # No-ops are not counted as skipped — they're already there.
        self.message_user(
            request,
            f"{ok} review(s) transitioned to {new_state}. {skipped} skipped (invalid transition).",
            level=messages.SUCCESS if ok else messages.WARNING,
        )
