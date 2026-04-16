from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.core.utils import DEFAULT_LANGS, localised, unique_slugify


class Listing(TimeStampedModel):
    """A service, product, or hybrid offered by an approved provider.

    Lifecycle mirrors `ProviderProfile`'s state-machine ergonomics: a
    declarative ``ALLOWED_TRANSITIONS`` map plus a ``transition_to`` helper
    that raises ``ValidationError`` on invalid moves. Publishing carries
    extra preconditions (provider approved, at least one category, at
    least one image) — those live in ``can_publish`` and short-circuit
    ``transition_to(PUBLISHED)``.
    """

    LANGS = DEFAULT_LANGS  # ("fr","it","ar","en","es")

    class Type(models.TextChoices):
        PRODUCT = "product", _("Product")
        SERVICE = "service", _("Service")
        HYBRID = "hybrid", _("Hybrid")

    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        ARCHIVED = "archived", _("Archived")

    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        State.DRAFT: {State.PUBLISHED, State.ARCHIVED},
        State.PUBLISHED: {State.DRAFT, State.ARCHIVED},
        State.ARCHIVED: {State.DRAFT, State.PUBLISHED},
    }

    provider = models.ForeignKey(
        "providers.ProviderProfile",
        on_delete=models.CASCADE,
        related_name="listings",
        verbose_name=_("provider"),
    )
    events = models.ManyToManyField(
        "taxonomy.Event",
        blank=True,
        related_name="listings",
        verbose_name=_("events"),
        limit_choices_to={"is_active": True},
    )
    categories = models.ManyToManyField(
        "taxonomy.Category",
        blank=True,
        related_name="listings",
        verbose_name=_("categories"),
        limit_choices_to={"is_active": True},
    )

    slug = models.SlugField(_("slug"), max_length=160, unique=True, allow_unicode=False)

    title_en = models.CharField(_("title (EN)"), max_length=160)
    title_fr = models.CharField(_("title (FR)"), max_length=160, blank=True)
    title_it = models.CharField(_("title (IT)"), max_length=160, blank=True)
    title_ar = models.CharField(_("title (AR)"), max_length=160, blank=True)
    title_es = models.CharField(_("title (ES)"), max_length=160, blank=True)

    description_en = models.TextField(_("description (EN)"), blank=True)
    description_fr = models.TextField(_("description (FR)"), blank=True)
    description_it = models.TextField(_("description (IT)"), blank=True)
    description_ar = models.TextField(_("description (AR)"), blank=True)
    description_es = models.TextField(_("description (ES)"), blank=True)

    listing_type = models.CharField(
        _("type"), max_length=16, choices=Type.choices, default=Type.SERVICE
    )
    state = models.CharField(
        _("state"), max_length=16, choices=State.choices, default=State.DRAFT
    )

    # M12.5 — optional per-listing service areas. Blank by default: the
    # listing inherits its provider's service_areas. Set to override —
    # e.g. a Brussels-based caterer who only delivers hot food within
    # Brussels but ships gift boxes everywhere can narrow one listing
    # without shrinking their whole storefront.
    service_areas = models.ManyToManyField(
        "providers.ServiceArea",
        blank=True,
        related_name="listings",
        verbose_name=_("listing service areas"),
        limit_choices_to={"is_active": True},
        help_text=_(
            "Optional. Leave blank to inherit your storefront's service areas."
        ),
    )

    # M10.5 — explicit universe tagging (comma-separated registry slugs,
    # e.g. "marocain,oriental"). The in-code registry in
    # ``apps/markets/universes.py`` stays the source of truth for the
    # universe *set*; this field opts a listing into 0+ of them. Kept as a
    # CharField rather than a M2M because the universe count is fixed at 4
    # and we want a cheap ``icontains`` filter on SQLite.
    universes = models.CharField(
        _("universes"),
        max_length=120,
        blank=True,
        default="",
        help_text=_(
            "Comma-separated universe slugs (e.g. 'marocain,oriental'). "
            "Leave blank when the listing is universe-agnostic."
        ),
    )

    price_amount = models.DecimalField(
        _("price amount"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Leave blank for 'contact for quote'."),
    )
    currency_code = models.CharField(
        _("currency"),
        max_length=3,
        default="EUR",
        help_text=_("ISO 4217 code (e.g. EUR, GBP, USD, AED)."),
    )

    class Meta:
        verbose_name = _("listing")
        verbose_name_plural = _("listings")
        ordering = ["-created_at"]

    # -- persistence --------------------------------------------------------
    def __str__(self) -> str:
        return self.title_en

    def save(self, *args, **kwargs):
        if not self.slug and self.title_en:
            unique_slugify(self, self.title_en)
        if self.currency_code:
            self.currency_code = self.currency_code.upper()
        super().save(*args, **kwargs)

    # -- i18n ---------------------------------------------------------------
    @property
    def title(self) -> str:
        return localised(self, "title", self.LANGS)

    @property
    def description(self) -> str:
        return localised(self, "description", self.LANGS)

    # -- URL & visibility --------------------------------------------------
    def get_absolute_url(self) -> str:
        return reverse("listings:public_detail", kwargs={"slug": self.slug})

    @property
    def is_published(self) -> bool:
        return self.state == self.State.PUBLISHED

    @property
    def is_publicly_visible(self) -> bool:
        """Only published listings whose provider is approved are visible."""
        return self.is_published and self.provider.is_approved

    # -- Image helpers ------------------------------------------------------
    def existing_images(self) -> list[ListingImage]:
        """Gallery images whose underlying file actually exists on disk.

        Filters out rows whose backing file vanished — for example after a
        local QA run that pointed MEDIA_ROOT at a temp directory. Returns a
        plain list (not a queryset) so callers can `len()` and iterate
        without further DB hits.
        """
        return [img for img in self.images.all() if img.file_exists()]

    @property
    def cover_image(self) -> ListingImage | None:
        for img in self.existing_images():
            return img
        return None

    @property
    def cover_image_url(self) -> str | None:
        img = self.cover_image
        return img.image.url if img else None

    # -- Service-area resolution (M12.5) -----------------------------------
    @property
    def effective_service_areas(self):
        """Return the areas this listing actually covers.

        Prefer the per-listing override when set; fall back to the
        provider's storefront-level areas otherwise. Both return querysets
        so callers can chain further filters.
        """
        if self.pk and self.service_areas.exists():
            return self.service_areas.all()
        return self.provider.service_areas.all()

    # -- Universe tagging (M10.5) -------------------------------------------
    @property
    def universe_slugs(self) -> list[str]:
        """Registry slugs this listing is tagged with (stable order)."""
        if not self.universes:
            return []
        return [s.strip() for s in self.universes.split(",") if s.strip()]

    def has_universe(self, slug: str) -> bool:
        return slug in self.universe_slugs

    @property
    def universe_labels(self) -> list[tuple[str, str, str]]:
        """[(slug, label, chip)] for each tagged universe — template-ready."""
        from apps.markets.universes import resolve as resolve_universe

        out: list[tuple[str, str, str]] = []
        for slug in self.universe_slugs:
            u = resolve_universe(slug)
            if u is not None:
                out.append((u.slug, str(u.label), u.country_chip))
        return out

    # -- Pricing helpers ----------------------------------------------------
    @property
    def has_price(self) -> bool:
        return self.price_amount is not None and self.price_amount > Decimal("0")

    # Currency symbols for the codes most likely to appear in the launch
    # region. Anything outside this map renders as "<CODE> <amount>" — safe,
    # unambiguous, and good enough for MVP without pulling in Babel.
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
    def display_price(self) -> str:
        """Human-friendly price string. Returns "" when no price is set.

        - Drops trailing ``.00`` for integral amounts (``£500`` not ``£500.00``).
        - Uses a currency symbol when the code is in our small known map.
        - Falls back to ``CODE 1234.50`` for unknown codes — never raises.
        """
        if not self.has_price:
            return ""
        amount = self.price_amount
        # Trim trailing zeros only when fully integral; preserve decimals
        # otherwise (e.g. 199.50 stays 199.50).
        amount_str = (
            f"{int(amount)}"
            if amount == amount.to_integral_value()
            else f"{amount.normalize():f}"
        )
        symbol = self._CURRENCY_SYMBOLS.get(self.currency_code)
        if symbol:
            return f"{symbol}{amount_str}" if not symbol.endswith(" ") else f"{symbol}{amount_str}"
        return f"{self.currency_code} {amount_str}"

    # -- State machine -----------------------------------------------------
    def can_transition_to(self, new_state: str) -> bool:
        return new_state in self.ALLOWED_TRANSITIONS.get(self.state, set())

    def can_publish(self) -> tuple[bool, list[str]]:
        """Return ``(ok, reasons)``. ``reasons`` is empty when ok=True.

        The reasons list is stable copy that forms pass straight into
        user-facing error messages.
        """
        reasons: list[str] = []
        if not self.provider.is_approved:
            reasons.append(_("Provider must be approved before publishing."))
        # For a brand-new unsaved listing the M2M queryset doesn't exist yet.
        if self.pk is None:
            reasons.append(_("Listing must be saved before it can be published."))
            return False, reasons
        if not self.categories.exists():
            reasons.append(_("Add at least one category."))
        if not self.images.exists():
            reasons.append(_("Add at least one image."))
        return (not reasons), reasons

    def transition_to(self, new_state: str, *, save: bool = True) -> bool:
        """Apply a lifecycle transition.

        Returns ``True`` when the state actually changed, ``False`` for a
        no-op (target already current). Raises ``ValidationError`` for
        invalid transitions or unmet publish preconditions.
        """
        if new_state == self.state:
            return False
        if not self.can_transition_to(new_state):
            raise ValidationError(
                {
                    "state": _(
                        "Cannot transition from %(current)s to %(new)s."
                    ) % {"current": self.state, "new": new_state}
                }
            )
        if new_state == self.State.PUBLISHED:
            ok, reasons = self.can_publish()
            if not ok:
                raise ValidationError({"state": reasons})
        self.state = new_state
        if save:
            self.save(update_fields=["state", "updated_at"])
        return True


def _listing_image_upload_to(instance: ListingImage, filename: str) -> str:
    return f"listings/{instance.listing.slug}/{filename}"


class ListingImage(models.Model):
    """Ordered gallery image for a Listing."""

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name=_("listing"),
    )
    image = models.ImageField(_("image"), upload_to=_listing_image_upload_to)
    alt_text = models.CharField(_("alt text"), max_length=140, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    created_at = models.DateTimeField(auto_now_add=True, editable=False)

    class Meta:
        verbose_name = _("listing image")
        verbose_name_plural = _("listing images")
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.alt_text or f"Image for {self.listing.title_en}"

    def file_exists(self) -> bool:
        """True iff the backing file is readable from configured storage.

        Cheap on the local filesystem; for remote storages this becomes a
        network round-trip — revisit if we move off filesystem storage.
        """
        if not self.image:
            return False
        try:
            return self.image.storage.exists(self.image.name)
        except Exception:
            return False
