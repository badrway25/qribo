from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import ProviderProfile, ServiceArea


@admin.register(ServiceArea)
class ServiceAreaAdmin(admin.ModelAdmin):
    """M12.5 — registered so the CityRequest admin helper can redirect
    staff into the ServiceArea add form with pre-filled query params."""
    list_display = ("name", "slug", "country", "kind", "postcode", "is_active")
    list_filter = ("country", "kind", "is_active")
    search_fields = ("name", "slug", "postcode")
    prepopulated_fields = {"slug": ("name",)}
    list_per_page = 50


@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "slug",
        "user_email",
        "verification_state",
        "created_at",
        "updated_at",
    )
    list_filter = ("verification_state", "created_at")
    search_fields = (
        "business_name",
        "slug",
        "public_email",
        "user__email",
        "instagram_handle",
    )
    autocomplete_fields = ("user",)
    prepopulated_fields = {"slug": ("business_name",)}
    readonly_fields = ("created_at", "updated_at")
    list_select_related = ("user",)
    list_per_page = 50
    save_on_top = True
    ordering = ("-created_at",)
    date_hierarchy = "created_at"
    actions = ("approve_providers", "suspend_providers")

    fieldsets = (
        (None, {"fields": ("user", "business_name", "slug", "verification_state")}),
        ("Public profile", {"fields": ("bio", "public_email", "public_phone")}),
        ("Social", {"fields": ("whatsapp_number", "instagram_handle")}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="User email", ordering="user__email")
    def user_email(self, obj: ProviderProfile) -> str:
        return obj.user.email

    @admin.action(description="Approve selected providers")
    def approve_providers(self, request, queryset):
        self._bulk_transition(
            request, queryset, ProviderProfile.VerificationState.APPROVED
        )

    @admin.action(description="Suspend selected providers")
    def suspend_providers(self, request, queryset):
        self._bulk_transition(
            request, queryset, ProviderProfile.VerificationState.SUSPENDED
        )

    def _bulk_transition(self, request, queryset, new_state: str) -> None:
        ok = skipped = 0
        for profile in queryset:
            try:
                profile.transition_to(new_state)
            except ValidationError:
                skipped += 1
            else:
                ok += 1
        self.message_user(
            request,
            f"{ok} provider(s) transitioned to {new_state}. {skipped} skipped (invalid transition).",
            level=messages.SUCCESS if ok else messages.WARNING,
        )
