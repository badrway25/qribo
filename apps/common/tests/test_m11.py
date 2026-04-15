"""M11 — listing detail + provider page + city memory."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.common.city_memory import COOKIE_NAME
from apps.listings.models import Listing

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    # seed_demo keeps listings DRAFT when images are skipped — lift them
    # to PUBLISHED directly so discovery tests have a populated feed.
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


# ---------------------------------------------------------------------------
# A — City memory cookie: set on city landing, exposed via context processor,
#     cleared by POST to /near-you/forget/.
# ---------------------------------------------------------------------------
def test_visiting_a_city_page_sets_the_souk_city_cookie(client, seeded):
    resp = client.get("/belgique/brussels/")
    assert resp.status_code == 200
    assert COOKIE_NAME in resp.cookies
    assert resp.cookies[COOKIE_NAME].value == "brussels"


def test_remembered_city_surfaces_in_every_template(client, seeded):
    # First, visit a city to plant the cookie.
    client.get("/belgique/brussels/")
    # Then any page — e.g. the homepage — should carry the city ribbon.
    resp = client.get("/")
    body = resp.content.decode()
    assert "Showing results around" in body
    assert "Brussels" in body or "Bruxelles" in body
    # The "Change city" form to forget points at the dedicated endpoint.
    assert "/near-you/forget/" in body


def test_forget_city_clears_the_cookie(client, seeded):
    client.get("/belgique/brussels/")
    assert client.cookies.get(COOKIE_NAME).value == "brussels"
    resp = client.post("/near-you/forget/", {"next": "/"})
    assert resp.status_code == 302
    # Django's test client exposes deletion as a cookie with empty value
    # and max-age=0.
    assert resp.cookies[COOKIE_NAME].value == ""


def test_forget_city_rejects_get(client):
    # POST-only — direct GET should 405.
    resp = client.get("/near-you/forget/")
    assert resp.status_code == 405


def test_home_near_you_section_shifts_to_remembered_city(client, seeded):
    # Antwerp seeds into the providers' service_areas; making it the
    # remembered city should nudge the home "Fresh picks around" heading.
    client.cookies[COOKIE_NAME] = "antwerp"
    resp = client.get("/")
    body = resp.content.decode()
    assert "Antwerp" in body or "Anvers" in body


# ---------------------------------------------------------------------------
# B — Listing detail meta row + continuation feeds
# ---------------------------------------------------------------------------
def test_listing_detail_meta_row_shows_universe_chip(client, seeded):
    # demo-eid-dessert-table seeds with universes="oriental,tunisien".
    resp = client.get("/listings/demo-eid-dessert-table/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # Universe chip links to the hub.
    assert "/univers/oriental/" in body
    assert "/univers/tunisien/" in body


def test_listing_detail_meta_row_shows_city_chip(client, seeded):
    resp = client.get("/listings/demo-eid-dessert-table/")
    body = resp.content.decode()
    # Primary service area link appears.
    assert "/belgique/" in body


def test_listing_detail_shows_more_from_provider(client, seeded):
    # Dar al-Walima has 2 listings — the sibling must appear in the
    # "More from <provider>" continuation.
    resp = client.get("/listings/demo-walima-signature/")
    body = resp.content.decode()
    assert "More from" in body
    assert "demo-eid-dessert-table" in body


def test_listing_detail_shows_similar_in_universe(client, seeded):
    resp = client.get("/listings/demo-walima-signature/")
    body = resp.content.decode()
    # walima is tagged marocain+oriental — other marocain/oriental
    # listings like demo-bridal-henna-session should surface.
    assert "Similar in the" in body or "Similar in this universe" in body


def test_listing_detail_shows_related_for_event(client, seeded):
    # walima event is shared between demo-walima-signature and the
    # nikah-day / walima-abaya listings.
    resp = client.get("/listings/demo-walima-signature/")
    body = resp.content.decode()
    assert "Other providers for" in body


def test_listing_detail_near_anchor_reflects_remembered_city(client, seeded):
    # With Antwerp remembered, the "Other listings around <city>" block
    # should surface Antwerp-serving listings.
    client.cookies[COOKIE_NAME] = "antwerp"
    resp = client.get("/listings/demo-eid-dessert-table/")
    body = resp.content.decode()
    assert "Other listings around" in body
    assert "Antwerp" in body or "Anvers" in body


def test_listing_detail_near_anchor_falls_back_to_provider_area(client, seeded):
    # Without a remembered city, the anchor is the provider's primary
    # service area. Dar al-Walima's first is Anderlecht alphabetically
    # (Anderlecht < Brussels < Ixelles < Schaerbeek), so the heading must
    # still render.
    resp = client.get("/listings/demo-eid-dessert-table/")
    body = resp.content.decode()
    assert "Other listings around" in body


# ---------------------------------------------------------------------------
# C — Provider storefront: listings-first structure
# ---------------------------------------------------------------------------
def test_provider_page_shows_products_and_services_headings(client, seeded):
    resp = client.get("/providers/demo-dar-al-walima/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "Products" in body
    assert "Services" in body
    # "Storefront" eyebrow replaces the old "Provider" eyebrow.
    assert "Storefront" in body or "Boutique" in body


def test_provider_page_shows_universe_pill_row(client, seeded):
    # Dar al-Walima seeds with universes="marocain,oriental". Both pills
    # must appear in the hero.
    resp = client.get("/providers/demo-dar-al-walima/")
    body = resp.content.decode()
    assert "/univers/marocain/" in body
    assert "/univers/oriental/" in body


def test_provider_page_service_areas_section_lists_linked_cities(client, seeded):
    resp = client.get("/providers/demo-dar-al-walima/")
    body = resp.content.decode()
    # Service-area chips live inside the About panel now.
    assert "Service areas" in body
    # At least one linked city.
    assert "/belgique/brussels/" in body


def test_provider_page_listings_first_ordering(client, seeded):
    # Listings heading ("Products" or "Services") must appear *before*
    # the "About this provider" heading — that's the M11 reordering.
    resp = client.get("/providers/demo-dar-al-walima/")
    body = resp.content.decode()
    products_idx = body.find(">Products<")
    about_idx = body.find("About this provider")
    assert products_idx != -1 and about_idx != -1
    assert products_idx < about_idx, "Products must render before About"


# ---------------------------------------------------------------------------
# D — Taxonomy category/event pages carry a "filter to my city" CTA
# ---------------------------------------------------------------------------
def test_event_detail_shows_only_in_city_cta_when_remembered(client, seeded):
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/events/walima/")
    body = resp.content.decode()
    assert "Only in" in body or "Uniquement à" in body
    assert "city=brussels" in body


def test_event_detail_hides_city_cta_when_no_memory(client, seeded):
    resp = client.get("/events/walima/")
    body = resp.content.decode()
    # Without a city cookie the CTA should not appear.
    assert "Only in" not in body
    assert "Uniquement à" not in body


def test_category_detail_shows_only_in_city_cta_when_remembered(client, seeded):
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/categories/sweets-and-desserts/")
    body = resp.content.decode()
    assert "Only in" in body or "Uniquement à" in body
    assert "city=brussels" in body


# ---------------------------------------------------------------------------
# E — Remembered-city invariants
# ---------------------------------------------------------------------------
def test_unknown_slug_in_cookie_degrades_gracefully(client, seeded):
    # A poisoned/stale cookie must not 500 — context processor returns None.
    client.cookies[COOKIE_NAME] = "narnia"
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # The ribbon should not render because get_remembered_city returned None.
    assert "Showing results around" not in body


def test_inactive_city_does_not_render_as_memory(client, seeded):
    from apps.providers.models import ServiceArea

    ServiceArea.objects.filter(slug="brussels").update(is_active=False)
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Showing results around" not in resp.content.decode()
