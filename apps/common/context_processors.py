"""Context processors registered in settings.TEMPLATES.

Currently only one — ``city_memory`` — but kept in its own module so future
processors don't crowd ``views.py``.
"""
from __future__ import annotations

from .city_memory import get_remembered_city


def city_memory(request) -> dict:
    """Expose the remembered city to every template as ``remembered_city``.

    Templates can branch on its truthiness; chips can render the city's
    localised name and link off to the relevant city market or filtered
    feed. Always returns a key (``None`` when nothing is remembered) so
    template authors don't have to guard with ``{% if remembered_city is defined %}``.
    """
    return {"remembered_city": get_remembered_city(request)}
