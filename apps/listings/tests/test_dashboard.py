import pytest
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category

pytestmark = pytest.mark.django_db


LIST_URL = "/dashboard/listings/"
CREATE_URL = "/dashboard/listings/new/"


def _approved_provider(**kwargs):
    return ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED, **kwargs
    )


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------
def test_list_requires_login(client):
    resp = client.get(LIST_URL)
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_list_redirects_users_without_provider_to_onboarding(client):
    client.force_login(UserFactory())
    resp = client.get(LIST_URL)
    assert resp.status_code == 302
    assert resp.url == reverse("providers:onboarding")


def test_list_renders_for_provider(client):
    provider = ProviderProfileFactory()
    ListingFactory(provider=provider, title_en="Walima Sweets")
    client.force_login(provider.user)
    resp = client.get(LIST_URL)
    assert resp.status_code == 200
    assert b"Walima Sweets" in resp.content


def test_list_only_shows_own_listings(client):
    mine = ProviderProfileFactory()
    theirs = ProviderProfileFactory()
    ListingFactory(provider=mine, title_en="Mine")
    ListingFactory(provider=theirs, title_en="Theirs")
    client.force_login(mine.user)
    resp = client.get(LIST_URL)
    assert resp.status_code == 200
    assert b"Mine" in resp.content
    assert b"Theirs" not in resp.content


# ---------------------------------------------------------------------------
# Create: approval gate + happy path
# ---------------------------------------------------------------------------
def test_create_blocked_for_pending_provider(client):
    pending = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    client.force_login(pending.user)
    resp = client.get(CREATE_URL)
    assert resp.status_code == 302
    assert resp.url == reverse("providers:dashboard")


def test_create_available_for_approved_provider(client):
    provider = _approved_provider()
    client.force_login(provider.user)
    resp = client.get(CREATE_URL)
    assert resp.status_code == 200
    assert b"New listing" in resp.content


def test_create_happy_path(client):
    provider = _approved_provider()
    cat = Category.objects.create(name_en="Catering")
    client.force_login(provider.user)
    resp = client.post(
        CREATE_URL,
        {
            "title_en": "Eid Catering",
            "title_ar": "",
            "title_fr": "",
            "description_en": "Full service Eid catering.",
            "description_ar": "",
            "description_fr": "",
            "listing_type": Listing.Type.SERVICE,
            "price_amount": "",
            "currency_code": "gbp",
            "events": [],
            "categories": [cat.pk],
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "12",
        },
    )
    assert resp.status_code == 302
    listing = Listing.objects.get(title_en="Eid Catering")
    assert listing.provider == provider
    assert listing.slug == "eid-catering"
    assert listing.currency_code == "GBP"
    assert listing.state == Listing.State.DRAFT
    assert cat in listing.categories.all()


# ---------------------------------------------------------------------------
# Update: ownership guard
# ---------------------------------------------------------------------------
def test_update_404_for_non_owner(client):
    mine = ProviderProfileFactory()
    theirs_listing = ListingFactory(provider=ProviderProfileFactory())
    client.force_login(mine.user)
    resp = client.get(f"/dashboard/listings/{theirs_listing.slug}/edit/")
    assert resp.status_code == 404


def test_update_renders_for_owner(client):
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider, title_en="My Listing")
    client.force_login(provider.user)
    resp = client.get(f"/dashboard/listings/{listing.slug}/edit/")
    assert resp.status_code == 200
    assert b"My Listing" in resp.content


# ---------------------------------------------------------------------------
# State transition view
# ---------------------------------------------------------------------------
def test_transition_publish_succeeds_when_preconditions_met(client):
    provider = _approved_provider()
    listing = ListingFactory(provider=provider)
    listing.categories.add(Category.objects.create(name_en="X"))
    ListingImageFactory(listing=listing)

    client.force_login(provider.user)
    resp = client.post(
        f"/dashboard/listings/{listing.slug}/transition/",
        {"to": Listing.State.PUBLISHED},
    )
    assert resp.status_code == 302
    listing.refresh_from_db()
    assert listing.state == Listing.State.PUBLISHED


def test_transition_publish_fails_without_image(client, django_capture_on_commit_callbacks=None):
    provider = _approved_provider()
    listing = ListingFactory(provider=provider)
    listing.categories.add(Category.objects.create(name_en="X"))
    # No image.

    client.force_login(provider.user)
    client.post(
        f"/dashboard/listings/{listing.slug}/transition/",
        {"to": Listing.State.PUBLISHED},
    )
    listing.refresh_from_db()
    assert listing.state == Listing.State.DRAFT  # unchanged


def test_transition_rejects_non_owner(client):
    provider = _approved_provider()
    listing = ListingFactory(provider=provider)

    other = ProviderProfileFactory()
    client.force_login(other.user)
    resp = client.post(
        f"/dashboard/listings/{listing.slug}/transition/",
        {"to": Listing.State.ARCHIVED},
    )
    assert resp.status_code == 404
    listing.refresh_from_db()
    assert listing.state == Listing.State.DRAFT


def test_transition_rejects_unknown_target(client):
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider)
    client.force_login(provider.user)
    resp = client.post(
        f"/dashboard/listings/{listing.slug}/transition/",
        {"to": "nonsense"},
    )
    assert resp.status_code == 302  # redirects with error message
    listing.refresh_from_db()
    assert listing.state == Listing.State.DRAFT


def test_transition_requires_post(client):
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider)
    client.force_login(provider.user)
    resp = client.get(
        f"/dashboard/listings/{listing.slug}/transition/"
    )
    assert resp.status_code == 405
