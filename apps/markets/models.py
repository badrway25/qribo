"""Market-layer models.

M11.9 introduces ``CityRequest`` — a lightweight "wish list" row written
when a visitor's reverse-geocoded city isn't in our seeded ``ServiceArea``
set. Admins can browse the queue from the Django admin or from the
``apps/approvals`` page; approving a request is a human operation (adds a
new ServiceArea + reruns seed_demo if needed).

This is not a moderation system — just a signal.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class CityRequest(models.Model):
    """A user's request to seed a not-yet-supported city.

    Written when the navbar "Request <city> on Souk" CTA is clicked.
    Visible to staff; silent to the user after submission.
    """

    slug = models.CharField(
        _("slug"),
        max_length=120,
        help_text=_("Slugified city/commune name (e.g. 'tournai', 'saint-gilles')."),
    )
    display_name = models.CharField(
        _("display name"),
        max_length=120,
        help_text=_("Human-readable name as shown to the user (e.g. 'Tournai')."),
    )
    country = models.CharField(
        _("country"),
        max_length=2,
        default="be",
        help_text=_("ISO 3166-1 alpha-2 country code."),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="city_requests",
        verbose_name=_("user"),
    )
    email = models.EmailField(
        _("contact email"),
        blank=True,
        help_text=_("Optional — lets us notify the requester when the city opens."),
    )
    note = models.TextField(
        _("note"),
        blank=True,
        help_text=_("Optional free-text context from the requester."),
    )

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    acknowledged_at = models.DateTimeField(
        _("acknowledged at"),
        null=True,
        blank=True,
        help_text=_("Set by staff when the row has been reviewed."),
    )

    class Meta:
        verbose_name = _("city request")
        verbose_name_plural = _("city requests")
        ordering = ["-created_at"]
        # Multiple requests for the same slug are fine — they're signal.
        # We just want to count them easily in the admin.
        indexes = [models.Index(fields=["slug"]), models.Index(fields=["acknowledged_at"])]

    def __str__(self) -> str:
        return f"{self.display_name} ({self.slug})"
