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
        ctx = super().get_context_data(**kwargs)
        ctx["profile"] = self.request.user.provider_profile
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
        from apps.listings.models import Listing  # local import avoids an
        # apps.providers ↔ apps.listings import cycle at module load.

        ctx = super().get_context_data(**kwargs)
        profile: ProviderProfile = ctx["profile"]
        ctx["listings"] = (
            Listing.objects.filter(
                provider=profile, state=Listing.State.PUBLISHED
            )
            .prefetch_related("images", "categories", "events")
            .order_by("-updated_at")
        )
        return ctx
