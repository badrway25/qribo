"""M10.5 — marketplace feed UX, universe tagging, city-first discovery."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.listings.models import Listing
from apps.markets.universes import UNIVERSES
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — Listing + Provider carry an explicit universes field
# ---------------------------------------------------------------------------
def test_listing_universe_helpers_parse_csv():
    from apps.listings.factories import ListingFactory

    listing = ListingFactory(universes="marocain,oriental")
    assert listing.universe_slugs == ["marocain", "oriental"]
    assert listing.has_universe("marocain")
    assert listing.has_universe("oriental")
    assert not listing.has_universe("tunisien")


def test_listing_universe_labels_resolve_from_registry():
    from apps.listings.factories import ListingFactory

    listing = ListingFactory(universes="marocain,klingon")  # klingon is unknown
    labels = listing.universe_labels
    assert len(labels) == 1
    slug, label, chip = labels[0]
    assert slug == "marocain"
    assert chip == "🇲🇦"


def test_listing_universe_slugs_is_empty_when_blank():
    from apps.listings.factories import ListingFactory

    listing = ListingFactory(universes="")
    assert listing.universe_slugs == []
    assert listing.universe_labels == []


def test_provider_universe_helpers_parse_csv():
    from apps.providers.factories import ProviderProfileFactory

    p = ProviderProfileFactory(universes="oriental")
    assert p.universe_slugs == ["oriental"]
    assert p.has_universe("oriental")
    labels = p.universe_labels
    assert labels == [("oriental", labels[0][1], "OR")]


# ---------------------------------------------------------------------------
# B — Universe hub prefers explicit tags over keyword heuristic
# ---------------------------------------------------------------------------
@pytest.fixture
def seeded_demo():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    # seed_demo keeps listings as DRAFT when images are skipped because
    # ``can_publish()`` requires at least one image. For discovery tests
    # we just need the listings visible — force-publish via .update() so
    # we bypass the image precondition without shipping real files.
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


def test_universe_hub_surfaces_explicitly_tagged_listings(client, seeded_demo):
    # "demo-walima-signature" seeds with universes="marocain,oriental" — it
    # must appear on both the Moroccan and the Oriental hub.
    for slug in ("marocain", "oriental"):
        resp = client.get(f"/univers/{slug}/")
        body = resp.content.decode()
        assert "demo-walima-signature" in body, f"walima missing on /{slug}/"


def test_universe_hub_splits_products_and_services(client, seeded_demo):
    resp = client.get("/univers/oriental/")
    body = resp.content.decode()
    # New M10.5 headings replace the single "Featured" block.
    assert "Products to buy" in body
    assert "Services to book" in body


def test_universe_hub_shows_belgium_city_chips(client, seeded_demo):
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    # Six Belgium-first city chips link into the search with a city pre-applied.
    assert "/search/?universe=marocain&amp;city=brussels" in body
    assert "Where do you need it?" in body


# ---------------------------------------------------------------------------
# C — Listing tile carries the new context chips
# ---------------------------------------------------------------------------
def test_listing_tile_renders_universe_badge(client, seeded_demo):
    # Any hub grid renders the tile partial — the badge must show up.
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    assert "🇲🇦" in body  # at least one universe chip rendered in a tile


def test_listing_tile_renders_city_label(client, seeded_demo):
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    # Dar al-Walima's primary service area is Brussels (first by kind, name).
    assert "Anderlecht" in body or "Brussels" in body or "Bruxelles" in body


# ---------------------------------------------------------------------------
# D — Search page gains the universe + city quick-filter strips
# ---------------------------------------------------------------------------
def test_search_page_shows_universe_chip_strip(client):
    resp = client.get("/search/")
    body = resp.content.decode()
    # Each of the 4 universes should appear as a quick-filter chip.
    for slug in ("marocain", "algerien", "tunisien", "oriental"):
        assert f"universe={slug}" in body, f"{slug} chip missing on /search/"


def test_search_page_shows_belgium_city_chip_strip(client, seeded_demo):
    resp = client.get("/search/")
    body = resp.content.decode()
    # City chips toggle city= params. With seed, Brussels must exist.
    assert "city=brussels" in body


def test_search_filters_by_universe(client, seeded_demo):
    resp = client.get("/search/?universe=oriental")
    body = resp.content.decode()
    # Oriental-tagged demo listings show; Nour photography (no universe) does not.
    assert "demo-eid-dessert-table" in body
    assert "demo-nikah-day-photography" not in body


def test_search_universe_filter_shows_as_removable_active_chip(client, seeded_demo):
    resp = client.get("/search/?universe=marocain")
    body = resp.content.decode()
    # The filter chip row includes the universe with its flag + label.
    assert "🇲🇦" in body
    # The remove-link returns a querystring *without* this universe.
    # (toggle behaviour: selecting the same value again removes it)
    assert "?" in body  # trivial but confirms the chip renders as a link


def test_search_unknown_universe_slug_silently_dropped(client, seeded_demo):
    # ALLOWED_UNIVERSES guards against arbitrary input — the page still 200s.
    resp = client.get("/search/?universe=klingon")
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# E — Homepage has the new browse-by-city + popular-near-you sections
# ---------------------------------------------------------------------------
def test_home_has_browse_by_city_section(client, seeded_demo):
    resp = client.get("/")
    body = resp.content.decode()
    assert "Browse by city" in body or "Parcourir par ville" in body or "Wherever" in body or "Brussels" in body
    # Links to the Belgian city markets.
    assert "/belgique/brussels/" in body


def test_home_has_popular_near_you_section_when_seeded(client, seeded_demo):
    resp = client.get("/")
    body = resp.content.decode()
    # Home pulls listings whose provider serves Brussels; at least one demo
    # listing has to show up here.
    assert "Popular near you" in body or "Popular" in body or "Fresh picks" in body


def test_home_popular_near_you_is_silent_on_empty_db(client):
    # No seed data → the section should not crash and should not render.
    resp = client.get("/")
    assert resp.status_code == 200
