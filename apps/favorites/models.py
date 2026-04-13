from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Favorite(TimeStampedModel):
    """A customer's bookmark on a listing.

    The (user, listing) pair is unique — toggling the favorite on/off is
    implemented as a get-or-create followed by a delete, which is naturally
    idempotent for double-clicks.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
        verbose_name=_("user"),
    )
    listing = models.ForeignKey(
        "listings.Listing",
        on_delete=models.CASCADE,
        related_name="favorited_by",
        verbose_name=_("listing"),
    )

    class Meta:
        verbose_name = _("favorite")
        verbose_name_plural = _("favorites")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "listing"], name="favorites_unique_user_listing"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.email} ♥ {self.listing.title_en}"
