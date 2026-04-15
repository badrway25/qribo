"""City memory — a lightweight cookie that remembers the buyer's city.

No geo engine. The user opts in by clicking a city chip or by landing on
``/belgique/<city>/``; we set a 90-day cookie and surface a ``remembered_city``
hint in every template via ``apps.common.context_processors.city_memory``.

The remembered city influences:

* homepage "Popular near you" feed (M10.5)
* listing detail "Near <city>" continuation block (M11)
* category/event page "Filter to <city>" CTA (M11)

Calling ``forget`` (or POSTing to ``common:forget_city``) clears the cookie.
"""
from __future__ import annotations

from django.http import HttpResponse

from apps.providers.models import ServiceArea

# Single source of truth — the cookie name is referenced from middleware,
# the context processor and the forget view, so changing it is a one-line edit.
COOKIE_NAME = "souk_city"
# 90 days — long enough to feel persistent, short enough to expire if the
# user actually moves. Refreshed on every set, so active users keep it.
COOKIE_MAX_AGE = 60 * 60 * 24 * 90


def remember(response: HttpResponse, slug: str) -> None:
    """Stamp the cookie. ``slug`` must already be a valid ServiceArea slug;
    callers verify before calling so the cookie can't be poisoned by URL."""
    response.set_cookie(
        COOKIE_NAME,
        slug,
        max_age=COOKIE_MAX_AGE,
        samesite="Lax",
        path="/",
    )


def forget(response: HttpResponse) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


def get_remembered_city(request) -> ServiceArea | None:
    """Return the live ServiceArea for the cookied slug, or ``None``.

    We resolve to a live row each request so a deactivated city falls back
    cleanly to "no memory" rather than rendering a stale label.
    """
    slug = request.COOKIES.get(COOKIE_NAME)
    if not slug:
        return None
    return ServiceArea.objects.filter(
        slug=slug, is_active=True, kind=ServiceArea.Kind.CITY
    ).first()
