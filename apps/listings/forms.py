from django import forms
from django.forms import inlineformset_factory
from django.utils.translation import get_language, gettext_lazy as _

from apps.markets.universes import all_universes
from apps.providers.models import ServiceArea
from apps.taxonomy.models import Category, Event

from .models import Listing, ListingImage


def _universe_choices() -> list[tuple[str, str]]:
    """Registry slugs as ``(slug, "🇲🇦 Univers marocain")`` choice tuples
    matched to the provider-side onboarding form for visual consistency."""
    return [(u.slug, f"{u.country_chip} {u.label}") for u in all_universes()]


class _LocalizedLabelField(forms.ModelMultipleChoiceField):
    """Render ``<option>`` labels with the current language's translated
    name rather than the canonical ``name_en``. The ``__str__`` of
    ``Event``/``Category`` intentionally stays English (admin + logs rely
    on it); this helper keeps the fix scoped to the wizard form."""

    def label_from_instance(self, obj):
        lang = (get_language() or "fr").split("-")[0]
        return getattr(obj, f"name_{lang}", None) or obj.name_en


class ListingForm(forms.ModelForm):
    """Single-form provider-dashboard CRUD.

    ``state`` is intentionally excluded — lifecycle changes go through the
    state-transition view so ``can_publish`` preconditions are enforced.
    """

    events = _LocalizedLabelField(
        queryset=Event.objects.filter(is_active=True).order_by("group__order", "group__name_en", "order", "name_en"),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Choose events…")}),
        label=_("Events"),
        help_text=_("Select every event this listing is relevant for."),
    )
    categories = _LocalizedLabelField(
        queryset=Category.objects.filter(is_active=True).order_by("parent__order", "parent__name_en", "order", "name_en"),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": _("Choose categories…")}),
        label=_("Categories"),
        help_text=_("At least one category is required to publish."),
    )
    # M12.5 — per-listing city override. Blank = inherit the provider's
    # storefront service_areas. Uses the remote Tom Select picker so
    # providers can type any BE/FR/IT city without waiting on a render
    # of 1500 <option> rows.
    service_areas = forms.ModelMultipleChoiceField(
        queryset=ServiceArea.objects.filter(is_active=True),
        required=False,
        widget=forms.SelectMultiple(attrs={
            "class": "tom-select tom-select-cities",
            "data-placeholder": _("Type a city name…"),
        }),
        label=_("Cities this listing serves"),
        help_text=_(
            "Optional. Leave blank to inherit your storefront's service areas. "
            "Set to narrow where THIS listing is offered (e.g. delivery only in Brussels)."
        ),
    )

    # M11.5 — listing-level universes. Empty by default — we want providers
    # to opt in deliberately. Falls back to the provider-level tagging when
    # blank, which is what the discovery query already prefers.
    universes = forms.MultipleChoiceField(
        label=_("Cultural universes"),
        choices=_universe_choices,
        required=False,
        help_text=_(
            "Tag this listing with one or two cultural universes. Buyers "
            "browsing the Moroccan, Algerian, Tunisian or Oriental hubs "
            "will see it surface there. Leave blank to use your business-level setting."
        ),
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = Listing
        fields = (
            "title_fr",
            "title_it",
            "title_ar",
            "title_en",
            "title_es",
            "description_fr",
            "description_it",
            "description_ar",
            "description_en",
            "description_es",
            "listing_type",
            "price_amount",
            "currency_code",
            "events",
            "categories",
            "service_areas",
        )
        widgets = {
            "description_fr": forms.Textarea(attrs={"rows": 5}),
            "description_it": forms.Textarea(attrs={"rows": 5}),
            "description_ar": forms.Textarea(attrs={"rows": 5}),
            "description_en": forms.Textarea(attrs={"rows": 5}),
            "description_es": forms.Textarea(attrs={"rows": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance: Listing | None = kwargs.get("instance") or getattr(self, "instance", None)
        # M11.5 — pre-tick universe checkboxes when editing.
        if instance and instance.pk and instance.universes:
            self.fields["universes"].initial = instance.universe_slugs

        # M13 — French-first positioning: no single language is required at
        # the form level. We validate "at least one title" in ``clean`` and
        # copy the first available title into ``title_en`` on save to keep
        # the model's canonical column populated (it backs slug, __str__,
        # and legacy fallbacks).
        for code in Listing.LANGS:
            title_field = f"title_{code}"
            if title_field in self.fields:
                self.fields[title_field].required = False

        # M12.5 — keep the city <select> small on load. On POST we need
        # the full active queryset so any submitted PK validates; on GET
        # we narrow to just the user's current selection so the browser
        # doesn't render 1500+ option rows. The remote Tom Select fetches
        # more via /api/cities/ as the user types.
        if self.is_bound:
            self.fields["service_areas"].queryset = ServiceArea.objects.filter(is_active=True)
        elif instance and instance.pk:
            self.fields["service_areas"].queryset = instance.service_areas.filter(is_active=True)
        else:
            self.fields["service_areas"].queryset = ServiceArea.objects.none()

    def clean(self):
        cleaned = super().clean()
        # M13 — require at least one title. French providers can submit
        # ``title_fr`` alone; English-speaking providers keep using
        # ``title_en``. Either way ``title_en`` is back-filled on save so
        # the model's required column stays populated.
        titles = [
            (cleaned.get(f"title_{code}") or "").strip()
            for code in Listing.LANGS
            if f"title_{code}" in self.fields
        ]
        if not any(titles):
            raise forms.ValidationError(
                _("Add a title in at least one language so customers can find your listing.")
            )
        return cleaned

    def save(self, commit: bool = True):
        instance: Listing = super().save(commit=False)
        # M11.5 — flatten checkbox list into the CSV column.
        universes = self.cleaned_data.get("universes") or []
        instance.universes = ",".join(universes)
        # M13 — back-fill ``title_en`` (required on the model) from the
        # first non-empty title so French-only submissions still save.
        if not (instance.title_en or "").strip():
            for code in Listing.LANGS:
                candidate = (self.cleaned_data.get(f"title_{code}") or "").strip()
                if candidate:
                    instance.title_en = candidate
                    break
        if commit:
            instance.save()
            self.save_m2m()
        return instance

    # Iteration helpers used by the dashboard template so the per-language
    # field grid stays in sync with whatever languages the model exposes —
    # add another `*_xx` field on `Listing` and these auto-extend.
    @property
    def title_fields(self):
        return [self[f"title_{code}"] for code in Listing.LANGS if f"title_{code}" in self.fields]

    @property
    def description_fields(self):
        return [self[f"description_{code}"] for code in Listing.LANGS if f"description_{code}" in self.fields]


class ListingImageForm(forms.ModelForm):
    class Meta:
        model = ListingImage
        fields = ("image", "alt_text", "order")


ListingImageFormSet = inlineformset_factory(
    Listing,
    ListingImage,
    form=ListingImageForm,
    fields=("image", "alt_text", "order"),
    extra=3,
    max_num=12,
    can_delete=True,
)
