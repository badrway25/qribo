"""Staff-only approvals queue for provider moderation.

These views are intentionally separate from Django admin. Django admin is
still wired up for direct ProviderProfile edits; this surface gives staff a
focused queue (pending first, filterable, with all submitted info on one
page) so approval decisions take seconds instead of minutes.
"""
from __future__ import annotations

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from apps.providers.models import Country, LegalForm, ProviderProfile

from .notifications import notify_provider_state_change


@staff_member_required
def queue(request):
    """List of providers awaiting moderation, with light filtering.

    Default sort: pending first (most recently created), then approved,
    then suspended. Filters are GET query params so URLs stay shareable.
    """
    qs = (
        ProviderProfile.objects.select_related("user")
        .prefetch_related("service_areas", "categories_served", "events_served", "listings")
        .order_by("verification_state", "-created_at")
    )

    # Filters
    state = (request.GET.get("state") or "").strip()
    if state in ProviderProfile.VerificationState.values:
        qs = qs.filter(verification_state=state)
    country = (request.GET.get("country") or "").strip().lower()
    if country in {c for c, _lbl in Country.choices}:
        qs = qs.filter(country=country)
    legal_form = (request.GET.get("legal_form") or "").strip()
    if legal_form in {c for c, _lbl in LegalForm.choices}:
        qs = qs.filter(legal_form=legal_form)
    invoice = (request.GET.get("invoice") or "").strip()
    if invoice == "yes":
        qs = qs.filter(invoice_available=True)
    elif invoice == "no":
        qs = qs.filter(invoice_available=False)

    # Counts for the header pills (always against the unfiltered set so the
    # numbers don't shift when staff applies a filter — gives a stable view
    # of the queue's true shape).
    base = ProviderProfile.objects.all()
    counts = {
        "total": base.count(),
        "pending": base.filter(
            verification_state=ProviderProfile.VerificationState.PENDING
        ).count(),
        "approved": base.filter(
            verification_state=ProviderProfile.VerificationState.APPROVED
        ).count(),
        "suspended": base.filter(
            verification_state=ProviderProfile.VerificationState.SUSPENDED
        ).count(),
    }

    return render(
        request,
        "approvals/queue.html",
        {
            "providers": qs[:200],  # safety cap; staff can filter to narrow
            "counts": counts,
            "selected": {
                "state": state,
                "country": country,
                "legal_form": legal_form,
                "invoice": invoice,
            },
            "country_choices": Country.choices,
            "legal_form_choices": LegalForm.choices,
            "state_choices": ProviderProfile.VerificationState.choices,
        },
    )


@staff_member_required
def detail(request, slug: str):
    """Single-provider review page — all info on one screen."""
    profile = get_object_or_404(
        ProviderProfile.objects.select_related("user").prefetch_related(
            "service_areas",
            "categories_served",
            "events_served",
            "listings__images",
        ),
        slug=slug,
    )
    listings = list(profile.listings.all().order_by("-created_at"))
    return render(
        request,
        "approvals/detail.html",
        {
            "profile": profile,
            "listings": listings,
            "completeness": profile.completeness(),
            "languages_display": profile.languages_spoken_display(),
            "service_offers": profile.service_offers,
        },
    )


@staff_member_required
@require_POST
def transition(request, slug: str):
    """POST-only state transition. Confirms via the model's transition_to.

    On a successful change we send an email to the provider. The email
    helper is silent on failure (uses fail_silently=True at send time) so
    a flaky SMTP backend doesn't block staff.
    """
    profile = get_object_or_404(ProviderProfile, slug=slug)
    target = (request.POST.get("to") or "").strip()
    if target not in ProviderProfile.VerificationState.values:
        messages.error(request, _("Unknown target state."))
        return redirect("approvals:queue")
    try:
        profile.transition_to(target)
    except ValidationError as exc:
        detail_msg = "; ".join(
            str(m) for lst in exc.message_dict.values() for m in lst
        )
        messages.error(
            request,
            _("Could not change state: %(detail)s") % {"detail": detail_msg},
        )
    else:
        notify_provider_state_change(profile, target)
        if target == ProviderProfile.VerificationState.APPROVED:
            messages.success(
                request,
                _("Approved %(name)s — they've been notified by email.")
                % {"name": profile.business_name},
            )
        elif target == ProviderProfile.VerificationState.SUSPENDED:
            messages.warning(
                request,
                _("Suspended %(name)s — they've been notified by email.")
                % {"name": profile.business_name},
            )
        else:
            messages.info(
                request,
                _("State changed to %(state)s.") % {"state": profile.get_verification_state_display()},
            )
    # Stay on the detail page if the user was there, otherwise back to queue.
    next_url = request.POST.get("next") or reverse("approvals:queue")
    return redirect(next_url)
