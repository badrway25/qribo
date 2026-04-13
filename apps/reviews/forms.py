from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Review


class ReviewForm(forms.ModelForm):
    """Single form for both provider-level and listing-level reviews.

    The view sets `provider` (and optionally `listing`) before saving;
    those FKs are not exposed in the form to keep tampering impossible.
    Eligibility is enforced upstream of the form (in the view's dispatch),
    but `clean` re-checks as a defence in depth.
    """

    rating = forms.TypedChoiceField(
        label=_("Rating"),
        choices=[
            (5, _("5 — Excellent")),
            (4, _("4 — Very good")),
            (3, _("3 — Good")),
            (2, _("2 — Fair")),
            (1, _("1 — Poor")),
        ],
        coerce=int,
        widget=forms.Select(),
    )

    class Meta:
        model = Review
        fields = ("rating", "body")
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 6,
                    "maxlength": 2000,
                    "placeholder": _(
                        "What was your experience like? Be specific — what worked, "
                        "what could improve, who would benefit from this provider."
                    ),
                }
            ),
        }
