from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Inquiry, QuoteRequest


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "listing",
        "provider",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at", "provider__verification_state")
    search_fields = (
        "customer__email",
        "listing__title_en",
        "listing__slug",
        "provider__business_name",
        "provider__user__email",
        "message",
    )
    autocomplete_fields = ("customer", "listing", "provider")
    list_select_related = ("customer", "listing", "provider")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    list_per_page = 50
    save_on_top = True

    fieldsets = (
        (None, {"fields": ("customer", "listing", "provider", "status")}),
        ("Message", {"fields": ("message",)}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(QuoteRequest)
class QuoteRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer",
        "listing",
        "provider",
        "status",
        "preferred_contact_method",
        "event_date",
        "guest_count",
        "created_at",
    )
    list_filter = (
        "status",
        "preferred_contact_method",
        "flexible_date",
        "created_at",
        "provider__verification_state",
        "event",
        "category",
    )
    search_fields = (
        "customer__email",
        "customer_name",
        "customer_email",
        "listing__title_en",
        "listing__slug",
        "provider__business_name",
        "provider__user__email",
        "message",
    )
    autocomplete_fields = ("customer", "listing", "provider", "event", "category")
    list_select_related = ("customer", "listing", "provider", "event", "category")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    list_per_page = 50
    save_on_top = True
    actions = ("mark_viewed", "mark_responded", "mark_closed")

    fieldsets = (
        (None, {"fields": ("customer", "listing", "provider", "status")}),
        ("Event context", {"fields": ("event", "category", "event_date", "flexible_date", "guest_count")}),
        ("Budget", {"fields": ("budget_min", "budget_max", "currency_code")}),
        ("Contact", {"fields": ("customer_name", "customer_email", "customer_phone", "preferred_contact_method")}),
        ("Message", {"fields": ("message",)}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )

    @admin.action(description="Mark selected as Viewed")
    def mark_viewed(self, request, queryset):
        self._bulk_transition(request, queryset, QuoteRequest.Status.VIEWED)

    @admin.action(description="Mark selected as Responded")
    def mark_responded(self, request, queryset):
        self._bulk_transition(request, queryset, QuoteRequest.Status.RESPONDED)

    @admin.action(description="Mark selected as Closed")
    def mark_closed(self, request, queryset):
        self._bulk_transition(request, queryset, QuoteRequest.Status.CLOSED)

    def _bulk_transition(self, request, queryset, new_state: str) -> None:
        ok = skipped = 0
        for qr in queryset:
            try:
                changed = qr.transition_to(new_state)
            except ValidationError:
                skipped += 1
            else:
                ok += int(changed)
        self.message_user(
            request,
            f"{ok} quote request(s) transitioned to {new_state}. {skipped} skipped (invalid transition).",
            level=messages.SUCCESS if ok else messages.WARNING,
        )
