"""M15 — distance helpers (haversine + formatter)."""
from __future__ import annotations

import pytest
from django.utils import translation

from apps.geo.distance import (
    format_distance_km,
    haversine_km,
    pair_distance_km,
    same_city_label,
)


# ---------------------------------------------------------------------------
# haversine_km — real-world reference pairs.
# ---------------------------------------------------------------------------
# (a_lat, a_lng, b_lat, b_lng, expected_km, tolerance_km)
_KNOWN_PAIRS = [
    # Brussels ↔ Antwerp, ~42km direct line.
    (50.8467, 4.3525, 51.2194, 4.4025, 42.0, 2.0),
    # Paris ↔ Lyon, ~393km.
    (48.8566, 2.3522, 45.7640, 4.8357, 393.0, 5.0),
    # Same point — must be ~0km (tiny float noise acceptable).
    (50.8467, 4.3525, 50.8467, 4.3525, 0.0, 0.001),
]


@pytest.mark.parametrize("a_lat,a_lng,b_lat,b_lng,expected_km,tol", _KNOWN_PAIRS)
def test_haversine_matches_known_pair(a_lat, a_lng, b_lat, b_lng, expected_km, tol):
    got = haversine_km(a_lat, a_lng, b_lat, b_lng)
    assert abs(got - expected_km) < tol, (
        f"expected ~{expected_km}km (±{tol}km), got {got:.2f}km"
    )


def test_haversine_is_symmetric():
    a = haversine_km(48.8566, 2.3522, 45.7640, 4.8357)
    b = haversine_km(45.7640, 4.8357, 48.8566, 2.3522)
    assert abs(a - b) < 1e-9


# ---------------------------------------------------------------------------
# pair_distance_km — None handling.
# ---------------------------------------------------------------------------
def test_pair_distance_returns_none_when_either_side_missing():
    assert pair_distance_km(None, (50.0, 4.0)) is None
    assert pair_distance_km((50.0, 4.0), None) is None
    assert pair_distance_km(None, None) is None


def test_pair_distance_passes_through_when_both_present():
    km = pair_distance_km((50.8467, 4.3525), (51.2194, 4.4025))
    assert km is not None
    assert 40 < km < 45


# ---------------------------------------------------------------------------
# format_distance_km — tier + prefix assertions.
# ---------------------------------------------------------------------------
def test_format_distance_none_returns_none():
    assert format_distance_km(None) is None


def test_format_distance_always_approximate_prefix():
    # Across every tier, the output must be prefixed with "~".
    for km in (0.2, 2.0, 25.0, 120.0, 4200.0):
        label = format_distance_km(km)
        assert label is not None
        assert label.startswith("~"), f"{km}km → {label!r}"


def test_format_distance_sub_kilometre_floors_to_1():
    # We never render "0 km" — the honest minimum is "~1 km".
    label = format_distance_km(0.2)
    assert label == "~1 km"


@pytest.mark.parametrize(
    "km,expected",
    [
        (1.4, "~1 km"),
        (3.2, "~3 km"),
        (9.4, "~9 km"),
        (12.0, "~12 km"),
        (89.0, "~89 km"),
        (99.4, "~99 km"),
    ],
)
def test_format_distance_rounds_to_integer_under_100(km, expected):
    assert format_distance_km(km) == expected


@pytest.mark.parametrize(
    "km,expected",
    [
        (120.0, "~120 km"),
        (126.0, "~130 km"),   # rounds up to nearest 10km
        (2500.0, "~2500 km"),
    ],
)
def test_format_distance_rounds_to_nearest_10_above_100(km, expected):
    assert format_distance_km(km) == expected


def test_format_distance_handles_negative_as_zero():
    # Degenerate input shouldn't raise — we treat it as 0 and clamp.
    assert format_distance_km(-3.2) == "~1 km"


def test_same_city_label_is_non_empty():
    assert same_city_label().strip()


def test_same_city_label_translates_in_french():
    # FR is the default production language; sanity-check the msgid is wired.
    # We don't compile .mo here — just confirm the string is marked translatable
    # and returns something usable under an active language.
    with translation.override("fr"):
        value = same_city_label()
    assert isinstance(value, str) and value
