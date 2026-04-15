from __future__ import annotations

from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from apps.listings.models import Listing

from .forms import InquiryForm, QuoteRequestForm, QuoteRequestResponseForm
from .models import Inquiry, QuoteRequest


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


# ===========================================================================
# Quote requests — structured leads
# ===========================================================================
def _customer_initials(user) -> dict:
    """Sensible defaults for the quote-request form's contact fields."""
    profile = getattr(user, "profile", None)
    name = (profile.display_name if profile else "") or user.email.split("@", 1)[0]
    return {"customer_name": name, "customer_email": user.email}


def quote_request_create(request, slug: str):
    """GET renders the structured form; POST creates the QuoteRequest.
    Anonymous users get redirected to login with `?next=` pointing at this
    same page so they can pick up where they left off after authenticating.
    """
    listing = get_object_or_404(Listing, slug=slug)
    if not listing.is_publicly_visible:
        raise Http404("Listing is not publicly visible.")

    if not request.user.is_authenticated:
        login_url = reverse("account_login")
        return HttpResponseRedirect(
            f"{login_url}?{urlencode({'next': reverse('inquiries:quote_create', kwargs={'slug': slug})})}"
        )

    if request.method == "POST":
        form = QuoteRequestForm(request.POST)
        if form.is_valid():
            qr: QuoteRequest = form.save(commit=False)
            qr.customer = request.user
            qr.listing = listing
            qr.provider = listing.provider  # denormalised at create-time
            qr.status = QuoteRequest.Status.NEW
            qr.full_clean()  # enforce budget_max ≥ budget_min
            qr.save()
            messages.success(
                request,
                _(
                    "Your quote request was sent. The provider will reach out "
                    "with an estimate."
                ),
            )
            return redirect("inquiries:my_quote_requests")
        # Form invalid — fall through to render with errors.
    else:
        initial = _customer_initials(request.user)
        # Pre-select the listing's first event/category as a sensible default,
        # but do not constrain the choice.
        ev = listing.events.filter(is_active=True).first()
        cat = listing.categories.filter(is_active=True).first()
        if ev:
            initial["event"] = ev
        if cat:
            initial["category"] = cat
        if listing.currency_code:
            initial["currency_code"] = listing.currency_code
        form = QuoteRequestForm(initial=initial)

    return render(
        request,
        "inquiries/quote_request_form.html",
        {"form": form, "listing": listing, "provider": listing.provider},
    )


class MyQuoteRequestsView(LoginRequiredMixin, ListView):
    template_name = "inquiries/my_quote_requests.html"
    context_object_name = "quote_requests"
    paginate_by = None

    def get_queryset(self):
        return (
            QuoteRequest.objects.filter(customer=self.request.user)
            .select_related("listing", "provider", "event", "category")
            .order_by("-created_at")
        )


class ProviderQuoteInboxView(LoginRequiredMixin, ListView):
    template_name = "inquiries/provider_quote_inbox.html"
    context_object_name = "quote_requests"
    paginate_by = None

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and getattr(
            request.user, "provider_profile", None
        ) is None:
            return redirect("providers:onboarding")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return (
            QuoteRequest.objects.filter(provider=self.request.user.provider_profile)
            .select_related("customer", "listing", "event", "category")
            .order_by("-created_at")
        )


class QuoteRequestRespondView(LoginRequiredMixin, View):
    """M9 — provider opens a quote request, sees the brief, and replies.

    GET marks the row VIEWED (auto-advance from NEW), then renders the
    detail + response form. POST validates the form and calls
    ``record_response`` which advances the lifecycle to RESPONDED and
    fires the customer-notification signal.

    Owner-scoped at the queryset layer: a provider can only act on their
    own quote requests.
    """

    template_name = "inquiries/provider_quote_respond.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and getattr(
            request.user, "provider_profile", None
        ) is None:
            return redirect("providers:onboarding")
        return super().dispatch(request, *args, **kwargs)

    def _get_quote(self, request, pk: int) -> QuoteRequest:
        return get_object_or_404(
            QuoteRequest.objects.select_related("customer", "listing", "event", "category", "provider")
            .filter(provider=request.user.provider_profile),
            pk=pk,
        )

    def get(self, request, pk: int):
        qr = self._get_quote(request, pk)
        # Auto-mark VIEWED on first open. Idempotent — no-op if not in NEW.
        qr.mark_viewed()
        form = QuoteRequestResponseForm(instance=qr)
        return render(request, self.template_name, {"qr": qr, "form": form})

    def post(self, request, pk: int):
        qr = self._get_quote(request, pk)
        form = QuoteRequestResponseForm(request.POST, instance=qr)
        if not form.is_valid():
            return render(request, self.template_name, {"qr": qr, "form": form})
        qr.record_response(
            message=form.cleaned_data["response_message"],
            response_type=form.cleaned_data["response_type"],
            follow_up_date=form.cleaned_data.get("follow_up_date"),
        )
        # Lazy import to avoid signals.py import-cycle gotchas.
        from .signals import email_customer_on_quote_response
        email_customer_on_quote_response(qr)
        messages.success(
            request,
            _("Reply sent — %(name)s has been notified by email.")
            % {"name": qr.customer_name or qr.customer.email},
        )
        return redirect("inquiries:provider_quote_inbox")


class QuoteRequestTransitionView(LoginRequiredMixin, View):
    """POST-only. Owner-scoped at the queryset layer."""

    http_method_names = ["post"]

    def post(self, request, pk: int, *args, **kwargs):
        if getattr(request.user, "provider_profile", None) is None:
            return redirect("providers:onboarding")
        qr = get_object_or_404(
            QuoteRequest.objects.filter(provider=request.user.provider_profile),
            pk=pk,
        )
        target = request.POST.get("to", "")
        if target not in QuoteRequest.Status.values:
            messages.error(request, _("Unknown target status."))
            return redirect("inquiries:provider_quote_inbox")
        try:
            changed = qr.transition_to(target)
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
                    _("Quote request marked %(state)s.")
                    % {"state": qr.get_status_display()},
                )
            else:
                messages.info(
                    request,
                    _("Quote request was already %(state)s.")
                    % {"state": qr.get_status_display()},
                )
        return redirect("inquiries:provider_quote_inbox")
