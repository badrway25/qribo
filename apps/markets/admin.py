"""Admin registration for the markets app."""
from django.contrib import admin

from .models import CityRequest


@admin.register(CityRequest)
class CityRequestAdmin(admin.ModelAdmin):
    list_display = ("display_name", "slug", "country", "user", "created_at", "acknowledged_at")
    list_filter = ("country", "acknowledged_at", "created_at")
    search_fields = ("slug", "display_name", "email")
    readonly_fields = ("created_at",)
    actions = ["mark_acknowledged"]

    @admin.action(description="Mark selected requests as acknowledged")
    def mark_acknowledged(self, request, queryset):
        from django.utils import timezone

        queryset.filter(acknowledged_at__isnull=True).update(
            acknowledged_at=timezone.now()
        )
