import pytest
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


DASHBOARD_URL = "/dashboard/"


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
def test_dashboard_requires_login(client):
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_dashboard_redirects_users_without_profile_to_onboarding(client):
    client.force_login(UserFactory())
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 302
    assert resp.url == reverse("providers:onboarding")


def test_dashboard_renders_for_provider(client):
    user = UserFactory()
    ProviderProfileFactory(user=user, business_name="Walima Sweets")
    client.force_login(user)
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 200
    assert b"Walima Sweets" in resp.content
    assert b"Provider dashboard" in resp.content


def test_dashboard_shows_pending_state_notice(client):
    user = UserFactory()
    ProviderProfileFactory(
        user=user, verification_state=ProviderProfile.VerificationState.PENDING
    )
    client.force_login(user)
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 200
    assert b"under review" in resp.content.lower() or b"Pending" in resp.content


def test_dashboard_shows_public_page_link_when_approved(client):
    user = UserFactory()
    profile = ProviderProfileFactory(
        user=user, verification_state=ProviderProfile.VerificationState.APPROVED
    )
    client.force_login(user)
    resp = client.get(DASHBOARD_URL)
    assert resp.status_code == 200
    assert profile.get_absolute_url().encode() in resp.content


# ---------------------------------------------------------------------------
# Public provider page
# ---------------------------------------------------------------------------
def test_public_page_renders_for_approved_provider(client):
    profile = ProviderProfileFactory(
        business_name="Approved Biz",
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    resp = client.get(profile.get_absolute_url())
    assert resp.status_code == 200
    assert b"Approved Biz" in resp.content
    assert profile.public_email.encode() in resp.content


def test_public_page_404_for_pending_provider(client):
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    resp = client.get(profile.get_absolute_url())
    assert resp.status_code == 404


def test_public_page_404_for_suspended_provider(client):
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.SUSPENDED
    )
    resp = client.get(profile.get_absolute_url())
    assert resp.status_code == 404


def test_public_page_404_for_unknown_slug(client):
    resp = client.get("/providers/does-not-exist/")
    assert resp.status_code == 404


def test_public_page_does_not_require_login(client):
    profile = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    # No client.force_login; should still return 200.
    resp = client.get(profile.get_absolute_url())
    assert resp.status_code == 200
