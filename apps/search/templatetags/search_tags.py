"""Template helpers for the search results page.

Single tag: ``{% facet_toggle_url request 'event' 'wedding' %}`` —
returns a querystring (with leading `?`) that mirrors the current request
but flips the given facet value on or off, while preserving `q` and every
other facet.
"""
from urllib.parse import urlencode

from django import template

register = template.Library()


@register.simple_tag
def facet_toggle_url(request, key: str, value: str) -> str:
    """Toggle a single facet value in the URL, preserving everything else.

    `key` is one of ``"event" / "category" / "type" / "city"``.
    """
    params: list[tuple[str, str]] = []

    # Preserve the free-text query + country scope verbatim.
    q = request.GET.get("q")
    if q:
        params.append(("q", q))
    country = request.GET.get("country")
    if country:
        params.append(("country", country))
    # M15 — preserve the radius_km pill across facet toggles.
    radius = request.GET.get("radius_km")
    if radius:
        params.append(("radius_km", radius))

    for facet in ("event", "category", "type", "city", "universe"):
        for v in request.GET.getlist(facet):
            if facet == key and v == value:
                # Drop this exact value — that's the "off" toggle.
                continue
            params.append((facet, v))

    # If the value wasn't already in the list, add it (the "on" toggle).
    if value not in request.GET.getlist(key):
        params.append((key, value))

    qs = urlencode(params, doseq=True)
    return f"?{qs}" if qs else "?"


@register.simple_tag
def facet_is_selected(request, key: str, value: str) -> bool:
    return value in request.GET.getlist(key)


@register.simple_tag
def dismiss_implicit_city_url(request) -> str:
    """URL that suppresses the cookie-driven implicit city for this query.

    Returns a querystring including ``city=`` (empty value). The view's
    parser treats an explicit empty ``city`` value as an opt-out, so the
    remembered city stops applying without the cookie being deleted —
    other surfaces (home, listing detail) still know the user's preferred
    city.
    """
    params: list[tuple[str, str]] = []
    q = request.GET.get("q")
    if q:
        params.append(("q", q))
    country = request.GET.get("country")
    if country:
        params.append(("country", country))
    radius = request.GET.get("radius_km")
    if radius:
        params.append(("radius_km", radius))
    for facet in ("event", "category", "type", "universe"):
        for v in request.GET.getlist(facet):
            params.append((facet, v))
    # Preserve any explicitly-listed cities (excluding the implicit one).
    for v in request.GET.getlist("city"):
        if v:
            params.append(("city", v))
    # The empty sentinel.
    params.append(("city", ""))
    return f"?{urlencode(params, doseq=True)}"


@register.simple_tag
def page_url(request, page_number) -> str:
    """Querystring with the same `q` + facets but a different `page=`."""
    params: list[tuple[str, str]] = []
    q = request.GET.get("q")
    if q:
        params.append(("q", q))
    country = request.GET.get("country")
    if country:
        params.append(("country", country))
    radius = request.GET.get("radius_km")
    if radius:
        params.append(("radius_km", radius))
    for facet in ("event", "category", "type", "city", "universe"):
        for v in request.GET.getlist(facet):
            params.append((facet, v))
    params.append(("page", str(page_number)))
    return f"?{urlencode(params, doseq=True)}"


@register.simple_tag
def radius_toggle_url(request, value) -> str:
    """Querystring that flips ``radius_km=`` to ``value``, or clears it when
    the current value already equals ``value`` (so clicking the active pill
    switches it off). ``value`` may be an int or ``""`` to explicitly force
    the "no limit" state.

    Preserves the free-text query, country scope, every facet, and the
    implicit-city sentinel — matches ``facet_toggle_url`` semantics.
    """
    params: list[tuple[str, str]] = []
    q = request.GET.get("q")
    if q:
        params.append(("q", q))
    country = request.GET.get("country")
    if country:
        params.append(("country", country))
    for facet in ("event", "category", "type", "city", "universe"):
        for v in request.GET.getlist(facet):
            params.append((facet, v))

    current = request.GET.get("radius_km", "")
    target = "" if value == "" or value is None else str(value)
    # Toggle: if already selected, clicking the pill clears the radius.
    if current == target and target != "":
        pass  # leave radius_km off
    elif target:
        params.append(("radius_km", target))
    qs = urlencode(params, doseq=True)
    return f"?{qs}" if qs else "?"
