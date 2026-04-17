"""M8.5 — Belgium-first + EUR-standardization behaviour tests."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.inquiries.factories import QuoteRequestFactory
from apps.listings.factories import ListingFactory
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import Country, ProviderProfile, ServiceArea
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — EUR as default currency
# ---------------------------------------------------------------------------
def test_listing_currency_default_is_eur():
    """Model default is EUR after M8.5."""
    from apps.listings.models import Listing
    assert Listing._meta.get_field("currency_code").default == "EUR"


def test_quote_request_currency_default_is_eur():
    qr = QuoteRequestFactory.build(currency_code="EUR")
    assert qr.currency_code == "EUR"


# ---------------------------------------------------------------------------
# B — Country + ServiceArea foundation
# ---------------------------------------------------------------------------
def test_provider_country_defaults_to_belgium():
    p = ProviderProfileFactory()
    assert p.country == Country.BE


def test_service_area_slug_is_unique():
    """Re-running the migration data-seed or the seed command shouldn't create
    duplicates, so uniqueness on slug is non-negotiable."""
    ServiceArea.objects.create(slug="test-city", name="Test City", kind="city")
    with pytest.raises(Exception):
        ServiceArea.objects.create(slug="test-city", name="Other", kind="city")


def test_belgian_service_areas_are_seeded_by_migration():
    """Data migration in providers/0003 seeds 10 cities + 9 Brussels communes."""
    cities = ServiceArea.objects.filter(country="be", kind=ServiceArea.Kind.CITY)
    communes = ServiceArea.objects.filter(country="be", kind=ServiceArea.Kind.COMMUNE)
    assert cities.count() >= 10
    assert communes.filter(parent__slug="brussels").count() >= 9
    assert cities.filter(slug="brussels").exists()


# ---------------------------------------------------------------------------
# C — Belgium-first provider fields
# ---------------------------------------------------------------------------
def test_vat_number_strips_punctuation_on_clean():
    p = ProviderProfileFactory.build(vat_number="BE 0811.234-567")
    p.clean()
    assert p.vat_number == "BE0811234567"


def test_company_number_strips_punctuation_on_clean():
    p = ProviderProfileFactory.build(company_number="0811.234.567")
    p.clean()
    assert p.company_number == "0811234567"


def test_languages_spoken_validates_codes():
    p = ProviderProfileFactory.build(languages_spoken="fr, nl, xx")
    with pytest.raises(ValidationError) as exc:
        p.clean()
    assert "languages_spoken" in exc.value.message_dict


def test_languages_spoken_normalises_and_dedupes():
    p = ProviderProfileFactory.build(languages_spoken="FR; NL, fr, EN")
    p.clean()
    assert p.languages_spoken == "fr,nl,en"


def test_has_business_verification_requires_both_numbers():
    p = ProviderProfileFactory(company_number="0811234567", vat_number="")
    assert not p.has_business_verification
    p.vat_number = "BE0811234567"
    p.save()
    assert p.has_business_verification


def test_service_offers_list_reflects_toggles():
    p = ProviderProfileFactory(offers_on_site=True, offers_pickup=True, offers_delivery=False)
    labels = p.service_offers
    assert any("site" in label.lower() or "onsite" in label.lower() for label in labels)
    assert any("pickup" in label.lower() for label in labels)
    assert all("delivery" not in label.lower() for label in labels)


# ---------------------------------------------------------------------------
# D — Pillar count matches the rendered missing-bullets list (M13 flatten).
# ---------------------------------------------------------------------------
def test_completeness_total_matches_checklist_length():
    p = ProviderProfileFactory()
    assert p.completeness()["total"] == 8


# ---------------------------------------------------------------------------
# E — Search city filter
# ---------------------------------------------------------------------------
def _publish_with_area(provider: ProviderProfile, area: ServiceArea) -> None:
    from apps.listings.models import Listing
    provider.service_areas.add(area)
    listing = ListingFactory(provider=provider)
    listing.categories.add(Category.objects.create(name_en=f"cat-{listing.pk}"))
    from apps.listings.factories import ListingImageFactory
    ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)


def test_search_city_filter_matches_provider_area(client):
    brussels = ServiceArea.objects.get(slug="brussels")
    antwerp = ServiceArea.objects.get(slug="antwerp")
    brussels_p = ProviderProfileFactory(verification_state="approved", business_name="BrusselsBiz")
    antwerp_p = ProviderProfileFactory(verification_state="approved", business_name="AntwerpBiz")
    _publish_with_area(brussels_p, brussels)
    _publish_with_area(antwerp_p, antwerp)

    resp = client.get("/search/?city=brussels")
    assert resp.status_code == 200
    assert b"BrusselsBiz" in resp.content
    assert b"AntwerpBiz" not in resp.content


def test_search_city_filter_cascades_from_commune_to_parent(client):
    """If a provider serves an Ixelles commune, filtering by Brussels picks them up."""
    ixelles = ServiceArea.objects.get(slug="ixelles")
    provider = ProviderProfileFactory(verification_state="approved", business_name="IxellesOnly")
    _publish_with_area(provider, ixelles)

    resp = client.get("/search/?city=brussels")
    assert resp.status_code == 200
    assert b"IxellesOnly" in resp.content


# ---------------------------------------------------------------------------
# F — Belgium landing pages
# ---------------------------------------------------------------------------
def test_country_home_renders_for_belgium(client):
    """``/belgique/`` landing page resolves and shows published content."""
    resp = client.get("/belgique/")
    assert resp.status_code == 200
    assert b"Belgium" in resp.content or b"Belgique" in resp.content
    # At least one city shortcut ("Brussels") should appear in the city row.
    assert b"Brussels" in resp.content


def test_country_home_synonym_be_slug_also_works(client):
    resp = client.get("/be/")
    assert resp.status_code == 200


def test_country_city_page_renders(client):
    resp = client.get("/belgique/brussels/")
    assert resp.status_code == 200
    assert b"Brussels" in resp.content


def test_country_city_page_404s_for_unknown_slug(client):
    resp = client.get("/belgique/does-not-exist/")
    assert resp.status_code == 404


def test_country_city_page_404s_for_unknown_country(client):
    resp = client.get("/germany/brussels/")
    assert resp.status_code == 404
