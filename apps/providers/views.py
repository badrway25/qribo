from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import DetailView, TemplateView

from .forms import (
    StepBusinessForm,
    StepContactForm,
    StepFirstListingForm,
    StepFocusForm,
)
from .models import ProviderProfile


def _user_profile(request) -> ProviderProfile | None:
    return getattr(request.user, "provider_profile", None)


class ProviderDashboardView(LoginRequiredMixin, TemplateView):
    """Provider dashboard shell.

    Logged-in users without a ``ProviderProfile`` are redirected to the
    onboarding wizard. Users mid-wizard are also redirected so they don't
    land on an empty dashboard.
    """

    template_name = "providers/dashboard.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            profile = _user_profile(request)
            if profile is None:
                return redirect("providers:onboarding")
            if not profile.is_onboarded:
                # Resume wizard instead of letting them land on a half-built
                # dashboard.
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
        ctx["completeness"] = profile.completeness()
        ctx["next_action"] = profile.next_action_hint()

        state_counts = dict(
            Listing.objects.filter(provider=profile)
            .values_list("state")
            .annotate(n=Count("id"))
            .values_list("state", "n")
        )
        # M9: action-required counts surface what needs the provider's
        # attention right now (not just "what's open"). Inquiries that are
        # NEW need a first action; quote requests that are NEW or VIEWED but
        # not yet RESPONDED need a reply.
        ctx["glance"] = {
            "listings_draft": state_counts.get(Listing.State.DRAFT, 0),
            "listings_published": state_counts.get(Listing.State.PUBLISHED, 0),
            "listings_archived": state_counts.get(Listing.State.ARCHIVED, 0),
            "inquiries_open": Inquiry.objects.filter(
                provider=profile,
                status__in=[Inquiry.Status.NEW, Inquiry.Status.READ],
            ).count(),
            "inquiries_new": Inquiry.objects.filter(
                provider=profile, status=Inquiry.Status.NEW
            ).count(),
            "quote_requests_open": QuoteRequest.objects.filter(
                provider=profile,
                status__in=[QuoteRequest.Status.NEW, QuoteRequest.Status.VIEWED],
            ).count(),
            "quote_requests_awaiting_reply": QuoteRequest.objects.filter(
                provider=profile,
                status__in=[QuoteRequest.Status.NEW, QuoteRequest.Status.VIEWED],
                responded_at__isnull=True,
            ).count(),
            "review_summary": review_summary(
                Review.objects.filter(provider=profile, status=Review.Status.PUBLISHED)
            ),
        }
        ctx["response_summary"] = profile.effective_response_summary()

        # M12 — explicit "your status" block for the dashboard. Renders
        # three clear signals: verification_state (approved / pending /
        # suspended), the turnaround promise, and a checklist of the
        # remaining gaps before listings can go live.
        ctx["approval_status"] = self._build_approval_status(profile)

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

    # M12 — build a structured "approval status" payload the dashboard
    # template turns into the clear status card. Kept as a method for
    # back-compat; delegates to the module-level helper (M12.5).
    def _build_approval_status(self, profile):
        return build_approval_status(profile)


def build_approval_status(profile) -> dict:
    """Structured payload for the "your storefront status" card.

    M12 shipped this on the provider dashboard; M12.5 lifts it out of the
    view so the onboarding review step can render the exact same
    checklist + copy before the user hits Submit.
    """
    from apps.listings.models import Listing

    state = profile.verification_state
    checklist = [
        (_("Business name and bio"), bool(profile.business_name and profile.bio)),
        (_("At least one event or category"),
         profile.events_served.exists() or profile.categories_served.exists()),
        (_("At least one service area"), profile.service_areas.exists()),
        (_("Public email and phone"),
         bool(profile.public_email and profile.public_phone)),
        (_("At least one published listing"),
         Listing.objects.filter(
             provider=profile, state=Listing.State.PUBLISHED
         ).exists()),
    ]
    if state == profile.VerificationState.APPROVED:
        headline = _("You're approved — your storefront is live.")
        helper = _("Listings you publish go public immediately. Drafts stay private until you publish them.")
    elif state == profile.VerificationState.SUSPENDED:
        headline = _("Your storefront is paused.")
        helper = _("A Qribo team member will be in touch. New listings will not appear publicly until you're restored.")
    else:
        headline = _("Your storefront is under review.")
        helper = _(
            "Our team manually reviews every new provider within 1–2 business days. "
            "You'll receive an email as soon as you're approved, and your published "
            "listings will go live automatically."
        )
    return {
        "state": state,
        "headline": headline,
        "helper": helper,
        "checklist": checklist,
    }


# ---------------------------------------------------------------------------
# Onboarding wizard.
#
# Design: each step owns its URL, but the *entry point* `providers:onboarding`
# routes to the right step so the wizard is resumable. We persist progress
# directly on ``ProviderProfile.onboarding_step`` so a browser restart or a
# bookmark-and-come-back-later just continues where the user left off.
# ---------------------------------------------------------------------------

STEP_META = [
    {
        "number": 1,
        "url_name": "providers:onboarding_business",
        "eyebrow": _("Step 1 of 5"),
        "title": _("Business basics"),
        "description": _("Tell us the name customers will see and a short story about your craft."),
    },
    {
        "number": 2,
        "url_name": "providers:onboarding_focus",
        "eyebrow": _("Step 2 of 5"),
        "title": _("What you serve"),
        "description": _("Pick the events and categories where you shine — we'll surface you there."),
    },
    {
        "number": 3,
        "url_name": "providers:onboarding_contact",
        "eyebrow": _("Step 3 of 5"),
        "title": _("Contact details"),
        "description": _("How customers reach you. Email and phone are required; WhatsApp and Instagram are a nice touch."),
    },
    {
        "number": 4,
        "url_name": "providers:onboarding_listing",
        "eyebrow": _("Step 4 of 5"),
        "title": _("Your first listing"),
        "description": _("A strong first listing makes approval easier. One photo and a few lines is enough to start — you can polish it later."),
    },
    {
        "number": 5,
        "url_name": "providers:onboarding_review",
        "eyebrow": _("Step 5 of 5"),
        "title": _("Review & submit"),
        "description": _("A quick scan of everything you've entered. Submit when you're ready."),
    },
]


def _step_meta(current: int) -> dict:
    """Return a step-meta dict with ``is_current`` and ``is_done`` flags."""
    return {
        "current": current,
        "total": ProviderProfile.ONBOARDING_TOTAL_STEPS,
        "steps": [
            {**s, "is_current": s["number"] == current, "is_done": s["number"] < current}
            for s in STEP_META
        ],
    }


class OnboardingEntryView(LoginRequiredMixin, View):
    """Route users to the right step based on their current progress."""

    def get(self, request, *args, **kwargs):
        profile = _user_profile(request)
        if profile is None:
            return redirect("providers:onboarding_business")
        if profile.is_onboarded:
            return redirect("providers:dashboard")
        # Resume: step numbers are 1-indexed; completed-step field tracks how
        # many we've finished. Next step is step+1 (bounded by total).
        next_step = min(
            profile.onboarding_step + 1, ProviderProfile.ONBOARDING_TOTAL_STEPS
        )
        target = STEP_META[next_step - 1]["url_name"]
        return redirect(target)


class _StepViewMixin(LoginRequiredMixin):
    """Common plumbing for wizard steps.

    Each subclass declares ``step_number`` (1-5), ``form_class`` (for steps 1-4),
    and ``template_name``. Shared context carries the step-meta for the
    progress bar partial.
    """

    step_number: int = 0
    template_name: str = "providers/onboarding/step.html"
    form_class = None

    # Steps 2+ need a profile to bind to. Step 1 creates one on success.
    requires_profile: bool = True

    def get_profile(self, request) -> ProviderProfile | None:
        return _user_profile(request)

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        profile = self.get_profile(request)
        if self.requires_profile and profile is None:
            return redirect("providers:onboarding_business")
        if profile and profile.is_onboarded:
            return redirect("providers:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def get_context(self, form=None, extra=None):
        meta = STEP_META[self.step_number - 1]
        ctx = {
            "profile": self.get_profile(self.request),
            "step": _step_meta(self.step_number),
            "step_eyebrow": meta["eyebrow"],
            "step_title": meta["title"],
            "step_description": meta["description"],
            "form": form,
        }
        if extra:
            ctx.update(extra)
        return ctx

    def mark_step_done(self, profile: ProviderProfile) -> None:
        """Bump ``onboarding_step`` forward if this step is the next unfinished one."""
        if profile.onboarding_step < self.step_number:
            profile.onboarding_step = self.step_number
            profile.save(update_fields=["onboarding_step", "updated_at"])


class StepBusinessView(_StepViewMixin, View):
    step_number = 1
    template_name = "providers/onboarding/step_business.html"
    form_class = StepBusinessForm
    requires_profile = False

    def get(self, request):
        profile = self.get_profile(request)
        form = self.form_class(instance=profile)
        return self._render(form)

    def post(self, request):
        profile = self.get_profile(request)
        form = self.form_class(request.POST, instance=profile)
        if form.is_valid():
            created = profile is None
            instance = form.save(commit=False)
            if created:
                instance.user = request.user
                instance.verification_state = ProviderProfile.VerificationState.PENDING
            instance.save()
            self.mark_step_done(instance)
            return redirect("providers:onboarding_focus")
        return self._render(form)

    def _render(self, form):
        from django.template.response import TemplateResponse

        return TemplateResponse(self.request, self.template_name, self.get_context(form=form))


class StepFocusView(_StepViewMixin, View):
    step_number = 2
    template_name = "providers/onboarding/step_focus.html"
    form_class = StepFocusForm

    def get(self, request):
        profile = self.get_profile(request)
        form = self.form_class(instance=profile)
        return self._render(form)

    def post(self, request):
        profile = self.get_profile(request)
        # M11.5 — pass request.FILES so the storefront_cover ImageField
        # can ingest the optional upload alongside the text fields.
        form = self.form_class(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            self.mark_step_done(profile)
            return redirect("providers:onboarding_contact")
        return self._render(form)

    def _render(self, form):
        from django.template.response import TemplateResponse

        return TemplateResponse(self.request, self.template_name, self.get_context(form=form))


class StepContactView(_StepViewMixin, View):
    step_number = 3
    template_name = "providers/onboarding/step_contact.html"
    form_class = StepContactForm

    def get(self, request):
        profile = self.get_profile(request)
        form = self.form_class(instance=profile)
        return self._render(form)

    def post(self, request):
        profile = self.get_profile(request)
        form = self.form_class(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            self.mark_step_done(profile)
            return redirect("providers:onboarding_listing")
        return self._render(form)

    def _render(self, form):
        from django.template.response import TemplateResponse

        return TemplateResponse(self.request, self.template_name, self.get_context(form=form))


class StepListingView(_StepViewMixin, View):
    step_number = 4
    template_name = "providers/onboarding/step_listing.html"
    form_class = StepFirstListingForm

    def get(self, request):
        profile = self.get_profile(request)
        initial = {
            "events": list(profile.events_served.values_list("pk", flat=True)),
            "categories": list(profile.categories_served.values_list("pk", flat=True)),
        }
        form = self.form_class(initial=initial)
        return self._render(form, profile)

    def post(self, request):
        profile = self.get_profile(request)
        # ``request.POST`` without FILES would silently drop the image; bind
        # both so the form sees the upload.
        form = self.form_class(request.POST, request.FILES)
        if form.is_valid():
            form.save(provider=profile)
            self.mark_step_done(profile)
            return redirect("providers:onboarding_review")
        return self._render(form, profile)

    def _render(self, form, profile):
        from django.template.response import TemplateResponse

        # Allow "skip for now" in the template — the provider can still
        # reach step 5 without a listing, though it's less compelling.
        existing_listings = list(profile.listings.all()[:3])
        return TemplateResponse(
            self.request,
            self.template_name,
            self.get_context(form=form, extra={"existing_listings": existing_listings}),
        )


class StepReviewView(_StepViewMixin, View):
    step_number = 5
    template_name = "providers/onboarding/step_review.html"
    form_class = None

    def get(self, request):
        return self._render(request)

    def post(self, request):
        profile = self.get_profile(request)
        profile.onboarding_step = ProviderProfile.ONBOARDING_COMPLETE
        profile.save(update_fields=["onboarding_step", "updated_at"])
        messages.success(
            request,
            _(
                "Thanks — your provider profile is submitted. We'll notify you as soon as it's approved."
            ),
        )
        return redirect("providers:dashboard")

    def _render(self, request):
        from django.template.response import TemplateResponse

        profile = self.get_profile(request)
        extra = {
            "latest_listing": profile.listings.order_by("-created_at").first(),
            "events_served": profile.events_served.all(),
            "categories_served": profile.categories_served.all(),
            # M12.5 — reuse the dashboard approval-status payload so the
            # review step ends with the same checklist + turnaround copy.
            "approval_status": build_approval_status(profile),
        }
        return TemplateResponse(
            request, self.template_name, self.get_context(extra=extra)
        )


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
        # M11 — split into products vs services so the storefront reads
        # like a real merchant page rather than a homogenous tile dump.
        all_listings = list(listings_qs)
        ctx["listings"] = all_listings  # legacy access kept for old templates
        ctx["listings_count"] = len(all_listings)
        ctx["product_listings"] = [
            l for l in all_listings if l.listing_type == Listing.Type.PRODUCT
        ]
        ctx["service_listings"] = [
            l for l in all_listings
            if l.listing_type in (Listing.Type.SERVICE, Listing.Type.HYBRID)
        ]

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
