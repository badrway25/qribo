from __future__ import annotations

from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, ListView

from apps.listings.models import Listing
from apps.providers.models import ProviderProfile

from .forms import ReviewForm
from .models import Review


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
def _login_redirect(request, next_url: str) -> HttpResponseRedirect:
    return HttpResponseRedirect(
        f"{reverse('account_login')}?{urlencode({'next': next_url})}"
    )


def published_reviews_for_provider(provider: ProviderProfile):
    return (
        Review.objects.filter(provider=provider, status=Review.Status.PUBLISHED)
        .select_related("customer", "customer__profile", "listing")
    )


def published_reviews_for_listing(listing: Listing):
    return (
        Review.objects.filter(
            listing=listing, status=Review.Status.PUBLISHED
        ).select_related("customer", "customer__profile")
    )


def review_summary(qs) -> dict:
    """Aggregate `{count, average}` for a published-review queryset."""
    agg = qs.aggregate(count=Count("id"), average=Avg("rating"))
    return {
        "count": agg["count"] or 0,
        "average": round(agg["average"], 1) if agg["average"] is not None else None,
    }


# ---------------------------------------------------------------------------
# Create flows
# ---------------------------------------------------------------------------
class _ReviewCreateBase(CreateView):
    """Shared logic for both provider-level and listing-level creation."""

    model = Review
    form_class = ReviewForm
    template_name = "reviews/create.html"

    # Subclasses populate these in `_resolve_targets`.
    _target_provider: ProviderProfile | None = None
    _target_listing: Listing | None = None
    _back_url: str = "/"

    def dispatch(self, request, *args, **kwargs):
        self._resolve_targets(*args, **kwargs)

        if not request.user.is_authenticated:
            return _login_redirect(request, self._back_url)

        # Eligibility gate (UX layer + defence-in-depth).
        if not Review.is_customer_eligible(request.user, self._target_provider):
            messages.warning(
                request,
                _(
                    "You can leave a review after the provider has replied to or "
                    "closed an inquiry from you."
                ),
            )
            return redirect(self._back_url)

        # Per-target uniqueness pre-check (the UniqueConstraint also enforces
        # this, but a friendly redirect beats an IntegrityError page).
        existing = Review.objects.filter(
            customer=request.user,
            provider=self._target_provider,
            listing=self._target_listing,
        ).first()
        if existing:
            messages.info(
                request,
                _("You've already reviewed this. See it from your reviews page."),
            )
            return redirect("reviews:my_reviews")

        return super().dispatch(request, *args, **kwargs)

    def _resolve_targets(self, *args, **kwargs) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["target_provider"] = self._target_provider
        ctx["target_listing"] = self._target_listing
        ctx["back_url"] = self._back_url
        return ctx

    def form_valid(self, form):
        review: Review = form.save(commit=False)
        review.customer = self.request.user
        review.provider = self._target_provider
        review.listing = self._target_listing
        review.status = Review.Status.PENDING
        # `full_clean` runs the model-level provider/listing consistency check.
        review.full_clean()
        review.save()
        messages.success(
            self.request,
            _(
                "Thanks for your review — it'll appear publicly once our team "
                "has reviewed it."
            ),
        )
        return redirect("reviews:my_reviews")


class ProviderReviewCreateView(_ReviewCreateBase):
    """Create a provider-level review (no listing scope)."""

    def _resolve_targets(self, *args, **kwargs):
        self._target_provider = get_object_or_404(
            ProviderProfile, slug=kwargs["slug"]
        )
        self._target_listing = None
        self._back_url = self._target_provider.get_absolute_url()


class ListingReviewCreateView(_ReviewCreateBase):
    """Create a listing-level review (provider derived from the listing)."""

    def _resolve_targets(self, *args, **kwargs):
        listing = get_object_or_404(Listing, slug=kwargs["slug"])
        self._target_listing = listing
        self._target_provider = listing.provider
        self._back_url = listing.get_absolute_url()


# ---------------------------------------------------------------------------
# Customer surface: my reviews
# ---------------------------------------------------------------------------
class MyReviewsView(LoginRequiredMixin, ListView):
    template_name = "reviews/my_reviews.html"
    context_object_name = "reviews"

    def get_queryset(self):
        return (
            Review.objects.filter(customer=self.request.user)
            .select_related("provider", "listing")
            .order_by("-created_at")
        )


# ---------------------------------------------------------------------------
# Provider surface: reviews about me (read-only — providers don't moderate)
# ---------------------------------------------------------------------------
class ProviderReviewsView(LoginRequiredMixin, ListView):
    template_name = "reviews/provider_inbox.html"
    context_object_name = "reviews"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and getattr(
            request.user, "provider_profile", None
        ) is None:
            return redirect("providers:onboarding")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return (
            Review.objects.filter(provider=self.request.user.provider_profile)
            .select_related("customer", "customer__profile", "listing")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        published = self.get_queryset().filter(status=Review.Status.PUBLISHED)
        ctx["summary"] = review_summary(published)
        return ctx
