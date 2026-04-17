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
    # M13 — hero copy reframed around "Maghrebi & Muslim" / "vetted providers".
    # The literal "Islamic events" wording was dropped; the marketplace cue is
    # now carried by "Local marketplace" eyebrow + Maghrebi/Muslim positioning
    # + the explicit "Muslim event" string in the SEO description.
    assert "Local marketplace" in body or "local" in body.lower()
    assert "Muslim" in body
    assert "Arab" in body or "Maghrebi" in body


def test_home_shows_themed_quick_browse_strip(client):
    """M13 — the standalone themed-now strip was folded into a single Browse
    band that puts "By event" and "By category" mosaics side by side.
    Assertion now checks that fused band renders both axes."""
    resp = client.get("/")
    body = resp.content.decode()
    assert "By event" in body
    assert "By category" in body


def test_home_shows_four_universes_section(client):
    resp = client.get("/")
    body = resp.content.decode()
    for needle in ("Moroccan world", "Algerian world", "Tunisian world", "Oriental world"):
        assert needle in body, f"missing universe tile: {needle}"
    # M15 — the circular 2-letter marks were replaced by real national flag
    # SVGs on the home universes band (Oriental keeps an ornamental SVG since
    # it's a cultural region, not a country). Assert on the flag asset paths.
    for asset in (
        "img/flags/ma.svg",
        "img/flags/dz.svg",
        "img/flags/tn.svg",
        "img/flags/orient.svg",
    ):
        assert asset in body, f"missing universe flag asset: {asset}"


def test_home_renders_universe_images(client):
    resp = client.get("/")
    body = resp.content.decode()
    for name in ("morocco", "algeria", "tunisia", "orient"):
        assert f"curated/universes/{name}.jpg" in body


# ---------------------------------------------------------------------------
# C — Navigation carries the new marketplace cues
# ---------------------------------------------------------------------------
def test_nav_shows_locality_entry_point(client):
    """M13 reworked the navbar — the explicit "Near you" link was replaced
    by an inline location chip dropdown ("Set your location" /
    "<remembered city>"). Either wording is acceptable; what matters is
    that locality is reachable from the chrome and that the Belgium
    market page is still linked from somewhere on the home page (the
    location chip dropdown lists it as a manual fallback)."""
    resp = client.get("/")
    body = resp.content.decode()
    # Location chip text — same on both states.
    assert (
        "Near you" in body
        or "Set your location" in body
        or "Définissez votre position" in body
        or "Use my current location" in body
    )
    assert "/belgique/" in body


def test_nav_shows_by_event_by_category_language(client):
    resp = client.get("/")
    body = resp.content.decode()
    assert "By event" in body
    assert "By category" in body


def test_nav_shows_offer_service_cta_for_anon_visitors(client):
    resp = client.get("/")
    body = resp.content.decode()
    # M13 — the anonymous self-identify CTA reads "Become a provider" in the
    # navbar (desktop outline link + mobile sheet) and "List your service" in
    # the Browse mega-panel shortcut column. Either is sufficient signal that a
    # provider self-identify path exists from the chrome.
    assert "Become a provider" in body or "List your service" in body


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
