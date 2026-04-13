from django import forms
from django.utils.translation import gettext_lazy as _

from apps.taxonomy.models import Category, Event

from .models import Inquiry, QuoteRequest


class InquiryForm(forms.ModelForm):
    """Customer-facing inquiry form embedded on the public listing page."""

    class Meta:
        model = Inquiry
        fields = ("message",)
        widgets = {
            "message": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": _(
                        "Tell the provider what you're planning — date, "
                        "guest count, location, anything that helps them quote."
                    ),
                    "maxlength": 2000,
                }
            )
        }


class QuoteRequestForm(forms.ModelForm):
    """Structured-lead form. The view sets `customer / listing / provider`
    before saving — those FKs are not exposed here, so user tampering can't
    redirect a quote to a different provider."""

    event = forms.ModelChoiceField(
        queryset=Event.objects.filter(is_active=True).order_by(
            "group__order", "group__name_en", "order", "name_en"
        ),
        required=False,
        widget=forms.Select(attrs={"class": "tom-select-single"}),
        label=_("Event"),
        help_text=_("Which moment is this for?"),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True).order_by(
            "parent__order", "parent__name_en", "order", "name_en"
        ),
        required=False,
        widget=forms.Select(attrs={"class": "tom-select-single"}),
        label=_("Category"),
        help_text=_("Optional — narrows the kind of service you need."),
    )

    class Meta:
        model = QuoteRequest
        fields = (
            "event",
            "category",
            "event_date",
            "flexible_date",
            "guest_count",
            "budget_min",
            "budget_max",
            "currency_code",
            "preferred_contact_method",
            "customer_name",
            "customer_email",
            "customer_phone",
            "message",
        )
        widgets = {
            "event_date": forms.DateInput(
                attrs={"type": "date", "class": "flatpickr-date"}
            ),
            "message": forms.Textarea(
                attrs={
                    "rows": 6,
                    "maxlength": 3000,
                    "placeholder": _(
                        "Anything that helps the provider give you an accurate "
                        "estimate — venue, dietary needs, style references, "
                        "delivery vs pick-up, anything else relevant."
                    ),
                }
            ),
        }
