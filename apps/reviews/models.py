from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Review(TimeStampedModel):
    """A customer review of a provider, optionally scoped to a listing.

    The provider FK is the source of truth for who is being reviewed; when
    `listing` is set, it must belong to that same provider (enforced in
    `clean`). Reviews always start in `pending`; only `published` rows are
    visible on public surfaces. Providers themselves do **not** moderate
    these — only staff transition through the admin or via the
    state-machine helper.
    """

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending review")
        PUBLISHED = "published", _("Published")
        HIDDEN = "hidden", _("Hidden")

    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        Status.PENDING: {Status.PUBLISHED, Status.HIDDEN},
        Status.PUBLISHED: {Status.HIDDEN},
        Status.HIDDEN: {Status.PUBLISHED},
    }

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews_written",
        verbose_name=_("customer"),
    )
    provider = models.ForeignKey(
        "providers.ProviderProfile",
        on_delete=models.CASCADE,
        related_name="reviews_received",
        verbose_name=_("provider"),
    )
    listing = models.ForeignKey(
        "listings.Listing",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reviews",
        verbose_name=_("listing"),
    )

    rating = models.PositiveSmallIntegerField(
        _("rating"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text=_("Whole number 1–5."),
    )
    body = models.TextField(_("body"), max_length=2000)

    status = models.CharField(
        _("status"),
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )

    class Meta:
        verbose_name = _("review")
        verbose_name_plural = _("reviews")
        ordering = ["-created_at"]
        constraints = [
            # Provider-level: one review per (customer, provider) when no listing.
            models.UniqueConstraint(
                fields=["customer", "provider"],
                condition=Q(listing__isnull=True),
                name="reviews_unique_provider_level",
            ),
            # Listing-level: one review per (customer, listing) when listing is set.
            models.UniqueConstraint(
                fields=["customer", "listing"],
                condition=Q(listing__isnull=False),
                name="reviews_unique_listing_level",
            ),
        ]

    def __str__(self) -> str:
        target = self.listing.title_en if self.listing_id else self.provider.business_name
        return f"{self.rating}★ from {self.customer.email} on {target}"

    # -- Validation --------------------------------------------------------
    def clean(self):
        super().clean()
        if self.listing_id and self.provider_id:
            if self.listing.provider_id != self.provider_id:
                raise ValidationError(
                    {
                        "listing": _(
                            "Listing must belong to the reviewed provider."
                        )
                    }
                )

    # -- State machine -----------------------------------------------------
    @property
    def allowed_targets(self) -> list[str]:
        return sorted(self.ALLOWED_TRANSITIONS.get(self.status, set()))

    def can_transition_to(self, new_state: str) -> bool:
        return new_state in self.ALLOWED_TRANSITIONS.get(self.status, set())

    def transition_to(self, new_state: str, *, save: bool = True) -> bool:
        if new_state == self.status:
            return False
        if not self.can_transition_to(new_state):
            raise ValidationError(
                {
                    "status": _(
                        "Cannot transition from %(current)s to %(new)s."
                    ) % {"current": self.status, "new": new_state}
                }
            )
        self.status = new_state
        if save:
            self.save(update_fields=["status", "updated_at"])
        return True

    # -- Public-ness -------------------------------------------------------
    @property
    def is_published(self) -> bool:
        return self.status == self.Status.PUBLISHED

    # -- Display helpers ---------------------------------------------------
    @property
    def reviewer_handle(self) -> str:
        """Marketplace-safe display name for the reviewer.

        Prefers `UserProfile.display_name` when set; otherwise derives a
        human-friendly handle from the email local-part (title-cased,
        separators replaced with spaces). Never reveals the full email.
        """
        profile = getattr(self.customer, "profile", None)
        name = (profile.display_name if profile else "") or ""
        if name.strip():
            return name.strip()
        local = self.customer.email.split("@", 1)[0]
        return local.replace(".", " ").replace("_", " ").replace("-", " ").title()

    # -- Eligibility -------------------------------------------------------
    @classmethod
    def is_customer_eligible(cls, user, provider) -> bool:
        """A customer may review a provider only after they've engaged.

        Engagement is proxied by an `Inquiry` in `replied` or `closed`
        status against the same provider. This is the cheapest credible
        signal we have until quote/booking flows arrive.
        """
        if not user or not getattr(user, "is_authenticated", False):
            return False
        # Local import to avoid a reviews ↔ inquiries cycle at module load.
        from apps.inquiries.models import Inquiry

        return Inquiry.objects.filter(
            customer=user,
            provider=provider,
            status__in=[Inquiry.Status.REPLIED, Inquiry.Status.CLOSED],
        ).exists()
