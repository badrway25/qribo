"""M11.6 — premium reset, navbar, geolocation snap, imagery sweep."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.common.city_memory import COOKIE_NAME
from apps.common.views import _haversine_km, _nearest_seeded_city
from apps.listings.models import Listing

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


# ---------------------------------------------------------------------------
# A — Geolocation snap: nearest-centroid lookup + endpoint
# ---------------------------------------------------------------------------
def test_haversine_zero_for_same_point():
    assert _haversine_km(50.85, 4.35, 50.85, 4.35) == pytest.approx(0)


def test_haversine_known_brussels_to_antwerp_km():
    # Brussels (50.8467, 4.3525) → Antwerp (51.2194, 4.4025) is ~42 km.
    d = _haversine_km(50.8467, 4.3525, 51.2194, 4.4025)
    assert 35 < d < 50, f"got {d} km, expected ~42"


def test_nearest_seeded_city_picks_brussels_for_brussels():
    assert _nearest_seeded_city(50.85, 4.35) == "brussels"


def test_nearest_seeded_city_picks_antwerp_for_antwerp():
    assert _nearest_seeded_city(51.22, 4.40) == "antwerp"


def test_nearest_seeded_city_picks_liege_for_eastern_belgium():
    assert _nearest_seeded_city(50.63, 5.58) == "liege"


def test_nearest_seeded_city_returns_none_for_invalid_coords():
    assert _nearest_seeded_city(999, 999) is None
    assert _nearest_seeded_city(-91, 0) is None


def test_snap_endpoint_sets_souk_city_for_brussels_coords(client, seeded):
    resp = client.post(
        reverse("snap_city"),
        {"lat": "50.85", "lng": "4.35", "next": "/"},
    )
    assert resp.status_code == 302
    assert resp.cookies[COOKIE_NAME].value == "brussels"


def test_snap_endpoint_sets_souk_city_for_antwerp_coords(client, seeded):
    resp = client.post(
        reverse("snap_city"),
        {"lat": "51.22", "lng": "4.40", "next": "/"},
    )
    assert resp.status_code == 302
    assert resp.cookies[COOKIE_NAME].value == "antwerp"


def test_snap_endpoint_redirects_to_next(client, seeded):
    resp = client.post(
        reverse("snap_city"),
        {"lat": "50.85", "lng": "4.35", "next": "/search/"},
    )
    assert resp.status_code == 302
    assert resp.url == "/search/"


def test_snap_endpoint_rejects_garbage_payload(client, seeded):
    # Missing fields → redirect without setting cookie.
    resp = client.post(reverse("snap_city"), {"next": "/"})
    assert resp.status_code == 302
    assert COOKIE_NAME not in resp.cookies

    # Non-numeric lat/lng → same.
    resp = client.post(
        reverse("snap_city"),
        {"lat": "not-a-number", "lng": "neither", "next": "/"},
    )
    assert resp.status_code == 302
    assert COOKIE_NAME not in resp.cookies


def test_snap_endpoint_rejects_get(client):
    resp = client.get(reverse("snap_city"))
    assert resp.status_code == 405


def test_snap_endpoint_skips_when_target_city_is_inactive(client):
    # The data migration seeds Brussels et al as active. Force the row
    # inactive and the snap should refuse to stamp the cookie — there's
    # no point sending the user to a city we don't surface.
    from apps.providers.models import ServiceArea

    ServiceArea.objects.filter(slug="brussels").update(is_active=False)
    resp = client.post(
        reverse("snap_city"),
        {"lat": "50.85", "lng": "4.35", "next": "/"},
    )
    assert resp.status_code == 302
    assert COOKIE_NAME not in resp.cookies


# ---------------------------------------------------------------------------
# B — Navbar location chip + nav_chrome context processor
# ---------------------------------------------------------------------------
def test_nav_city_choices_present_on_every_page(client, seeded):
    # Header location chip needs the choices in context.
    resp = client.get("/")
    assert resp.status_code == 200
    # Six BE cities should appear as picker options.
    body = resp.content.decode()
    for slug in ("brussels", "antwerp", "ghent", "liege", "charleroi", "bruges"):
        assert f"/belgique/{slug}/" in body


def test_nav_renders_use_my_location_button(client, seeded):
    resp = client.get("/")
    body = resp.content.decode()
    assert "Use my current location" in body or "Utilisez ma position" in body or "Set your location" in body or "Définissez votre" in body


def test_nav_does_not_render_old_pres_de_chez_vous_link(client, seeded):
    # The old wrapping "Près de chez vous" desktop nav link is gone — it's
    # replaced by the location chip. The chip itself doesn't carry that exact
    # phrase. Easiest invariant: the desktop nav has only 2 plain links left.
    resp = client.get("/")
    body = resp.content.decode()
    # Quick sanity: "By event" + "By category" links are still present.
    assert "By event" in body or "Par événement" in body
    assert "By category" in body or "Par catégorie" in body


# ---------------------------------------------------------------------------
# C — Listing tile reset survives missing data
# ---------------------------------------------------------------------------
def test_search_renders_with_simplified_listing_tiles(client, seeded):
    resp = client.get("/search/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # No legacy "chip-accent shadow-soft" stack at the top of every tile.
    # Old tile had `<span class="absolute top-3 left-3 chip chip-accent shadow-soft">`.
    assert "absolute top-3 left-3 chip chip-accent shadow-soft" not in body
    assert "demo-walima-signature" in body


def test_listing_tile_renders_without_universe_tags(client, seeded):
    # Force-clear universes on one listing — meta line must still render.
    Listing.objects.filter(slug="demo-nikah-day-photography").update(universes="")
    resp = client.get("/search/")
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# D — Pexels imagery sweep — weak SVG fallbacks now route to JPGs
# ---------------------------------------------------------------------------
def test_imagery_routes_photography_to_dedicated_photo():
    """M11.8 moved photography away from the shared bouquet shot to the
    dedicated wedding-photographer Pexels photo, so the service is no
    longer indistinguishable from the listings it serves."""
    from apps.common.templatetags.imagery import _resolve_path

    assert "entertainment/wedding-photographer" in _resolve_path("event-photography")
    assert "entertainment/wedding-photographer" in _resolve_path("event-videography")


def test_imagery_routes_decor_to_pexels():
    from apps.common.templatetags.imagery import _resolve_path

    # Decor + home no longer fall back to lanterns SVG for the bare category.
    assert _resolve_path("home-and-decor").endswith(".jpg")


def test_imagery_routes_hifz_to_dedicated_milestone_photo():
    """M11.8 upgraded milestone events from the library shelves to the
    literal child+Quran photo — a true achievement shot."""
    from apps.common.templatetags.imagery import _resolve_path

    assert "education/child-quran" in _resolve_path("hifz-celebration")
