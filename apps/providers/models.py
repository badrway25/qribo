from __future__ import annotations

import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.core.utils import unique_slugify


# ---------------------------------------------------------------------------
# M8.5 — Country + market foundation.
#
# Belgium-first launch. The enum is ordered so ``BE`` is the natural default;
# France and Italy slot in later without a schema change. Country codes are
# ISO 3166-1 alpha-2, lowercased to match URL slug conventions we use
# elsewhere in the app.
# ---------------------------------------------------------------------------
class Country(models.TextChoices):
    BE = "be", _("Belgium")
    FR = "fr", _("France")
    IT = "it", _("Italy")


class LegalForm(models.TextChoices):
    """Belgium-first legal forms. We keep the label in French since it's the
    primary onboarding language, but the code space is deliberately broad
    enough to cover neighbouring markets (SARL, SRL, etc. carry over)."""

    SOLE_TRADER = "sole_trader", _("Independent / sole trader")
    SRL_SPRL = "srl_sprl", _("SRL / SPRL")
    SA = "sa", _("SA")
    ASBL = "asbl", _("ASBL (non-profit)")
    OTHER = "other", _("Other")


class SpokenLanguage(models.TextChoices):
    """Languages a provider offers to customers. Matches the taxonomy languages
    plus Dutch (critical in Belgium)."""

    FR = "fr", _("French")
    NL = "nl", _("Dutch")
    EN = "en", _("English")
    AR = "ar", _("Arabic")
    IT = "it", _("Italian")
    ES = "es", _("Spanish")


def _bucket_label(hours: float) -> str:
    """Shared bucketed label used by both self-reported + computed response time.

    Buckets:
      ≤ 4h  → "Fast"
      ≤ 12h → "Same day"
      ≤ 24h → "Next day"
      ≤ 48h → "Within 2 days"
      else  → "Within a few days"
    """
    if hours <= 4:
        return str(_("Fast — typically replies within a few hours"))
    if hours <= 12:
        return str(_("Same day — usually replies within 12 hours"))
    if hours <= 24:
        return str(_("Next day — typically replies within 24 hours"))
    if hours <= 48:
        return str(_("Within 2 days"))
    return str(_("Within a few days"))


class ServiceArea(TimeStampedModel):
    """A city, commune, or region a provider serves.

    Deliberately lightweight: no coordinates, no geocoding, no polygons. This
    is a *listing-level geography* — enough to drive a "find providers in
    Brussels" filter and a `/belgique/<city>/` landing page without opening
    a full geo system. Real geo features are deferred to a later milestone.
    """

    class Kind(models.TextChoices):
        CITY = "city", _("City")
        COMMUNE = "commune", _("Commune")
        REGION = "region", _("Region")

    country = models.CharField(
        _("country"),
        max_length=2,
        choices=Country.choices,
        default=Country.BE,
    )
    kind = models.CharField(
        _("kind"),
        max_length=16,
        choices=Kind.choices,
        default=Kind.CITY,
    )
    # ``name`` remains the canonical storage (back-compat + admin). Per-language
    # names below are optional; when set they take precedence via the
    # ``localised_name`` property used by templates.
    name = models.CharField(_("name"), max_length=120)
    name_fr = models.CharField(_("name (French)"), max_length=120, blank=True)
    name_nl = models.CharField(_("name (Dutch)"), max_length=120, blank=True)
    name_en = models.CharField(_("name (English)"), max_length=120, blank=True)
    name_it = models.CharField(_("name (Italian)"), max_length=120, blank=True)
    name_ar = models.CharField(_("name (Arabic)"), max_length=120, blank=True)
    name_es = models.CharField(_("name (Spanish)"), max_length=120, blank=True)
    slug = models.SlugField(_("slug"), max_length=140, unique=True, allow_unicode=False)
    postcode = models.CharField(
        _("postcode"),
        max_length=12,
        blank=True,
        help_text=_(
            "Primary postcode for this area. Belgian postcodes are 4 digits; "
            "leave blank for larger regions."
        ),
    )
    # M15 — city-centroid coordinates, seeded from GeoNames. Nullable because
    # older ServiceArea rows may predate the coords column; search + distance
    # helpers treat a ``None`` pair as "no proximity signal available". No
    # per-listing coords — this is deliberate. See ``apps.geo.distance``.
    latitude = models.DecimalField(
        _("latitude"),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text=_(
            "City-centroid latitude. Used for approximate distance signals "
            "only — we never claim per-listing precision."
        ),
    )
    longitude = models.DecimalField(
        _("longitude"),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text=_(
            "City-centroid longitude. Used for approximate distance signals "
            "only — we never claim per-listing precision."
        ),
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
        help_text=_(
            "When a commune rolls up to a larger city (e.g. Schaerbeek → Brussels), "
            "link it here so filters cascade cleanly."
        ),
    )
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("service area")
        verbose_name_plural = _("service areas")
        ordering = ["country", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_country_display()})"

    @property
    def coords(self) -> tuple[float, float] | None:
        """Return ``(lat, lng)`` as floats, or ``None`` when either is unset.

        Centralised so callers don't each have to reason about the
        Decimal → float conversion or the partial-nullability case (we
        only expose a pair; one missing side means "no coords").
        """
        if self.latitude is None or self.longitude is None:
            return None
        return (float(self.latitude), float(self.longitude))

    @property
    def localised_name(self) -> str:
        """Return the per-language name for the active UI language.

        Falls back through FR → EN → any other set translation → ``name``
        via the shared ``localised()`` helper.
        """
        from apps.core.utils import localised
        langs = ("fr", "nl", "en", "it", "ar", "es")
        out = localised(self, "name", langs)
        return out or self.name

    def get_absolute_url(self) -> str:
        return reverse(
            "markets:country_city",
            kwargs={"country": self.country, "slug": self.slug},
        )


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

    # Onboarding wizard step marker. See ``apps.providers.views.onboarding``
    # for the step definitions. Profiles created pre-M8 are migrated to step
    # ``ONBOARDING_COMPLETE`` so they're not pushed back through the wizard.
    ONBOARDING_TOTAL_STEPS = 5
    ONBOARDING_COMPLETE = ONBOARDING_TOTAL_STEPS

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

    events_served = models.ManyToManyField(
        "taxonomy.Event",
        related_name="providers",
        blank=True,
        limit_choices_to={"is_active": True},
        verbose_name=_("events served"),
    )
    categories_served = models.ManyToManyField(
        "taxonomy.Category",
        related_name="providers",
        blank=True,
        limit_choices_to={"is_active": True},
        verbose_name=_("categories served"),
    )

    onboarding_step = models.PositiveSmallIntegerField(
        _("onboarding step"),
        default=0,
        help_text=_(
            "Current step in the provider onboarding wizard. 0 means not started; "
            "reaches %(complete)d when the wizard has been submitted."
        ) % {"complete": ONBOARDING_COMPLETE},
    )

    verification_state = models.CharField(
        _("verification state"),
        max_length=16,
        choices=VerificationState.choices,
        default=VerificationState.PENDING,
    )

    # -- M8.5 Belgium-first business + market fields ------------------------
    country = models.CharField(
        _("country"),
        max_length=2,
        choices=Country.choices,
        default=Country.BE,
        help_text=_("Primary country of operation. Belgium-first in launch phase."),
    )
    legal_form = models.CharField(
        _("legal form"),
        max_length=24,
        choices=LegalForm.choices,
        blank=True,
    )
    company_number = models.CharField(
        _("company number"),
        max_length=32,
        blank=True,
        help_text=_(
            "Belgian BCE/KBO number (10 digits, usually displayed as 0xxx.xxx.xxx). "
            "Leave blank outside Belgium for now."
        ),
    )
    vat_number = models.CharField(
        _("VAT number"),
        max_length=32,
        blank=True,
        help_text=_("Optional. Belgian format is BE0xxxxxxxxx."),
    )
    invoice_available = models.BooleanField(
        _("invoice available"),
        default=False,
        help_text=_("Whether the provider can issue a VAT-compliant invoice."),
    )
    languages_spoken = models.CharField(
        _("languages spoken"),
        max_length=64,
        blank=True,
        help_text=_(
            "Comma-separated ISO codes of languages the provider offers "
            "(fr, nl, en, ar, it, es)."
        ),
    )
    service_areas = models.ManyToManyField(
        "providers.ServiceArea",
        related_name="providers",
        blank=True,
        limit_choices_to={"is_active": True},
        verbose_name=_("service areas"),
    )
    service_radius_km = models.PositiveIntegerField(
        _("service radius (km)"),
        null=True,
        blank=True,
        help_text=_("Optional. How far the provider typically travels from their base."),
    )
    minimum_order_cents = models.PositiveIntegerField(
        _("minimum order (cents)"),
        null=True,
        blank=True,
        help_text=_("Optional. Minimum spend to book, stored in cents of the default currency."),
    )
    offers_on_site = models.BooleanField(_("offers on-site service"), default=True)
    offers_pickup = models.BooleanField(_("offers pickup"), default=False)
    offers_delivery = models.BooleanField(_("offers delivery"), default=False)

    # M10.5 — explicit cultural universe tagging for the provider. Same
    # CSV-of-registry-slugs shape as ``Listing.universes``; kept on the
    # provider too so a buyer browsing a universe hub can also see "100%
    # Moroccan" stamps on the provider card even for un-tagged listings.
    universes = models.CharField(
        _("universes"),
        max_length=120,
        blank=True,
        default="",
        help_text=_(
            "Comma-separated universe slugs (e.g. 'marocain,oriental'). "
            "Leave blank when the business is universe-agnostic."
        ),
    )

    # M11.5 — provider-controlled storefront hero. Optional; when missing,
    # the public page falls back to the existing curated SVG placeholder.
    storefront_cover = models.ImageField(
        _("storefront cover"),
        upload_to="providers/storefronts/",
        blank=True,
        null=True,
        help_text=_(
            "Wide hero image shown on your public page. Landscape works best — "
            "1600×800 or larger. Leave blank to use the default emerald hero."
        ),
    )

    # -- M8.7 Practical service info ---------------------------------------
    # All optional. Surfaced on the public provider page and dashboard so
    # customers know what to expect before they reach out — opening hours,
    # how far ahead they need to book, response speed, women-only flag.
    opening_hours = models.CharField(
        _("opening hours"),
        max_length=200,
        blank=True,
        help_text=_(
            "Free-form text. e.g. \"Mon–Sat 9:00–18:00, closed Sundays\" or "
            "\"By appointment only — Tue/Thu/Sat afternoons.\""
        ),
    )
    appointment_only = models.BooleanField(
        _("appointment only"),
        default=False,
        help_text=_("Customers must book a slot before visiting or being served."),
    )
    lead_time_days = models.PositiveSmallIntegerField(
        _("lead time (days)"),
        null=True,
        blank=True,
        help_text=_(
            "Typical days needed between booking and event/delivery. "
            "Leave blank if it varies wildly."
        ),
    )
    minimum_notice_days = models.PositiveSmallIntegerField(
        _("minimum notice (days)"),
        null=True,
        blank=True,
        help_text=_(
            "Minimum days of notice you can accept. Customers will see this "
            "before they send an inquiry."
        ),
    )
    typical_response_hours = models.PositiveSmallIntegerField(
        _("typical response time (hours)"),
        null=True,
        blank=True,
        help_text=_(
            "How fast you usually reply to inquiries. Set to 1–4 for fast, "
            "24 for next-day, 48+ for relaxed."
        ),
    )
    women_only_service = models.BooleanField(
        _("women-only service"),
        default=False,
        help_text=_(
            "Switch on if your service is offered exclusively to women "
            "(common for bridal henna, spa, certain coaching services)."
        ),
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
        # Normalise VAT + company number: strip separators so lookups stay
        # reliable. We preserve the human-friendly BE prefix on VAT.
        if self.vat_number:
            self.vat_number = re.sub(r"[\s\.\-/]", "", self.vat_number).upper()
        if self.company_number:
            self.company_number = re.sub(r"[\s\.\-/]", "", self.company_number)
        # Languages: de-dup, lowercase, validate codes.
        if self.languages_spoken:
            valid = {c for c, _lbl in SpokenLanguage.choices}
            tokens = [
                t.strip().lower()
                for t in self.languages_spoken.replace(";", ",").split(",")
                if t.strip()
            ]
            unknown = [t for t in tokens if t not in valid]
            if unknown:
                raise ValidationError(
                    {
                        "languages_spoken": _(
                            "Unknown language code(s): %(codes)s. "
                            "Use fr, nl, en, ar, it, es."
                        ) % {"codes": ", ".join(unknown)}
                    }
                )
            # Dedupe, preserve order.
            self.languages_spoken = ",".join(dict.fromkeys(tokens))

    # -- public-ness --------------------------------------------------------
    @property
    def is_approved(self) -> bool:
        return self.verification_state == self.VerificationState.APPROVED

    @property
    def is_publicly_visible(self) -> bool:
        return self.is_approved

    def get_absolute_url(self) -> str:
        return reverse("providers:public_detail", kwargs={"slug": self.slug})

    # -- M8.5 derived / display helpers -------------------------------------
    @property
    def languages_spoken_list(self) -> list[str]:
        if not self.languages_spoken:
            return []
        return [t for t in self.languages_spoken.split(",") if t]

    def languages_spoken_display(self) -> list[str]:
        """Human-readable language labels in the current UI language."""
        labels = dict(SpokenLanguage.choices)
        return [str(labels[c]) for c in self.languages_spoken_list if c in labels]

    @property
    def has_business_verification(self) -> bool:
        """True when we have both a KBO/BCE company number and a VAT number —
        our proxy for a verifiable Belgian business."""
        return bool(self.company_number) and bool(self.vat_number)

    @property
    def service_offers(self) -> list[str]:
        """Short pill-friendly labels for on-site/pickup/delivery availability."""
        out: list[str] = []
        if self.offers_on_site:
            out.append(str(_("On-site")))
        if self.offers_pickup:
            out.append(str(_("Pickup")))
        if self.offers_delivery:
            out.append(str(_("Delivery")))
        return out

    # -- Universe tagging (M10.5) ------------------------------------------
    @property
    def universe_slugs(self) -> list[str]:
        if not self.universes:
            return []
        return [s.strip() for s in self.universes.split(",") if s.strip()]

    def has_universe(self, slug: str) -> bool:
        return slug in self.universe_slugs

    @property
    def universe_labels(self) -> list[tuple[str, str, str]]:
        from apps.markets.universes import resolve as resolve_universe

        out: list[tuple[str, str, str]] = []
        for slug in self.universe_slugs:
            u = resolve_universe(slug)
            if u is not None:
                out.append((u.slug, str(u.label), u.country_chip))
        return out

    @property
    def primary_service_area(self):
        """First active service area — a reasonable "where are they?" signal."""
        return self.service_areas.filter(is_active=True).order_by("kind", "name").first()

    @property
    def storefront_cover_url(self) -> str | None:
        """Public URL of the uploaded storefront cover, or ``None``.

        The template uses this to decide between the photo hero and the
        SVG placeholder fallback — never raises if the field is empty or
        if storage hasn't materialised the file yet.
        """
        if not self.storefront_cover:
            return None
        try:
            return self.storefront_cover.url
        except (ValueError, AttributeError):
            return None

    # -- M8.7 practical-info helpers ---------------------------------------
    @property
    def response_time_label(self) -> str | None:
        """Human-friendly response-time bucket. Returns ``None`` when unset."""
        if not self.typical_response_hours:
            return None
        return _bucket_label(self.typical_response_hours)

    # -- M9 computed response-time metric ----------------------------------
    COMPUTED_RESPONSE_MIN_SAMPLE = 3

    def computed_response_hours(self, *, max_sample: int = 30) -> float | None:
        """Median first-response time (in hours) derived from real inquiries.

        Definition of "first response": any Inquiry status that's not NEW.
        We use the difference between ``Inquiry.updated_at`` and
        ``Inquiry.created_at`` — when the provider transitions an inquiry
        out of NEW, ``updated_at`` jumps. This is an approximation (later
        status changes also bump ``updated_at``) but works well for fresh
        inquiries that go straight from NEW to READ/REPLIED.

        Returns ``None`` if the sample is too small (< 3 responded
        inquiries) — surface logic should fall back to self-reported.
        """
        from statistics import median
        from apps.inquiries.models import Inquiry
        qs = (
            Inquiry.objects.filter(provider=self)
            .exclude(status=Inquiry.Status.NEW)
            .order_by("-created_at")
            .values_list("created_at", "updated_at")[:max_sample]
        )
        deltas = [
            (u - c).total_seconds() / 3600.0
            for c, u in qs
            if u and c and (u - c).total_seconds() > 0
        ]
        if len(deltas) < self.COMPUTED_RESPONSE_MIN_SAMPLE:
            return None
        return median(deltas)

    def effective_response_summary(self) -> dict | None:
        """Best signal we have to surface to customers about response speed.

        Order of preference:
          1. Computed median (when sample >= 3) — labelled "based on N replies"
          2. Self-reported ``typical_response_hours`` — labelled as such
          3. ``None`` — render nothing.
        """
        computed = self.computed_response_hours()
        if computed is not None:
            return {
                "source": "computed",
                "hours": round(computed, 1),
                "label": _bucket_label(computed),
                "sample": min(
                    30,
                    self.inquiries_received.exclude(status="new").count(),
                ),
            }
        if self.typical_response_hours:
            return {
                "source": "self_reported",
                "hours": self.typical_response_hours,
                "label": _bucket_label(self.typical_response_hours),
                "sample": None,
            }
        return None

    @property
    def has_practical_info(self) -> bool:
        """True if any of the M8.7 practical-info fields are filled — used by
        the public page to decide whether to render the section at all."""
        return bool(
            self.opening_hours
            or self.appointment_only
            or self.lead_time_days
            or self.minimum_notice_days
            or self.typical_response_hours
            or self.women_only_service
        )

    # -- onboarding completeness --------------------------------------------
    @property
    def is_onboarded(self) -> bool:
        return self.onboarding_step >= self.ONBOARDING_COMPLETE

    def completeness(self) -> dict:
        """Return completion score + missing-field hints for the dashboard.

        M8.5 added the Belgium-oriented trust pillars (KBO + VAT, service
        area). M13 flattens the counter so ``pillars`` / ``total`` line up
        one-for-one with the "missing" bullets rendered underneath —
        otherwise a provider could stare at "0 of 6" above a list of seven
        bullets and reasonably doubt the count. Rows that are optional on
        the business side (e.g. ``invoice_available``) intentionally don't
        move the bar on their own — they're trust signals, not completion
        blockers.
        """
        # Each tuple: (label for the "still missing" bullet, done?). Order
        # mirrors the onboarding wizard so the list reads like a checklist.
        has_business_name = bool(self.business_name)
        has_bio = bool(self.bio.strip())
        has_focus = (
            self.pk is not None
            and (self.events_served.exists() or self.categories_served.exists())
        )
        has_public_email = bool(self.public_email)
        has_public_phone = bool(self.public_phone)
        has_kbo_vat = self.has_business_verification
        has_areas = self.pk is not None and self.service_areas.exists()
        has_listing = self.pk is not None and self.listings.exists()

        items = [
            (_("Add your business name"), has_business_name),
            (_("Write a short bio"), has_bio),
            (_("Pick the events or categories you serve"), has_focus),
            (_("Add a public email"), has_public_email),
            (_("Add a public phone"), has_public_phone),
            (_("Add your KBO / BCE and VAT number"), has_kbo_vat),
            (_("Declare the cities or communes you serve"), has_areas),
            (_("Create your first listing"), has_listing),
        ]

        missing = [label for label, done in items if not done]
        total = len(items)
        pillars = total - len(missing)

        return {
            "pillars": pillars,
            "total": total,
            "percent": int(round(pillars * 100 / total)) if total else 0,
            "missing": missing,
        }

    def next_action_hint(self) -> dict | None:
        """One punchy call-to-action for the dashboard top banner.

        Returns ``None`` when there's nothing obvious to nudge. Keep this list
        in priority order: the first matching hint wins.
        """
        if not self.is_onboarded:
            return {
                "kind": "onboarding",
                "label": _("Finish setting up your provider profile"),
                "cta": _("Resume onboarding"),
                "url_name": "providers:onboarding",
            }
        # Suspended profiles already get the full approval-status card +
        # dedicated suspension flash above; a second "pending" banner would
        # just confuse the provider. Let the approval card own that state.
        if self.verification_state == self.VerificationState.SUSPENDED:
            return None
        if not self.is_approved:
            return {
                "kind": "pending",
                "label": _("Your profile is under review — we'll email you once it's approved."),
                "cta": None,
                "url_name": None,
            }
        if self.pk and not self.listings.exists():
            return {
                "kind": "first_listing",
                "label": _("You're approved — add your first listing to go live."),
                "cta": _("Create listing"),
                "url_name": "listings:dashboard_create",
            }
        # Import locally to avoid provider ↔ listings cycle at module load.
        from apps.listings.models import Listing

        draft_qs = self.listings.filter(state=Listing.State.DRAFT)
        if draft_qs.exists():
            return {
                "kind": "draft",
                "label": _("You have listings waiting in draft — publish when ready."),
                "cta": _("Manage listings"),
                "url_name": "listings:dashboard_list",
            }
        return None

    # -- state machine ------------------------------------------------------
    @property
    def allowed_targets(self) -> list[str]:
        """Sorted list of states this provider can transition to.

        Used by the approvals queue + provider dashboard to render only the
        moderation actions that are actually valid from the current state.
        """
        return sorted(self.ALLOWED_TRANSITIONS.get(self.verification_state, set()))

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
