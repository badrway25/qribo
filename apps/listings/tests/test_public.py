"""Public detail + grid integration on taxonomy/provider pages."""
import pytest

from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


def _publish(listing: Listing):
    """Fast-path helper: force a listing into PUBLISHED + approved state."""
    if not listing.provider.is_approved:
        listing.provider.verification_state = ProviderProfile.VerificationState.APPROVED
        listing.provider.save()
    if not listing.categories.exists():
        listing.categories.add(Category.objects.create(name_en=f"Cat {listing.pk}"))
    if not listing.images.exists():
        ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)
    listing.refresh_from_db()
    return listing


# ---------------------------------------------------------------------------
# Public detail visibility
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "listing_state, provider_state, expected_status",
    [
        (Listing.State.PUBLISHED, ProviderProfile.VerificationState.APPROVED, 200),
        (Listing.State.PUBLISHED, ProviderProfile.VerificationState.PENDING, 404),
        (Listing.State.PUBLISHED, ProviderProfile.VerificationState.SUSPENDED, 404),
        (Listing.State.DRAFT,     ProviderProfile.VerificationState.APPROVED, 404),
        (Listing.State.ARCHIVED,  ProviderProfile.VerificationState.APPROVED, 404),
    ],
)
def test_public_detail_visibility_matrix(client, listing_state, provider_state, expected_status):
    provider = ProviderProfileFactory(verification_state=provider_state)
    listing = ListingFactory(provider=provider, state=listing_state)
    resp = client.get(listing.get_absolute_url())
    assert resp.status_code == expected_status


def test_public_detail_renders_core_fields(client):
    # Factory default is EUR (M8.5 standardisation); render with the € symbol.
    listing = _publish(ListingFactory(title_en="Premium Nikah Catering", price_amount=500))
    resp = client.get(listing.get_absolute_url())
    assert resp.status_code == 200
    assert b"Premium Nikah Catering" in resp.content
    assert listing.provider.business_name.encode() in resp.content
    # display_price renders EUR as a € symbol with the trailing .00 trimmed.
    assert "€500".encode() in resp.content


def test_public_detail_404_for_unknown_slug(client):
    resp = client.get("/listings/does-not-exist/")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Grid integration: event detail
# ---------------------------------------------------------------------------
def test_event_detail_shows_published_listing(client):
    event = Event.objects.create(name_en="Wedding")
    listing = _publish(ListingFactory(title_en="Wedding Photographer"))
    listing.events.add(event)

    resp = client.get(event.get_absolute_url())
    assert resp.status_code == 200
    assert b"Wedding Photographer" in resp.content


def test_event_detail_hides_draft_listing(client):
    event = Event.objects.create(name_en="Wedding")
    listing = ListingFactory(title_en="Draft Photographer")
    listing.events.add(event)

    resp = client.get(event.get_absolute_url())
    assert b"Draft Photographer" not in resp.content


def test_event_detail_hides_listing_of_pending_provider(client):
    event = Event.objects.create(name_en="Wedding")
    pending = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    # Force PUBLISHED state at the DB level to simulate an edge case
    # (real transition_to would refuse because provider isn't approved).
    listing = ListingFactory(
        provider=pending, title_en="Hidden Photographer", state=Listing.State.PUBLISHED
    )
    listing.events.add(event)

    resp = client.get(event.get_absolute_url())
    assert b"Hidden Photographer" not in resp.content


# ---------------------------------------------------------------------------
# Grid integration: category detail
# ---------------------------------------------------------------------------
def test_category_detail_shows_published_listing(client):
    category = Category.objects.create(name_en="Catering")
    listing = _publish(ListingFactory(title_en="Iftar Boxes"))
    listing.categories.add(category)

    resp = client.get(category.get_absolute_url())
    assert resp.status_code == 200
    assert b"Iftar Boxes" in resp.content


def test_category_detail_hides_archived_listing(client):
    category = Category.objects.create(name_en="Catering")
    listing = ListingFactory(
        title_en="Archived Catering", state=Listing.State.ARCHIVED
    )
    listing.categories.add(category)

    resp = client.get(category.get_absolute_url())
    assert b"Archived Catering" not in resp.content


# ---------------------------------------------------------------------------
# Grid integration: public provider page
# ---------------------------------------------------------------------------
def test_provider_public_page_shows_own_published_listings(client):
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = _publish(ListingFactory(provider=provider, title_en="Featured Listing"))
    assert listing.state == Listing.State.PUBLISHED

    resp = client.get(provider.get_absolute_url())
    assert resp.status_code == 200
    assert b"Featured Listing" in resp.content


def test_provider_public_page_hides_draft_listings(client):
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    ListingFactory(
        provider=provider, title_en="Work In Progress", state=Listing.State.DRAFT
    )
    resp = client.get(provider.get_absolute_url())
    assert resp.status_code == 200
    assert b"Work In Progress" not in resp.content
