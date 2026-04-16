"""M4.1 polish tests:
- missing-image fallback (model + tile rendering)
- no-op transition messaging
- non-approved provider CTA
- display_price formatting
"""
from decimal import Decimal

import pytest

from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Missing-image fallback
# ---------------------------------------------------------------------------
def test_file_exists_true_for_normal_image():
    img = ListingImageFactory()
    assert img.file_exists() is True


def test_file_exists_false_when_underlying_file_removed(tmp_path):
    img = ListingImageFactory()
    img.image.storage.delete(img.image.name)
    assert img.file_exists() is False


def test_existing_images_skips_missing_files():
    listing = ListingFactory()
    good = ListingImageFactory(listing=listing, order=0)
    bad = ListingImageFactory(listing=listing, order=1)
    bad.image.storage.delete(bad.image.name)
    surviving = listing.existing_images()
    assert good in surviving
    assert bad not in surviving


def test_cover_image_returns_first_existing_image():
    """`cover_image` must skip rows whose file vanished and return the
    first one that's actually readable from storage."""
    listing = ListingFactory()
    # Create the "good" image first so its real file lands on disk.
    good = ListingImageFactory(listing=listing, order=1)
    # Add a "bad" row whose `image.name` points at a file that doesn't exist
    # on disk — simulating a stale DB row after a MEDIA_ROOT swap.
    bad = ListingImageFactory(listing=listing, order=0)
    bad.image.name = f"listings/{listing.slug}/does-not-exist.jpg"
    bad.save(update_fields=["image"])

    assert bad.file_exists() is False
    assert good.file_exists() is True
    assert listing.cover_image == good


def test_cover_image_url_none_when_no_image_files_exist():
    listing = ListingFactory()
    bad = ListingImageFactory(listing=listing)
    bad.image.storage.delete(bad.image.name)
    assert listing.cover_image is None
    assert listing.cover_image_url is None


def _publish(listing: Listing):
    if not listing.provider.is_approved:
        listing.provider.verification_state = ProviderProfile.VerificationState.APPROVED
        listing.provider.save()
    if not listing.categories.exists():
        listing.categories.add(Category.objects.create(name_en=f"Cat {listing.pk}"))
    if not listing.images.exists():
        ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)
    return listing


def test_event_grid_falls_back_to_placeholder_when_image_missing(client):
    """A listing whose only image file is missing should still render its
    tile, with the placeholder SVG instead of a broken <img> + raw alt."""
    event = Event.objects.create(name_en="Wedding QA")
    listing = _publish(ListingFactory(title_en="QA Tile Fallback"))
    listing.events.add(event)
    # Wipe the image file from storage but leave the DB row intact.
    img = listing.images.first()
    bad_name = img.image.name
    img.image.storage.delete(bad_name)

    resp = client.get(event.get_absolute_url())
    assert resp.status_code == 200
    assert b"QA Tile Fallback" in resp.content
    # Curated neutral hero is used as the cover image src...
    assert b"img/curated/hero/moroccan-tea.jpg" in resp.content
    # ...and the broken file's URL is NOT in the rendered page.
    assert bad_name.encode() not in resp.content


# ---------------------------------------------------------------------------
# Lifecycle: no-op transition
# ---------------------------------------------------------------------------
def test_transition_to_returns_true_on_state_change():
    listing = ListingFactory()
    assert listing.transition_to(Listing.State.ARCHIVED) is True
    assert listing.state == Listing.State.ARCHIVED


def test_transition_to_returns_false_on_noop():
    listing = ListingFactory()
    assert listing.transition_to(Listing.State.DRAFT) is False
    assert listing.state == Listing.State.DRAFT


def test_transition_view_shows_info_not_success_on_noop(client):
    """The view should surface an informational flash (not green success)
    when the listing is already in the target state."""
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider, state=Listing.State.DRAFT)
    client.force_login(provider.user)

    resp = client.post(
        f"/dashboard/listings/{listing.slug}/transition/",
        {"to": Listing.State.DRAFT},
        follow=True,
    )
    assert resp.status_code == 200
    msgs = list(resp.context["messages"])
    assert len(msgs) == 1
    msg = msgs[0]
    assert "already" in str(msg).lower()
    # Django messaging tags use "info" / "success" / "error" / "warning".
    assert "info" in msg.tags
    assert "success" not in msg.tags


def test_transition_view_shows_success_on_actual_change(client):
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider, state=Listing.State.DRAFT)
    client.force_login(provider.user)
    resp = client.post(
        f"/dashboard/listings/{listing.slug}/transition/",
        {"to": Listing.State.ARCHIVED},
        follow=True,
    )
    msgs = list(resp.context["messages"])
    assert len(msgs) == 1
    assert "success" in msgs[0].tags


# ---------------------------------------------------------------------------
# Dashboard CTA gating for non-approved providers
# ---------------------------------------------------------------------------
def test_dashboard_cta_active_for_approved_provider(client):
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    client.force_login(provider.user)
    resp = client.get("/dashboard/listings/")
    assert resp.status_code == 200
    # Active CTA is a real <a class="btn btn-primary"> linking to /new/.
    assert b'href="/dashboard/listings/new/"' in resp.content
    # The disabled-state copy must NOT be on the page.
    assert b"awaiting approval" not in resp.content.lower()


def test_dashboard_cta_disabled_for_pending_provider(client):
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    client.force_login(provider.user)
    resp = client.get("/dashboard/listings/")
    assert resp.status_code == 200
    # Disabled-styled span replaces the active anchor.
    assert b'href="/dashboard/listings/new/"' not in resp.content
    assert b"awaiting approval" in resp.content.lower()
    # Banner explains the gate.
    assert b"awaiting approval" in resp.content.lower()


def test_dashboard_cta_disabled_for_suspended_provider(client):
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.SUSPENDED
    )
    client.force_login(provider.user)
    resp = client.get("/dashboard/listings/")
    assert resp.status_code == 200
    assert b'href="/dashboard/listings/new/"' not in resp.content
    assert b"suspended" in resp.content.lower()


def test_dashboard_empty_state_cta_hidden_for_pending_provider(client):
    """Non-approved providers with zero listings should not see the
    'Create a listing' empty-state primary CTA either."""
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    client.force_login(provider.user)
    resp = client.get("/dashboard/listings/")
    assert resp.status_code == 200
    assert b"No listings yet" in resp.content
    assert b"Create a listing" not in resp.content


# ---------------------------------------------------------------------------
# Price formatting
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "amount, currency, expected",
    [
        (Decimal("500"),    "GBP", "£500"),
        (Decimal("500.00"), "GBP", "£500"),
        (Decimal("199.50"), "GBP", "£199.5"),
        (Decimal("1200"),   "USD", "$1200"),
        (Decimal("450"),    "EUR", "€450"),
        (Decimal("799"),    "XYZ", "XYZ 799"),  # unknown code falls back
        (Decimal("0"),      "GBP", ""),         # zero/None reads as no price
    ],
)
def test_display_price_formatting(amount, currency, expected):
    listing = ListingFactory.build(price_amount=amount, currency_code=currency)
    assert listing.display_price == expected


def test_display_price_blank_when_no_amount():
    listing = ListingFactory.build(price_amount=None, currency_code="GBP")
    assert listing.display_price == ""
