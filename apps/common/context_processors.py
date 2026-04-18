"""Context processors registered in settings.TEMPLATES.

Currently two — ``city_memory`` and ``nav_chrome`` — kept in their own
module so future processors don't crowd ``views.py``.
"""
from __future__ import annotations

from apps.providers.models import ServiceArea

from .city_memory import get_remembered_city
from .user_reference import get_user_reference

# Six BE cities surfaced in the navbar location chip dropdown. Match the
# home strip + search quick-pick set so the user sees the same "shortcut"
# locations everywhere.
_NAV_CITY_SLUGS = ("brussels", "antwerp", "ghent", "liege", "charleroi", "bruges")

# M15 — the location chip ships a searchable typeahead across every
# seeded country. These slugs are the "shortcut" tier surfaced without a
# search query; the full country list drops in behind the search input.
_NAV_FR_SHORTCUT_SLUGS = (
    "paris", "lyon", "marseille", "lille", "roubaix",
    "strasbourg", "toulouse", "nice", "bordeaux", "nantes",
)
_NAV_IT_SHORTCUT_SLUGS = (
    "rome", "milan", "naples", "turin", "florence", "bologna",
)

# URL-safe country slugs used by ``markets:country_city``. Matches
# ``apps/markets/views.py::_COUNTRY_SLUGS`` on the forward path.
_COUNTRY_URL_SLUG = {"be": "belgique", "fr": "france", "it": "italie"}


def city_memory(request) -> dict:
    """Expose the remembered city to every template as ``remembered_city``.

    Also exposes ``detected_city_note`` — a pretty-printed free-text
    city name (NOT a slug) when the user's geolocation snap detected a
    city we don't yet seed. The ribbon uses it to say "Detected Namur,
    showing Charleroi" so the UX never silently misleads.
    """
    from .views import CITY_NOTE_COOKIE

    detected = request.COOKIES.get(CITY_NOTE_COOKIE)
    # The slug is already readable (e.g. "namur") — capitalise for display.
    # M13: ``str.title()`` mangles apostrophes ("braine-l'alleud" →
    # "Braine-L'Alleud" turning the 'A' odd, "saint-gilles" is fine but
    # edge cases break). Capitalise each hyphen-part by hand so words
    # like "saint-gilles" → "Saint-Gilles" and "braine-l'alleud" stays
    # clean. If we ever localise these, swap this for a ServiceArea lookup.
    pretty_note = None
    if detected:
        parts = [p[:1].upper() + p[1:] if p else "" for p in detected.split("-")]
        pretty_note = "-".join(parts)
    # M15 — expose the proximity reference so templates (mainly the
    # location chip) can label the mode honestly as "détectée" or "choisie"
    # instead of lying about a precision we don't have.
    return {
        "remembered_city": get_remembered_city(request),
        "detected_city_note": pretty_note,
        "user_reference": get_user_reference(request),
    }


def nav_chrome(request) -> dict:
    """Tiny shared lookups used by the navbar partial.

    M11.6 — six nav-shortcut cities for the location chip dropdown.
    M13 — adds top-level event groups + top-level categories for the
    "Browse" mega-panel so the navbar can surface real discovery
    entry points without every view having to push them into context.
    Also derives ``nav_country_*`` keys so the location chip stops
    hardcoding "Belgium" when a future FR/IT market is seeded.
    M15 — expands the picker to all three seeded markets (BE + FR + IT)
    so a visitor in Paris or Milan actually sees their own coverage.
    Exposes ``nav_city_groups`` (grouped by country, ready to render in a
    searchable typeahead) alongside the legacy ``nav_city_choices``.
    M15 follow-up — also exposes ``nav_featured_upcoming_event``, the
    soonest time-bound event within the 90-day window (``None`` when
    nothing qualifies). The Browse mega-panel is on every page, so this
    has to live here and not on ``HomeView`` alone — otherwise non-home
    routes would fall back to plain ordering and surface an evergreen
    hub under an "Upcoming events" eyebrow (dishonest).
    """
    from django.utils.translation import gettext_lazy as _
    from apps.taxonomy.models import Category, Event
    from .views import _soonest_dated_event

    rows = {
        a.slug: a
        for a in ServiceArea.objects.filter(
            country="be",
            is_active=True,
            kind=ServiceArea.Kind.CITY,
            slug__in=_NAV_CITY_SLUGS,
        )
    }
    nav_city_choices = [
        (slug, rows[slug].localised_name) for slug in _NAV_CITY_SLUGS if slug in rows
    ]
    nav_event_groups = list(
        Event.objects.filter(is_active=True, group__isnull=True)
        .order_by("order", "name_en")[:8]
    )
    # Soonest dated event in-window for the Browse mega-panel's
    # "Upcoming events" eyebrow. ``None`` when no dated event qualifies
    # — the template must fall back to a generic label or hide the block.
    # Filtered against the same nav_event_groups list so the navbar
    # never advertises an event that isn't in the top-level nav tier.
    nav_featured_upcoming_event = _soonest_dated_event(
        nav_event_groups, window_days=90
    )
    nav_top_categories = list(
        Category.objects.filter(is_active=True, parent__isnull=True)
        .order_by("order", "name_en")[:8]
    )

    # M15 — full picker payload: every seeded city in BE + FR + IT, grouped
    # by country. Template renders one <ul> per country inside a scroll box
    # so typing into the Alpine filter narrows across all three at once.
    # We pick the shortcut tier first (these stay pinned to the top of each
    # country group) then append the remaining cities alphabetically.
    shortcut_by_country = {
        "be": _NAV_CITY_SLUGS,
        "fr": _NAV_FR_SHORTCUT_SLUGS,
        "it": _NAV_IT_SHORTCUT_SLUGS,
    }
    group_label_by_code = {
        "be": _("Belgium"),
        "fr": _("France"),
        "it": _("Italy"),
    }
    nav_city_groups: list[dict] = []
    for code in ("be", "fr", "it"):
        areas = list(
            ServiceArea.objects.filter(
                country=code,
                is_active=True,
                kind=ServiceArea.Kind.CITY,
            ).order_by("name")
        )
        if not areas:
            continue
        shortcut_slugs = shortcut_by_country.get(code, ())
        by_slug = {a.slug: a for a in areas}
        shortcut: list = []
        seen: set[str] = set()
        for slug in shortcut_slugs:
            a = by_slug.get(slug)
            if a is not None:
                shortcut.append(a)
                seen.add(a.slug)
        rest = [a for a in areas if a.slug not in seen]

        def _payload(a):
            return {
                "slug": a.slug,
                "label": a.localised_name,
                "country_slug": _COUNTRY_URL_SLUG.get(code, code),
                # ``search`` is a lowercase ASCII haystack so the Alpine
                # typeahead matches "Liege" against "Liège" and vice-versa.
                "search": _ascii_fold(a.localised_name) + " " + a.slug,
            }

        nav_city_groups.append({
            "country_code": code,
            "country_slug": _COUNTRY_URL_SLUG.get(code, code),
            "label": group_label_by_code[code],
            "count": len(shortcut) + len(rest),
            # Only the shortcut tier is pre-rendered inline. When the user
            # types, the location-chip Alpine calls ``/api/cities/?q=…``
            # (already serves the onboarding picker) and renders matches
            # from the JSON response. Keeps the navbar payload ~15KB not
            # ~170KB even with 1500 cities seeded.
            "shortcut_cities": [_payload(a) for a in shortcut],
        })

    # M15 — country label derived from the remembered city when present.
    # When no city is remembered we deliberately leave the label empty so
    # the picker header reads "Choisissez votre ville" instead of lying
    # about a country we can't confirm the visitor is in.
    remembered = get_remembered_city(request)
    if remembered is not None:
        country_code = remembered.country
    else:
        country_code = None
    _country_label_by_code = {
        "be": _("Belgium"),
        "fr": _("France"),
        "it": _("Italy"),
    }
    _country_all_cities_label = {
        "be": _("All Belgian cities"),
        "fr": _("All French cities"),
        "it": _("All Italian cities"),
    }
    nav_country_slug = _COUNTRY_URL_SLUG.get(country_code) if country_code else None
    nav_country_label = _country_label_by_code.get(country_code) if country_code else None
    nav_country_all_cities_label = (
        _country_all_cities_label.get(country_code) if country_code else None
    )

    return {
        "nav_city_choices": nav_city_choices,
        "nav_city_groups": nav_city_groups,
        "nav_event_groups": nav_event_groups,
        "nav_featured_upcoming_event": nav_featured_upcoming_event,
        "nav_top_categories": nav_top_categories,
        "nav_country_code": country_code,
        "nav_country_slug": nav_country_slug,
        "nav_country_label": nav_country_label,
        "nav_country_all_cities_label": nav_country_all_cities_label,
    }


def _ascii_fold(value: str) -> str:
    """Cheap diacritic-strip for the typeahead haystack.

    Matches the strip the seed + reverse-geocoder use so "Liège" and "Liege"
    both find the same row. Kept inline here (tiny helper) to avoid a new
    import from ``apps.common.geocoding``.
    """
    import unicodedata

    lowered = value.lower().replace("œ", "oe").replace("æ", "ae")
    normalised = unicodedata.normalize("NFKD", lowered)
    return "".join(c for c in normalised if not unicodedata.combining(c))
