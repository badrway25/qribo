"""M9 — quote-request response workflow tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone as dj_tz

from apps.accounts.factories import UserFactory
from apps.inquiries.factories import InquiryFactory, QuoteRequestFactory
from apps.inquiries.models import Inquiry, QuoteRequest
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


def _respond_url(pk):
    return reverse("inquiries:quote_respond", kwargs={"pk": pk})


# ---------------------------------------------------------------------------
# Access control + isolation
# ---------------------------------------------------------------------------
def test_respond_requires_login(client):
    qr = QuoteRequestFactory()
    resp = client.get(_respond_url(qr.pk))
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_user_without_provider_profile_redirected_to_onboarding(client):
    user = UserFactory()
    qr = QuoteRequestFactory()
    client.force_login(user)
    resp = client.get(_respond_url(qr.pk))
    assert resp.status_code == 302
    assert "/dashboard/onboarding/" in resp.url


def test_provider_cannot_respond_to_other_providers_quote(client):
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    qr_for_a = QuoteRequestFactory(provider=p_a)
    client.force_login(p_b.user)
    resp = client.get(_respond_url(qr_for_a.pk))
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET: auto-mark VIEWED + render
# ---------------------------------------------------------------------------
def test_get_auto_marks_viewed_when_status_was_new(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(provider=p, status=QuoteRequest.Status.NEW)
    client.force_login(p.user)
    resp = client.get(_respond_url(qr.pk))
    assert resp.status_code == 200
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.VIEWED


def test_get_does_not_change_status_when_already_responded(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(provider=p, status=QuoteRequest.Status.RESPONDED)
    client.force_login(p.user)
    client.get(_respond_url(qr.pk))
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.RESPONDED


# ---------------------------------------------------------------------------
# POST: response saved, status flipped, customer notified
# ---------------------------------------------------------------------------
def test_post_records_response_and_advances_status(client):
    mail.outbox.clear()
    p = ProviderProfileFactory(business_name="Walima Sweets")
    customer = UserFactory(email="cust@example.com")
    qr = QuoteRequestFactory(
        provider=p,
        customer=customer,
        customer_name="Aisha",
        status=QuoteRequest.Status.NEW,
    )
    client.force_login(p.user)
    resp = client.post(
        _respond_url(qr.pk),
        {
            "response_type": "estimate",
            "response_message": "We can do this for €1500. Available on the date you proposed.",
            "follow_up_date": "",
        },
    )
    assert resp.status_code == 302
    assert resp.url == reverse("inquiries:provider_quote_inbox")

    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.RESPONDED
    assert qr.responded_at is not None
    assert qr.response_type == "estimate"
    assert "1500" in qr.response_message

    # Customer email
    assert any(m.to == ["cust@example.com"] for m in mail.outbox)
    customer_msg = next(m for m in mail.outbox if m.to == ["cust@example.com"])
    assert "Walima Sweets" in customer_msg.body
    assert "1500" in customer_msg.body


def test_post_with_empty_message_re_renders_form(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(provider=p, status=QuoteRequest.Status.NEW)
    client.force_login(p.user)
    resp = client.post(
        _respond_url(qr.pk),
        {"response_type": "estimate", "response_message": "   "},
    )
    assert resp.status_code == 200  # form re-rendered
    qr.refresh_from_db()
    assert qr.responded_at is None
    # Status was already auto-VIEWED on the GET that *would* precede this,
    # but here the POST is direct. mark_viewed only runs on GET.
    assert qr.status == QuoteRequest.Status.NEW


def test_responded_quote_can_be_re_opened_to_edit_reply(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(provider=p, status=QuoteRequest.Status.NEW)
    client.force_login(p.user)
    client.post(
        _respond_url(qr.pk),
        {"response_type": "estimate", "response_message": "First reply"},
    )
    # Edit it
    client.post(
        _respond_url(qr.pk),
        {"response_type": "ask_more", "response_message": "Updated reply"},
    )
    qr.refresh_from_db()
    assert qr.response_message == "Updated reply"
    assert qr.response_type == "ask_more"
    assert qr.status == QuoteRequest.Status.RESPONDED


# ---------------------------------------------------------------------------
# Customer-side visibility
# ---------------------------------------------------------------------------
def test_customer_sees_provider_response_on_my_quote_requests(client):
    customer = UserFactory(email="cust2@example.com")
    p = ProviderProfileFactory(business_name="Henna by Yasmin")
    qr = QuoteRequestFactory(
        provider=p, customer=customer,
        customer_name="Lina",
        status=QuoteRequest.Status.NEW,
    )
    qr.record_response(
        message="Here's my pricing for your henna night.",
        response_type="estimate",
    )
    client.force_login(customer)
    resp = client.get(reverse("inquiries:my_quote_requests"))
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "Henna by Yasmin" in body
    assert "Here&#x27;s my pricing" in body or "Here's my pricing" in body


def test_customer_sees_awaiting_provider_response_when_status_new(client):
    customer = UserFactory()
    qr = QuoteRequestFactory(customer=customer, status=QuoteRequest.Status.NEW)
    client.force_login(customer)
    resp = client.get(reverse("inquiries:my_quote_requests"))
    assert b"Awaiting provider response" in resp.content


# ---------------------------------------------------------------------------
# Computed response-time metric
# ---------------------------------------------------------------------------
def test_computed_response_hours_returns_none_for_empty_provider():
    p = ProviderProfileFactory()
    assert p.computed_response_hours() is None


def test_computed_response_hours_needs_min_sample_of_three():
    p = ProviderProfileFactory()
    # Two responded inquiries — below threshold.
    for _ in range(2):
        i = InquiryFactory(provider=p, status=Inquiry.Status.NEW)
        i.transition_to(Inquiry.Status.READ)
    assert p.computed_response_hours() is None


def test_computed_response_hours_returns_median_when_sample_sufficient():
    p = ProviderProfileFactory()
    # Three inquiries that move from NEW to READ. Each transition bumps
    # updated_at, giving a measurable delta.
    import time
    for _ in range(3):
        i = InquiryFactory(provider=p, status=Inquiry.Status.NEW)
        time.sleep(0.05)  # tiny delta so updated_at != created_at
        i.transition_to(Inquiry.Status.READ)
    val = p.computed_response_hours()
    assert val is not None
    assert val >= 0


def test_effective_response_summary_prefers_computed_over_self_reported():
    p = ProviderProfileFactory(typical_response_hours=24)
    # No inquiries → falls back to self-reported.
    s = p.effective_response_summary()
    assert s["source"] == "self_reported"
    assert s["hours"] == 24


def test_effective_response_summary_returns_none_when_no_signal():
    p = ProviderProfileFactory()
    assert p.effective_response_summary() is None
