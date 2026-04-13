from django import forms

from .models import ProviderProfile


class ProviderOnboardingForm(forms.ModelForm):
    """Fields a user fills in to become a provider.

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
