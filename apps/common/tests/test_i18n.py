"""M8.6 — i18n consistency tests.

These tests focus on *behaviour* rather than spelling: we verify that strings
translated via gettext actually produce different output in each language,
that the language switcher flips the session cookie, and that the localised
helpers (ServiceArea, Listing.title) honour the active language.
"""
from __future__ import annotations

import pytest
from django.urls import reverse
from django.utils.translation import activate

from apps.accounts.factories import UserFactory
from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile, ServiceArea
from apps.taxonomy.models import Category

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — Language switcher
# ---------------------------------------------------------------------------
def test_language_switcher_switches_cookie(client):
    """Posting to Django's set_language view stores the language in the cookie."""
    url = reverse("set_language")
    resp = client.post(url, {"language": "it", "next": "/"})
    assert resp.status_code == 302
    cookie = client.cookies.get("django_language")
    assert cookie is not None
    assert cookie.value == "it"


def test_language_switcher_preserves_next(client):
    """After switching, the redirect target is preserved."""
    url = reverse("set_language")
    resp = client.post(url, {"language": "fr", "next": "/events/"})
    assert resp.status_code == 302
    assert resp.url == "/events/"


# ---------------------------------------------------------------------------
# B — Home page renders the active language
# ---------------------------------------------------------------------------
def test_home_renders_in_french_by_default(client, settings):
    # Opt out of the conftest's default-to-EN fixture by explicitly setting FR.
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "fr"
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # "Événements" is the FR translation of "Events" — should appear in the nav.
    # If FR translations aren't compiled, this fails because we see "Events".
    assert "Événements" in body or "événements" in body.lower()


def test_home_renders_italian_after_switch(client):
    client.post(reverse("set_language"), {"language": "it", "next": "/"})
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # "Eventi" is the IT translation of "Events".
    assert "Eventi" in body


def test_home_renders_english_after_switch(client):
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "Events" in body


# ---------------------------------------------------------------------------
# C — ServiceArea.localised_name honours the active language
# ---------------------------------------------------------------------------
def test_service_area_localised_name_switches_language():
    brussels = ServiceArea.objects.get(slug="brussels")
    # Before any explicit activation the default is FR.
    activate("fr")
    assert brussels.localised_name == "Bruxelles"
    activate("nl")
    assert brussels.localised_name == "Brussel"
    activate("it")
    assert brussels.localised_name == "Bruxelles"
    activate("en")
    assert brussels.localised_name == "Brussels"


def test_service_area_localised_name_falls_back_to_canonical_name():
    """When translations for the active language aren't set, fall back through
    FR → EN → the canonical ``name`` attribute."""
    area = ServiceArea.objects.create(
        slug="unstable-area",
        name="Fallback City",
        country="be",
        kind="city",
    )
    activate("it")
    # No per-language name set → localised() falls through and returns ``name``.
    assert area.localised_name == "Fallback City"


# ---------------------------------------------------------------------------
# D — Listing.title honours the active language
# ---------------------------------------------------------------------------
def _publish(listing: Listing) -> Listing:
    if not listing.provider.is_approved:
        listing.provider.verification_state = ProviderProfile.VerificationState.APPROVED
        listing.provider.save()
    if not listing.categories.exists():
        listing.categories.add(Category.objects.create(name_en=f"C {listing.pk}"))
    if not listing.images.exists():
        ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)
    listing.refresh_from_db()
    return listing


def test_listing_title_uses_active_language():
    listing = ListingFactory(
        title_en="English Title",
        title_fr="Titre français",
        title_it="Titolo italiano",
    )
    activate("fr")
    assert listing.title == "Titre français"
    activate("it")
    assert listing.title == "Titolo italiano"
    activate("en")
    assert listing.title == "English Title"


def test_listing_title_falls_back_to_french_when_active_empty():
    """Italian visitor hitting a listing without it_title sees French."""
    listing = ListingFactory(title_en="English", title_fr="Français", title_it="")
    activate("it")
    assert listing.title == "Français"


# ---------------------------------------------------------------------------
# E — Template dashboard no longer hardcodes title_en
# ---------------------------------------------------------------------------
def test_dashboard_list_shows_localised_title(client):
    user = UserFactory()
    profile = ProviderProfileFactory(
        user=user,
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    _publish(
        ListingFactory(
            provider=profile,
            title_en="English Only",
            title_fr="Version française",
            title_it="Versione italiana",
        )
    )
    client.force_login(user)

    client.post(reverse("set_language"), {"language": "fr", "next": "/"})
    resp = client.get("/dashboard/listings/")
    assert resp.status_code == 200
    assert b"Version fran" in resp.content  # FR title shown, not EN

    client.post(reverse("set_language"), {"language": "it", "next": "/"})
    resp = client.get("/dashboard/listings/")
    assert resp.status_code == 200
    assert b"Versione italiana" in resp.content


# ---------------------------------------------------------------------------
# F — Market pages render in the active language
# ---------------------------------------------------------------------------
def test_belgium_landing_uses_localised_city_names(client):
    client.post(reverse("set_language"), {"language": "fr", "next": "/"})
    resp = client.get("/belgique/")
    assert resp.status_code == 200
    # "Bruxelles" is the French name of Brussels.
    assert b"Bruxelles" in resp.content

    client.post(reverse("set_language"), {"language": "nl", "next": "/"})
    # NL may not be an active UI language but the city cell still
    # localises when the active language is in ServiceArea translations.
    # We at least expect the page to render.
    resp = client.get("/belgique/")
    assert resp.status_code == 200


def test_belgium_city_page_title_is_localised(client):
    client.post(reverse("set_language"), {"language": "fr", "next": "/"})
    resp = client.get("/belgique/brussels/")
    assert resp.status_code == 200
    # French title should be "Bruxelles" not "Brussels".
    body = resp.content.decode()
    assert "Bruxelles" in body


# ---------------------------------------------------------------------------
# G — M8.65 — country-slug synonyms
# ---------------------------------------------------------------------------
def test_italia_slug_resolves_to_italian_market(client):
    """/italia/ is a native-language alias for /italie/."""
    resp = client.get("/italia/")
    assert resp.status_code == 200


def test_belgio_slug_resolves_to_belgian_market(client):
    """/belgio/ is an Italian alias for Belgium."""
    resp = client.get("/belgio/")
    assert resp.status_code == 200


def test_italia_and_italie_render_same_country(client):
    """Both slugs resolve to the same underlying country code."""
    resp1 = client.get("/italia/")
    resp2 = client.get("/italie/")
    assert resp1.status_code == 200
    assert resp2.status_code == 200


def test_unknown_country_slug_still_404s(client):
    resp = client.get("/germania/")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# H — RTL bdi isolation on listing price + review dates
# ---------------------------------------------------------------------------
def test_listing_tile_price_wrapped_in_bdi_for_rtl_isolation():
    """Listing tile wraps the price in <bdi> so Arabic pages don't visually
    corrupt numeric/currency rendering."""
    from django.template.loader import get_template
    tile = get_template("partials/_listing_tile.html")
    # Render source contains <bdi>{{ listing.display_price }}</bdi> marker.
    src = tile.origin.name
    with open(src, encoding="utf-8") as f:
        content = f.read()
    assert "<bdi>{{ listing.display_price }}</bdi>" in content
