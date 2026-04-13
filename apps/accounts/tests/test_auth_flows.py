import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.accounts.factories import UserFactory

User = get_user_model()

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Signup
# ---------------------------------------------------------------------------
def test_signup_creates_user_and_unverified_email(client):
    resp = client.post(
        reverse("account_signup"),
        {
            "email": "new@example.com",
            "password1": "ComplexPwd!42",
            "password2": "ComplexPwd!42",
        },
        follow=True,
    )
    assert resp.status_code == 200
    user = User.objects.get(email="new@example.com")
    assert user.is_active is True
    # Email verification is mandatory -> EmailAddress exists but is unverified.
    email = EmailAddress.objects.get(user=user, email="new@example.com")
    assert email.verified is False


# ---------------------------------------------------------------------------
# Email verification configuration
# ---------------------------------------------------------------------------
def test_email_verification_setting_is_mandatory(settings):
    assert settings.ACCOUNT_EMAIL_VERIFICATION == "mandatory"


def test_unverified_user_cannot_log_in(client):
    user = UserFactory(email="needsverify@example.com")
    # No verified EmailAddress created -> allauth blocks login.
    resp = client.post(
        reverse("account_login"),
        {"login": user.email, "password": "pw-test-1234!"},
        follow=True,
    )
    # allauth redirects to the "verification sent" / "email confirmation" page.
    assert resp.status_code == 200
    assert "_auth_user_id" not in client.session


# ---------------------------------------------------------------------------
# Login (with a verified email)
# ---------------------------------------------------------------------------
def test_verified_user_can_log_in(client):
    user = UserFactory(email="verified@example.com")
    EmailAddress.objects.create(
        user=user, email=user.email, verified=True, primary=True
    )
    resp = client.post(
        reverse("account_login"),
        {"login": user.email, "password": "pw-test-1234!"},
        follow=True,
    )
    assert resp.status_code == 200
    assert client.session.get("_auth_user_id") == str(user.pk)


# ---------------------------------------------------------------------------
# Dashboard access control
# ---------------------------------------------------------------------------
def test_dashboard_requires_login(client):
    resp = client.get(reverse("accounts:dashboard"))
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_dashboard_accessible_when_logged_in(client):
    user = UserFactory()
    client.force_login(user)
    resp = client.get(reverse("accounts:dashboard"))
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Profile edit
# ---------------------------------------------------------------------------
def test_profile_edit_get(client):
    user = UserFactory()
    client.force_login(user)
    resp = client.get(reverse("accounts:profile_edit"))
    assert resp.status_code == 200


def test_profile_edit_post_updates_profile(client):
    user = UserFactory()
    client.force_login(user)
    resp = client.post(
        reverse("accounts:profile_edit"),
        {"display_name": "Khadija", "preferred_language": "ar"},
    )
    assert resp.status_code == 302
    user.profile.refresh_from_db()
    assert user.profile.display_name == "Khadija"
    assert user.profile.preferred_language == "ar"
