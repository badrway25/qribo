from __future__ import annotations

from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _

from apps.listings.models import Listing
from apps.markets.universes import all_universes, resolve as resolve_universe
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


_FLAGSHIP_CITY_SLUGS: dict[str, tuple[str, ...]] = {
    # BE is the only seeded market today; extend when FR/IT open.
    "be": ("brussels", "antwerp", "ghent", "liege", "charleroi", "bruges"),
}

# Historical slug duplicates we want to collapse so the sibling-cities row
# never renders "Antwerp" + "Antwerpen" side-by-side. Flagship slug wins.
_SIBLING_SLUG_DEDUPE: dict[str, str] = {
    "antwerpen": "antwerp",
    "brugge": "bruges",
    "gent": "ghent",
}


def _sibling_cities(country_code: str, current_area) -> list:
    """Curated six-city row for ``country_city.html``.

    M13 — prefer the flagship BE cities (the ones the nav picker shows)
    so the page reads consistently with the rest of the marketplace.
    Fall back to alphabetical neighbours only when there are fewer than
    six flagships to pull from. Collapses the Flemish/French slug
    duplicates (antwerp vs antwerpen) in favour of the flagship.
    """
    flagships = _FLAGSHIP_CITY_SLUGS.get(country_code, ())
    base_qs = ServiceArea.objects.filter(
        country=country_code,
        kind=ServiceArea.Kind.CITY,
        is_active=True,
    ).exclude(pk=current_area.pk)

    canonical_current = _SIBLING_SLUG_DEDUPE.get(current_area.slug, current_area.slug)

    by_slug = {a.slug: a for a in base_qs.filter(slug__in=flagships)}
    picks: list = []
    seen_canonical: set[str] = {canonical_current}
    for slug in flagships:
        area = by_slug.get(slug)
        if not area:
            continue
        canonical = _SIBLING_SLUG_DEDUPE.get(area.slug, area.slug)
        if canonical in seen_canonical:
            continue
        seen_canonical.add(canonical)
        picks.append(area)
        if len(picks) == 6:
            return picks

    if len(picks) < 6:
        for area in base_qs.order_by("name"):
            canonical = _SIBLING_SLUG_DEDUPE.get(area.slug, area.slug)
            if canonical in seen_canonical:
                continue
            seen_canonical.add(canonical)
            picks.append(area)
            if len(picks) == 6:
                break
    return picks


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
    # M15 — date-aware filter: no fake Ramadan-in-July on country landings.
    from apps.common.views import _filter_upcoming_events, _soonest_dated_event

    _event_pool = list(
        Event.objects.filter(is_active=True, group__isnull=True).order_by("order", "name_en")
    )
    ctx["featured_events"] = _filter_upcoming_events(_event_pool, window_days=90)[:4]
    ctx["featured_upcoming_event"] = _soonest_dated_event(_event_pool, window_days=90)
    ctx["country_slug"] = country  # preserve the URL slug the user hit (e.g. "belgique")
    return render(request, "markets/country_home.html", ctx)


def country_city(request, country: str, slug: str):
    """``/belgique/bruxelles/``. City-scoped provider + listing snapshot.

    M11 — landing on a city page is treated as soft consent to remember
    that city in a cookie (``souk_city``), which then personalises home,
    listing-detail and category/event pages until the user clears it.
    """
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
        "sibling_cities": _sibling_cities(country_code, area),
    }
    response = render(request, "markets/country_city.html", ctx)
    # M11 — remember the city for future "near you" surfaces. Only stamp
    # CITY-kind areas (not communes), so the cookie maps cleanly to the
    # markets we built locality features around.
    if area.kind == ServiceArea.Kind.CITY:
        from apps.common.city_memory import remember as remember_city
        remember_city(response, area.slug)
    return response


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


# ---------------------------------------------------------------------------
# M10 — Cultural universe hubs (``/univers/<slug>/``).
#
# A universe is a curated cultural lens (Moroccan, Algerian, Tunisian,
# Oriental). Each hub composes existing taxonomy rows + a keyword boost
# filter into a discovery page; no new DB model is needed — the registry
# in ``apps/markets/universes.py`` is the source of truth.
# ---------------------------------------------------------------------------
def universe_hub(request, slug: str):
    universe = resolve_universe(slug)
    if universe is None:
        raise Http404("Unknown universe.")

    categories = _ordered_by_slug(
        Category.objects.filter(slug__in=universe.category_slugs, is_active=True),
        universe.category_slugs,
    )
    events = _ordered_by_slug(
        Event.objects.filter(slug__in=universe.event_slugs, is_active=True),
        universe.event_slugs,
    )

    base_listings = (
        Listing.objects.filter(
            state=Listing.State.PUBLISHED,
            provider__verification_state=ProviderProfile.VerificationState.APPROVED,
        )
        .select_related("provider")
        .prefetch_related("images", "categories", "events")
    )

    # M10.5 — prefer the explicit tag when the listing/provider carries
    # one. The curated-taxonomy + title-keyword heuristic stays as a
    # fallback so legacy listings without a universe tag still surface on
    # their cultural hub.
    explicit_q = Q(universes__icontains=universe.slug) | Q(
        provider__universes__icontains=universe.slug
    )
    taxonomy_q = Q(categories__slug__in=universe.category_slugs) | Q(
        events__slug__in=universe.event_slugs
    )
    keyword_q = Q()
    for kw in universe.keywords:
        keyword_q |= Q(title_en__icontains=kw) | Q(title_fr__icontains=kw)
    listings_qs = (
        base_listings.filter(explicit_q | taxonomy_q | keyword_q)
        .distinct()
        .order_by("-updated_at")
    )
    listings = list(listings_qs[:12])

    # M11.9 — "Near you" slice follows the remembered_city cookie when
    # set, falling back to the whole Belgium roster otherwise. Label
    # context flows through so the template can render an honest heading.
    from apps.common.city_memory import get_remembered_city

    # M13 dedup — build the products/services split *first* so we can
    # compute the seen-id set and exclude anything already rendered in
    # the featured grid from the "near you" row.
    products = [l for l in listings if l.listing_type == Listing.Type.PRODUCT][:6]
    services = [l for l in listings if l.listing_type == Listing.Type.SERVICE][:6]
    # Hybrids fall into the services column by default — they're the
    # rarer case and grouping them with products reads oddly.
    services += [l for l in listings if l.listing_type == Listing.Type.HYBRID][:6]

    seen_ids: set[int] = set()
    seen_ids.update(l.id for l in products)
    seen_ids.update(l.id for l in services)

    remembered_area = get_remembered_city(request)
    near_label = None
    if remembered_area is not None:
        target_slugs = [remembered_area.slug] + list(
            remembered_area.children.values_list("slug", flat=True)
        )
        near_listings = list(
            listings_qs.filter(
                provider__service_areas__slug__in=target_slugs
            )
            .exclude(id__in=seen_ids)
            .distinct()[:6]
        )
        near_label = remembered_area.localised_name
    else:
        near_listings = list(
            listings_qs.filter(provider__country="be").exclude(id__in=seen_ids)[:6]
        )

    siblings = [u for u in all_universes() if u.slug != universe.slug]

    # Belgium city chips — tap into the hub with a city pre-applied.
    belgium_cities = list(
        ServiceArea.objects.filter(
            country="be",
            is_active=True,
            kind=ServiceArea.Kind.CITY,
            slug__in=["brussels", "antwerp", "ghent", "liege", "charleroi", "bruges"],
        )
    )

    # M10.5 — split the featured grid into products vs services so the
    # marketplace feel is clearer. Each group caps at 6 to keep the page
    # tight. Computed above so near_listings can exclude already-rendered IDs.

    ctx = {
        "universe": universe,
        "categories": categories,
        "events": events,
        "listings": listings,
        "products": products,
        "services": services,
        "listing_count": listings_qs.count(),
        # M11.9: renamed from ``be_listings`` — the slice now follows the
        # remembered city when present, so ``be_listings`` no longer
        # described the behaviour. Kept the old key pointing at the same
        # list for template back-compat.
        "near_listings": near_listings,
        "near_label": near_label,
        "be_listings": near_listings,
        "siblings": siblings,
        "belgium_cities": belgium_cities,
    }
    return render(request, "markets/universe.html", ctx)


def _ordered_by_slug(qs, slugs: tuple[str, ...]) -> list:
    """Preserve the editorial ordering declared in the registry rather than
    the DB default (alpha by ``name_en``)."""
    by_slug = {row.slug: row for row in qs}
    return [by_slug[s] for s in slugs if s in by_slug]
