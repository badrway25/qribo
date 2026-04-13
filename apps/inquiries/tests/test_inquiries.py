import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.inquiries.factories import InquiryFactory
from apps.inquiries.models import Inquiry
from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category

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


# ---------------------------------------------------------------------------
# Model defaults + state machine
# ---------------------------------------------------------------------------
def test_default_status_is_new():
    inq = InquiryFactory()
    assert inq.status == Inquiry.Status.NEW


def test_str_includes_customer_and_listing():
    inq = InquiryFactory(customer=UserFactory(email="c@example.com"))
    s = str(inq)
    assert "c@example.com" in s
    assert inq.listing.title_en in s


def test_allowed_targets_for_each_status():
    inq = InquiryFactory()
    assert set(inq.allowed_targets) == {"read", "replied", "closed"}
    inq.transition_to(Inquiry.Status.READ)
    assert set(inq.allowed_targets) == {"replied", "closed"}
    inq.transition_to(Inquiry.Status.REPLIED)
    assert set(inq.allowed_targets) == {"closed"}
    inq.transition_to(Inquiry.Status.CLOSED)
    assert inq.allowed_targets == []


@pytest.mark.parametrize(
    "src, target, ok",
    [
        ("new", "read", True),
        ("new", "replied", True),
        ("new", "closed", True),
        ("read", "replied", True),
        ("read", "closed", True),
        ("read", "new", False),
        ("replied", "closed", True),
        ("replied", "new", False),
        ("replied", "read", False),
        ("closed", "new", False),
        ("closed", "read", False),
        ("closed", "replied", False),
    ],
)
def test_transition_matrix(src, target, ok):
    inq = InquiryFactory(status=src)
    if ok:
        assert inq.transition_to(target) is True
        assert inq.status == target
    else:
        with pytest.raises(ValidationError):
            inq.transition_to(target)


def test_transition_returns_false_on_noop():
    inq = InquiryFactory(status=Inquiry.Status.READ)
    assert inq.transition_to(Inquiry.Status.READ) is False
    assert inq.status == Inquiry.Status.READ


# ---------------------------------------------------------------------------
# Inquiry create flow
# ---------------------------------------------------------------------------
def test_create_anonymous_redirects_to_login_with_next(client):
    listing = _publish(ListingFactory())
    resp = client.post(
        reverse("inquiries:create", kwargs={"slug": listing.slug}),
        {"message": "Hi"},
    )
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url
    assert f"next={listing.get_absolute_url()}".replace(":", "%3A").replace(
        "/", "%2F"
    ) in resp.url
    assert Inquiry.objects.count() == 0


def test_create_authenticated_persists_inquiry_with_recipient(client):
    customer = UserFactory()
    listing = _publish(ListingFactory(title_en="Inquiry Target"))
    client.force_login(customer)
    resp = client.post(
        reverse("inquiries:create", kwargs={"slug": listing.slug}),
        {"message": "Available for 2026-06-12?"},
    )
    assert resp.status_code == 302
    assert resp.url == listing.get_absolute_url()
    inq = Inquiry.objects.get()
    assert inq.customer == customer
    assert inq.listing == listing
    assert inq.provider == listing.provider
    assert inq.status == Inquiry.Status.NEW
    assert inq.message == "Available for 2026-06-12?"


def test_create_blocked_for_non_publicly_visible_listing(client):
    customer = UserFactory()
    listing = ListingFactory(state=Listing.State.DRAFT)  # provider pending too
    client.force_login(customer)
    resp = client.post(
        reverse("inquiries:create", kwargs={"slug": listing.slug}),
        {"message": "anything"},
    )
    assert resp.status_code == 404
    assert Inquiry.objects.count() == 0


def test_create_with_blank_message_shows_error(client):
    customer = UserFactory()
    listing = _publish(ListingFactory())
    client.force_login(customer)
    resp = client.post(
        reverse("inquiries:create", kwargs={"slug": listing.slug}),
        {"message": ""},
        follow=True,
    )
    assert Inquiry.objects.count() == 0
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("message" in m.lower() for m in msgs)


def test_create_message_length_limit_enforced(client):
    customer = UserFactory()
    listing = _publish(ListingFactory())
    client.force_login(customer)
    too_long = "x" * 2001
    client.post(
        reverse("inquiries:create", kwargs={"slug": listing.slug}),
        {"message": too_long},
    )
    assert Inquiry.objects.count() == 0


# ---------------------------------------------------------------------------
# Email notification (post_save signal)
# ---------------------------------------------------------------------------
def test_provider_receives_email_on_new_inquiry(client):
    mail.outbox.clear()
    customer = UserFactory(email="customer@example.com")
    provider_user = UserFactory(email="biz@example.com")
    provider = ProviderProfileFactory(
        user=provider_user,
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    listing = _publish(ListingFactory(provider=provider, title_en="Premium Catering"))
    client.force_login(customer)
    client.post(
        reverse("inquiries:create", kwargs={"slug": listing.slug}),
        {"message": "Booking for July."},
    )
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.to == ["biz@example.com"]
    assert "Premium Catering" in msg.subject
    assert "Booking for July." in msg.body
    assert "customer@example.com" in msg.body


def test_email_sent_only_on_create_not_update():
    inq = InquiryFactory()
    mail.outbox.clear()
    inq.transition_to(Inquiry.Status.READ)
    assert mail.outbox == []


# ---------------------------------------------------------------------------
# /me/inquiries/ — customer surface
# ---------------------------------------------------------------------------
def test_my_inquiries_requires_login(client):
    resp = client.get("/me/inquiries/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_my_inquiries_lists_only_own(client):
    me = UserFactory()
    other = UserFactory()
    InquiryFactory(customer=me, message="My message")
    InquiryFactory(customer=other, message="Their message")
    client.force_login(me)
    resp = client.get("/me/inquiries/")
    assert b"My message" in resp.content
    assert b"Their message" not in resp.content


def test_my_inquiries_shows_status_badge(client):
    me = UserFactory()
    InquiryFactory(customer=me, status=Inquiry.Status.REPLIED, message="hello")
    client.force_login(me)
    resp = client.get("/me/inquiries/")
    assert resp.status_code == 200
    assert b"Replied" in resp.content


def test_my_inquiries_empty_state(client):
    client.force_login(UserFactory())
    resp = client.get("/me/inquiries/")
    assert resp.status_code == 200
    assert b"No inquiries yet" in resp.content


# ---------------------------------------------------------------------------
# /dashboard/inquiries/ — provider surface
# ---------------------------------------------------------------------------
def test_provider_inbox_requires_login(client):
    resp = client.get("/dashboard/inquiries/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_provider_inbox_redirects_to_onboarding_when_not_a_provider(client):
    client.force_login(UserFactory())
    resp = client.get("/dashboard/inquiries/")
    assert resp.status_code == 302
    assert resp.url == reverse("providers:onboarding")


def test_provider_inbox_shows_only_own_inquiries(client):
    """No cross-provider leakage — provider A must never see provider B's inquiries."""
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    listing_a = ListingFactory(provider=p_a)
    listing_b = ListingFactory(provider=p_b)
    InquiryFactory(listing=listing_a, provider=p_a, message="To A")
    InquiryFactory(listing=listing_b, provider=p_b, message="To B")
    client.force_login(p_a.user)
    resp = client.get("/dashboard/inquiries/")
    assert resp.status_code == 200
    assert b"To A" in resp.content
    assert b"To B" not in resp.content


def test_provider_inbox_empty_state(client):
    p = ProviderProfileFactory()
    client.force_login(p.user)
    resp = client.get("/dashboard/inquiries/")
    assert resp.status_code == 200
    assert b"No inquiries yet" in resp.content


# ---------------------------------------------------------------------------
# Provider transition endpoint
# ---------------------------------------------------------------------------
def test_provider_can_transition_own_inquiry(client):
    p = ProviderProfileFactory()
    inq = InquiryFactory(listing=ListingFactory(provider=p), provider=p)
    client.force_login(p.user)
    resp = client.post(
        reverse("inquiries:transition", kwargs={"pk": inq.pk}),
        {"to": Inquiry.Status.READ},
        follow=True,
    )
    assert resp.status_code == 200
    inq.refresh_from_db()
    assert inq.status == Inquiry.Status.READ


def test_provider_cannot_transition_other_provider_inquiry(client):
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    inq = InquiryFactory(listing=ListingFactory(provider=p_b), provider=p_b)
    client.force_login(p_a.user)
    resp = client.post(
        reverse("inquiries:transition", kwargs={"pk": inq.pk}),
        {"to": Inquiry.Status.READ},
    )
    assert resp.status_code == 404
    inq.refresh_from_db()
    assert inq.status == Inquiry.Status.NEW


def test_provider_transition_blocked_for_invalid_target(client):
    p = ProviderProfileFactory()
    inq = InquiryFactory(
        listing=ListingFactory(provider=p), provider=p, status=Inquiry.Status.CLOSED
    )
    client.force_login(p.user)
    resp = client.post(
        reverse("inquiries:transition", kwargs={"pk": inq.pk}),
        {"to": Inquiry.Status.NEW},
        follow=True,
    )
    inq.refresh_from_db()
    assert inq.status == Inquiry.Status.CLOSED  # unchanged
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("could not change" in m.lower() for m in msgs)


def test_provider_transition_noop_shows_info_not_success(client):
    p = ProviderProfileFactory()
    inq = InquiryFactory(
        listing=ListingFactory(provider=p), provider=p, status=Inquiry.Status.READ
    )
    client.force_login(p.user)
    resp = client.post(
        reverse("inquiries:transition", kwargs={"pk": inq.pk}),
        {"to": Inquiry.Status.READ},
        follow=True,
    )
    msgs = list(resp.context["messages"])
    assert len(msgs) == 1
    assert "info" in msgs[0].tags
    assert "already" in str(msgs[0]).lower()


def test_provider_transition_unknown_target_shows_error(client):
    p = ProviderProfileFactory()
    inq = InquiryFactory(listing=ListingFactory(provider=p), provider=p)
    client.force_login(p.user)
    resp = client.post(
        reverse("inquiries:transition", kwargs={"pk": inq.pk}),
        {"to": "garbage"},
        follow=True,
    )
    inq.refresh_from_db()
    assert inq.status == Inquiry.Status.NEW
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("unknown" in m.lower() for m in msgs)


def test_provider_transition_get_not_allowed(client):
    p = ProviderProfileFactory()
    inq = InquiryFactory(listing=ListingFactory(provider=p), provider=p)
    client.force_login(p.user)
    resp = client.get(reverse("inquiries:transition", kwargs={"pk": inq.pk}))
    assert resp.status_code == 405


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------
def test_inquiry_admin_changelist_accessible(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    InquiryFactory()
    client.force_login(staff)
    resp = client.get(reverse("admin:inquiries_inquiry_changelist"))
    assert resp.status_code == 200


def test_inquiry_admin_filter_by_status(client):
    """Filter narrows the changelist to matching rows. We assert via the
    customer-email column (which IS in list_display) since `message` is not."""
    staff = UserFactory(is_staff=True, is_superuser=True)
    new_customer = UserFactory(email="new-row@qa.example")
    closed_customer = UserFactory(email="closed-row@qa.example")
    InquiryFactory(customer=new_customer, status=Inquiry.Status.NEW)
    InquiryFactory(customer=closed_customer, status=Inquiry.Status.CLOSED)
    client.force_login(staff)
    resp = client.get(
        reverse("admin:inquiries_inquiry_changelist") + "?status__exact=closed"
    )
    assert b"closed-row@qa.example" in resp.content
    assert b"new-row@qa.example" not in resp.content
