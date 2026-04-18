"""Lightweight proximity helpers — approximate, city-centroid distance only.

Honesty model (non-negotiable):

* The only distance we ever compute is *city-centroid to reference point*.
  We do NOT store per-listing coords and we do NOT claim per-listing
  precision.
* Every user-facing label is explicitly approximate ("~12 km"). The UI
  helpers in ``format_distance_km`` round aggressively by default so we
  never imply sub-kilometre precision we can't earn from a municipal
  centroid.
* When either side of the pair is missing we return ``None``. Callers must
  handle that case — never fake a fallback distance.

No PostGIS, no GeoDjango, no numpy — plain stdlib math. This module is
intentionally dependency-free and safe to import from any app.
"""
from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Optional, Tuple

from django.utils.translation import gettext as _
from django.utils.translation import pgettext

# Mean Earth radius in kilometres (IUGG). Good enough for the ~100 km scale
# we care about — error well under 0.5%.
_EARTH_RADIUS_KM = 6371.0

LatLng = Tuple[float, float]


def haversine_km(
    lat1: float, lng1: float, lat2: float, lng2: float
) -> float:
    """Great-circle distance between two ``(lat, lng)`` pairs in kilometres.

    The inputs must be finite numbers in the normal lat/lng range
    (``-90..90`` / ``-180..180``). Out-of-range inputs are clamped
    implicitly via the trig functions — callers that care about input
    hygiene should validate upstream.
    """
    a_lat = radians(lat1)
    b_lat = radians(lat2)
    d_lat = b_lat - a_lat
    d_lng = radians(lng2 - lng1)
    h = sin(d_lat / 2) ** 2 + cos(a_lat) * cos(b_lat) * sin(d_lng / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * asin(sqrt(h))


def pair_distance_km(a: Optional[LatLng], b: Optional[LatLng]) -> Optional[float]:
    """Distance between two optional pairs. ``None`` if either side is missing.

    Thin wrapper so call-sites don't have to juggle ``None`` checks — the
    ``ServiceArea.coords`` property already returns ``None`` on unseeded
    rows, and the user-reference helper returns ``None`` when we don't have
    a coordinate reference for the session.
    """
    if a is None or b is None:
        return None
    return haversine_km(a[0], a[1], b[0], b[1])


# ---------------------------------------------------------------------------
# User-facing formatter.
#
# Rounding tiers are deliberately coarse:
#
#   < 1.5 km  → "~1 km"         (same municipality — we never render "0 km")
#   < 10  km  → "~3 km"         (nearest integer, still coarse)
#   < 100 km  → "~12 km"        (nearest integer)
#   ≥ 100 km  → "~120 km"       (nearest 10 km)
#
# Prefix is a localised "~" marker; a caller wanting the math-style "≈"
# should render that separately (we keep "~" because it types cleanly on
# every French keyboard layout).
# ---------------------------------------------------------------------------
def format_distance_km(km: Optional[float]) -> Optional[str]:
    """Format an approximate distance label. ``None`` in → ``None`` out.

    The label is always prefixed with ``~`` so the UI can never imply
    precision we don't have. "0 km" is forbidden — callers that want
    "same city" messaging should branch on ``km < 1.0`` themselves.
    """
    if km is None:
        return None
    if km < 0:
        # Degenerate — pretend it was 0. Should never happen in practice.
        km = 0.0
    # Short-circuit the sub-kilometre case so the label stays honest.
    if km < 1.5:
        value = 1
    elif km < 10:
        value = int(round(km))
    elif km < 100:
        value = int(round(km))
    else:
        # Nearest 10 km, never crossing the "over 9000" threshold badly.
        value = int(round(km / 10.0)) * 10

    # ``pgettext`` so translators can swap "~" for "≈" without touching the
    # integer. "{n} km" is kept plain — unit abbreviation is the same in
    # every supported locale (FR, NL, EN, IT, AR all use "km").
    return pgettext("approximate distance", "~{n} km").format(n=value)


# Helpful label constants — centralised so templates + views agree.
SAME_CITY_LABEL_KEY = "distance:same_city"


def same_city_label() -> str:
    """Short label when reference and target are the same city.

    We never render "0 km" — too misleading when the real truth is "we
    both live in this municipality". The formatter caller branches on the
    distance magnitude and picks this label instead.
    """
    return _("Same city")
