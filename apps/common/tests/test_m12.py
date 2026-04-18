"""M12 — launch-correction: city dataset, autocomplete API, approval panel,
email templates, geocoder aliases."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command
from django.template.loader import render_to_string
from django.urls import reverse

from apps.listings.models import Listing
from apps.providers.models import ProviderProfile, ServiceArea

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded_cities():
    """Import the BE/FR/IT city dataset once per test run."""
    call_command("seed_cities")


@pytest.fixture
def seeded():
    call_command("seed_taxonomy")
    call_command("seed_demo", "--no-images")
    Listing.objects.all().update(state=Listing.State.PUBLISHED)


# ---------------------------------------------------------------------------
# A — BE/FR/IT city seed delivers the long tail
# ---------------------------------------------------------------------------
def test_seed_cities_covers_major_be_cities(seeded_cities):
    for slug in ("brussels", "antwerp", "ghent", "liege", "namur", "tournai", "mons"):
        assert ServiceArea.objects.filter(
            slug=slug, country="be", is_active=True, kind=ServiceArea.Kind.CITY
        ).exists(), f"BE city missing: {slug}"


def test_seed_cities_covers_major_fr_cities(seeded_cities):
    for slug in ("paris", "lyon", "marseille", "lille", "toulouse"):
        assert ServiceArea.objects.filter(
            slug=slug, country="fr", is_active=True
        ).exists(), f"FR city missing: {slug}"


def test_seed_cities_covers_major_it_cities(seeded_cities):
    # GeoNames uses English-ish forms (Milan / Turin / Naples). The
    # geocoder aliases handle Italian spellings at lookup time.
    for slug in ("milan", "turin", "naples", "bologna"):
        assert ServiceArea.objects.filter(
            slug=slug, country="it", is_active=True
        ).exists(), f"IT city missing: {slug}"


def test_seed_cities_is_idempotent(seeded_cities):
    """Re-running must not duplicate rows."""
    before = ServiceArea.objects.count()
    call_command("seed_cities")
    after = ServiceArea.objects.count()
    assert before == after


def test_seed_cities_total_volume(seeded_cities):
    """At least 1000 combined rows across BE+FR+IT — we're no longer a toy."""
    assert ServiceArea.objects.filter(country__in=("be", "fr", "it")).count() > 1000


# ---------------------------------------------------------------------------
# B — City autocomplete JSON API
# ---------------------------------------------------------------------------
def test_cities_api_returns_empty_payload_without_data():
    from django.test import Client

    c = Client()
    resp = c.get(reverse("cities_api"))
    assert resp.status_code == 200
    assert resp.headers.get("content-type", "").startswith("application/json")
    import json

    data = json.loads(resp.content)
    assert "cities" in data
    assert isinstance(data["cities"], list)


def test_cities_api_filters_by_query_prefix(client, seeded_cities):
    resp = client.get(reverse("cities_api") + "?q=brus&country=be")
    import json

    data = json.loads(resp.content)
    # Brussels starts with "brus" → must be first.
    assert data["cities"], "empty payload"
    assert data["cities"][0]["name"].lower().startswith("brus")


def test_cities_api_filters_by_country(client, seeded_cities):
    resp = client.get(reverse("cities_api") + "?q=paris&country=fr")
    import json

    data = json.loads(resp.content)
    assert all(c["country"] == "fr" for c in data["cities"])


def test_cities_api_falls_back_to_icontains_for_midstring(client, seeded_cities):
    # "gille" matches Saint-Gilles even though name doesn't start with it.
    resp = client.get(reverse("cities_api") + "?q=gille&country=be")
    import json

    data = json.loads(resp.content)
    names = {c["name"] for c in data["cities"]}
    assert any("Gille" in n for n in names), names


def test_cities_api_payload_shape(client, seeded_cities):
    resp = client.get(reverse("cities_api") + "?q=liege&country=be")
    import json

    data = json.loads(resp.content)
    first = data["cities"][0]
    assert set(first.keys()) >= {"pk", "slug", "name", "country"}
    assert isinstance(first["pk"], int)


# ---------------------------------------------------------------------------
# C — Reverse geocoder city alias resolution
# ---------------------------------------------------------------------------
def test_alias_maps_italian_names_to_stored_slugs():
    from apps.common.geocoding import alias_for

    assert alias_for("milano") == "milan"
    assert alias_for("torino") == "turin"
    assert alias_for("napoli") == "naples"


def test_alias_maps_french_dutch_be_names():
    from apps.common.geocoding import alias_for

    assert alias_for("bruxelles") == "brussels"
    assert alias_for("anvers") == "antwerp"
    assert alias_for("gand") == "ghent"


def test_alias_returns_none_for_unknown():
    from apps.common.geocoding import alias_for

    assert alias_for("klingonville") is None


def test_snap_uses_alias_when_detected_slug_differs(client, seeded_cities):
    from apps.common.city_memory import COOKIE_NAME
    from unittest.mock import patch

    # Nominatim returns "milano" (Italian); DB has "milan".
    with patch("apps.common.geocoding.reverse_city", return_value="milano"):
        resp = client.post(
            reverse("snap_city"),
            {"lat": "45.46", "lng": "9.19", "next": "/"},
        )
    assert resp.status_code == 302
    assert resp.cookies[COOKIE_NAME].value == "milan"


# ---------------------------------------------------------------------------
# D — Provider dashboard approval panel
# ---------------------------------------------------------------------------
def test_dashboard_shows_pending_headline_for_new_provider(client, seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    profile.verification_state = ProviderProfile.VerificationState.PENDING
    profile.save()
    client.force_login(profile.user)
    resp = client.get("/dashboard/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "under review" in body.lower() or "cours de validation" in body.lower()
    assert "1" in body and "business days" in body.lower() or "jours ouvrables" in body.lower()


def test_dashboard_shows_approved_headline_for_approved_provider(client, seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    profile.verification_state = ProviderProfile.VerificationState.APPROVED
    profile.save()
    client.force_login(profile.user)
    resp = client.get("/dashboard/")
    body = resp.content.decode()
    assert "approved" in body.lower() or "approuvé" in body.lower()


def test_dashboard_shows_suspended_headline(client, seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    profile.verification_state = ProviderProfile.VerificationState.SUSPENDED
    profile.save()
    client.force_login(profile.user)
    resp = client.get("/dashboard/")
    body = resp.content.decode()
    assert "paused" in body.lower() or "pause" in body.lower()


def test_dashboard_approval_checklist_renders_items(client, seeded):
    profile = ProviderProfile.objects.get(slug="demo-dar-al-walima")
    profile.verification_state = ProviderProfile.VerificationState.PENDING
    profile.save()
    client.force_login(profile.user)
    resp = client.get("/dashboard/")
    body = resp.content.decode()
    # "Before your listings go public" heading renders + at least one item.
    assert (
        "Before your listings go public" in body
        or "Avant que vos annonces soient publiques" in body
    )
    assert (
        "Business name and bio" in body
        or "Nom et bio de l'entreprise" in body
    )


# ---------------------------------------------------------------------------
# E — Branded HTML email templates
# ---------------------------------------------------------------------------
def test_html_email_confirmation_template_renders_with_code():
    from django.contrib.auth import get_user_model

    User = get_user_model()
    user = User(email="test@example.com")
    body = render_to_string(
        "account/email/email_confirmation_message.html",
        {"user": user, "code": "123456"},
    )
    assert "Confirm" in body or "Confirmez" in body
    assert "123456" in body
    # The serif wordmark + arabesque identity are part of the base email template.
    assert "Qribo" in body


def test_html_email_confirmation_template_renders_with_link():
    from django.contrib.auth import get_user_model

    User = get_user_model()
    user = User(email="test@example.com")
    body = render_to_string(
        "account/email/email_confirmation_message.html",
        {"user": user, "activate_url": "https://qribo.local/verify/abc123"},
    )
    assert "https://qribo.local/verify/abc123" in body
    assert ("Confirm my email" in body or "Confirmer mon email" in body)


def test_email_base_template_has_premium_layout():
    body = render_to_string("emails/_base.html", {})
    # Inline styles (Gmail-safe) + rounded card + colors
    assert "border-radius" in body
    assert "Qribo" in body
    assert "#1C3E2D" in body or "#1C1711" in body


# ---------------------------------------------------------------------------
# F — Homepage hero uses the new Moroccan-tea photo
# ---------------------------------------------------------------------------
def test_homepage_uses_moroccan_tea_hero(client, seeded):
    resp = client.get("/")
    body = resp.content.decode()
    assert "curated/hero/moroccan-tea.jpg" in body


def test_moroccan_tea_asset_shipped():
    p = Path(settings.BASE_DIR) / "static" / "img" / "curated" / "hero" / "moroccan-tea.jpg"
    assert p.is_file()
    assert p.stat().st_size > 50000
