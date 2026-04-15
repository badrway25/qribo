from django import forms
from django.utils.translation import gettext_lazy as _

from apps.listings.models import Listing, ListingImage
from apps.markets.universes import all_universes
from apps.taxonomy.models import Category, Event

from .models import Country, LegalForm, ProviderProfile, ServiceArea, SpokenLanguage


def _universe_choices() -> list[tuple[str, str]]:
    """Registry slugs as ``(slug, "🇲🇦 Univers marocain")`` choice tuples
    for the multi-checkbox widget. The chip prefix is intentional — it
    gives the provider a visual cue that matches the public chip on cards."""
    return [(u.slug, f"{u.country_chip} {u.label}") for u in all_universes()]


class ProviderOnboardingForm(forms.ModelForm):
    """Legacy single-step form — kept for the admin/back-compat path.

    The interactive onboarding flow uses the per-step forms below.
    ``verification_state`` is intentionally not editable — new profiles
    always start at ``PENDING`` and state transitions are staff-driven.
    """

    class Meta:
        model = ProviderProfile
        fields = (
            "business_name",
            "bio",
            "public_email",
            "public_phone",
            "whatsapp_number",
            "instagram_handle",
        )
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 5}),
        }


# ---------------------------------------------------------------------------
# Wizard step forms. Each step validates only its own slice of fields so the
# user never sees errors for data they haven't reached yet. We re-use
# ``ProviderProfile`` as the ModelForm base to keep validation centralised.
# ---------------------------------------------------------------------------


class StepBusinessForm(forms.ModelForm):
    """Step 1 — identity + country + legal form."""

    class Meta:
        model = ProviderProfile
        fields = ("business_name", "bio", "country", "legal_form")
        widgets = {
            "bio": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": _(
                        "One short paragraph. Who are you, what do you do, and what makes your craft yours?"
                    ),
                }
            ),
            "business_name": forms.TextInput(
                attrs={"placeholder": _("e.g. Dar al-Walima Catering")}
            ),
        }
        labels = {
            "country": _("Country of operation"),
            "legal_form": _("Legal form"),
        }
        help_texts = {
            "country": _("Belgium-first during launch. France and Italy open up later."),
            "legal_form": _("Optional at this step — add it now if you have it handy."),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Country has a DB default (BE) — don't force the form to re-assert it.
        # Providers who skip the control get the default without an error.
        self.fields["country"].required = False
        self.fields["legal_form"].required = False

    def clean_country(self):
        # Fall back to the model default when the field wasn't submitted.
        return self.cleaned_data.get("country") or Country.BE


class StepFocusForm(forms.ModelForm):
    """Step 2 — events, categories, service areas, languages spoken."""

    events_served = forms.ModelMultipleChoiceField(
        label=_("Events you can support"),
        queryset=Event.objects.filter(is_active=True).order_by("group__order", "order", "name_en"),
        required=False,
        help_text=_(
            "Select every event you'd be happy to quote for. You can change this later."
        ),
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Choose events…")}),
    )
    categories_served = forms.ModelMultipleChoiceField(
        label=_("Categories you cover"),
        queryset=Category.objects.filter(is_active=True).order_by("parent__order", "order", "name_en"),
        required=False,
        help_text=_(
            "The broader service areas your business operates in."
        ),
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Choose categories…")}),
    )
    # M12 — city picker now uses a remote autocomplete (``/api/cities/``)
    # backed by a 1500+ city GeoNames seed. The queryset below only
    # validates the submitted PKs server-side; the browser loads options
    # on demand so the provider can type "brus", "nam", "tou"… and find
    # the exact city for BE/FR/IT.
    service_areas = forms.ModelMultipleChoiceField(
        label=_("Cities or communes you serve"),
        queryset=ServiceArea.objects.filter(is_active=True),
        required=False,
        help_text=_(
            "Start typing a city name. Belgium, France and Italy are supported — "
            "customers filter listings by these areas."
        ),
        widget=forms.SelectMultiple(attrs={
            "class": "tom-select tom-select-cities",
            "data-placeholder": _("Type a city name…"),
        }),
    )
    languages_spoken = forms.MultipleChoiceField(
        label=_("Languages you speak with customers"),
        choices=SpokenLanguage.choices,
        required=False,
        help_text=_("At least one. French and Dutch are common in Belgium."),
        widget=forms.CheckboxSelectMultiple,
    )
    # M11.5 — provider-controlled cultural universe tagging. CSV under the
    # hood (``ProviderProfile.universes``); marshalled to/from a checkbox
    # set in ``__init__`` + ``save``. We lean on multi-select here rather
    # than a single dropdown because providers can authentically straddle
    # cultures (e.g. Moroccan + Oriental).
    universes = forms.MultipleChoiceField(
        label=_("Cultural universes you fit into"),
        choices=_universe_choices,
        required=False,
        help_text=_(
            "Pick one or two. This is how buyers find you when browsing "
            "the Moroccan, Algerian, Tunisian or Oriental hubs. Leave blank "
            "if your business is universe-agnostic."
        ),
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = ProviderProfile
        # Language storage is a CharField under the hood — we marshal to/from
        # the CheckboxSelectMultiple in the __init__ + clean hooks below.
        # Universes is the same shape; storefront_cover is a real ImageField.
        fields = (
            "events_served",
            "categories_served",
            "service_areas",
            "storefront_cover",
        )
        widgets = {
            "storefront_cover": forms.ClearableFileInput(
                attrs={"accept": "image/*", "class": "input"}
            ),
        }
        help_texts = {
            "storefront_cover": _(
                "Optional. Wide hero image shown on your public storefront — "
                "1600×800 or larger looks best. You can change this anytime."
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance: ProviderProfile | None = kwargs.get("instance") or getattr(self, "instance", None)
        if instance and instance.languages_spoken:
            self.fields["languages_spoken"].initial = instance.languages_spoken_list
        if instance and instance.universes:
            self.fields["universes"].initial = instance.universe_slugs

        # M12 — the city picker's <select> would otherwise render 1500+
        # <option> rows every time the wizard loads. Narrow the queryset
        # to just the user's current selection; the browser Tom Select
        # fetches more via /api/cities/ on demand. On POST we restore the
        # full queryset so submitted PKs validate.
        if instance and instance.pk:
            self.fields["service_areas"].queryset = instance.service_areas.filter(is_active=True)
        elif not self.is_bound:
            self.fields["service_areas"].queryset = ServiceArea.objects.none()
        else:
            # Bound POST — validate against the full active set.
            self.fields["service_areas"].queryset = ServiceArea.objects.filter(is_active=True)

    def clean(self):
        cleaned = super().clean()
        events = cleaned.get("events_served")
        cats = cleaned.get("categories_served")
        if not events and not cats:
            raise forms.ValidationError(
                _("Pick at least one event or category so we know how to showcase you.")
            )
        return cleaned

    def save(self, commit: bool = True):
        """Persist the CharField-backed language + universe lists alongside the M2Ms."""
        instance: ProviderProfile = super().save(commit=False)
        langs = self.cleaned_data.get("languages_spoken") or []
        instance.languages_spoken = ",".join(langs)
        universes = self.cleaned_data.get("universes") or []
        instance.universes = ",".join(universes)
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class StepContactForm(forms.ModelForm):
    """Step 3 — public contact details + Belgian business verification +
    M8.7 practical service info (hours, lead time, response time, women-only)."""

    class Meta:
        model = ProviderProfile
        fields = (
            "public_email",
            "public_phone",
            "whatsapp_number",
            "instagram_handle",
            "company_number",
            "vat_number",
            "invoice_available",
            "offers_on_site",
            "offers_pickup",
            "offers_delivery",
            # M8.7 practical service info
            "opening_hours",
            "appointment_only",
            "lead_time_days",
            "minimum_notice_days",
            "typical_response_hours",
            "women_only_service",
        )
        widgets = {
            "public_email": forms.EmailInput(attrs={"placeholder": _("hello@your-business.com")}),
            "public_phone": forms.TextInput(attrs={"placeholder": _("+32 2 123 45 67")}),
            "whatsapp_number": forms.TextInput(attrs={"placeholder": _("Optional — include country code")}),
            "instagram_handle": forms.TextInput(attrs={"placeholder": _("@your_handle")}),
            "company_number": forms.TextInput(attrs={"placeholder": _("e.g. 0800.123.456")}),
            "vat_number": forms.TextInput(attrs={"placeholder": _("e.g. BE0800123456")}),
            "opening_hours": forms.TextInput(
                attrs={"placeholder": _("e.g. Mon–Sat 9:00–18:00, closed Sundays")}
            ),
            "lead_time_days": forms.NumberInput(attrs={"min": 0, "max": 365, "placeholder": "14"}),
            "minimum_notice_days": forms.NumberInput(attrs={"min": 0, "max": 90, "placeholder": "3"}),
            "typical_response_hours": forms.NumberInput(attrs={"min": 1, "max": 168, "placeholder": "24"}),
        }
        help_texts = {
            "company_number": _(
                "Belgian BCE/KBO number — 10 digits. Verifiable businesses get a visible trust badge."
            ),
            "vat_number": _("Optional. Required if you plan to issue invoices."),
            "invoice_available": _("Customers often filter on this. Switch on if you can invoice."),
            "offers_on_site": _("You travel to the customer's venue."),
            "offers_pickup": _("Customers come to your studio/shop."),
            "offers_delivery": _("You ship products or deliver orders."),
        }


class StepFirstListingForm(forms.ModelForm):
    """Step 4 — a streamlined draft-listing form.

    Deliberately lighter than ``listings.forms.ListingForm``: we ask for one
    language's title + description, one listing type, one event or category,
    an optional price, and a single image. The full multilingual editor
    opens up once the provider can reach the dashboard listing pages.
    """

    events = forms.ModelMultipleChoiceField(
        label=_("Event focus"),
        queryset=Event.objects.filter(is_active=True).order_by("group__order", "order", "name_en"),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Pick the events this listing fits…")}),
        help_text=_("At least one event or category is required."),
    )
    categories = forms.ModelMultipleChoiceField(
        label=_("Category"),
        queryset=Category.objects.filter(is_active=True).order_by("parent__order", "order", "name_en"),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Pick the categories this listing fits…")}),
    )
    image = forms.ImageField(
        label=_("Cover image"),
        required=False,
        help_text=_("A single good photo goes a long way. You can add more later."),
    )

    class Meta:
        model = Listing
        fields = (
            "title_en",
            "description_en",
            "listing_type",
            "price_amount",
            "currency_code",
        )
        widgets = {
            "title_en": forms.TextInput(attrs={"placeholder": _("e.g. Signature Walima Catering")}),
            "description_en": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": _(
                        "What do you offer, who is it for, and what makes it stand out?"
                    ),
                }
            ),
            "currency_code": forms.TextInput(attrs={"maxlength": 3, "placeholder": "EUR"}),
        }
        labels = {
            "title_en": _("Listing title"),
            "description_en": _("Short description"),
            "listing_type": _("What is it?"),
            "price_amount": _("Starting price (optional)"),
            "currency_code": _("Currency"),
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("events") and not cleaned.get("categories"):
            raise forms.ValidationError(
                _("Pick at least one event or category so customers can find this listing.")
            )
        return cleaned

    def save(self, *, provider: ProviderProfile, commit: bool = True) -> Listing:
        """Save the draft listing, bind it to ``provider``, set M2M + cover image.

        Always saves the listing as ``DRAFT`` — publishing is a separate
        action once the provider is approved and the listing has at least
        one category + image.
        """
        listing: Listing = super().save(commit=False)
        listing.provider = provider
        listing.state = Listing.State.DRAFT
        if commit:
            listing.save()
            listing.events.set(self.cleaned_data.get("events") or [])
            listing.categories.set(self.cleaned_data.get("categories") or [])
            image_file = self.cleaned_data.get("image")
            if image_file:
                ListingImage.objects.create(
                    listing=listing,
                    image=image_file,
                    alt_text=listing.title_en,
                    order=0,
                )
        return listing
