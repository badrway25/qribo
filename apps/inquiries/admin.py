from django.contrib import admin

from .models import Inquiry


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
