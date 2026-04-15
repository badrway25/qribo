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
    # If we ever localise these, swap this for a ServiceArea lookup.
    pretty_note = None
    if detected:
        pretty_note = detected.replace("-", " ").title()
    return {
        "remembered_city": get_remembered_city(request),
        "detected_city_note": pretty_note,
    }


def nav_chrome(request) -> dict:
    """Tiny shared lookups used by the navbar partial.

    Resolves the six nav-shortcut cities once per request so the location
    chip dropdown can render localised labels without forcing every view
    to push them into context.
    """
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
    return {"nav_city_choices": nav_city_choices}
