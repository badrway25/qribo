from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.core.utils import unique_slugify


class ProviderProfile(TimeStampedModel):
    """Business-facing profile for a user who lists services or products.

    A user gains the provider role simply by having a ``ProviderProfile``.
    We avoid a second account so a single login works for both customer
    and provider surfaces.
    """

    class VerificationState(models.TextChoices):
        PENDING = "pending", _("Pending review")
        APPROVED = "approved", _("Approved")
        SUSPENDED = "suspended", _("Suspended")

    # Transitions allowed programmatically. Admin changes go through the
    # change form and bypass this map by design — staff is trusted.
    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        VerificationState.PENDING: {VerificationState.APPROVED, VerificationState.SUSPENDED},
        VerificationState.APPROVED: {VerificationState.SUSPENDED},
        VerificationState.SUSPENDED: {VerificationState.APPROVED},
    }

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="provider_profile",
        verbose_name=_("user"),
    )
    business_name = models.CharField(_("business name"), max_length=120)
    slug = models.SlugField(_("slug"), max_length=140, unique=True, allow_unicode=False)
    bio = models.TextField(_("bio"), blank=True)

    public_email = models.EmailField(_("public email"))
    public_phone = models.CharField(_("public phone"), max_length=32)
    whatsapp_number = models.CharField(_("WhatsApp number"), max_length=32, blank=True)
    instagram_handle = models.CharField(_("Instagram handle"), max_length=60, blank=True)

    verification_state = models.CharField(
        _("verification state"),
        max_length=16,
        choices=VerificationState.choices,
        default=VerificationState.PENDING,
    )

    class Meta:
        verbose_name = _("provider profile")
        verbose_name_plural = _("provider profiles")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.business_name

    # -- persistence --------------------------------------------------------
    def save(self, *args, **kwargs):
        if not self.slug and self.business_name:
            unique_slugify(self, self.business_name)
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        # Normalise Instagram handle: strip leading '@' and surrounding space.
        if self.instagram_handle:
            self.instagram_handle = self.instagram_handle.strip().lstrip("@")

    # -- public-ness --------------------------------------------------------
    @property
    def is_approved(self) -> bool:
        return self.verification_state == self.VerificationState.APPROVED

    @property
    def is_publicly_visible(self) -> bool:
        return self.is_approved

    def get_absolute_url(self) -> str:
        return reverse("providers:public_detail", kwargs={"slug": self.slug})

    # -- state machine ------------------------------------------------------
    def can_transition_to(self, new_state: str) -> bool:
        return new_state in self.ALLOWED_TRANSITIONS.get(self.verification_state, set())

    def transition_to(self, new_state: str, *, save: bool = True) -> None:
        """Apply a verification-state transition with validation.

        Raises ``ValidationError`` if the transition is not allowed from the
        current state. Admin edits bypass this — this is the path for
        programmatic/business-logic changes only.
        """
        if new_state == self.verification_state:
            return
        if not self.can_transition_to(new_state):
            raise ValidationError(
                {
                    "verification_state": _(
                        "Cannot transition from %(current)s to %(new)s."
                    )
                    % {"current": self.verification_state, "new": new_state}
                }
            )
        self.verification_state = new_state
        if save:
            self.save(update_fields=["verification_state", "updated_at"])
