from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DetailView, TemplateView

from .forms import ProviderOnboardingForm
from .models import ProviderProfile


def _user_profile(request) -> ProviderProfile | None:
    return getattr(request.user, "provider_profile", None)


class ProviderDashboardView(LoginRequiredMixin, TemplateView):
    """Provider dashboard shell.

    Logged-in users without a ``ProviderProfile`` are redirected to the
    onboarding flow — that's the expected entry path for M3.
    """

    template_name = "providers/dashboard.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and _user_profile(request) is None:
            return redirect("providers:onboarding")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        from django.db.models import Count

        from apps.inquiries.models import Inquiry, QuoteRequest
        from apps.listings.models import Listing
        from apps.reviews.models import Review
        from apps.reviews.views import review_summary

        ctx = super().get_context_data(**kwargs)
        profile = self.request.user.provider_profile
        ctx["profile"] = profile

        state_counts = dict(
            Listing.objects.filter(provider=profile)
            .values_list("state")
            .annotate(n=Count("id"))
            .values_list("state", "n")
        )
        ctx["glance"] = {
            "listings_draft": state_counts.get(Listing.State.DRAFT, 0),
            "listings_published": state_counts.get(Listing.State.PUBLISHED, 0),
            "listings_archived": state_counts.get(Listing.State.ARCHIVED, 0),
            "inquiries_open": Inquiry.objects.filter(
                provider=profile,
                status__in=[Inquiry.Status.NEW, Inquiry.Status.READ],
            ).count(),
            "quote_requests_open": QuoteRequest.objects.filter(
                provider=profile,
                status__in=[QuoteRequest.Status.NEW, QuoteRequest.Status.VIEWED],
            ).count(),
            "review_summary": review_summary(
                Review.objects.filter(provider=profile, status=Review.Status.PUBLISHED)
            ),
        }

        # Inline previews — latest 2 of each stream. Keeps the dashboard
        # operational ("what needs my attention?") instead of just
        # navigational.
        ctx["recent_inquiries"] = list(
            Inquiry.objects.filter(provider=profile)
            .select_related("customer", "listing")
            .order_by("-created_at")[:2]
        )
        ctx["recent_quote_requests"] = list(
            QuoteRequest.objects.filter(provider=profile)
            .select_related("customer", "listing", "event")
            .order_by("-created_at")[:2]
        )
        ctx["recent_reviews"] = list(
            Review.objects.filter(
                provider=profile, status=Review.Status.PUBLISHED
            )
            .select_related("customer", "customer__profile", "listing")
            .order_by("-created_at")[:2]
        )
        return ctx


class ProviderOnboardingView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = ProviderProfile
    form_class = ProviderOnboardingForm
    template_name = "providers/onboarding.html"
    success_url = reverse_lazy("providers:dashboard")
    success_message = _(
        "Your provider profile was submitted and is pending review."
    )

    def dispatch(self, request, *args, **kwargs):
        # If the user already has a provider profile, there's nothing to
        # onboard — send them to the dashboard.
        if request.user.is_authenticated and _user_profile(request) is not None:
            return redirect("providers:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form) -> HttpResponseRedirect:
        form.instance.user = self.request.user
        # New profiles always start at PENDING; the model default enforces it,
        # but we pin it explicitly for clarity.
        form.instance.verification_state = ProviderProfile.VerificationState.PENDING
        return super().form_valid(form)


class ProviderPublicDetailView(DetailView):
    """Public provider page. Only approved providers are visible."""

    model = ProviderProfile
    template_name = "providers/public_detail.html"
    context_object_name = "profile"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_object(self, queryset=None) -> ProviderProfile:
        profile = get_object_or_404(
            ProviderProfile.objects.select_related("user"), slug=self.kwargs["slug"]
        )
        if not profile.is_publicly_visible:
            raise Http404("Provider is not publicly visible.")
        return profile

    def get_context_data(self, **kwargs):
        # Local imports to avoid providers ↔ {listings, reviews} cycles.
        from apps.listings.models import Listing
        from apps.reviews.models import Review
        from apps.reviews.views import published_reviews_for_provider, review_summary

        ctx = super().get_context_data(**kwargs)
        profile: ProviderProfile = ctx["profile"]
        listings_qs = (
            Listing.objects.filter(
                provider=profile, state=Listing.State.PUBLISHED
            )
            .prefetch_related("images", "categories", "events")
            .order_by("-updated_at")
        )
        ctx["listings"] = listings_qs
        ctx["listings_count"] = listings_qs.count()

        reviews_qs = published_reviews_for_provider(profile).order_by("-created_at")
        ctx["review_summary"] = review_summary(reviews_qs)
        ctx["reviews"] = reviews_qs[:6]
        ctx["can_review"] = Review.is_customer_eligible(self.request.user, profile)
        ctx["already_reviewed"] = (
            self.request.user.is_authenticated
            and Review.objects.filter(
                customer=self.request.user, provider=profile, listing__isnull=True
            ).exists()
        )
        return ctx
