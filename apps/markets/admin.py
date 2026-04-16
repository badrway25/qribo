"""Admin registration for the markets app.

M12.5 — CityRequest gets a "Create ServiceArea from this request" row
action that funnels the admin straight into the ServiceArea add form
with slug + name + country pre-filled, then marks the request
acknowledged.
"""
from __future__ import annotations

from urllib.parse import urlencode

from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import CityRequest


@admin.register(CityRequest)
class CityRequestAdmin(admin.ModelAdmin):
    list_display = (
        "display_name",
        "slug",
        "country",
        "user",
        "created_at",
        "acknowledged_at",
        "open_action",
    )
    list_filter = ("country", "acknowledged_at", "created_at")
    search_fields = ("slug", "display_name", "email")
    readonly_fields = ("created_at",)
    actions = ["mark_acknowledged"]

    @admin.action(description="Mark selected requests as acknowledged")
    def mark_acknowledged(self, request, queryset):
        queryset.filter(acknowledged_at__isnull=True).update(
            acknowledged_at=timezone.now()
        )

    # ------------------------------------------------------------------
    # Row-level "open as ServiceArea" helper
    # ------------------------------------------------------------------
    def get_urls(self):
        base = super().get_urls()
        extra = [
            path(
                "<int:request_id>/open-as-service-area/",
                self.admin_site.admin_view(self.open_as_service_area),
                name="markets_cityrequest_open_as_service_area",
            ),
        ]
        return extra + base

    def open_action(self, obj):  # pragma: no cover - rendered HTML helper
        """Render an "Open as ServiceArea" link in the list view."""
        url = reverse(
            "admin:markets_cityrequest_open_as_service_area",
            args=[obj.pk],
        )
        label = "Open as ServiceArea"
        if obj.acknowledged_at is not None:
            label = "Re-open"
        return format_html('<a href="{}">{}</a>', url, label)

    open_action.short_description = "Action"  # type: ignore[attr-defined]

    def open_as_service_area(self, request, request_id):
        """Redirect to the ServiceArea add form with fields pre-filled,
        and mark the CityRequest acknowledged. Staff-only (the
        ``admin_view`` wrapper on the URL enforces that).
        """
        try:
            city_request = CityRequest.objects.get(pk=request_id)
        except CityRequest.DoesNotExist:
            messages.error(request, "City request not found.")
            return HttpResponseRedirect(
                reverse("admin:markets_cityrequest_changelist")
            )

        # Mark acknowledged immediately — the staff member is opting to
        # act on it. If they bail out on the ServiceArea form, the
        # acknowledged timestamp stays (rowing forward is deliberate).
        if city_request.acknowledged_at is None:
            city_request.acknowledged_at = timezone.now()
            city_request.save(update_fields=["acknowledged_at"])

        params = urlencode({
            "slug": city_request.slug,
            "name": city_request.display_name,
            "country": city_request.country,
            "kind": "city",
            "is_active": "on",
        })
        target = reverse("admin:providers_servicearea_add") + "?" + params
        return HttpResponseRedirect(target)
