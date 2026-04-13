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
        widget=forms.CheckboxSelectMultiple,
        label=_("Events"),
        help_text=_("Select every event this listing is relevant for."),
    )
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.filter(is_active=True).order_by("parent__order", "parent__name_en", "order", "name_en"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label=_("Categories"),
        help_text=_("At least one category is required to publish."),
    )

    class Meta:
        model = Listing
        fields = (
            "title_en",
            "title_ar",
            "title_fr",
            "description_en",
            "description_ar",
            "description_fr",
            "listing_type",
            "price_amount",
            "currency_code",
            "events",
            "categories",
        )
        widgets = {
            "description_en": forms.Textarea(attrs={"rows": 5}),
            "description_ar": forms.Textarea(attrs={"rows": 5}),
            "description_fr": forms.Textarea(attrs={"rows": 5}),
        }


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
