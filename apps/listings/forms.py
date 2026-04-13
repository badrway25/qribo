from django import forms
from django.forms import inlineformset_factory
from django.utils.translation import gettext_lazy as _

from apps.taxonomy.models import Category, Event

from .models import Listing, ListingImage


class ListingForm(forms.ModelForm):
    """Single-form provider-dashboard CRUD.

    ``state`` is intentionally excluded — lifecycle changes go through the
    state-transition view so ``can_publish`` preconditions are enforced.
    """

    events = forms.ModelMultipleChoiceField(
        queryset=Event.objects.filter(is_active=True).order_by("group__order", "group__name_en", "order", "name_en"),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": "Choose events…"}),
        label=_("Events"),
        help_text=_("Select every event this listing is relevant for."),
    )
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.filter(is_active=True).order_by("parent__order", "parent__name_en", "order", "name_en"),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "tom-select", "data-placeholder": "Choose categories…"}),
        label=_("Categories"),
        help_text=_("At least one category is required to publish."),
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
        )
        widgets = {
            "description_fr": forms.Textarea(attrs={"rows": 5}),
            "description_it": forms.Textarea(attrs={"rows": 5}),
            "description_ar": forms.Textarea(attrs={"rows": 5}),
            "description_en": forms.Textarea(attrs={"rows": 5}),
            "description_es": forms.Textarea(attrs={"rows": 5}),
        }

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
