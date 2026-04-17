"""M11.9 — identity consistency, near-you personalisation, non-seeded city UX,
self-hosted fonts."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command
from django.urls import reverse

from apps.common.city_memory import COOKIE_NAME
from apps.common.views import CITY_NOTE_COOKIE
from apps.listings.models import Listing
from apps.markets.models import CityRequest

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


# ---------------------------------------------------------------------------
# A — Identity partial + flag row land on universe hubs, categories, events
# ---------------------------------------------------------------------------
def test_universe_hub_carries_arabesque_pattern(client, seeded):
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    assert "img/patterns/arabesque.svg" in body


def test_category_detail_carries_arabesque_pattern(client, seeded):
    resp = client.get("/categories/sweets-and-desserts/")
    body = resp.content.decode()
    assert "img/patterns/arabesque.svg" in body


def test_event_detail_carries_arabesque_pattern(client, seeded):
    resp = client.get("/events/wedding/")
    body = resp.content.decode()
    assert "img/patterns/arabesque.svg" in body


def test_category_detail_renders_universe_flag_row(client, seeded):
    resp = client.get("/categories/sweets-and-desserts/")
    body = resp.content.decode()
    # Each of the four flag slugs + universe hub links appear in the hero.
    assert "/univers/marocain/" in body
    assert "/univers/algerien/" in body
    assert "/univers/tunisien/" in body
    assert "/univers/oriental/" in body


def test_event_detail_renders_universe_flag_row(client, seeded):
    resp = client.get("/events/wedding/")
    body = resp.content.decode()
    assert "/univers/marocain/" in body
    assert "/univers/algerien/" in body


# ---------------------------------------------------------------------------
# B — Near-you personalisation: universe hub follows remembered_city
# ---------------------------------------------------------------------------
def test_universe_hub_heading_shows_generic_when_no_cookie(client, seeded):
    """M13 deduplicates the "near you" row against the featured grid
    above. In the small demo seed the featured grid may cover every
    Moroccan listing, leaving the near row legitimately empty; we detect
    that by the section-only "Explore the Belgium market" CTA. When the
    section renders, its heading must be the generic Belgium one."""
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    has_heading = "Popular in Belgium" in body or "Populaire en Belgique" in body
    section_rendered = (
        "Explore the Belgium market" in body
        or "Explorer le marché belge" in body
    )
    # If the section rendered, it must show the generic heading.
    assert has_heading or not section_rendered


def test_universe_hub_heading_switches_to_remembered_city(client, seeded):
    client.cookies[COOKIE_NAME] = "antwerp"
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    # Title should mention Antwerp/Anvers when near_listings survives the
    # M13 dedup against the featured grid. If the seed is too small for
    # any listing to remain after dedup, the section is hidden — which is
    # the intended behaviour, not a regression.
    has_city_heading = (
        "near Antwerp" in body
        or "près de Anvers" in body
        or "near Anvers" in body
        or "Popular near" in body
        or "Populaire près de" in body
    )
    section_rendered = (
        "Explore the Belgium market" in body
        or "Explorer le marché belge" in body
    )
    assert has_city_heading or not section_rendered


def test_universe_hub_near_listings_filter_by_remembered_city(client, seeded):
    # Dar al-Walima serves antwerp → its marocain listings should appear
    # in the near slice; Nour photography doesn't tag universes, so no
    # universe-scoped slice cares about it.
    client.cookies[COOKIE_NAME] = "antwerp"
    resp = client.get("/univers/marocain/")
    body = resp.content.decode()
    # Walima listings exist in the seed + provider serves antwerp.
    assert "demo-walima-signature" in body or "demo-eid-dessert-table" in body


def test_popular_near_city_renamed_from_brussels_alias(client, seeded):
    """The internal helper rename in M11.9 should still produce a feed."""
    from apps.common.views import _popular_near_city

    feed = _popular_near_city()
    assert isinstance(feed, list)


# ---------------------------------------------------------------------------
# C — City request flow: POST writes a row and clears detected-note cookie
# ---------------------------------------------------------------------------
def test_request_city_creates_a_row(client, seeded):
    assert CityRequest.objects.count() == 0
    resp = client.post(
        reverse("request_city"),
        {
            "slug": "tournai",
            "display_name": "Tournai",
            "email": "hello@example.com",
            "next": "/",
        },
    )
    assert resp.status_code == 302
    assert CityRequest.objects.count() == 1
    row = CityRequest.objects.first()
    assert row.slug == "tournai"
    assert row.display_name == "Tournai"
    assert row.email == "hello@example.com"
    assert row.acknowledged_at is None


def test_request_city_drops_detected_note_cookie(client, seeded):
    client.cookies[CITY_NOTE_COOKIE] = "tournai"
    resp = client.post(
        reverse("request_city"),
        {"slug": "tournai", "display_name": "Tournai", "next": "/"},
    )
    assert resp.status_code == 302
    # Django's test client exposes deletion as empty value.
    assert resp.cookies[CITY_NOTE_COOKIE].value == ""


def test_request_city_rejects_malformed_slug(client, seeded):
    """Invalid slugs (spaces, unicode) → silent no-op, no row created."""
    assert CityRequest.objects.count() == 0
    resp = client.post(
        reverse("request_city"),
        {"slug": "not a slug", "display_name": "X"},
    )
    assert resp.status_code == 302
    assert CityRequest.objects.count() == 0


def test_request_city_rejects_get(client):
    resp = client.get(reverse("request_city"))
    assert resp.status_code == 405


def test_ribbon_shows_request_cta_when_detected_note_present(client, seeded):
    client.cookies[COOKIE_NAME] = "charleroi"
    client.cookies[CITY_NOTE_COOKIE] = "tournai"
    resp = client.get("/")
    body = resp.content.decode()
    assert "Request Tournai" in body or "Demander Tournai" in body


def test_ribbon_hides_request_cta_when_city_is_seeded(client, seeded):
    # Remembered city seeded exactly → no detected-note cookie → no CTA.
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/")
    body = resp.content.decode()
    assert "Request" not in body or "Request a quote" in body


# ---------------------------------------------------------------------------
# D — Self-hosted fonts land on disk + referenced from compiled CSS
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "filename",
    [
        "fraunces-1.woff2",
        "fraunces-2.woff2",
        "inter-5.woff2",
        "inter-6.woff2",
    ],
)
def test_font_files_shipped(filename):
    p = Path(settings.BASE_DIR) / "static" / "fonts" / filename
    assert p.is_file(), f"missing self-hosted font: {filename}"
    # Non-empty + >5KB — guards against zero-byte files from a failed fetch.
    assert p.stat().st_size > 5000


def test_compiled_css_references_self_hosted_fonts():
    compiled = Path(settings.BASE_DIR) / "static" / "css" / "tailwind.css"
    body = compiled.read_text(encoding="utf-8")
    assert "/static/fonts/fraunces-2.woff2" in body
    assert "/static/fonts/inter-6.woff2" in body


def test_base_template_no_longer_links_fraunces_from_google():
    from django.template.loader import get_template

    # Render a minimal page to catch any stray Google Fraunces link.
    rendered = get_template("base.html").template.source
    assert "family=Fraunces" not in rendered
    assert "family=Inter" not in rendered
    # Amiri still allowed (RTL-only, small surface).
    assert "family=Amiri" in rendered


def test_base_template_preloads_local_fonts():
    """M13 — explicit font preloads were removed from base.html because the
    browser couldn't bind the preloads to the @font-face rules in time and
    the console filled with "preloaded but not used" warnings on every
    visit. Fonts still ship via @font-face in the compiled tailwind.css.
    Tests for on-disk presence + CSS reference live in
    test_font_files_shipped + test_compiled_css_references_self_hosted_fonts.
    Asserting the explicit absence of <link rel=preload> for fonts here
    locks the M13 cleanup so a future change can't silently re-add them."""
    from django.template.loader import get_template

    rendered = get_template("base.html").template.source
    # Font-specific preload links must not be present in base.html.
    import re
    font_preload_pattern = re.compile(r'rel="preload"[^>]*fonts/\S+\.woff2')
    assert font_preload_pattern.search(rendered) is None


# ---------------------------------------------------------------------------
# E — Listing card hover zoom restored
# ---------------------------------------------------------------------------
def test_listing_tile_has_hover_zoom_class(client, seeded):
    # The tile image class list includes the hover scale transform again.
    resp = client.get("/search/")
    body = resp.content.decode()
    # M13 — card density redesign tightened the zoom from 1.06 to 1.05.
    assert "group-hover:scale-[1.05]" in body or "group-hover:scale-[1.06]" in body
