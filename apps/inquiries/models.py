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


class QuoteRequest(TimeStampedModel):
    """A structured lead — more serious than an `Inquiry`.

    Sits between casual inquiry (a chat) and a future booking flow
    (calendar + payment). Captures everything a provider needs to send a
    real estimate: event context, date intent, headcount, budget range,
    and contact preference.
    """

    class Status(models.TextChoices):
        NEW = "new", _("New")
        VIEWED = "viewed", _("Viewed")
        RESPONDED = "responded", _("Responded")
        CLOSED = "closed", _("Closed")

    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        Status.NEW: {Status.VIEWED, Status.RESPONDED, Status.CLOSED},
        Status.VIEWED: {Status.RESPONDED, Status.CLOSED},
        Status.RESPONDED: {Status.CLOSED},
        Status.CLOSED: set(),
    }

    class ContactMethod(models.TextChoices):
        EMAIL = "email", _("Email")
        PHONE = "phone", _("Phone")
        WHATSAPP = "whatsapp", _("WhatsApp")

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quote_requests_sent",
        verbose_name=_("customer"),
    )
    listing = models.ForeignKey(
        "listings.Listing",
        on_delete=models.CASCADE,
        related_name="quote_requests",
        verbose_name=_("listing"),
    )
    provider = models.ForeignKey(
        "providers.ProviderProfile",
        on_delete=models.CASCADE,
        related_name="quote_requests_received",
        verbose_name=_("provider"),
    )

    event = models.ForeignKey(
        "taxonomy.Event",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quote_requests",
        verbose_name=_("event"),
        limit_choices_to={"is_active": True},
    )
    category = models.ForeignKey(
        "taxonomy.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quote_requests",
        verbose_name=_("category"),
        limit_choices_to={"is_active": True},
    )

    customer_name = models.CharField(_("name"), max_length=120, blank=True)
    customer_email = models.EmailField(_("contact email"))
    customer_phone = models.CharField(_("contact phone"), max_length=32, blank=True)
    preferred_contact_method = models.CharField(
        _("preferred contact"),
        max_length=16,
        choices=ContactMethod.choices,
        default=ContactMethod.EMAIL,
    )

    event_date = models.DateField(_("event date"), null=True, blank=True)
    flexible_date = models.BooleanField(_("dates flexible"), default=True)
    guest_count = models.PositiveIntegerField(_("guest count"), null=True, blank=True)

    budget_min = models.DecimalField(
        _("budget min"), max_digits=10, decimal_places=2, null=True, blank=True
    )
    budget_max = models.DecimalField(
        _("budget max"), max_digits=10, decimal_places=2, null=True, blank=True
    )
    currency_code = models.CharField(
        _("currency"),
        max_length=3,
        default="GBP",
        help_text=_("ISO 4217 code (GBP, EUR, USD, AED…)."),
    )

    message = models.TextField(_("message"), max_length=3000)
    status = models.CharField(
        _("status"), max_length=16, choices=Status.choices, default=Status.NEW
    )

    class Meta:
        verbose_name = _("quote request")
        verbose_name_plural = _("quote requests")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Quote request from {self.customer.email} re: {self.listing.title_en}"

    # -- Persistence helpers ----------------------------------------------
    def save(self, *args, **kwargs):
        if self.currency_code:
            self.currency_code = self.currency_code.upper()
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        # Coherence: when both budget bounds are set, max ≥ min.
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_max < self.budget_min
        ):
            raise ValidationError(
                {"budget_max": _("Max budget must be greater than or equal to min budget.")}
            )

    # -- Display helpers --------------------------------------------------
    # Mirror the small known-currency symbol map from Listing so the quote
    # inbox renders "£500–£800" instead of "GBP 500–800".
    _CURRENCY_SYMBOLS = {
        "GBP": "£",
        "USD": "$",
        "EUR": "€",
        "CAD": "$",
        "AUD": "$",
        "AED": "د.إ ",
        "SAR": "ر.س ",
        "QAR": "ر.ق ",
        "MAD": "د.م. ",
    }

    @property
    def has_budget(self) -> bool:
        return self.budget_min is not None or self.budget_max is not None

    def _format_amount(self, amount) -> str:
        symbol = self._CURRENCY_SYMBOLS.get(self.currency_code)
        amount_str = f"{int(amount)}" if amount == amount.to_integral_value() else f"{amount.normalize():f}"
        return f"{symbol}{amount_str}" if symbol else f"{self.currency_code} {amount_str}"

    @property
    def budget_summary(self) -> str:
        if self.budget_min is not None and self.budget_max is not None:
            return f"{self._format_amount(self.budget_min)}–{self._format_amount(self.budget_max)}"
        if self.budget_min is not None:
            return f"{self._format_amount(self.budget_min)}+"
        if self.budget_max is not None:
            return f"≤ {self._format_amount(self.budget_max)}"
        return ""

    # -- State machine ----------------------------------------------------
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
