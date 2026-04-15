from __future__ import annotations

from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import render

from apps.listings.models import Listing
from apps.markets.universes import UNIVERSES, all_universes
from apps.providers.models import Country, ServiceArea
from apps.taxonomy.models import Category, Event

from .queries import SearchParams, search_listings

PAGE_SIZE = 24
ALLOWED_TYPES = {choice for choice, _label in Listing.Type.choices}
ALLOWED_COUNTRIES = {code for code, _label in Country.choices}
ALLOWED_UNIVERSES = set(UNIVERSES.keys())


def _parse_params(request) -> tuple[SearchParams, "ServiceArea | None"]:
    """Pull and normalise query params from the request.

    Returns ``(params, implicit_city)``. ``implicit_city`` is the
    ``ServiceArea`` resolved from the ``souk_city`` cookie when no ``city=``
    param is in the URL — the view applies it as a soft filter and renders
    a "remembered" chip the user can dismiss.

    Sentinel: an explicit ``?city=`` (empty value) in the URL means the
    user removed the remembered chip on this query — in that case we
    suppress the cookie-driven filter without touching the cookie itself
    (so other surfaces still know the user's preferred city).
    """
    from apps.common.city_memory import get_remembered_city

    country = (request.GET.get("country") or "").strip().lower()
    if country not in ALLOWED_COUNTRIES:
        country = ""
    explicit_city_values = request.GET.getlist("city")
    # Filter out empty sentinels — they exist to opt out of the implicit
    # remembered city, not as real filter values.
    explicit_city_slugs = [c for c in explicit_city_values if c]

    implicit_city = None
    if not explicit_city_values:  # nothing about city in the URL
        implicit_city = get_remembered_city(request)

    city_slugs = list(explicit_city_slugs)
    if implicit_city is not None and implicit_city.slug not in city_slugs:
        city_slugs.append(implicit_city.slug)

    return (
        SearchParams(
            q=(request.GET.get("q") or "").strip(),
            event_slugs=request.GET.getlist("event"),
            category_slugs=request.GET.getlist("category"),
            types=[t for t in request.GET.getlist("type") if t in ALLOWED_TYPES],
            city_slugs=city_slugs,
            country=country,
            universe_slugs=[
                u for u in request.GET.getlist("universe") if u in ALLOWED_UNIVERSES
            ],
        ),
        implicit_city,
    )


def _facet_options() -> dict:
    """Active taxonomy options for the sidebar checkboxes."""
    return {
        "events": list(
            Event.objects.filter(is_active=True).order_by(
                "group__order", "group__name_en", "order", "name_en"
            )
        ),
        "categories": list(
            Category.objects.filter(is_active=True).order_by(
                "parent__order", "parent__name_en", "order", "name_en"
            )
        ),
        "types": list(Listing.Type.choices),
        "cities": list(
            ServiceArea.objects.filter(is_active=True, kind=ServiceArea.Kind.CITY).order_by(
                "country", "name"
            )
        ),
    }


def _suggestions() -> dict:
    """Empty-state suggestions: top-level events + categories.

    Cheap query against active taxonomy. Same source as the home page so
    the visual tone stays consistent.
    """
    return {
        "events": list(
            Event.objects.filter(is_active=True, group__isnull=True)
            .order_by("order", "name_en")[:4]
        ),
        "categories": list(
            Category.objects.filter(is_active=True, parent__isnull=True)
            .order_by("order", "name_en")[:6]
        ),
    }


def _querystring_for_filter(request, **overrides) -> str:
    """Build a querystring that mirrors the current request but with one
    facet toggled. Used by template helpers to render filter links that
    preserve `q` and other facets.
    """
    params = []
    for key in ("q", "country"):
        val = request.GET.get(key)
        if val:
            params.append((key, val))
    for key in ("event", "category", "type", "city", "universe"):
        for val in request.GET.getlist(key):
            params.append((key, val))
    for key, value in overrides.items():
        params.append((key, value))
    return urlencode(params, doseq=True)


def search_view(request):
    params, implicit_city = _parse_params(request)
    qs = search_listings(params)

    paginator = Paginator(qs, PAGE_SIZE)
    page_number = request.GET.get("page") or 1
    page = paginator.get_page(page_number)

    facets = _facet_options()
    facets_with_counts = _annotate_facet_counts(facets, params)

    # Resolve selected facet slugs → objects so the chip row can display the
    # human-readable name in the active language without a second query per chip.
    event_by_slug = {e.slug: e for e in facets["events"]}
    category_by_slug = {c.slug: c for c in facets["categories"]}
    city_by_slug = {c.slug: c for c in facets["cities"]}
    type_label_by_code = dict(facets["types"])
    active_filters = []
    for slug in params.event_slugs:
        if slug in event_by_slug:
            active_filters.append({"key": "event", "value": slug, "label": event_by_slug[slug].name})
    for slug in params.category_slugs:
        if slug in category_by_slug:
            active_filters.append({"key": "category", "value": slug, "label": category_by_slug[slug].name})
    for code in params.types:
        if code in type_label_by_code:
            active_filters.append({"key": "type", "value": code, "label": str(type_label_by_code[code])})
    for slug in params.city_slugs:
        if slug in city_by_slug:
            from_memory = implicit_city is not None and implicit_city.slug == slug
            active_filters.append({
                "key": "city",
                "value": slug,
                "label": city_by_slug[slug].name,
                "from_memory": from_memory,
            })
    for slug in params.universe_slugs:
        u = UNIVERSES.get(slug)
        if u is not None:
            active_filters.append(
                {"key": "universe", "value": slug, "label": f"{u.country_chip} {u.label}"}
            )

    ctx = {
        "params": params,
        "page": page,
        "results": page.object_list,
        "result_count": paginator.count,
        "facets": facets_with_counts,
        "selected": {
            "events": set(params.event_slugs),
            "categories": set(params.category_slugs),
            "types": set(params.types),
            "cities": set(params.city_slugs),
            "universes": set(params.universe_slugs),
        },
        "active_filters": active_filters,
        "universes_for_chips": all_universes(),
        "belgium_city_chips": _belgium_city_chips(),
        "suggestions": _suggestions() if paginator.count == 0 else None,
        "query_for_form": params.q,
        "implicit_city": implicit_city,
    }
    return render(request, "search/results.html", ctx)


def _belgium_city_chips() -> list:
    """Top Belgium cities for the quick-pick strip at the top of /search/.

    Kept deliberately small (6 entries) — the full sidebar facet covers the
    exhaustive set; this is the one-tap city shortcut for the most
    discoverable Belgian markets.
    """
    slugs = ["brussels", "antwerp", "ghent", "liege", "charleroi", "bruges"]
    by_slug = {
        a.slug: a
        for a in ServiceArea.objects.filter(
            country="be", is_active=True, kind=ServiceArea.Kind.CITY, slug__in=slugs
        )
    }
    return [by_slug[s] for s in slugs if s in by_slug]


def _annotate_facet_counts(facets: dict, params: SearchParams) -> dict:
    """Count visible listings per facet option (under the current text query
    only — facets themselves don't constrain each other's counts so the user
    can always *see* what would be available).
    """
    base = search_listings(SearchParams(q=params.q))  # text-only filter
    event_counts = dict(
        base.values_list("events__slug")
        .annotate(c=Count("id", distinct=True))
        .filter(events__slug__isnull=False)
    )
    category_counts = dict(
        base.values_list("categories__slug")
        .annotate(c=Count("id", distinct=True))
        .filter(categories__slug__isnull=False)
    )
    type_counts = dict(
        base.values_list("listing_type").annotate(c=Count("id", distinct=True))
    )
    return {
        "events": [(e, event_counts.get(e.slug, 0)) for e in facets["events"]],
        "categories": [(c, category_counts.get(c.slug, 0)) for c in facets["categories"]],
        "types": [(code, label, type_counts.get(code, 0)) for code, label in facets["types"]],
    }
