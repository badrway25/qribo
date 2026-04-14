import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import translation

from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Slug behaviour
# ---------------------------------------------------------------------------
def test_slug_auto_generated_from_title_en():
    listing = ListingFactory(title_en="Nikah Catering Package")
    assert listing.slug == "nikah-catering-package"


def test_slug_collisions_are_resolved():
    a = ListingFactory(title_en="Henna Artist")
    b = ListingFactory(title_en="Henna Artist")
    c = ListingFactory(title_en="Henna Artist")
    assert a.slug == "henna-artist"
    assert b.slug == "henna-artist-2"
    assert c.slug == "henna-artist-3"


def test_explicit_duplicate_slug_raises():
    ListingFactory(title_en="A", slug="fixed-slug")
    with pytest.raises(IntegrityError):
        Listing.objects.create(
            provider=ProviderProfileFactory(),
            title_en="B",
            slug="fixed-slug",
        )


# ---------------------------------------------------------------------------
# Persistence normalisations
# ---------------------------------------------------------------------------
def test_currency_code_uppercased_on_save():
    """Validates the model's normalisation rather than the default. We pass
    a non-EUR code to prove the upper-casing applies to *any* code."""
    listing = ListingFactory(currency_code="usd")
    assert listing.currency_code == "USD"


def test_currency_code_default_is_eur():
    """Default for a freshly-built listing is now EUR after M8.5."""
    from apps.listings.models import Listing
    assert Listing._meta.get_field("currency_code").default == "EUR"


def test_str_returns_title_en():
    assert str(ListingFactory(title_en="Walima Sweets")) == "Walima Sweets"


# ---------------------------------------------------------------------------
# i18n
# ---------------------------------------------------------------------------
def test_title_falls_back_to_english_when_translation_missing():
    listing = ListingFactory(title_en="Wedding Catering", title_ar="")
    with translation.override("ar"):
        assert listing.title == "Wedding Catering"


def test_title_prefers_active_language_when_present():
    listing = ListingFactory(
        title_en="Wedding Catering",
        title_ar="تموين زواج",
        title_fr="Traiteur Mariage",
    )
    with translation.override("ar"):
        assert listing.title == "تموين زواج"
    with translation.override("fr"):
        assert listing.title == "Traiteur Mariage"
    with translation.override("en"):
        assert listing.title == "Wedding Catering"


# ---------------------------------------------------------------------------
# Default state + visibility
# ---------------------------------------------------------------------------
def test_default_state_is_draft():
    listing = ListingFactory()
    assert listing.state == Listing.State.DRAFT
    assert listing.is_published is False
    assert listing.is_publicly_visible is False


def test_published_listing_with_approved_provider_is_visible():
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider, state=Listing.State.PUBLISHED)
    assert listing.is_publicly_visible is True


def test_published_listing_with_pending_provider_is_invisible():
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    listing = ListingFactory(provider=provider, state=Listing.State.PUBLISHED)
    assert listing.is_publicly_visible is False


def test_draft_listing_with_approved_provider_is_invisible():
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider, state=Listing.State.DRAFT)
    assert listing.is_publicly_visible is False


# ---------------------------------------------------------------------------
# can_publish() preconditions
# ---------------------------------------------------------------------------
def _approved_listing_with_cat_and_image():
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider)
    category = Category.objects.create(name_en="Test Category")
    listing.categories.add(category)
    ListingImageFactory(listing=listing)
    return listing


def test_can_publish_requires_approved_provider():
    listing = ListingFactory()  # pending provider
    Category.objects.create(name_en="Cat")
    listing.categories.add(Category.objects.first())
    ListingImageFactory(listing=listing)
    ok, reasons = listing.can_publish()
    assert ok is False
    assert any("approved" in str(r).lower() for r in reasons)


def test_can_publish_requires_at_least_one_category():
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider)
    ListingImageFactory(listing=listing)  # has image, but no category
    ok, reasons = listing.can_publish()
    assert ok is False
    assert any("category" in str(r).lower() for r in reasons)


def test_can_publish_requires_at_least_one_image():
    provider = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    listing = ListingFactory(provider=provider)
    category = Category.objects.create(name_en="Cat")
    listing.categories.add(category)
    ok, reasons = listing.can_publish()
    assert ok is False
    assert any("image" in str(r).lower() for r in reasons)


def test_can_publish_all_preconditions_met():
    listing = _approved_listing_with_cat_and_image()
    ok, reasons = listing.can_publish()
    assert ok is True
    assert reasons == []


# ---------------------------------------------------------------------------
# Lifecycle transitions
# ---------------------------------------------------------------------------
def test_draft_to_published_succeeds_when_preconditions_met():
    listing = _approved_listing_with_cat_and_image()
    listing.transition_to(Listing.State.PUBLISHED)
    listing.refresh_from_db()
    assert listing.state == Listing.State.PUBLISHED


def test_draft_to_published_blocked_when_preconditions_missing():
    listing = ListingFactory()  # pending provider, no category, no image
    with pytest.raises(ValidationError):
        listing.transition_to(Listing.State.PUBLISHED)


def test_draft_to_archived_is_allowed():
    listing = ListingFactory()
    listing.transition_to(Listing.State.ARCHIVED)
    assert listing.state == Listing.State.ARCHIVED


def test_published_to_archived_is_allowed():
    listing = _approved_listing_with_cat_and_image()
    listing.transition_to(Listing.State.PUBLISHED)
    listing.transition_to(Listing.State.ARCHIVED)
    assert listing.state == Listing.State.ARCHIVED


def test_published_to_draft_is_allowed():
    listing = _approved_listing_with_cat_and_image()
    listing.transition_to(Listing.State.PUBLISHED)
    listing.transition_to(Listing.State.DRAFT)
    assert listing.state == Listing.State.DRAFT


def test_archived_to_published_requires_preconditions():
    listing = ListingFactory()
    listing.transition_to(Listing.State.ARCHIVED)
    # Archived but no approved provider, no image, no category.
    with pytest.raises(ValidationError):
        listing.transition_to(Listing.State.PUBLISHED)


def test_noop_transition_is_silent():
    listing = ListingFactory()
    listing.transition_to(Listing.State.DRAFT)  # already draft
    assert listing.state == Listing.State.DRAFT


# ---------------------------------------------------------------------------
# Pricing helper
# ---------------------------------------------------------------------------
def test_has_price_false_when_amount_none():
    listing = ListingFactory(price_amount=None)
    assert listing.has_price is False


def test_has_price_true_when_amount_positive():
    listing = ListingFactory(price_amount=250)
    assert listing.has_price is True


# ---------------------------------------------------------------------------
# Taxonomy M2Ms
# ---------------------------------------------------------------------------
def test_event_and_category_m2m_attach_and_reverse_access():
    listing = ListingFactory()
    event = Event.objects.create(name_en="Wedding")
    cat = Category.objects.create(name_en="Catering")
    listing.events.add(event)
    listing.categories.add(cat)
    assert listing in event.listings.all()
    assert listing in cat.listings.all()
