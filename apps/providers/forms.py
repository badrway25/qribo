from django import forms
from django.utils.translation import gettext_lazy as _

from apps.listings.models import Listing, ListingImage
from apps.taxonomy.models import Category, Event

from .models import Country, LegalForm, ProviderProfile, ServiceArea, SpokenLanguage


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
    service_areas = forms.ModelMultipleChoiceField(
        label=_("Cities or communes you serve"),
        queryset=ServiceArea.objects.filter(is_active=True).order_by("country", "kind", "name"),
        required=False,
        help_text=_(
            "Pick every city or Brussels commune you can travel to. Customers filter by this."
        ),
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Choose cities or communes…")}),
    )
    languages_spoken = forms.MultipleChoiceField(
        label=_("Languages you speak with customers"),
        choices=SpokenLanguage.choices,
        required=False,
        help_text=_("At least one. French and Dutch are common in Belgium."),
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = ProviderProfile
        # Language storage is a CharField under the hood — we marshal to/from
        # the CheckboxSelectMultiple in the __init__ + clean hooks below.
        fields = ("events_served", "categories_served", "service_areas")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance: ProviderProfile | None = kwargs.get("instance") or getattr(self, "instance", None)
        if instance and instance.languages_spoken:
            self.fields["languages_spoken"].initial = instance.languages_spoken_list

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
        """Persist the CharField-backed language list alongside the M2Ms."""
        instance: ProviderProfile = super().save(commit=False)
        langs = self.cleaned_data.get("languages_spoken") or []
        instance.languages_spoken = ",".join(langs)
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
