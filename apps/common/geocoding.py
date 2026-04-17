"""Reverse geocoding helper — browser geolocation → exact city slug.

M11.8 replaces the six-city haversine snap from M11.6 with a real reverse
geocoder call to OpenStreetMap's Nominatim service. No API key, no
payment, and the per-second request budget is fine for our volume
(≤1 req/user/session, cached in-process).

Privacy
-------
Raw latitude/longitude are consumed in-memory only. We keep just the
resulting city slug in the souk_city cookie — the same cookie the manual
picker has been writing all along.

Compliance
----------
Nominatim's usage policy requires:

* a descriptive User-Agent — we send ``Souk-CityLookup/1.0 (+contact souk.local)``
* no bulk geocoding — we make one call per user action
* a reasonable timeout — we cap at 5 seconds

When Nominatim is unreachable the caller falls through to the old
nearest-centroid snap so the geolocation flow never dies.
"""
from __future__ import annotations

import json
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

# Tier-3 free reverse endpoint. ``zoom=10`` returns city-level granularity
# (the city/municipality field is always populated at this zoom, even for
# rural coordinates).
NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"

# Rolling in-process cache. Key = (rounded lat, rounded lng) at ~100m
# precision; value = the resolved city slug or None. 500 entries is plenty
# for a single dev/prod process lifetime — we drop the oldest on overflow.
_CACHE: dict[tuple[float, float], str | None] = {}
_CACHE_MAX = 500


def _slugify(name: str) -> str:
    """Cheap accent-strip + lower + hyphenate — matches how ServiceArea
    slugs were generated in the data migration, so a Nominatim "Liège" maps
    cleanly to our ``liege`` row. Mirrors ``seed_cities._slugify`` (French
    ligatures expanded, non-ASCII dropped) so reverse-geocoded names hit
    the same slugs the seed wrote."""
    lowered = name.lower().replace("œ", "oe").replace("æ", "ae")
    normalised = unicodedata.normalize("NFKD", lowered)
    ascii_only = "".join(c for c in normalised if not unicodedata.combining(c))
    ascii_only = ascii_only.encode("ascii", "ignore").decode("ascii")
    cleaned = "".join(c if c.isalnum() else "-" for c in ascii_only)
    # Collapse runs of dashes + trim leading/trailing ones.
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")


# M12 — small alias table for city names that differ between Nominatim's
# preferred spelling (follows our ``Accept-Language: fr,en``) and the
# GeoNames-seeded ``ServiceArea.slug``. Applied as a fall-through when
# the primary slug doesn't match anything in the DB.
_CITY_ALIASES: dict[str, str] = {
    "milano": "milan",
    "torino": "turin",
    "napoli": "naples",
    "firenze": "florence",
    "venezia": "venice",
    "roma": "rome",
    "bruxelles": "brussels",
    "anvers": "antwerp",
    "gand": "ghent",
    "brugge": "bruges",
}


def alias_for(slug: str) -> str | None:
    """Return the stored ServiceArea slug for a locale-specific city name
    (e.g. ``milano`` → ``milan``). None when the slug has no known alias."""
    return _CITY_ALIASES.get(slug)


def reverse_city(lat: float, lng: float, *, timeout: float = 5.0) -> str | None:
    """Return the slugified city/municipality for ``(lat, lng)``.

    ``None`` on network failure, bad input, or when Nominatim doesn't give
    us a usable city/town/village/municipality/suburb field.
    """
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None

    cache_key = (round(lat, 3), round(lng, 3))
    if cache_key in _CACHE:
        return _CACHE[cache_key]

    params = urllib.parse.urlencode({
        "format": "jsonv2",
        "lat": f"{lat:.5f}",
        "lon": f"{lng:.5f}",
        "zoom": "10",
        "addressdetails": "1",
        # Nominatim respects the Accept-Language header; we ask for French
        # since the UI defaults to FR and the Belgian admin names we store
        # are FR ("Liège" not "Lüttich").
    })
    req = urllib.request.Request(
        f"{NOMINATIM_URL}?{params}",
        headers={
            "User-Agent": "Souk-CityLookup/1.0 (+contact souk.local)",
            "Accept": "application/json",
            "Accept-Language": "fr,en;q=0.8",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
        _cache_put(cache_key, None)
        return None

    address = payload.get("address") or {}
    # Nominatim picks one of these depending on population density.
    # ``city`` for major; ``town``/``village`` for small; ``municipality``
    # for BE communes; ``suburb`` when the centroid falls inside a Brussels
    # commune like Ixelles; ``city_district`` for Parisian arrondissements.
    for field in ("city", "town", "municipality", "village", "suburb", "city_district"):
        if value := address.get(field):
            slug = _slugify(value)
            if slug:
                _cache_put(cache_key, slug)
                return slug

    _cache_put(cache_key, None)
    return None


def _cache_put(key: tuple[float, float], value: str | None) -> None:
    if len(_CACHE) >= _CACHE_MAX:
        # Drop oldest entry. Deterministic (insertion-ordered dict).
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = value
