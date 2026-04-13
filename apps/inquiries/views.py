from __future__ import annotations

from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from apps.listings.models import Listing

from .forms import InquiryForm
from .models import Inquiry


# ---------------------------------------------------------------------------
# Create an inquiry from the public listing page
# ---------------------------------------------------------------------------
@require_POST
def inquiry_create(request, slug: str):
    """POST-only inquiry create. Anonymous users get redirected to login
    with `?next=` pointing back at the listing detail page so they can
    re-attempt after authentication."""
    listing = get_object_or_404(Listing, slug=slug)
    if not listing.is_publicly_visible:
        raise Http404("Listing is not publicly visible.")

    if not request.user.is_authenticated:
        login_url = reverse("account_login")
        return HttpResponseRedirect(
            f"{login_url}?{urlencode({'next': listing.get_absolute_url()})}"
        )

    form = InquiryForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Please write a message before sending."))
        return redirect(listing.get_absolute_url())

    inquiry = form.save(commit=False)
    inquiry.customer = request.user
    inquiry.listing = listing
    inquiry.provider = listing.provider  # denormalised at create-time
    inquiry.status = Inquiry.Status.NEW
    inquiry.save()
    messages.success(
        request,
        _("Your inquiry was sent. The provider will reach out by email."),
    )
    return redirect(listing.get_absolute_url())


# ---------------------------------------------------------------------------
# Customer inbox: inquiries I sent
# ---------------------------------------------------------------------------
class MyInquiriesView(LoginRequiredMixin, ListView):
    template_name = "inquiries/my_inquiries.html"
    context_object_name = "inquiries"
    paginate_by = None

    def get_queryset(self):
        return (
            Inquiry.objects.filter(customer=self.request.user)
            .select_related("listing", "provider")
            .order_by("-created_at")
        )


# ---------------------------------------------------------------------------
# Provider inbox: inquiries addressed to my listings
# ---------------------------------------------------------------------------
class ProviderInquiriesView(LoginRequiredMixin, ListView):
    template_name = "inquiries/provider_inbox.html"
    context_object_name = "inquiries"
    paginate_by = None

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and getattr(
            request.user, "provider_profile", None
        ) is None:
            return redirect("providers:onboarding")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return (
            Inquiry.objects.filter(provider=self.request.user.provider_profile)
            .select_related("customer", "listing")
            .order_by("-created_at")
        )


# ---------------------------------------------------------------------------
# Provider state-transition endpoint
# ---------------------------------------------------------------------------
class InquiryTransitionView(LoginRequiredMixin, View):
    """POST-only. Owner-scoped: a provider can only transition inquiries
    addressed to themselves."""

    http_method_names = ["post"]

    def post(self, request, pk: int, *args, **kwargs):
        if getattr(request.user, "provider_profile", None) is None:
            return redirect("providers:onboarding")
        inquiry = get_object_or_404(
            Inquiry.objects.filter(provider=request.user.provider_profile),
            pk=pk,
        )
        target = request.POST.get("to", "")
        if target not in Inquiry.Status.values:
            messages.error(request, _("Unknown target status."))
            return redirect("inquiries:provider_inbox")
        try:
            changed = inquiry.transition_to(target)
        except ValidationError as exc:
            detail = "; ".join(
                str(m) for lst in exc.message_dict.values() for m in lst
            )
            messages.error(
                request,
                _("Could not change status: %(detail)s") % {"detail": detail},
            )
        else:
            if changed:
                messages.success(
                    request,
                    _("Inquiry marked %(state)s.")
                    % {"state": inquiry.get_status_display()},
                )
            else:
                messages.info(
                    request,
                    _("Inquiry was already %(state)s.")
                    % {"state": inquiry.get_status_display()},
                )
        return redirect("inquiries:provider_inbox")
