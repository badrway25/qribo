"""M9.3 — repositioning: universes, themed quick-browse, richer nav."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — Four universe photos exist on disk
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["morocco", "algeria", "tunisia", "orient"])
def test_universe_photo_exists(name):
    p = Path(settings.BASE_DIR) / "static" / "img" / "curated" / "universes" / f"{name}.jpg"
    assert p.is_file(), f"universes/{name}.jpg missing"


# ---------------------------------------------------------------------------
# B — Homepage renders the new positioning copy + sections
# ---------------------------------------------------------------------------
def test_home_hero_uses_local_marketplace_copy(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # Key positioning cues: local, Islamic events, Arab/Maghrebi world.
    assert "Local marketplace" in body or "local" in body.lower()
    assert "Islamic events" in body or "Islamic" in body
    assert "Arab" in body or "Maghrebi" in body


def test_home_shows_themed_quick_browse_strip(client):
    resp = client.get("/")
    body = resp.content.decode()
    # The 6 themed shortcuts should all render.
    for needle in (
        "Moroccan sweets", "Halal catering", "Henna &amp; beauty",
        "Nikah", "Islamic books", "Prayer essentials",
    ):
        assert needle in body, f"missing quick-browse chip: {needle}"


def test_home_shows_four_universes_section(client):
    resp = client.get("/")
    body = resp.content.decode()
    for needle in ("Moroccan world", "Algerian world", "Tunisian world", "Oriental world"):
        assert needle in body, f"missing universe tile: {needle}"
    # Flag chips appear once each in the universe cards.
    assert body.count("🇲🇦") >= 1
    assert body.count("🇩🇿") >= 1
    assert body.count("🇹🇳") >= 1


def test_home_renders_universe_images(client):
    resp = client.get("/")
    body = resp.content.decode()
    for name in ("morocco", "algeria", "tunisia", "orient"):
        assert f"curated/universes/{name}.jpg" in body


# ---------------------------------------------------------------------------
# C — Navigation carries the new marketplace cues
# ---------------------------------------------------------------------------
def test_nav_shows_near_you_link(client):
    resp = client.get("/")
    body = resp.content.decode()
    assert "Near you" in body
    # Desktop nav link points at the Belgium market landing.
    assert "/belgique/" in body


def test_nav_shows_by_event_by_category_language(client):
    resp = client.get("/")
    body = resp.content.decode()
    assert "By event" in body
    assert "By category" in body


def test_nav_shows_offer_service_cta_for_anon_visitors(client):
    resp = client.get("/")
    body = resp.content.decode()
    # Anonymous visitors see "Offer a product or service" or "Offer a service".
    assert "Offer a" in body


# ---------------------------------------------------------------------------
# D — Universes + themed-browse context helpers are stable
# ---------------------------------------------------------------------------
def test_universes_helper_returns_four_entries():
    from apps.common.views import _universes
    data = _universes()
    assert len(data) == 4
    slugs = {u["slug"] for u in data}
    assert slugs == {"maroc", "algerie", "tunisie", "orient"}
    for u in data:
        assert u["image"].startswith("img/curated/universes/")
        # M10 — tiles now point at dedicated universe hubs, not a search shim.
        assert u["url"].startswith("/univers/")


def test_themed_browse_returns_six_entries():
    from apps.common.views import _themed_browse
    data = _themed_browse()
    assert len(data) == 6
    labels = {str(d["label"]) for d in data}
    assert "Moroccan sweets" in labels
    assert "Halal catering" in labels
    assert "Henna & beauty" in labels
    assert "Nikah & wedding" in labels
    assert "Islamic books" in labels
    assert "Prayer essentials" in labels
