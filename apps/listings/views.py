from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import ListingForm, ListingImageFormSet
from .models import Listing


# ---------------------------------------------------------------------------
# Shared provider-scoped mixin
# ---------------------------------------------------------------------------
class ProviderRequiredMixin(LoginRequiredMixin):
    """Require a ProviderProfile. Unauthenticated users get the LoginRequired
    redirect; authenticated users without a profile are sent to onboarding."""

    require_approved = False

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        profile = getattr(request.user, "provider_profile", None)
        if profile is None:
            return redirect("providers:onboarding")
        if self.require_approved and not profile.is_approved:
            messages.warning(
                request,
                _("Your provider profile must be approved before you can do that."),
            )
            return redirect("providers:dashboard")
        return super().dispatch(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# Dashboard: list / create / update
# ---------------------------------------------------------------------------
class DashboardListingListView(ProviderRequiredMixin, ListView):
    template_name = "listings/dashboard_list.html"
    context_object_name = "listings"

    def get_queryset(self):
        return (
            self.request.user.provider_profile.listings
            .prefetch_related("images", "categories", "events")
            .order_by("-updated_at")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Attach a lightweight "publish readiness" payload per listing so the
        # list can show blockers inline without re-running can_publish() in
        # the template. We only compute for DRAFT rows — published/archived
        # already cleared the gate.
        readiness: dict[int, dict] = {}
        for listing in ctx["listings"]:
            if listing.state == Listing.State.DRAFT:
                ok, reasons = listing.can_publish()
                readiness[listing.pk] = {"ok": ok, "reasons": reasons}
        ctx["publish_readiness"] = readiness
        return ctx


class _ListingFormMixin:
    """Shared form+formset plumbing for create and update."""

    model = Listing
    form_class = ListingForm
    template_name = "listings/dashboard_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.method == "POST":
            ctx["image_formset"] = ListingImageFormSet(
                self.request.POST, self.request.FILES, instance=self.object
            )
        else:
            ctx["image_formset"] = ListingImageFormSet(instance=self.object)
        return ctx

    def form_valid(self, form):
        # Bind the listing to the current provider before saving so the M2Ms
        # can be associated and the formset can reference a saved instance.
        if self.object is None:
            form.instance.provider = self.request.user.provider_profile
        response = super().form_valid(form)
        # ``self.object`` is now set by CreateView/UpdateView.
        ctx = self.get_context_data()
        formset = ListingImageFormSet(
            self.request.POST, self.request.FILES, instance=self.object
        )
        if formset.is_valid():
            formset.save()
        else:
            # Invalid image rows — render the form with errors instead of
            # silently discarding them.
            ctx["image_formset"] = formset
            return self.render_to_response(ctx)
        return response

    def get_success_url(self) -> str:
        return reverse("listings:dashboard_edit", kwargs={"slug": self.object.slug})


class DashboardListingCreateView(ProviderRequiredMixin, _ListingFormMixin, CreateView):
    require_approved = True  # Only approved providers can create listings.
    object = None

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["is_create"] = True
        return ctx


class DashboardListingUpdateView(ProviderRequiredMixin, _ListingFormMixin, UpdateView):
    slug_url_kwarg = "slug"

    def get_queryset(self):
        # Ownership enforced at queryset level: non-owners get 404 naturally.
        return Listing.objects.filter(provider=self.request.user.provider_profile)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["is_create"] = False
        listing: Listing = self.object
        allowed = listing.ALLOWED_TRANSITIONS.get(listing.state, set())
        ctx["allowed_transitions"] = sorted(allowed)
        ctx["publish_ok"], ctx["publish_reasons"] = listing.can_publish()
        return ctx

    def form_valid(self, form):
        response = super().form_valid(form)
        # M13 — confirm the save explicitly. Without a flash the page
        # just re-renders and the provider is left guessing.
        messages.success(self.request, _("Your listing has been saved."))
        return response


class DashboardListingTransitionView(ProviderRequiredMixin, View):
    """POST-only endpoint that transitions a listing's lifecycle state."""

    http_method_names = ["post"]

    def post(self, request, slug: str, *args, **kwargs):
        listing = get_object_or_404(
            Listing.objects.filter(provider=request.user.provider_profile),
            slug=slug,
        )
        target = request.POST.get("to", "")
        if target not in Listing.State.values:
            messages.error(request, _("Unknown target state."))
            return redirect("listings:dashboard_edit", slug=listing.slug)
        try:
            changed = listing.transition_to(target)
        except ValidationError as exc:
            # Flatten into a single human-readable line.
            detail = "; ".join(
                str(m) for lst in exc.message_dict.values() for m in lst
            )
            messages.error(request, _("Could not change state: %(detail)s") % {"detail": detail})
        else:
            if changed:
                messages.success(
                    request,
                    _("Listing is now %(state)s.") % {"state": listing.get_state_display()},
                )
            else:
                messages.info(
                    request,
                    _("Listing is already %(state)s.") % {"state": listing.get_state_display()},
                )
        return redirect("listings:dashboard_edit", slug=listing.slug)


# ---------------------------------------------------------------------------
# Public detail
# ---------------------------------------------------------------------------
class PublicListingDetailView(DetailView):
    model = Listing
    template_name = "listings/public_detail.html"
    context_object_name = "listing"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_object(self, queryset=None) -> Listing:
        listing = get_object_or_404(
            Listing.objects.select_related("provider", "provider__user")
            .prefetch_related("images", "categories", "events"),
            slug=self.kwargs["slug"],
        )
        if not listing.is_publicly_visible:
            raise Http404("Listing is not publicly visible.")
        return listing

    def get_context_data(self, **kwargs):
        # Local imports to avoid an apps.listings ↔ engagement import cycle.
        from apps.common.city_memory import get_remembered_city
        from apps.favorites.models import Favorite
        from apps.inquiries.forms import InquiryForm
        from apps.providers.models import ProviderProfile
        from apps.reviews.models import Review
        from apps.reviews.views import published_reviews_for_listing, review_summary

        ctx = super().get_context_data(**kwargs)
        listing: Listing = ctx["listing"]
        ctx["provider"] = listing.provider
        # Only show images whose backing file is actually present, so missing
        # uploads don't render as broken/alt-text-only frames.
        ctx["gallery"] = listing.existing_images()

        ctx["inquiry_form"] = InquiryForm()
        if self.request.user.is_authenticated:
            ctx["is_favorited"] = Favorite.objects.filter(
                user=self.request.user, listing=listing
            ).exists()
        else:
            ctx["is_favorited"] = False

        # Listing-scoped published reviews + CTA eligibility.
        listing_reviews = published_reviews_for_listing(listing).order_by("-created_at")
        ctx["review_summary"] = review_summary(listing_reviews)
        ctx["reviews"] = listing_reviews[:6]
        ctx["can_review"] = Review.is_customer_eligible(
            self.request.user, listing.provider
        )
        ctx["already_reviewed"] = (
            self.request.user.is_authenticated
            and Review.objects.filter(
                customer=self.request.user, listing=listing
            ).exists()
        )

        # ----- M11: continuation feeds ---------------------------------
        # Base queryset of publicly visible siblings (excludes the current
        # listing). Reused by every continuation block so we only build the
        # JOIN/filter chain once.
        siblings = (
            Listing.objects.filter(
                state=Listing.State.PUBLISHED,
                provider__verification_state=ProviderProfile.VerificationState.APPROVED,
            )
            .exclude(pk=listing.pk)
            .select_related("provider")
            .prefetch_related("images", "categories", "events")
            .order_by("-updated_at")
        )

        # M13 — each continuation feed drops anything the earlier feed
        # already rendered so the page never shows the same listing twice.
        seen_ids: set[int] = set()

        # 1. More from this provider — strongest cross-link.
        more_from_provider = list(siblings.filter(provider=listing.provider)[:3])
        ctx["more_from_provider"] = more_from_provider
        seen_ids.update(l.id for l in more_from_provider)

        # 2. Same universe(s). Match listings tagged with any of *this*
        #    listing's universes OR whose provider is tagged with one.
        #    Build a single OR-of-Q filter — SQLite rejects sliced-union.
        if listing.universe_slugs:
            from django.db.models import Q

            u_q = Q()
            for u_slug in listing.universe_slugs:
                u_q |= Q(universes__icontains=u_slug) | Q(
                    provider__universes__icontains=u_slug
                )
            similar_in_universe = list(
                siblings.filter(u_q).exclude(id__in=seen_ids).distinct()[:3]
            )
        else:
            similar_in_universe = []
        ctx["similar_in_universe"] = similar_in_universe
        seen_ids.update(l.id for l in similar_in_universe)

        # 3. Same primary event — useful for "you're shopping for a wedding,
        #    here are other wedding-ready providers".
        primary_event = listing.events.first()
        if primary_event is not None:
            related_for_event = list(
                siblings.filter(events=primary_event)
                .exclude(id__in=seen_ids)
                .distinct()[:3]
            )
            ctx["related_for_event"] = related_for_event
            ctx["related_event"] = primary_event
            seen_ids.update(l.id for l in related_for_event)
        else:
            ctx["related_for_event"] = []
            ctx["related_event"] = None

        # 4. M11 city memory — listings whose provider serves the
        #    remembered city (or this provider's primary area as fallback).
        remembered = get_remembered_city(self.request)
        anchor_area = remembered or listing.provider.primary_service_area
        if anchor_area is not None:
            target_slugs = [anchor_area.slug] + list(
                anchor_area.children.values_list("slug", flat=True)
            )
            ctx["near_anchor"] = list(
                siblings.filter(provider__service_areas__slug__in=target_slugs)
                .exclude(id__in=seen_ids)
                .distinct()[:3]
            )
            ctx["anchor_area"] = anchor_area
            ctx["anchor_is_remembered"] = remembered is not None
        else:
            ctx["near_anchor"] = []
            ctx["anchor_area"] = None
            ctx["anchor_is_remembered"] = False

        return ctx
