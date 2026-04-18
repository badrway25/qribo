"""M15 — user coordinate reference resolution.

Returns the "where is the visitor?" answer every proximity feature asks
before rendering a distance. Two honest modes:

* ``detected`` — the browser handed us real lat/lng via the geolocation
  flow (``snap_city_view``). Short-TTL cookie; we stamp rounded coords
  (3 decimals ≈ 110m precision) so cookies never leak a precise address.
* ``chosen`` — the visitor picked a city via the location chip or a
  landing page. We use the ``ServiceArea`` centroid as the reference
  point. Still useful for "nearest city" distance labels, deliberately
  labelled as "chosen" in the UI so we don't oversell its precision.

When neither is present → ``None``. Callers that depend on distance must
branch on that — never invent a fallback like "start of the country".
"""
from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Optional

from django.http import HttpResponse

from apps.providers.models import ServiceArea

from .city_memory import get_remembered_city


COORDS_COOKIE = "souk_coords"
# 24 hours. A real move (new laptop spot, etc.) should re-ask; we don't
# want stale "detected Brussels" when the user is clearly in Paris today.
COORDS_MAX_AGE = 60 * 60 * 24


@dataclass(frozen=True)
class UserReference:
    """What we know about the visitor's physical position, honestly labelled.

    ``mode`` is either ``"detected"`` (browser gave us lat/lng this session)
    or ``"chosen"`` (user picked a city, we use its centroid). ``lat`` /
    ``lng`` are always populated; ``city`` may be ``None`` in the detected
    mode when the coords are outside every seeded centroid (unlikely).
    """

    mode: str  # "detected" | "chosen"
    lat: float
    lng: float
    city: Optional[ServiceArea]

    @property
    def coords(self) -> tuple[float, float]:
        return (self.lat, self.lng)

    @property
    def is_detected(self) -> bool:
        return self.mode == "detected"

    @property
    def is_chosen(self) -> bool:
        return self.mode == "chosen"


def remember_coords(response: HttpResponse, lat: float, lng: float) -> None:
    """Stamp the ``souk_coords`` cookie. Rounds to 3 decimals before writing
    so we never persist a raw street-address-grade coordinate in a
    browser-readable cookie. TTL is short (24h) so stale references
    self-expire without extra cleanup."""
    # 3 decimals keeps precision to ~110m — enough to drop you in the right
    # neighbourhood, not enough to pinpoint a flat.
    rounded_lat = round(float(lat), 3)
    rounded_lng = round(float(lng), 3)
    stamp = int(time.time())
    response.set_cookie(
        COORDS_COOKIE,
        f"{rounded_lat},{rounded_lng},{stamp}",
        max_age=COORDS_MAX_AGE,
        samesite="Lax",
        path="/",
    )


def forget_coords(response: HttpResponse) -> None:
    response.delete_cookie(COORDS_COOKIE, path="/")


def _parse_coords_cookie(value: str | None) -> tuple[float, float, int] | None:
    if not value:
        return None
    parts = value.split(",")
    if len(parts) != 3:
        return None
    try:
        lat = float(parts[0])
        lng = float(parts[1])
        stamp = int(parts[2])
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return (lat, lng, stamp)


def get_user_reference(request) -> Optional[UserReference]:
    """Resolve the visitor's best coordinate reference for this request.

    Resolution order:

    1. If ``souk_coords`` is set AND younger than TTL → mode="detected".
       We try to attach the remembered city (cookie) as a label; falling
       back to ``None`` is fine — the coords stand on their own.
    2. Else if a remembered city is set AND has seeded coords → mode="chosen".
    3. Else → ``None``. Callers must handle that branch.
    """
    now = int(time.time())
    parsed = _parse_coords_cookie(request.COOKIES.get(COORDS_COOKIE))
    if parsed is not None:
        lat, lng, stamp = parsed
        if now - stamp <= COORDS_MAX_AGE:
            city = get_remembered_city(request)
            return UserReference(mode="detected", lat=lat, lng=lng, city=city)

    city = get_remembered_city(request)
    if city is not None:
        coords = city.coords
        if coords is not None:
            return UserReference(
                mode="chosen",
                lat=coords[0],
                lng=coords[1],
                city=city,
            )
    return None
