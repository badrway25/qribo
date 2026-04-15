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

    Templates can branch on its truthiness; chips can render the city's
    localised name and link off to the relevant city market or filtered
    feed. Always returns a key (``None`` when nothing is remembered) so
    template authors don't have to guard with ``{% if remembered_city is defined %}``.
    """
    return {"remembered_city": get_remembered_city(request)}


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
