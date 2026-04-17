"""M11.8 — Pexels coherence, imagery matrix, Nominatim reverse geocode,
identity polish."""
from __future__ import annotations

from unittest.mock import patch
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command
from django.urls import reverse

from apps.common.city_memory import COOKIE_NAME
from apps.common.geocoding import _slugify, reverse_city
from apps.common.templatetags.imagery import EXACT_MAP, _resolve_path
from apps.common.views import CITY_NOTE_COOKIE
from apps.listings.models import Listing

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


# ---------------------------------------------------------------------------
# A — New Pexels assets exist on disk
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "rel_path",
    [
        "gifts/eid-boxes.jpg",
        "decor/moroccan-interior.jpg",
        "decor/arab-lanterns.jpg",
        "travel/pilgrims-ihram.jpg",
        "eid/arabian-tea.jpg",
        "eid/qurbani-lamb.jpg",
        "education/child-quran.jpg",
        "entertainment/wedding-photographer.jpg",
        "clothing/prayer-attire.jpg",
    ],
)
def test_m118_new_pexels_assets_shipped(rel_path):
    p = Path(settings.BASE_DIR) / "static" / "img" / "curated" / rel_path
    assert p.is_file(), f"missing Pexels asset: {rel_path}"


# ---------------------------------------------------------------------------
# B — Exact-map dedup invariant: every top-level category + event hub
#     resolves to a distinct image.
# ---------------------------------------------------------------------------
def test_top_level_categories_all_resolve_to_distinct_images():
    category_slugs = [
        "food-and-catering",
        "sweets-and-desserts",
        "full-catering",
        "beauty-and-adornment",
        "clothing-and-attire",
        "home-and-decor",
        "gifts-and-keepsakes",
        "events-and-entertainment",
        "education-and-faith",
        "travel-and-logistics",
    ]
    paths = {slug: _resolve_path(slug) for slug in category_slugs}
    unique = set(paths.values())
    # Allow up to 2 categories to share one image (e.g. catering subfamily),
    # but the current matrix should resolve them all to fully distinct files.
    assert len(unique) == len(paths), f"duplicates: {paths}"


def test_top_level_event_hubs_all_resolve_to_distinct_images():
    event_slugs = [
        "wedding",
        "ramadan",
        "eid-al-fitr",
        "eid-al-adha",
        "aqiqah",
        "hajj-and-umrah",
        "community-and-guests",
        "quran-milestones",
    ]
    paths = {slug: _resolve_path(slug) for slug in event_slugs}
    assert len(set(paths.values())) == len(paths), f"duplicates: {paths}"


def test_imagery_exact_map_covers_problem_niches():
    """Explicit checks for the slugs the user called out in M11.8."""
    assert _resolve_path("home-and-decor") == "img/curated/decor/moroccan-interior.jpg"
    assert _resolve_path("travel-and-logistics") == "img/curated/travel/pilgrims-ihram.jpg"
    assert _resolve_path("gifts-and-keepsakes") == "img/curated/gifts/eid-boxes.jpg"
    assert _resolve_path("eid-al-fitr") == "img/curated/eid/arabian-tea.jpg"
    assert _resolve_path("eid-al-adha") == "img/curated/eid/qurbani-lamb.jpg"
    assert _resolve_path("kids-islamic-books") == "img/curated/education/child-quran.jpg"
    assert _resolve_path("events-and-entertainment") == "img/curated/entertainment/wedding-photographer.jpg"


def test_imagery_family_rules_still_match_compound_slugs():
    # Compound slugs that contain a family keyword still resolve.
    assert _resolve_path("some-nikah-variant").endswith(".jpg")
    assert _resolve_path("my-iftar-boxes").endswith(".jpg")
    # Totally unrelated slug falls through to the curated neutral hero.
    assert _resolve_path("entirely-unknown-slug") == "img/curated/hero/moroccan-tea.jpg"


# ---------------------------------------------------------------------------
# C — Reverse geocoding via Nominatim
# ---------------------------------------------------------------------------
def test_slugify_handles_accents_and_whitespace():
    assert _slugify("Liège") == "liege"
    assert _slugify("Saint-Josse-ten-Noode") == "saint-josse-ten-noode"
    assert _slugify("  Anvers  ") == "anvers"
    assert _slugify("Ixelles / Elsene") == "ixelles-elsene"


def test_reverse_city_returns_none_for_invalid_coords():
    # Out of range → no network call, immediate None.
    assert reverse_city(999, 999) is None
    assert reverse_city(-91, 0) is None


def test_reverse_city_uses_cache(monkeypatch):
    """A second call with the same rounded coords must not hit the network."""
    calls = {"n": 0}

    class _FakeResp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self):
            calls["n"] += 1
            return b'{"address": {"city": "Brussels"}}'

    def fake_urlopen(*args, **kwargs):
        return _FakeResp()

    monkeypatch.setattr("apps.common.geocoding.urllib.request.urlopen", fake_urlopen)
    # Clear cache so the test is hermetic.
    from apps.common import geocoding
    geocoding._CACHE.clear()

    slug = reverse_city(50.8467, 4.3525)
    slug2 = reverse_city(50.8467, 4.3525)
    assert slug == "brussels"
    assert slug2 == "brussels"
    assert calls["n"] == 1  # only one network call


def test_reverse_city_degrades_to_none_on_http_error(monkeypatch):
    import urllib.error

    def fake_urlopen(*args, **kwargs):
        raise urllib.error.URLError("boom")

    monkeypatch.setattr("apps.common.geocoding.urllib.request.urlopen", fake_urlopen)
    from apps.common import geocoding
    geocoding._CACHE.clear()
    # coords not cached from prior test
    assert reverse_city(51.0, 3.0) is None


# ---------------------------------------------------------------------------
# D — snap_city_view integrates Nominatim + centroid fallback
# ---------------------------------------------------------------------------
def test_snap_with_detected_seeded_city_stamps_cookie(client, seeded):
    with patch("apps.common.geocoding.reverse_city", return_value="brussels"):
        resp = client.post(
            reverse("snap_city"),
            {"lat": "50.85", "lng": "4.35", "next": "/"},
        )
    assert resp.status_code == 302
    assert resp.cookies[COOKIE_NAME].value == "brussels"
    # No detected-note cookie — we hit a seeded market exactly.
    assert resp.cookies.get(CITY_NOTE_COOKIE, None) is None or resp.cookies[CITY_NOTE_COOKIE].value == ""


def test_snap_with_unseeded_city_falls_back_with_note(client, seeded):
    """Detected city isn't seeded → should snap to nearest centroid and
    leave a souk_city_note cookie explaining the substitution."""
    # Fake a village-level slug that isn't in the seeded ServiceArea set.
    # Coordinates put us closest to Brussels centroid.
    with patch("apps.common.geocoding.reverse_city", return_value="some-tiny-commune"):
        resp = client.post(
            reverse("snap_city"),
            {"lat": "50.85", "lng": "4.35", "next": "/"},
        )
    assert resp.status_code == 302
    # Nearest seeded centroid is Brussels.
    assert resp.cookies[COOKIE_NAME].value == "brussels"
    assert resp.cookies[CITY_NOTE_COOKIE].value == "some-tiny-commune"


def test_snap_when_nominatim_fails_falls_back_to_haversine(client, seeded):
    with patch("apps.common.geocoding.reverse_city", return_value=None):
        resp = client.post(
            reverse("snap_city"),
            {"lat": "50.85", "lng": "4.35", "next": "/"},
        )
    assert resp.status_code == 302
    assert resp.cookies[COOKIE_NAME].value == "brussels"


def test_forget_city_clears_note_cookie_too(client, seeded):
    # Prime both cookies.
    client.cookies[COOKIE_NAME] = "charleroi"
    client.cookies[CITY_NOTE_COOKIE] = "namur"
    resp = client.post("/near-you/forget/", {"next": "/"})
    assert resp.status_code == 302
    assert resp.cookies[COOKIE_NAME].value == ""
    assert resp.cookies[CITY_NOTE_COOKIE].value == ""


# ---------------------------------------------------------------------------
# E — City-note cookie is exposed to every template
# ---------------------------------------------------------------------------
def test_ribbon_shows_detected_note_when_present(client, seeded):
    client.cookies[COOKIE_NAME] = "charleroi"
    client.cookies[CITY_NOTE_COOKIE] = "namur"
    resp = client.get("/")
    body = resp.content.decode()
    assert "Detected" in body or "Détecté" in body
    assert "Namur" in body


# ---------------------------------------------------------------------------
# F — Flag row rendered on the right surfaces
# ---------------------------------------------------------------------------
def test_home_renders_universe_flag_row(client, seeded):
    resp = client.get("/")
    body = resp.content.decode()
    # M15 — circular text marks replaced by real national flag SVGs inside the
    # universes band on the home page (Oriental keeps a crescent+star ornament
    # since it is a cultural region, not a country).
    for asset in ("img/flags/ma.svg", "img/flags/dz.svg", "img/flags/tn.svg", "img/flags/orient.svg"):
        assert asset in body, f"missing universe flag asset: {asset}"
    # Row label.
    assert "Universes" in body or "Univers" in body or "Maghrebi" in body


def test_category_list_renders_universe_flag_row(client, seeded):
    resp = client.get("/categories/")
    body = resp.content.decode()
    # M15 — real flag SVGs replace the 2-letter marks on the universe row partial.
    for asset in ("img/flags/ma.svg", "img/flags/dz.svg", "img/flags/tn.svg", "img/flags/orient.svg"):
        assert asset in body, f"missing universe flag asset: {asset}"


def test_event_list_renders_universe_flag_row(client, seeded):
    resp = client.get("/events/")
    body = resp.content.decode()
    # M15 — real flag SVGs replace the 2-letter marks on the universe row partial.
    for asset in ("img/flags/ma.svg", "img/flags/dz.svg", "img/flags/tn.svg", "img/flags/orient.svg"):
        assert asset in body, f"missing universe flag asset: {asset}"
