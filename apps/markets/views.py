from __future__ import annotations

from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _

from apps.listings.models import Listing
from apps.providers.models import Country, ProviderProfile, ServiceArea
from apps.taxonomy.models import Category, Event


# ---------------------------------------------------------------------------
# Belgium-first landing pages.
#
# These are pure composition of existing data — no new models. Each view
# builds a curated snapshot for a country + optional facet, framed with a
# premium hero.
# ---------------------------------------------------------------------------
def _country_ctx(country_code: str) -> dict:
    """Approved providers and published listings scoped to a country."""
    providers_qs = (
        ProviderProfile.objects.filter(
            country=country_code,
            verification_state=ProviderProfile.VerificationState.APPROVED,
        )
        .prefetch_related("service_areas", "categories_served", "events_served")
        .order_by("-updated_at")
    )
    listings_qs = (
        Listing.objects.filter(
            state=Listing.State.PUBLISHED,
            provider__country=country_code,
            provider__verification_state=ProviderProfile.VerificationState.APPROVED,
        )
        .select_related("provider")
        .prefetch_related("images", "categories", "events")
        .order_by("-updated_at")
    )
    return {
        "country_code": country_code,
        "country_label": dict(Country.choices).get(country_code, country_code),
        "providers": providers_qs,
        "provider_count": providers_qs.count(),
        "listings": listings_qs,
        "listing_count": listings_qs.count(),
    }


def country_home(request, country: str):
    """``/belgique/`` (or ``/france/``, ``/italie/`` later).

    The main landing for a country market. Renders featured providers,
    city shortcuts, and headline categories.
    """
    country_code = _resolve_country_from_slug(country)
    ctx = _country_ctx(country_code)
    ctx["cities"] = list(
        ServiceArea.objects.filter(
            country=country_code, kind=ServiceArea.Kind.CITY, is_active=True
        ).order_by("name")
    )
    ctx["featured_categories"] = list(
        Category.objects.filter(is_active=True, parent__isnull=True).order_by("order", "name_en")[:6]
    )
    ctx["featured_events"] = list(
        Event.objects.filter(is_active=True, group__isnull=True).order_by("order", "name_en")[:4]
    )
    ctx["country_slug"] = country  # preserve the URL slug the user hit (e.g. "belgique")
    return render(request, "markets/country_home.html", ctx)


def country_city(request, country: str, slug: str):
    """``/belgique/bruxelles/``. City-scoped provider + listing snapshot."""
    country_code = _resolve_country_from_slug(country)
    area = get_object_or_404(
        ServiceArea,
        country=country_code,
        slug=slug,
        is_active=True,
    )
    # Providers who cover this area *or* any commune under it.
    child_slugs = list(area.children.values_list("slug", flat=True))
    target_slugs = [area.slug, *child_slugs]
    providers_qs = (
        ProviderProfile.objects.filter(
            country=country_code,
            verification_state=ProviderProfile.VerificationState.APPROVED,
            service_areas__slug__in=target_slugs,
        )
        .distinct()
        .order_by("-updated_at")
    )
    listings_qs = (
        Listing.objects.filter(
            state=Listing.State.PUBLISHED,
            provider__country=country_code,
            provider__verification_state=ProviderProfile.VerificationState.APPROVED,
            provider__service_areas__slug__in=target_slugs,
        )
        .select_related("provider")
        .prefetch_related("images", "categories", "events")
        .distinct()
        .order_by("-updated_at")
    )
    ctx = {
        "country_code": country_code,
        "country_label": dict(Country.choices).get(country_code, country_code),
        "country_slug": country,
        "area": area,
        "providers": providers_qs,
        "provider_count": providers_qs.count(),
        "listings": listings_qs,
        "listing_count": listings_qs.count(),
        "sibling_cities": list(
            ServiceArea.objects.filter(
                country=country_code, kind=ServiceArea.Kind.CITY, is_active=True
            )
            .exclude(pk=area.pk)
            .order_by("name")[:10]
        ),
    }
    return render(request, "markets/country_city.html", ctx)


# ---------------------------------------------------------------------------
# Slug ↔ country-code mapping.
#
# ``/belgique/`` reads better than ``/be/`` for a French-first product, but
# we keep ``/be/`` as a synonym so the URL scheme is consistent in code.
# M8.65 adds native-language synonyms: ``/italia/`` alongside ``/italie/``
# so Italian visitors land on a URL that reads natively.
# ---------------------------------------------------------------------------
_COUNTRY_SLUGS: dict[str, str] = {
    # Belgium
    "belgique": "be",
    "belgie": "be",   # Dutch (no diacritic for URL-safety)
    "belgio": "be",   # Italian
    "be": "be",
    # France
    "france": "fr",
    "francia": "fr",  # Italian
    "fr": "fr",
    # Italy
    "italie": "it",
    "italia": "it",   # Native Italian + Spanish
    "italy": "it",
    "it": "it",
}


def _resolve_country_from_slug(slug: str) -> str:
    code = _COUNTRY_SLUGS.get(slug.lower())
    if not code:
        raise Http404("Unknown country.")
    # Belgium is the only market we actively publish for during M8.5.
    # France and Italy resolve but their landing pages currently render an
    # empty-state until their markets are opened.
    return code
