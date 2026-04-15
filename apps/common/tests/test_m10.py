"""M10 — dedicated universe hubs at ``/univers/<slug>/``."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.markets.universes import UNIVERSES, all_universes, resolve


pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — Registry shape is stable
# ---------------------------------------------------------------------------
def test_registry_has_four_universes():
    assert set(UNIVERSES.keys()) == {"marocain", "algerien", "tunisien", "oriental"}


def test_registry_entries_are_fully_populated():
    for universe in UNIVERSES.values():
        assert universe.slug
        assert universe.label
        assert universe.headline
        assert universe.subtitle
        assert universe.editorial
        assert universe.country_chip
        assert universe.hero_image.startswith("img/curated/universes/")
        assert universe.category_slugs, f"{universe.slug} has no curated categories"
        assert universe.event_slugs, f"{universe.slug} has no curated events"


def test_all_universes_helper_is_ordered():
    order = [u.slug for u in all_universes()]
    assert order == ["marocain", "algerien", "tunisien", "oriental"]


def test_resolve_accepts_aliases():
    for alias, canonical in (
        ("moroccan", "marocain"),
        ("maroc", "marocain"),
        ("algerian", "algerien"),
        ("algerie", "algerien"),
        ("tunisian", "tunisien"),
        ("orient", "oriental"),
    ):
        assert resolve(alias).slug == canonical


def test_resolve_returns_none_for_unknown_slug():
    assert resolve("klingon") is None


# ---------------------------------------------------------------------------
# B — URL routing works for every canonical slug + one alias
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("slug", ["marocain", "algerien", "tunisien", "oriental"])
def test_universe_hub_reverses(slug):
    url = reverse("markets:universe", kwargs={"slug": slug})
    assert url == f"/univers/{slug}/"


@pytest.mark.parametrize("slug", ["marocain", "algerien", "tunisien", "oriental"])
def test_universe_hub_renders_200(client, slug):
    resp = client.get(f"/univers/{slug}/")
    assert resp.status_code == 200


def test_universe_hub_alias_also_renders(client):
    # The registry resolves ``moroccan`` to ``marocain``. The URL pattern
    # itself is permissive (any ``<slug>``), so an alias hitting the view
    # should still render 200.
    resp = client.get("/univers/moroccan/")
    assert resp.status_code == 200


def test_universe_hub_unknown_slug_returns_404(client):
    resp = client.get("/univers/klingon/")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# C — Hero + editorial + curated chip rows render when taxonomy is seeded
# ---------------------------------------------------------------------------
@pytest.fixture
def seeded_taxonomy():
    call_command("seed_taxonomy")


def test_universe_page_shows_hero_copy(client, seeded_taxonomy):
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    # Editorial copy from the registry must actually reach the page.
    assert "mint tea" in body.lower() or "moroccan" in body.lower()
    # Flag chip appears in the hero.
    assert "🇲🇦" in body


def test_universe_page_renders_curated_category_chips(client, seeded_taxonomy):
    resp = client.get("/univers/algerien/")
    body = resp.content.decode()
    # At least one of Algeria's curated category slugs should be linked.
    assert "/categories/" in body
    # Curated events too.
    assert "/events/" in body


def test_universe_page_renders_sibling_universes(client, seeded_taxonomy):
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    # Sibling hubs should be linked as "keep exploring" tiles.
    assert "/univers/algerien/" in body
    assert "/univers/tunisien/" in body
    assert "/univers/oriental/" in body


def test_universe_page_has_universe_image_in_hero(client, seeded_taxonomy):
    resp = client.get("/univers/tunisien/")
    body = resp.content.decode()
    assert "curated/universes/tunisia.jpg" in body


# ---------------------------------------------------------------------------
# D — Home tiles link to universe hubs, not the search shim
# ---------------------------------------------------------------------------
def test_home_universe_tiles_link_to_hubs(client):
    resp = client.get("/")
    body = resp.content.decode()
    assert 'href="/univers/marocain/"' in body
    assert 'href="/univers/algerien/"' in body
    assert 'href="/univers/tunisien/"' in body
    assert 'href="/univers/oriental/"' in body


# ---------------------------------------------------------------------------
# E — Empty state is graceful when no listings match
# ---------------------------------------------------------------------------
def test_universe_page_shows_empty_state_on_fresh_db(client):
    # No seeded taxonomy, no listings → the page must still render 200
    # with a calm fallback rather than crashing.
    resp = client.get("/univers/oriental/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "Universe coming to life" in body or "preparing their listings" in body
