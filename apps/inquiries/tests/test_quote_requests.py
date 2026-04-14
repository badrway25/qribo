"""M7.5 — Quote requests."""
from datetime import date
from decimal import Decimal

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.inquiries.factories import QuoteRequestFactory
from apps.inquiries.models import QuoteRequest
from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


def _publish(listing: Listing) -> Listing:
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


def _form_payload(**overrides) -> dict:
    base = {
        "event": "",
        "category": "",
        "event_date": "",
        "flexible_date": "on",
        "guest_count": "",
        "budget_min": "",
        "budget_max": "",
        "currency_code": "EUR",
        "preferred_contact_method": QuoteRequest.ContactMethod.EMAIL,
        "customer_name": "Aisha",
        "customer_email": "aisha@example.com",
        "customer_phone": "",
        "message": "We're planning a Nikah for ~80 guests.",
    }
    base.update(overrides)
    return base


# ===========================================================================
# Model + validation
# ===========================================================================
def test_default_status_is_new():
    assert QuoteRequestFactory().status == QuoteRequest.Status.NEW


def test_str_includes_customer_and_listing():
    qr = QuoteRequestFactory(customer=UserFactory(email="cust@example.com"))
    s = str(qr)
    assert "cust@example.com" in s
    assert qr.listing.title_en in s


def test_currency_code_uppercased_on_save():
    """Validates the model's normalisation rather than the default."""
    qr = QuoteRequestFactory(currency_code="usd")
    assert qr.currency_code == "USD"


def test_quote_request_currency_default_is_eur():
    """M8.5 standardisation: default currency for new quote requests is EUR."""
    from apps.inquiries.models import QuoteRequest
    assert QuoteRequest._meta.get_field("currency_code").default == "EUR"


def test_clean_rejects_max_budget_below_min():
    qr = QuoteRequestFactory.build(budget_min=Decimal("500"), budget_max=Decimal("300"))
    with pytest.raises(ValidationError) as exc:
        qr.clean()
    assert "budget_max" in exc.value.message_dict


def test_clean_accepts_equal_min_max_budget():
    QuoteRequestFactory.build(
        budget_min=Decimal("500"), budget_max=Decimal("500")
    ).clean()  # no raise


def test_budget_summary_formats_range_and_open_ended_cases():
    """Known currencies render with symbols (€, £, $…); unknown fallbacks
    keep the ISO prefix. M7.2 polish fix."""
    qr = QuoteRequestFactory.build(
        budget_min=Decimal("500"), budget_max=Decimal("1000"), currency_code="EUR"
    )
    assert qr.budget_summary == "€500–€1000"
    qr.budget_max = None
    assert qr.budget_summary == "€500+"
    qr.budget_min = None
    qr.budget_max = Decimal("1000")
    assert qr.budget_summary == "≤ €1000"
    qr.budget_min = qr.budget_max = None
    assert qr.budget_summary == ""


# ===========================================================================
# Lifecycle
# ===========================================================================
@pytest.mark.parametrize(
    "src, target, ok",
    [
        ("new", "viewed", True),
        ("new", "responded", True),
        ("new", "closed", True),
        ("viewed", "responded", True),
        ("viewed", "closed", True),
        ("viewed", "new", False),
        ("responded", "closed", True),
        ("responded", "new", False),
        ("responded", "viewed", False),
        ("closed", "new", False),
        ("closed", "viewed", False),
        ("closed", "responded", False),
    ],
)
def test_transition_matrix(src, target, ok):
    qr = QuoteRequestFactory(status=src)
    if ok:
        assert qr.transition_to(target) is True
        assert qr.status == target
    else:
        with pytest.raises(ValidationError):
            qr.transition_to(target)


def test_transition_returns_false_on_noop():
    qr = QuoteRequestFactory(status=QuoteRequest.Status.VIEWED)
    assert qr.transition_to(QuoteRequest.Status.VIEWED) is False
    assert qr.status == QuoteRequest.Status.VIEWED


def test_allowed_targets():
    qr = QuoteRequestFactory(status=QuoteRequest.Status.NEW)
    assert set(qr.allowed_targets) == {"viewed", "responded", "closed"}
    qr.transition_to(QuoteRequest.Status.VIEWED)
    assert set(qr.allowed_targets) == {"responded", "closed"}
    qr.transition_to(QuoteRequest.Status.RESPONDED)
    assert set(qr.allowed_targets) == {"closed"}
    qr.transition_to(QuoteRequest.Status.CLOSED)
    assert qr.allowed_targets == []


# ===========================================================================
# Create flow
# ===========================================================================
def _quote_url(slug):
    return reverse("inquiries:quote_create", kwargs={"slug": slug})


def test_anonymous_create_redirects_to_login_with_next(client):
    listing = _publish(ListingFactory())
    resp = client.post(_quote_url(listing.slug), _form_payload())
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url
    # next= should send the user back to the quote form, not the listing,
    # so the structured intent isn't lost.
    assert "quote" in resp.url
    assert QuoteRequest.objects.count() == 0


def test_anonymous_get_renders_login_redirect(client):
    listing = _publish(ListingFactory())
    resp = client.get(_quote_url(listing.slug))
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_authenticated_get_renders_form(client):
    listing = _publish(ListingFactory())
    customer = UserFactory(email="x@example.com")
    client.force_login(customer)
    resp = client.get(_quote_url(listing.slug))
    assert resp.status_code == 200
    # Customer email pre-populated from the user.
    assert b'value="x@example.com"' in resp.content


def test_authenticated_post_persists_with_correct_provider(client):
    customer = UserFactory(email="cust@example.com")
    listing = _publish(ListingFactory(title_en="Premium Catering"))
    event = Event.objects.create(name_en="Wedding-X", slug="wed-x")
    listing.events.add(event)
    cat = Category.objects.create(name_en="Catering-X", slug="cat-x")
    listing.categories.add(cat)

    client.force_login(customer)
    resp = client.post(
        _quote_url(listing.slug),
        _form_payload(
            event=event.pk,
            category=cat.pk,
            event_date="2026-06-15",
            guest_count="80",
            budget_min="2000",
            budget_max="3500",
            currency_code="eur",
            preferred_contact_method=QuoteRequest.ContactMethod.PHONE,
            customer_phone="+447000000000",
            message="Wedding for 80 guests, central London, June.",
        ),
    )
    assert resp.status_code == 302
    qr = QuoteRequest.objects.get()
    assert qr.customer == customer
    assert qr.listing == listing
    assert qr.provider == listing.provider
    assert qr.event == event
    assert qr.category == cat
    assert qr.event_date == date(2026, 6, 15)
    assert qr.guest_count == 80
    assert qr.budget_min == Decimal("2000")
    assert qr.budget_max == Decimal("3500")
    assert qr.currency_code == "EUR"
    assert qr.preferred_contact_method == QuoteRequest.ContactMethod.PHONE
    assert qr.customer_phone == "+447000000000"
    assert qr.status == QuoteRequest.Status.NEW


def test_create_blocks_listing_not_publicly_visible(client):
    listing = ListingFactory(state=Listing.State.DRAFT)
    customer = UserFactory()
    client.force_login(customer)
    resp = client.post(_quote_url(listing.slug), _form_payload())
    assert resp.status_code == 404
    assert QuoteRequest.objects.count() == 0


def test_create_invalid_form_renders_with_errors(client):
    listing = _publish(ListingFactory())
    customer = UserFactory()
    client.force_login(customer)
    resp = client.post(_quote_url(listing.slug), _form_payload(message=""))
    assert resp.status_code == 200
    assert QuoteRequest.objects.count() == 0


def test_create_rejects_inverted_budget_range(client):
    listing = _publish(ListingFactory())
    customer = UserFactory()
    client.force_login(customer)
    resp = client.post(
        _quote_url(listing.slug),
        _form_payload(budget_min="900", budget_max="500"),
    )
    # full_clean raises; the view rerenders or 200s without persisting.
    assert QuoteRequest.objects.count() == 0
    assert resp.status_code in (200, 302)


# ===========================================================================
# Email notification
# ===========================================================================
def test_email_sent_to_provider_on_create(client):
    mail.outbox.clear()
    customer = UserFactory(email="customer@example.com")
    provider_user = UserFactory(email="biz@example.com")
    provider = ProviderProfileFactory(
        user=provider_user,
        verification_state=ProviderProfile.VerificationState.APPROVED,
        business_name="Biz Co",
    )
    listing = _publish(ListingFactory(provider=provider, title_en="Catering Premium"))
    client.force_login(customer)
    client.post(
        _quote_url(listing.slug),
        _form_payload(
            customer_name="Aisha", customer_email="customer@example.com",
            event_date="2026-09-01", guest_count="60",
            budget_min="1500", budget_max="2500", currency_code="GBP",
            preferred_contact_method=QuoteRequest.ContactMethod.EMAIL,
            message="June wedding, 60 guests.",
        ),
    )
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.to == ["biz@example.com"]
    assert "Catering Premium" in msg.subject
    assert "Aisha" in msg.body
    assert "60" in msg.body  # guest count
    assert "£1500" in msg.body  # budget summary with symbol (M7.2 polish)


def test_email_only_on_create_not_on_update():
    qr = QuoteRequestFactory()
    mail.outbox.clear()
    qr.transition_to(QuoteRequest.Status.VIEWED)
    assert mail.outbox == []


# ===========================================================================
# Customer surface
# ===========================================================================
def test_my_quote_requests_requires_login(client):
    resp = client.get("/me/quote-requests/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_my_quote_requests_only_lists_own(client):
    me = UserFactory()
    other = UserFactory()
    QuoteRequestFactory(customer=me, message="MINE-MARKER")
    QuoteRequestFactory(customer=other, message="OTHERS-MARKER")
    client.force_login(me)
    resp = client.get("/me/quote-requests/")
    assert b"MINE-MARKER" in resp.content
    assert b"OTHERS-MARKER" not in resp.content


def test_my_quote_requests_empty_state(client):
    client.force_login(UserFactory())
    resp = client.get("/me/quote-requests/")
    assert resp.status_code == 200
    assert b"No quote requests yet" in resp.content


# ===========================================================================
# Provider inbox
# ===========================================================================
def test_provider_inbox_requires_login(client):
    resp = client.get("/dashboard/quote-requests/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_provider_inbox_redirects_non_provider_to_onboarding(client):
    client.force_login(UserFactory())
    resp = client.get("/dashboard/quote-requests/")
    assert resp.status_code == 302
    assert resp.url == reverse("providers:onboarding")


def test_provider_inbox_only_shows_own_quote_requests(client):
    """No cross-provider leakage."""
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    QuoteRequestFactory(
        listing=ListingFactory(provider=p_a), provider=p_a, message="TO-A-MARKER"
    )
    QuoteRequestFactory(
        listing=ListingFactory(provider=p_b), provider=p_b, message="TO-B-MARKER"
    )
    client.force_login(p_a.user)
    resp = client.get("/dashboard/quote-requests/")
    assert resp.status_code == 200
    assert b"TO-A-MARKER" in resp.content
    assert b"TO-B-MARKER" not in resp.content


def test_provider_inbox_empty_state(client):
    p = ProviderProfileFactory()
    client.force_login(p.user)
    resp = client.get("/dashboard/quote-requests/")
    assert resp.status_code == 200
    assert b"No quote requests yet" in resp.content


# ===========================================================================
# Provider transition endpoint
# ===========================================================================
def test_provider_can_transition_own_quote_request(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(listing=ListingFactory(provider=p), provider=p)
    client.force_login(p.user)
    resp = client.post(
        reverse("inquiries:quote_transition", kwargs={"pk": qr.pk}),
        {"to": QuoteRequest.Status.VIEWED},
        follow=True,
    )
    assert resp.status_code == 200
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.VIEWED


def test_provider_cannot_transition_other_provider_quote_request(client):
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    qr = QuoteRequestFactory(listing=ListingFactory(provider=p_b), provider=p_b)
    client.force_login(p_a.user)
    resp = client.post(
        reverse("inquiries:quote_transition", kwargs={"pk": qr.pk}),
        {"to": QuoteRequest.Status.VIEWED},
    )
    assert resp.status_code == 404
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.NEW


def test_provider_transition_blocked_for_invalid_target(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(
        listing=ListingFactory(provider=p), provider=p, status=QuoteRequest.Status.CLOSED
    )
    client.force_login(p.user)
    client.post(
        reverse("inquiries:quote_transition", kwargs={"pk": qr.pk}),
        {"to": QuoteRequest.Status.NEW},
        follow=True,
    )
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.CLOSED


def test_provider_transition_noop_shows_info_not_success(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(
        listing=ListingFactory(provider=p), provider=p, status=QuoteRequest.Status.VIEWED
    )
    client.force_login(p.user)
    resp = client.post(
        reverse("inquiries:quote_transition", kwargs={"pk": qr.pk}),
        {"to": QuoteRequest.Status.VIEWED},
        follow=True,
    )
    msgs = list(resp.context["messages"])
    assert len(msgs) == 1
    assert "info" in msgs[0].tags


def test_provider_transition_unknown_target_shows_error(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(listing=ListingFactory(provider=p), provider=p)
    client.force_login(p.user)
    client.post(
        reverse("inquiries:quote_transition", kwargs={"pk": qr.pk}),
        {"to": "garbage"},
        follow=True,
    )
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.NEW


def test_provider_transition_get_not_allowed(client):
    p = ProviderProfileFactory()
    qr = QuoteRequestFactory(listing=ListingFactory(provider=p), provider=p)
    client.force_login(p.user)
    resp = client.get(reverse("inquiries:quote_transition", kwargs={"pk": qr.pk}))
    assert resp.status_code == 405


# ===========================================================================
# UI integration
# ===========================================================================
def test_listing_detail_page_renders_both_inquiry_and_quote_cta(client):
    listing = _publish(ListingFactory())
    resp = client.get(listing.get_absolute_url())
    assert resp.status_code == 200
    body = resp.content.decode()
    # Both affordances present.
    assert "Request a quote" in body
    assert "send a quick question" in body or "Send an inquiry" in body
    # The quote CTA links to the new structured form.
    assert reverse("inquiries:quote_create", kwargs={"slug": listing.slug}) in body


def test_listing_detail_quote_cta_anonymous_redirects_to_login_with_quote_next(client):
    listing = _publish(ListingFactory())
    resp = client.get(listing.get_absolute_url())
    body = resp.content.decode()
    # The anonymous CTA goes to login with `next=` pointing at the quote form.
    assert "/accounts/login/?next=" in body
    quote_path = reverse("inquiries:quote_create", kwargs={"slug": listing.slug})
    assert quote_path in body


def test_account_dashboard_links_to_my_quote_requests(client):
    client.force_login(UserFactory())
    resp = client.get("/me/")
    assert resp.status_code == 200
    assert reverse("inquiries:my_quote_requests").encode() in resp.content


def test_provider_dashboard_shows_quote_request_section_and_glance(client):
    p = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )
    QuoteRequestFactory(
        listing=ListingFactory(provider=p), provider=p, status=QuoteRequest.Status.NEW
    )
    QuoteRequestFactory(
        listing=ListingFactory(provider=p), provider=p, status=QuoteRequest.Status.CLOSED
    )
    client.force_login(p.user)
    resp = client.get("/dashboard/")
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "Quote requests" in body
    # Glance shows open count = 1 (closed excluded).
    glance_section = body.split("Quote requests", 1)[1][:300]
    assert ">1<" in glance_section


# ===========================================================================
# Admin
# ===========================================================================
def test_admin_changelist_accessible(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    QuoteRequestFactory()
    client.force_login(staff)
    resp = client.get(reverse("admin:inquiries_quoterequest_changelist"))
    assert resp.status_code == 200


def test_admin_status_filter(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    new_customer = UserFactory(email="new-q@qa.example")
    closed_customer = UserFactory(email="closed-q@qa.example")
    QuoteRequestFactory(customer=new_customer, status=QuoteRequest.Status.NEW)
    QuoteRequestFactory(customer=closed_customer, status=QuoteRequest.Status.CLOSED)
    client.force_login(staff)
    url = reverse("admin:inquiries_quoterequest_changelist") + "?status__exact=closed"
    resp = client.get(url)
    assert b"closed-q@qa.example" in resp.content
    assert b"new-q@qa.example" not in resp.content


def test_admin_bulk_mark_viewed(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    qr = QuoteRequestFactory(status=QuoteRequest.Status.NEW)
    client.force_login(staff)
    client.post(
        reverse("admin:inquiries_quoterequest_changelist"),
        {"action": "mark_viewed", "_selected_action": [str(qr.pk)]},
    )
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.VIEWED


def test_admin_bulk_mark_closed_skips_already_terminal(client):
    """Closed → closed is a no-op (transition_to returns False, so skipped=0
    but transitioned=0 too)."""
    staff = UserFactory(is_staff=True, is_superuser=True)
    qr = QuoteRequestFactory(status=QuoteRequest.Status.CLOSED)
    client.force_login(staff)
    resp = client.post(
        reverse("admin:inquiries_quoterequest_changelist"),
        {"action": "mark_closed", "_selected_action": [str(qr.pk)]},
        follow=True,
    )
    qr.refresh_from_db()
    assert qr.status == QuoteRequest.Status.CLOSED
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("0 quote request" in m for m in msgs)
