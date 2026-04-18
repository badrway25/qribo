"""M9 — staff approvals queue tests."""
from __future__ import annotations

import pytest
from django.core import mail
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


QUEUE_URL = "/admin/approvals/"


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------
def test_queue_redirects_anon_to_admin_login(client):
    resp = client.get(QUEUE_URL)
    assert resp.status_code == 302
    assert "/admin/login/" in resp.url


def test_queue_blocks_non_staff(client):
    user = UserFactory()
    client.force_login(user)
    resp = client.get(QUEUE_URL)
    assert resp.status_code == 302
    assert "/admin/login/" in resp.url


def test_queue_renders_for_staff(client):
    staff = UserFactory(is_staff=True)
    client.force_login(staff)
    resp = client.get(QUEUE_URL)
    assert resp.status_code == 200
    assert b"Provider approvals" in resp.content


# ---------------------------------------------------------------------------
# Listing + filtering
# ---------------------------------------------------------------------------
def test_queue_lists_pending_providers(client):
    staff = UserFactory(is_staff=True)
    pending = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING,
        business_name="Pending Biz",
    )
    ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
        business_name="Approved Biz",
    )
    client.force_login(staff)
    resp = client.get(QUEUE_URL)
    assert resp.status_code == 200
    assert b"Pending Biz" in resp.content
    assert b"Approved Biz" in resp.content


def test_queue_filters_by_state(client):
    staff = UserFactory(is_staff=True)
    ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING,
        business_name="OnlyPending",
    )
    ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
        business_name="OnlyApproved",
    )
    client.force_login(staff)
    resp = client.get(QUEUE_URL + "?state=pending")
    assert b"OnlyPending" in resp.content
    assert b"OnlyApproved" not in resp.content


def test_queue_filters_by_country(client):
    staff = UserFactory(is_staff=True)
    ProviderProfileFactory(business_name="BelgianBiz", country="be")
    ProviderProfileFactory(business_name="ItalianBiz", country="it")
    client.force_login(staff)
    resp = client.get(QUEUE_URL + "?country=it")
    assert b"ItalianBiz" in resp.content
    assert b"BelgianBiz" not in resp.content


# ---------------------------------------------------------------------------
# Detail view
# ---------------------------------------------------------------------------
def test_detail_renders_for_staff(client):
    staff = UserFactory(is_staff=True)
    p = ProviderProfileFactory(business_name="Detail Biz")
    client.force_login(staff)
    resp = client.get(reverse("approvals:detail", kwargs={"slug": p.slug}))
    assert resp.status_code == 200
    assert b"Detail Biz" in resp.content


def test_detail_blocks_non_staff(client):
    user = UserFactory()
    p = ProviderProfileFactory()
    client.force_login(user)
    resp = client.get(reverse("approvals:detail", kwargs={"slug": p.slug}))
    assert resp.status_code == 302


# ---------------------------------------------------------------------------
# Transition + email notifications
# ---------------------------------------------------------------------------
def test_approve_transitions_state_and_emails_provider(client):
    mail.outbox.clear()
    staff = UserFactory(is_staff=True)
    p = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING,
        user=UserFactory(email="biz@example.com"),
        business_name="Approve Me",
    )
    client.force_login(staff)
    resp = client.post(
        reverse("approvals:transition", kwargs={"slug": p.slug}),
        {"to": "approved"},
    )
    assert resp.status_code == 302
    p.refresh_from_db()
    assert p.verification_state == ProviderProfile.VerificationState.APPROVED
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.to == ["biz@example.com"]
    subject_lower = msg.subject.lower()
    assert ("approved" in subject_lower) or ("approuv" in subject_lower)
    assert "qribo" in subject_lower


def test_suspend_transitions_state_and_emails_provider(client):
    mail.outbox.clear()
    staff = UserFactory(is_staff=True)
    p = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
        user=UserFactory(email="biz2@example.com"),
    )
    client.force_login(staff)
    client.post(
        reverse("approvals:transition", kwargs={"slug": p.slug}),
        {"to": "suspended"},
    )
    p.refresh_from_db()
    assert p.verification_state == ProviderProfile.VerificationState.SUSPENDED
    # M12.5 intentionally softened the suspension email subject from the
    # legal "suspended" to the more human "paused". Either wording is
    # acceptable — the email fired is what matters.
    assert any(
        ("suspend" in m.subject.lower()) or ("pause" in m.subject.lower())
        for m in mail.outbox
    )


def test_invalid_transition_target_does_not_change_state(client):
    staff = UserFactory(is_staff=True)
    p = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.SUSPENDED,
    )
    client.force_login(staff)
    # SUSPENDED -> SUSPENDED is invalid (no-op via state machine and not in
    # ALLOWED_TRANSITIONS); confirm nothing breaks.
    resp = client.post(
        reverse("approvals:transition", kwargs={"slug": p.slug}),
        {"to": "pending"},
    )
    assert resp.status_code == 302
    p.refresh_from_db()
    # SUSPENDED -> PENDING isn't allowed in the existing state machine.
    assert p.verification_state == ProviderProfile.VerificationState.SUSPENDED


def test_unknown_target_state_redirects_with_error(client):
    staff = UserFactory(is_staff=True)
    p = ProviderProfileFactory()
    client.force_login(staff)
    resp = client.post(
        reverse("approvals:transition", kwargs={"slug": p.slug}),
        {"to": "garbage"},
    )
    assert resp.status_code == 302


def test_transition_requires_post(client):
    staff = UserFactory(is_staff=True)
    p = ProviderProfileFactory()
    client.force_login(staff)
    resp = client.get(reverse("approvals:transition", kwargs={"slug": p.slug}))
    assert resp.status_code == 405
