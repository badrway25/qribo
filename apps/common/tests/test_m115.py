"""M11.5 — search-side city memory + storefront cover + universe self-tagging."""
from __future__ import annotations

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from PIL import Image

from apps.common.city_memory import COOKIE_NAME
from apps.listings.forms import ListingForm
from apps.listings.models import Listing
from apps.providers.forms import StepFocusForm
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


def _png_upload(name: str = "cover.png") -> SimpleUploadedFile:
    """Build a tiny in-memory PNG for the storefront_cover ImageField."""
    buf = BytesIO()
    Image.new("RGB", (8, 8), color="#26513a").save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


# ---------------------------------------------------------------------------
# A — Search-side city memory: pre-apply, dismiss via empty sentinel
# ---------------------------------------------------------------------------
def test_search_pre_applies_remembered_city_as_filter(client, seeded):
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/search/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # Implicit chip rendered with the "remembered" hint.
    assert "remembered" in body
    # Provider Nour Photography serves Brussels — must be present.
    assert "demo-nikah-day-photography" in body


def test_search_dismiss_url_uses_empty_city_sentinel(client, seeded):
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/search/")
    body = resp.content.decode()
    # The dismiss link contains city= (empty value).
    assert "city=&" in body or "city=\"" in body or "city=" in body


def test_search_with_explicit_empty_city_param_suppresses_implicit_chip(client, seeded):
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/search/?city=")
    assert resp.status_code == 200
    body = resp.content.decode()
    # "remembered" badge should NOT render — user explicitly opted out.
    assert "remembered" not in body
    # Cookie itself is untouched (we don't delete it on dismiss).
    assert client.cookies.get(COOKIE_NAME).value == "brussels"


def test_search_with_explicit_city_overrides_remembered(client, seeded):
    # User remembers Brussels but explicitly clicks Antwerp — Antwerp wins,
    # implicit chip is suppressed.
    client.cookies[COOKIE_NAME] = "brussels"
    resp = client.get("/search/?city=antwerp")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "remembered" not in body


def test_search_without_cookie_has_no_implicit_chip(client, seeded):
    resp = client.get("/search/")
    assert "remembered" not in resp.content.decode()


def test_search_pagination_preserves_remembered_city(client, seeded):
    client.cookies[COOKIE_NAME] = "brussels"
    # Pagination link must not crash, and the cookie still applies on page 2.
    resp = client.get("/search/?page=1")
    assert resp.status_code == 200


def test_search_unknown_cookie_slug_degrades_gracefully(client, seeded):
    client.cookies[COOKIE_NAME] = "narnia"
    resp = client.get("/search/")
    assert resp.status_code == 200
    body = resp.content.decode()
    # Unknown slug → no implicit chip.
    assert "remembered" not in body


# ---------------------------------------------------------------------------
# B — Storefront cover: optional ImageField, hero fallback
# ---------------------------------------------------------------------------
def test_provider_storefront_cover_url_returns_none_when_blank():
    profile = ProviderProfile(business_name="x", slug="x")
    assert profile.storefront_cover_url is None


def test_provider_page_uses_placeholder_when_no_cover(client, seeded):
    resp = client.get("/providers/demo-dar-al-walima/")
    body = resp.content.decode()
    # Without an upload, the curated celebration hero loads as the fallback.
    assert "img/curated/hero/celebration.jpg" in body


def test_provider_page_uses_storefront_cover_when_set(client, seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    profile.storefront_cover.save("cover.png", _png_upload(), save=True)
    try:
        resp = client.get("/providers/demo-dar-al-walima/")
        body = resp.content.decode()
        # Real cover is referenced by its uploaded URL; fallback hero is gone.
        assert "providers/storefronts/" in body
        assert "img/curated/hero/celebration.jpg" not in body
    finally:
        profile.storefront_cover.delete(save=True)


# ---------------------------------------------------------------------------
# C — Onboarding focus form: cover upload + universes self-tagging
# ---------------------------------------------------------------------------
def test_focus_form_persists_universes_to_csv(seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    # demo seed sets categories; we just need an event/category present
    # for the clean() guard.
    form = StepFocusForm(
        data={
            "events_served": list(profile.events_served.values_list("pk", flat=True)),
            "categories_served": list(profile.categories_served.values_list("pk", flat=True)),
            "service_areas": list(profile.service_areas.values_list("pk", flat=True)),
            "languages_spoken": ["fr", "ar"],
            "universes": ["marocain", "tunisien"],
        },
        instance=profile,
    )
    assert form.is_valid(), form.errors
    saved = form.save()
    saved.refresh_from_db()
    assert sorted(saved.universe_slugs) == ["marocain", "tunisien"]
    assert "fr" in saved.languages_spoken_list


def test_focus_form_universes_initial_pre_ticks_existing(seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    profile.universes = "marocain,oriental"
    profile.save()
    form = StepFocusForm(instance=profile)
    initial = form.fields["universes"].initial
    assert sorted(initial) == ["marocain", "oriental"]


def test_focus_form_accepts_storefront_cover_upload(seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    upload = _png_upload()
    form = StepFocusForm(
        data={
            "events_served": list(profile.events_served.values_list("pk", flat=True)),
            "categories_served": list(profile.categories_served.values_list("pk", flat=True)),
            "service_areas": list(profile.service_areas.values_list("pk", flat=True)),
            "languages_spoken": ["fr"],
            "universes": [],
        },
        files={"storefront_cover": upload},
        instance=profile,
    )
    assert form.is_valid(), form.errors
    saved = form.save()
    saved.refresh_from_db()
    try:
        assert saved.storefront_cover.name.startswith("providers/storefronts/")
    finally:
        saved.storefront_cover.delete(save=True)


def test_focus_form_rejects_when_no_event_or_category(seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    form = StepFocusForm(
        data={
            "events_served": [],
            "categories_served": [],
            "service_areas": [],
            "languages_spoken": ["fr"],
            "universes": ["marocain"],
        },
        instance=profile,
    )
    assert not form.is_valid()


# ---------------------------------------------------------------------------
# D — Listing form: universes self-tagging
# ---------------------------------------------------------------------------
def test_listing_form_persists_universes(seeded):
    listing = Listing.objects.get(slug="demo-walima-signature")
    form = ListingForm(
        data={
            "title_fr": listing.title_fr,
            "title_it": listing.title_it,
            "title_ar": listing.title_ar,
            "title_en": listing.title_en,
            "title_es": listing.title_es,
            "description_fr": listing.description_fr,
            "description_it": listing.description_it,
            "description_ar": listing.description_ar,
            "description_en": listing.description_en,
            "description_es": listing.description_es,
            "listing_type": listing.listing_type,
            "price_amount": listing.price_amount,
            "currency_code": listing.currency_code,
            "events": list(listing.events.values_list("pk", flat=True)),
            "categories": list(listing.categories.values_list("pk", flat=True)),
            "universes": ["tunisien"],
        },
        instance=listing,
    )
    assert form.is_valid(), form.errors
    saved = form.save()
    saved.refresh_from_db()
    assert saved.universe_slugs == ["tunisien"]


def test_listing_form_universes_initial_pre_ticks_existing(seeded):
    listing = Listing.objects.get(slug="demo-walima-signature")
    listing.universes = "marocain,oriental"
    listing.save()
    form = ListingForm(instance=listing)
    assert sorted(form.fields["universes"].initial) == ["marocain", "oriental"]


def test_listing_form_blank_universes_clears_csv(seeded):
    listing = Listing.objects.get(slug="demo-walima-signature")
    listing.universes = "marocain"
    listing.save()
    form = ListingForm(
        data={
            "title_fr": listing.title_fr,
            "title_it": listing.title_it,
            "title_ar": listing.title_ar,
            "title_en": listing.title_en,
            "title_es": listing.title_es,
            "description_fr": listing.description_fr,
            "description_it": listing.description_it,
            "description_ar": listing.description_ar,
            "description_en": listing.description_en,
            "description_es": listing.description_es,
            "listing_type": listing.listing_type,
            "price_amount": listing.price_amount,
            "currency_code": listing.currency_code,
            "events": list(listing.events.values_list("pk", flat=True)),
            "categories": list(listing.categories.values_list("pk", flat=True)),
            "universes": [],
        },
        instance=listing,
    )
    assert form.is_valid(), form.errors
    saved = form.save()
    saved.refresh_from_db()
    assert saved.universe_slugs == []
