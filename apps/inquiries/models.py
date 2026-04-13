from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Inquiry(TimeStampedModel):
    """A customer message addressed to a provider about a specific listing.

    The recipient (`provider`) is denormalised at create-time so the inquiry
    survives provider-name churn and is queryable without a JOIN. State
    machine mirrors the M4.1 lifecycle pattern: ``transition_to`` returns
    ``True`` on a real change, ``False`` on a no-op, and raises
    ``ValidationError`` for disallowed transitions.
    """

    class Status(models.TextChoices):
        NEW = "new", _("New")
        READ = "read", _("Read")
        REPLIED = "replied", _("Replied")
        CLOSED = "closed", _("Closed")

    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        Status.NEW: {Status.READ, Status.REPLIED, Status.CLOSED},
        Status.READ: {Status.REPLIED, Status.CLOSED},
        Status.REPLIED: {Status.CLOSED},
        Status.CLOSED: set(),
    }

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="inquiries_sent",
        verbose_name=_("customer"),
    )
    listing = models.ForeignKey(
        "listings.Listing",
        on_delete=models.CASCADE,
        related_name="inquiries",
        verbose_name=_("listing"),
    )
    provider = models.ForeignKey(
        "providers.ProviderProfile",
        on_delete=models.CASCADE,
        related_name="inquiries_received",
        verbose_name=_("provider"),
    )
    message = models.TextField(_("message"), max_length=2000)
    status = models.CharField(
        _("status"),
        max_length=16,
        choices=Status.choices,
        default=Status.NEW,
    )

    class Meta:
        verbose_name = _("inquiry")
        verbose_name_plural = _("inquiries")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Inquiry from {self.customer.email} re: {self.listing.title_en}"

    # -- State machine -----------------------------------------------------
    @property
    def allowed_targets(self) -> list[str]:
        """Sorted list of statuses this inquiry can transition to. Used by
        the provider-inbox row template to render action buttons."""
        return sorted(self.ALLOWED_TRANSITIONS.get(self.status, set()))

    def can_transition_to(self, new_state: str) -> bool:
        return new_state in self.ALLOWED_TRANSITIONS.get(self.status, set())

    def transition_to(self, new_state: str, *, save: bool = True) -> bool:
        """Apply a status transition.

        Returns ``True`` when the status actually changed, ``False`` for a
        no-op (target already current). Raises ``ValidationError`` for
        invalid transitions.
        """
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
