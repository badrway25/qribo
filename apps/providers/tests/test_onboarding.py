"""Tests for the M8 multi-step provider onboarding wizard."""
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.factories import UserFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


ENTRY_URL = "/dashboard/onboarding/"
STEP1_URL = "/dashboard/onboarding/business/"
STEP2_URL = "/dashboard/onboarding/focus/"
STEP3_URL = "/dashboard/onboarding/contact/"
STEP4_URL = "/dashboard/onboarding/listing/"
STEP5_URL = "/dashboard/onboarding/review/"
DASHBOARD_URL = "/dashboard/"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def wedding_event(db) -> Event:
    return Event.objects.create(slug="wedding-e2e", name_en="Wedding E2E", is_active=True)


@pytest.fixture
def food_category(db) -> Category:
    return Category.objects.create(
        slug="food-e2e", name_en="Food E2E", is_active=True
    )


@pytest.fixture
def jpeg_bytes() -> bytes:
    """A minimal valid JPEG so ``ImageField`` validates the upload."""
    buf = BytesIO()
    Image.new("RGB", (10, 10), color="green").save(buf, "JPEG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Entry-point routing — where `/dashboard/onboarding/` sends the user.
# ---------------------------------------------------------------------------
def test_entry_requires_login(client):
    resp = client.get(ENTRY_URL)
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_entry_without_profile_redirects_to_step1(client):
    client.force_login(UserFactory())
    resp = client.get(ENTRY_URL)
    assert resp.status_code == 302
    assert resp.url == STEP1_URL


def test_entry_with_onboarded_profile_redirects_to_dashboard(client):
    user = UserFactory()
    ProviderProfileFactory(
        user=user,
        onboarding_step=ProviderProfile.ONBOARDING_COMPLETE,
    )
    client.force_login(user)
    resp = client.get(ENTRY_URL)
    assert resp.status_code == 302
    assert resp.url == DASHBOARD_URL


def test_entry_resumes_at_next_unfinished_step(client):
    user = UserFactory()
    # Profile has finished step 2 → entry should send them to step 3.
    ProviderProfileFactory(user=user, onboarding_step=2)
    client.force_login(user)
    resp = client.get(ENTRY_URL)
    assert resp.status_code == 302
    assert resp.url == STEP3_URL


# ---------------------------------------------------------------------------
# Step 1 — business basics.
# ---------------------------------------------------------------------------
def test_step1_renders_for_logged_in_user_without_profile(client):
    client.force_login(UserFactory())
    resp = client.get(STEP1_URL)
    assert resp.status_code == 200
    assert b"Business basics" in resp.content
    assert b"Step 1 of 5" in resp.content


def test_step1_post_creates_profile_pending_and_bumps_step(client):
    user = UserFactory()
    client.force_login(user)
    resp = client.post(
        STEP1_URL,
        {"business_name": "Atelier Nour", "bio": "Bespoke modest couture."},
    )
    assert resp.status_code == 302
    assert resp.url == STEP2_URL
    profile = ProviderProfile.objects.get(user=user)
    assert profile.business_name == "Atelier Nour"
    assert profile.verification_state == ProviderProfile.VerificationState.PENDING
    assert profile.onboarding_step == 1


def test_step1_missing_business_name_shows_errors(client):
    client.force_login(UserFactory())
    resp = client.post(STEP1_URL, {"business_name": "", "bio": "x"})
    assert resp.status_code == 200
    assert ProviderProfile.objects.count() == 0


def test_step1_does_not_expose_verification_state(client):
    """A malicious client cannot self-approve by submitting the state field."""
    user = UserFactory()
    client.force_login(user)
    client.post(
        STEP1_URL,
        {
            "business_name": "Sneaky",
            "bio": "x",
            "verification_state": "approved",
        },
    )
    profile = ProviderProfile.objects.get(user=user)
    assert profile.verification_state == ProviderProfile.VerificationState.PENDING


# ---------------------------------------------------------------------------
# Step 2 — service focus.
# ---------------------------------------------------------------------------
def test_step2_requires_profile(client):
    client.force_login(UserFactory())
    resp = client.get(STEP2_URL)
    assert resp.status_code == 302
    assert resp.url == STEP1_URL


def test_step2_post_saves_m2m_and_bumps_step(client, wedding_event, food_category):
    user = UserFactory()
    profile = ProviderProfileFactory(user=user, onboarding_step=1)
    client.force_login(user)
    resp = client.post(
        STEP2_URL,
        {
            "events_served": [wedding_event.pk],
            "categories_served": [food_category.pk],
        },
    )
    assert resp.status_code == 302
    assert resp.url == STEP3_URL
    profile.refresh_from_db()
    assert profile.onboarding_step == 2
    assert list(profile.events_served.all()) == [wedding_event]
    assert list(profile.categories_served.all()) == [food_category]


def test_step2_requires_at_least_one_focus(client):
    user = UserFactory()
    ProviderProfileFactory(user=user, onboarding_step=1)
    client.force_login(user)
    resp = client.post(STEP2_URL, {})
    assert resp.status_code == 200
    assert b"at least one event or category" in resp.content.lower()


# ---------------------------------------------------------------------------
# Step 3 — contact details.
# ---------------------------------------------------------------------------
def test_step3_post_saves_contact_and_bumps_step(client):
    user = UserFactory()
    profile = ProviderProfileFactory(user=user, onboarding_step=2)
    client.force_login(user)
    resp = client.post(
        STEP3_URL,
        {
            "public_email": "studio@example.demo",
            "public_phone": "+44 20 1111 2222",
            "whatsapp_number": "",
            "instagram_handle": "@my.handle",
        },
    )
    assert resp.status_code == 302
    assert resp.url == STEP4_URL
    profile.refresh_from_db()
    assert profile.public_email == "studio@example.demo"
    # Instagram handle loses leading '@' via clean().
    assert profile.instagram_handle == "my.handle"
    assert profile.onboarding_step == 3


# ---------------------------------------------------------------------------
# Step 4 — first listing.
# ---------------------------------------------------------------------------
def test_step4_post_creates_draft_listing_with_image(
    client, wedding_event, food_category, jpeg_bytes
):
    user = UserFactory()
    profile = ProviderProfileFactory(user=user, onboarding_step=3)
    client.force_login(user)
    image = SimpleUploadedFile("cover.jpg", jpeg_bytes, content_type="image/jpeg")
    resp = client.post(
        STEP4_URL,
        {
            "title_en": "Signature Wedding Catering",
            "description_en": "End-to-end service.",
            "listing_type": "service",
            "price_amount": "200",
            "currency_code": "EUR",
            "events": [wedding_event.pk],
            "categories": [food_category.pk],
            "image": image,
        },
    )
    assert resp.status_code == 302
    assert resp.url == STEP5_URL
    profile.refresh_from_db()
    assert profile.onboarding_step == 4

    listing = Listing.objects.get(provider=profile)
    assert listing.state == Listing.State.DRAFT
    assert listing.title_en == "Signature Wedding Catering"
    assert listing.images.count() == 1


def test_step4_requires_event_or_category(client, jpeg_bytes):
    user = UserFactory()
    ProviderProfileFactory(user=user, onboarding_step=3)
    client.force_login(user)
    resp = client.post(
        STEP4_URL,
        {
            "title_en": "t",
            "description_en": "d",
            "listing_type": "service",
            "currency_code": "EUR",
        },
    )
    assert resp.status_code == 200
    assert Listing.objects.count() == 0


# ---------------------------------------------------------------------------
# Step 5 — review & submit.
# ---------------------------------------------------------------------------
def test_step5_post_marks_onboarding_complete_and_redirects(client):
    user = UserFactory()
    profile = ProviderProfileFactory(user=user, onboarding_step=4)
    client.force_login(user)
    resp = client.post(STEP5_URL)
    assert resp.status_code == 302
    assert resp.url == DASHBOARD_URL
    profile.refresh_from_db()
    assert profile.onboarding_step == ProviderProfile.ONBOARDING_COMPLETE
    assert profile.is_onboarded


# ---------------------------------------------------------------------------
# Dashboard gating — must redirect back to wizard when not onboarded.
# ---------------------------------------------------------------------------
def test_dashboard_redirects_mid_wizard_user(client):
    user = UserFactory()
    ProviderProfileFactory(user=user, onboarding_step=2)
    client.force_login(user)
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 302
    assert resp.url == ENTRY_URL


def test_dashboard_renders_once_onboarded(client):
    user = UserFactory()
    ProviderProfileFactory(
        user=user, onboarding_step=ProviderProfile.ONBOARDING_COMPLETE
    )
    client.force_login(user)
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 200
    assert b"Provider dashboard" in resp.content


# ---------------------------------------------------------------------------
# Provider isolation — user B can't POST to user A's wizard.
# ---------------------------------------------------------------------------
def test_step_posts_only_touch_current_users_profile(client, wedding_event):
    user_a = UserFactory()
    user_b = UserFactory()
    profile_a = ProviderProfileFactory(user=user_a, onboarding_step=1)
    # Log in as B and try to move step 2 forward.
    client.force_login(user_b)
    resp = client.post(STEP2_URL, {"events_served": [wedding_event.pk]})
    # B has no profile yet — they should be sent to step 1, and A's profile
    # must remain untouched.
    assert resp.status_code == 302
    assert resp.url == STEP1_URL
    profile_a.refresh_from_db()
    assert profile_a.onboarding_step == 1
    assert not profile_a.events_served.exists()


# ---------------------------------------------------------------------------
# Completeness + next-action helpers.
# ---------------------------------------------------------------------------
def test_completeness_tracks_six_pillars(wedding_event):
    """M13 flattens the counter so every missing-bullet maps 1:1 to a
    pillar slot. Identity/focus/contact/KBO+VAT/areas/listing — each
    broken into its own row — total eight items."""
    profile = ProviderProfileFactory(
        business_name="Biz",
        bio="A short bio.",
        public_email="a@b.demo",
        public_phone="+1",
        onboarding_step=3,
    )
    score = profile.completeness()
    assert score["total"] == 8
    # Business name + bio + public email + public phone = 4 of 8.
    assert score["pillars"] == 4
    assert score["percent"] == 50

    profile.events_served.add(wedding_event)
    assert profile.completeness()["pillars"] == 5  # focus now satisfied

    profile.company_number = "0811234567"
    profile.vat_number = "BE0811234567"
    profile.save()
    assert profile.completeness()["pillars"] == 6  # verification satisfied


def test_next_action_hints_at_onboarding_for_unfinished_profile():
    profile = ProviderProfileFactory(onboarding_step=2)
    hint = profile.next_action_hint()
    assert hint and hint["kind"] == "onboarding"


def test_next_action_hints_at_pending_when_no_approval():
    profile = ProviderProfileFactory(
        onboarding_step=ProviderProfile.ONBOARDING_COMPLETE,
        verification_state=ProviderProfile.VerificationState.PENDING,
    )
    hint = profile.next_action_hint()
    assert hint and hint["kind"] == "pending"


def test_next_action_hints_at_first_listing_when_approved_and_empty():
    profile = ProviderProfileFactory(
        onboarding_step=ProviderProfile.ONBOARDING_COMPLETE,
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    hint = profile.next_action_hint()
    assert hint and hint["kind"] == "first_listing"
