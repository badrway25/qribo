"""Context processors registered in settings.TEMPLATES.

Currently two — ``city_memory`` and ``nav_chrome`` — kept in their own
module so future processors don't crowd ``views.py``.
"""
from __future__ import annotations

from apps.providers.models import ServiceArea

from .city_memory import get_remembered_city

# Six BE cities surfaced in the navbar location chip dropdown. Match the
# home strip + search quick-pick set so the user sees the same "shortcut"
# locations everywhere.
_NAV_CITY_SLUGS = ("brussels", "antwerp", "ghent", "liege", "charleroi", "bruges")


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
    return {
        "remembered_city": get_remembered_city(request),
        "detected_city_note": pretty_note,
    }


def nav_chrome(request) -> dict:
    """Tiny shared lookups used by the navbar partial.

    M11.6 — six nav-shortcut cities for the location chip dropdown.
    M13 — adds top-level event groups + top-level categories for the
    "Browse" mega-panel so the navbar can surface real discovery
    entry points without every view having to push them into context.
    Also derives ``nav_country_*`` keys so the location chip stops
    hardcoding "Belgium" when a future FR/IT market is seeded.
    """
    from django.utils.translation import gettext_lazy as _
    from apps.taxonomy.models import Category, Event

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
    nav_top_categories = list(
        Category.objects.filter(is_active=True, parent__isnull=True)
        .order_by("order", "name_en")[:8]
    )

    # M13 — country label derived from the remembered city when present.
    # Only BE is actively seeded, so BE is the default. When the
    # remembered country is not in our slug map we omit the "all cities"
    # link target rather than lie about coverage.
    remembered = get_remembered_city(request)
    country_code = remembered.country if remembered else "be"
    _country_slug_by_code = {"be": "belgique"}  # extend with fr/it when seeded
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
    nav_country_slug = _country_slug_by_code.get(country_code)
    nav_country_label = _country_label_by_code.get(country_code, _("Belgium"))
    nav_country_all_cities_label = _country_all_cities_label.get(
        country_code, _("All Belgian cities")
    )

    return {
        "nav_city_choices": nav_city_choices,
        "nav_event_groups": nav_event_groups,
        "nav_top_categories": nav_top_categories,
        "nav_country_code": country_code,
        "nav_country_slug": nav_country_slug,
        "nav_country_label": nav_country_label,
        "nav_country_all_cities_label": nav_country_all_cities_label,
    }
