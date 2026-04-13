import pytest
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


ONBOARDING_URL = "/dashboard/onboarding/"
DASHBOARD_URL = "/dashboard/"


@pytest.fixture
def payload():
    return {
        "business_name": "Nikah Catering Co",
        "bio": "We cater Islamic events end to end.",
        "public_email": "hello@nikah-catering.example",
        "public_phone": "+447000000000",
        "whatsapp_number": "",
        "instagram_handle": "",
    }


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------
def test_onboarding_requires_login(client):
    resp = client.get(ONBOARDING_URL)
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_onboarding_get_renders_for_logged_in_user(client):
    client.force_login(UserFactory())
    resp = client.get(ONBOARDING_URL)
    assert resp.status_code == 200
    assert b"Become a provider" in resp.content


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------
def test_onboarding_creates_pending_provider_profile(client, payload):
    user = UserFactory()
    client.force_login(user)
    resp = client.post(ONBOARDING_URL, payload)
    assert resp.status_code == 302
    assert resp.url == reverse("providers:dashboard")

    profile = ProviderProfile.objects.get(user=user)
    assert profile.business_name == "Nikah Catering Co"
    assert profile.slug == "nikah-catering-co"
    assert profile.verification_state == ProviderProfile.VerificationState.PENDING


def test_onboarding_ignores_submitted_verification_state(client, payload):
    """Even if a malicious client tries to submit an approved state, the form
    doesn't expose that field — the new profile is always PENDING."""
    user = UserFactory()
    client.force_login(user)
    resp = client.post(
        ONBOARDING_URL,
        {**payload, "verification_state": "approved"},
    )
    assert resp.status_code == 302
    profile = ProviderProfile.objects.get(user=user)
    assert profile.verification_state == ProviderProfile.VerificationState.PENDING


# ---------------------------------------------------------------------------
# Duplicate onboarding
# ---------------------------------------------------------------------------
def test_onboarding_redirects_when_profile_exists(client):
    user = UserFactory()
    ProviderProfileFactory(user=user)
    client.force_login(user)

    resp = client.get(ONBOARDING_URL)
    assert resp.status_code == 302
    assert resp.url == reverse("providers:dashboard")


def test_onboarding_post_blocked_when_profile_exists(client, payload):
    user = UserFactory()
    ProviderProfileFactory(user=user, business_name="Already Onboarded")
    client.force_login(user)

    resp = client.post(ONBOARDING_URL, payload)
    # Dispatch redirects before the form is processed.
    assert resp.status_code == 302
    assert ProviderProfile.objects.filter(user=user).count() == 1
    assert ProviderProfile.objects.get(user=user).business_name == "Already Onboarded"


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def test_onboarding_missing_required_field_shows_errors(client, payload):
    client.force_login(UserFactory())
    resp = client.post(ONBOARDING_URL, {**payload, "business_name": ""})
    assert resp.status_code == 200
    assert ProviderProfile.objects.count() == 0
