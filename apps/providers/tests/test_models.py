import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.accounts.factories import UserFactory
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Slug behaviour
# ---------------------------------------------------------------------------
def test_slug_auto_generated_from_business_name():
    profile = ProviderProfileFactory(business_name="Halal Catering Co")
    assert profile.slug == "halal-catering-co"


def test_slug_collisions_are_resolved():
    a = ProviderProfileFactory(business_name="Same Name")
    b = ProviderProfileFactory(business_name="Same Name")
    c = ProviderProfileFactory(business_name="Same Name")
    assert a.slug == "same-name"
    assert b.slug == "same-name-2"
    assert c.slug == "same-name-3"


def test_duplicate_explicit_slug_raises():
    ProviderProfileFactory(business_name="Biz One", slug="unique-slug")
    with pytest.raises(IntegrityError):
        ProviderProfileFactory(business_name="Biz Two", slug="unique-slug")


# ---------------------------------------------------------------------------
# OneToOne to User
# ---------------------------------------------------------------------------
def test_user_can_have_only_one_provider_profile():
    """OneToOne enforces a single provider profile per user at the DB level."""
    user = UserFactory()
    ProviderProfileFactory(user=user)
    with pytest.raises(IntegrityError):
        # Bypass the factory's django_get_or_create safety to exercise the
        # underlying UNIQUE constraint on the user FK.
        ProviderProfile.objects.create(
            user=user,
            business_name="Second Business",
            public_email="x@example.com",
            public_phone="+10000000000",
        )


def test_user_without_provider_profile_reverse_access_is_silent():
    """Reverse O2O raises DoesNotExist which Django templates treat as falsy,
    so `if user.provider_profile` works in templates."""
    user = UserFactory()
    with pytest.raises(ProviderProfile.DoesNotExist):
        _ = user.provider_profile


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def test_instagram_handle_strips_leading_at_on_clean():
    profile = ProviderProfileFactory.build(
        user=UserFactory(), instagram_handle="  @halal_bakery  "
    )
    profile.clean()
    assert profile.instagram_handle == "halal_bakery"


def test_str_returns_business_name():
    profile = ProviderProfileFactory(business_name="Suhoor Snacks")
    assert str(profile) == "Suhoor Snacks"


def test_default_state_is_pending():
    profile = ProviderProfileFactory()
    assert profile.verification_state == ProviderProfile.VerificationState.PENDING
    assert profile.is_approved is False
    assert profile.is_publicly_visible is False


# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------
def test_pending_to_approved_is_allowed():
    profile = ProviderProfileFactory()
    profile.transition_to(ProviderProfile.VerificationState.APPROVED)
    profile.refresh_from_db()
    assert profile.is_approved


def test_pending_to_suspended_is_allowed():
    profile = ProviderProfileFactory()
    profile.transition_to(ProviderProfile.VerificationState.SUSPENDED)
    assert profile.verification_state == ProviderProfile.VerificationState.SUSPENDED


def test_approved_to_suspended_is_allowed():
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    profile.transition_to(ProviderProfile.VerificationState.SUSPENDED)
    assert profile.verification_state == ProviderProfile.VerificationState.SUSPENDED


def test_suspended_to_approved_is_allowed():
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.SUSPENDED
    )
    profile.transition_to(ProviderProfile.VerificationState.APPROVED)
    assert profile.is_approved


def test_approved_to_pending_is_blocked():
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    with pytest.raises(ValidationError):
        profile.transition_to(ProviderProfile.VerificationState.PENDING)


def test_suspended_to_pending_is_blocked():
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.SUSPENDED
    )
    with pytest.raises(ValidationError):
        profile.transition_to(ProviderProfile.VerificationState.PENDING)


def test_noop_transition_is_silent():
    profile = ProviderProfileFactory()
    # pending -> pending should not raise, should not mutate.
    profile.transition_to(ProviderProfile.VerificationState.PENDING)
    assert profile.verification_state == ProviderProfile.VerificationState.PENDING
