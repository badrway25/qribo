from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Inquiry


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
