import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.inquiries.factories import InquiryFactory
from apps.inquiries.models import Inquiry
from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.reviews.factories import ReviewFactory
from apps.reviews.models import Review
from apps.taxonomy.models import Category

pytestmark = pytest.mark.django_db


def _approved_provider(**kw):
    return ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED, **kw
    )


def _publish(listing: Listing) -> Listing:
    """Helper: drag a listing all the way to PUBLISHED with a real image+cat."""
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


def _qualify(customer, provider, status=Inquiry.Status.REPLIED):
    """Create an Inquiry that satisfies the eligibility gate."""
    listing = ListingFactory(provider=provider)
    return InquiryFactory(
        customer=customer, listing=listing, provider=provider, status=status
    )


# ===========================================================================
# Model + validation
# ===========================================================================
@pytest.mark.parametrize("bad", [0, 6, -1, 100])
def test_rating_validators_reject_out_of_range(bad):
    review = ReviewFactory.build(rating=bad)
    with pytest.raises(ValidationError):
        review.full_clean()


@pytest.mark.parametrize("good", [1, 2, 3, 4, 5])
def test_rating_validators_accept_in_range(good):
    customer = UserFactory()
    provider = ProviderProfileFactory()
    review = Review(customer=customer, provider=provider, rating=good, body="ok")
    review.full_clean()  # should not raise


def test_listing_must_belong_to_provider():
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    listing_b = ListingFactory(provider=p_b)
    review = Review(
        customer=UserFactory(),
        provider=p_a,
        listing=listing_b,
        rating=4,
        body="...",
    )
    with pytest.raises(ValidationError) as exc:
        review.full_clean()
    assert "listing" in exc.value.message_dict


def test_default_status_is_pending():
    assert ReviewFactory().status == Review.Status.PENDING


def test_str_includes_rating_and_target():
    review = ReviewFactory(rating=4, customer=UserFactory(email="c@example.com"))
    s = str(review)
    assert "4★" in s
    assert "c@example.com" in s
    assert review.provider.business_name in s


# ===========================================================================
# Eligibility gate
# ===========================================================================
def test_eligibility_false_for_anonymous():
    from django.contrib.auth.models import AnonymousUser
    assert Review.is_customer_eligible(AnonymousUser(), ProviderProfileFactory()) is False


def test_eligibility_false_with_no_inquiry():
    customer = UserFactory()
    provider = ProviderProfileFactory()
    assert Review.is_customer_eligible(customer, provider) is False


@pytest.mark.parametrize("status", [Inquiry.Status.NEW, Inquiry.Status.READ])
def test_eligibility_false_for_inquiry_in_progress_states(status):
    customer = UserFactory()
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider)
    InquiryFactory(customer=customer, listing=listing, provider=provider, status=status)
    assert Review.is_customer_eligible(customer, provider) is False


@pytest.mark.parametrize("status", [Inquiry.Status.REPLIED, Inquiry.Status.CLOSED])
def test_eligibility_true_for_replied_or_closed_inquiry(status):
    customer = UserFactory()
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider)
    InquiryFactory(customer=customer, listing=listing, provider=provider, status=status)
    assert Review.is_customer_eligible(customer, provider) is True


def test_eligibility_per_provider_not_global():
    """Engagement with provider A doesn't unlock reviews for provider B."""
    customer = UserFactory()
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    _qualify(customer, p_a)
    assert Review.is_customer_eligible(customer, p_a) is True
    assert Review.is_customer_eligible(customer, p_b) is False


# ===========================================================================
# Uniqueness
# ===========================================================================
def test_unique_provider_level_review_per_customer():
    customer = UserFactory()
    provider = ProviderProfileFactory()
    Review.objects.create(customer=customer, provider=provider, rating=5, body="a")
    with pytest.raises(IntegrityError):
        Review.objects.create(customer=customer, provider=provider, rating=4, body="b")


def test_unique_listing_level_review_per_customer():
    customer = UserFactory()
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider)
    Review.objects.create(
        customer=customer, provider=provider, listing=listing, rating=5, body="a"
    )
    with pytest.raises(IntegrityError):
        Review.objects.create(
            customer=customer, provider=provider, listing=listing, rating=4, body="b"
        )


def test_provider_and_listing_reviews_can_coexist_for_same_pair():
    """The two unique constraints have orthogonal scopes (`listing IS NULL`
    vs `listing IS NOT NULL`), so a customer can leave both kinds for the
    same provider."""
    customer = UserFactory()
    provider = ProviderProfileFactory()
    listing = ListingFactory(provider=provider)
    Review.objects.create(customer=customer, provider=provider, rating=5, body="prov")
    Review.objects.create(
        customer=customer, provider=provider, listing=listing, rating=5, body="listing"
    )
    assert Review.objects.filter(customer=customer, provider=provider).count() == 2


def test_two_customers_can_review_same_provider():
    a, b = UserFactory(), UserFactory()
    provider = ProviderProfileFactory()
    Review.objects.create(customer=a, provider=provider, rating=5, body="a")
    Review.objects.create(customer=b, provider=provider, rating=4, body="b")  # no error


# ===========================================================================
# Lifecycle / state machine
# ===========================================================================
@pytest.mark.parametrize(
    "src, target, ok",
    [
        ("pending",   "published", True),
        ("pending",   "hidden",    True),
        ("published", "hidden",    True),
        ("hidden",    "published", True),
        ("published", "pending",   False),
        ("hidden",    "pending",   False),
    ],
)
def test_transition_matrix(src, target, ok):
    review = ReviewFactory(status=src)
    if ok:
        assert review.transition_to(target) is True
        assert review.status == target
    else:
        with pytest.raises(ValidationError):
            review.transition_to(target)


def test_transition_returns_false_on_noop():
    review = ReviewFactory(status=Review.Status.PUBLISHED)
    assert review.transition_to(Review.Status.PUBLISHED) is False
    assert review.status == Review.Status.PUBLISHED


def test_allowed_targets():
    pending = ReviewFactory(status=Review.Status.PENDING)
    assert set(pending.allowed_targets) == {"published", "hidden"}
    pub = ReviewFactory(status=Review.Status.PUBLISHED)
    assert set(pub.allowed_targets) == {"hidden"}
    hid = ReviewFactory(status=Review.Status.HIDDEN)
    assert set(hid.allowed_targets) == {"published"}


# ===========================================================================
# Create flow
# ===========================================================================
def _create_url_provider(provider):
    return reverse("reviews:create_for_provider", kwargs={"slug": provider.slug})


def _create_url_listing(listing):
    return reverse("reviews:create_for_listing", kwargs={"slug": listing.slug})


def test_anonymous_provider_review_redirects_to_login(client):
    provider = ProviderProfileFactory()
    resp = client.get(_create_url_provider(provider))
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_authenticated_ineligible_redirects_with_warning(client):
    customer = UserFactory()
    provider = _approved_provider()  # so the back-redirect target (200) exists
    client.force_login(customer)
    resp = client.get(_create_url_provider(provider), follow=True)
    assert resp.status_code == 200
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("after the provider" in m.lower() for m in msgs)
    assert Review.objects.count() == 0


def test_create_redirects_to_back_url_when_ineligible(client):
    """Without `follow`, assert just the redirect target is the back URL."""
    customer = UserFactory()
    provider = ProviderProfileFactory()  # any state — we don't load the page
    client.force_login(customer)
    resp = client.get(_create_url_provider(provider))
    assert resp.status_code == 302
    assert resp.url == provider.get_absolute_url()
    assert Review.objects.count() == 0


def test_eligible_user_can_create_provider_level_review(client):
    customer = UserFactory()
    provider = _approved_provider()
    _qualify(customer, provider)
    client.force_login(customer)
    resp = client.post(
        _create_url_provider(provider),
        {"rating": 5, "body": "Excellent service."},
        follow=True,
    )
    assert resp.status_code == 200
    review = Review.objects.get()
    assert review.customer == customer
    assert review.provider == provider
    assert review.listing is None
    assert review.status == Review.Status.PENDING
    assert review.rating == 5


def test_eligible_user_can_create_listing_level_review(client):
    customer = UserFactory()
    provider = _approved_provider()
    listing = _publish(ListingFactory(provider=provider))
    _qualify(customer, provider)
    client.force_login(customer)
    resp = client.post(
        _create_url_listing(listing),
        {"rating": 4, "body": "Loved this listing."},
        follow=True,
    )
    assert resp.status_code == 200
    review = Review.objects.get()
    assert review.listing == listing
    assert review.provider == listing.provider
    assert review.status == Review.Status.PENDING


def test_create_view_redirects_when_already_reviewed(client):
    customer = UserFactory()
    provider = _approved_provider()
    _qualify(customer, provider)
    Review.objects.create(customer=customer, provider=provider, rating=5, body="x")
    client.force_login(customer)
    resp = client.get(_create_url_provider(provider), follow=True)
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("already reviewed" in m.lower() for m in msgs)
    # No second review created.
    assert Review.objects.filter(provider=provider, customer=customer).count() == 1


def test_create_form_invalid_rating_rejected(client):
    customer = UserFactory()
    provider = _approved_provider()
    _qualify(customer, provider)
    client.force_login(customer)
    resp = client.post(
        _create_url_provider(provider),
        {"rating": 7, "body": "Out of range."},
    )
    assert resp.status_code == 200  # re-renders form
    assert Review.objects.count() == 0


# ===========================================================================
# Customer surface
# ===========================================================================
def test_my_reviews_requires_login(client):
    resp = client.get("/me/reviews/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_my_reviews_only_shows_own(client):
    me = UserFactory()
    other = UserFactory()
    ReviewFactory(customer=me, body="MY-REVIEW")
    ReviewFactory(customer=other, body="OTHER-REVIEW")
    client.force_login(me)
    resp = client.get("/me/reviews/")
    assert b"MY-REVIEW" in resp.content
    assert b"OTHER-REVIEW" not in resp.content


def test_my_reviews_empty_state(client):
    client.force_login(UserFactory())
    resp = client.get("/me/reviews/")
    assert resp.status_code == 200
    assert b"No reviews yet" in resp.content


# ===========================================================================
# Provider surface (read-only)
# ===========================================================================
def test_provider_inbox_requires_login(client):
    resp = client.get("/dashboard/reviews/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_provider_inbox_redirects_non_provider_to_onboarding(client):
    client.force_login(UserFactory())
    resp = client.get("/dashboard/reviews/")
    assert resp.status_code == 302
    assert resp.url == reverse("providers:onboarding")


def test_provider_inbox_only_shows_own_reviews(client):
    p_a = ProviderProfileFactory()
    p_b = ProviderProfileFactory()
    ReviewFactory(provider=p_a, body="REVIEW-FOR-A")
    ReviewFactory(provider=p_b, body="REVIEW-FOR-B")
    client.force_login(p_a.user)
    resp = client.get("/dashboard/reviews/")
    assert b"REVIEW-FOR-A" in resp.content
    assert b"REVIEW-FOR-B" not in resp.content


def test_provider_inbox_summary_uses_published_only(client):
    p = ProviderProfileFactory()
    ReviewFactory(provider=p, status=Review.Status.PUBLISHED, rating=5)
    ReviewFactory(provider=p, status=Review.Status.PUBLISHED, rating=3)
    ReviewFactory(provider=p, status=Review.Status.PENDING, rating=1)
    ReviewFactory(provider=p, status=Review.Status.HIDDEN, rating=1)
    client.force_login(p.user)
    resp = client.get("/dashboard/reviews/")
    # Average of 5 and 3 = 4.0 — accept either decimal separator since the
    # site renders under whichever LANGUAGE_CODE is active (fr → "4,0").
    assert b"4.0" in resp.content or b"4,0" in resp.content
    assert b"2 published reviews" in resp.content


# ===========================================================================
# Public visibility integration
# ===========================================================================
def test_provider_page_shows_only_published_reviews(client):
    provider = _approved_provider()
    ReviewFactory(provider=provider, status=Review.Status.PUBLISHED, body="PUB-REVIEW")
    ReviewFactory(provider=provider, status=Review.Status.PENDING, body="PEND-REVIEW")
    ReviewFactory(provider=provider, status=Review.Status.HIDDEN, body="HID-REVIEW")
    resp = client.get(provider.get_absolute_url())
    assert resp.status_code == 200
    assert b"PUB-REVIEW" in resp.content
    assert b"PEND-REVIEW" not in resp.content
    assert b"HID-REVIEW" not in resp.content


def test_listing_page_shows_only_published_listing_scoped_reviews(client):
    provider = _approved_provider()
    listing = _publish(ListingFactory(provider=provider))
    other_listing = _publish(ListingFactory(provider=provider))
    ReviewFactory(
        provider=provider, listing=listing, status=Review.Status.PUBLISHED,
        body="THIS-LISTING-REVIEW",
    )
    ReviewFactory(
        provider=provider, listing=other_listing, status=Review.Status.PUBLISHED,
        body="OTHER-LISTING-REVIEW",
    )
    ReviewFactory(
        provider=provider, listing=listing, status=Review.Status.PENDING,
        body="PEND-LISTING-REVIEW",
    )
    resp = client.get(listing.get_absolute_url())
    assert b"THIS-LISTING-REVIEW" in resp.content
    assert b"OTHER-LISTING-REVIEW" not in resp.content
    assert b"PEND-LISTING-REVIEW" not in resp.content


def test_provider_page_shows_summary_average_when_published_reviews_exist(client):
    provider = _approved_provider()
    ReviewFactory(provider=provider, status=Review.Status.PUBLISHED, rating=5)
    ReviewFactory(provider=provider, status=Review.Status.PUBLISHED, rating=4)
    resp = client.get(provider.get_absolute_url())
    # Average 4.5, count 2.
    assert b"4.5" in resp.content
    assert b"2 reviews" in resp.content


def test_provider_page_review_cta_hidden_for_anonymous(client):
    provider = _approved_provider()
    resp = client.get(provider.get_absolute_url())
    # Neither active link nor disabled span should appear for anonymous.
    assert b"Write a review" not in resp.content


def test_provider_page_review_cta_disabled_for_ineligible_user(client):
    provider = _approved_provider()
    client.force_login(UserFactory())
    resp = client.get(provider.get_absolute_url())
    assert b"Write a review" in resp.content
    # Active create-link must NOT be present — only the disabled span.
    create_link = reverse(
        "reviews:create_for_provider", kwargs={"slug": provider.slug}
    )
    assert f'href="{create_link}"'.encode() not in resp.content


def test_provider_page_review_cta_active_for_eligible_user(client):
    customer = UserFactory()
    provider = _approved_provider()
    _qualify(customer, provider)
    client.force_login(customer)
    resp = client.get(provider.get_absolute_url())
    create_link = reverse(
        "reviews:create_for_provider", kwargs={"slug": provider.slug}
    )
    assert f'href="{create_link}"'.encode() in resp.content


def test_provider_page_review_cta_shows_already_reviewed_when_done(client):
    customer = UserFactory()
    provider = _approved_provider()
    _qualify(customer, provider)
    Review.objects.create(customer=customer, provider=provider, rating=5, body="hi")
    client.force_login(customer)
    resp = client.get(provider.get_absolute_url())
    assert b"Review submitted" in resp.content


# ===========================================================================
# Admin
# ===========================================================================
def test_admin_changelist_accessible(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    ReviewFactory()
    client.force_login(staff)
    resp = client.get(reverse("admin:reviews_review_changelist"))
    assert resp.status_code == 200


def test_admin_filter_by_status(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    pub_customer = UserFactory(email="pub@qa.example")
    hid_customer = UserFactory(email="hid@qa.example")
    ReviewFactory(customer=pub_customer, status=Review.Status.PUBLISHED)
    ReviewFactory(customer=hid_customer, status=Review.Status.HIDDEN)
    client.force_login(staff)
    resp = client.get(
        reverse("admin:reviews_review_changelist") + "?status__exact=published"
    )
    assert b"pub@qa.example" in resp.content
    assert b"hid@qa.example" not in resp.content


def test_admin_bulk_publish_action(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    pending = ReviewFactory(status=Review.Status.PENDING)
    client.force_login(staff)
    resp = client.post(
        reverse("admin:reviews_review_changelist"),
        {
            "action": "publish_reviews",
            "_selected_action": [str(pending.pk)],
        },
        follow=True,
    )
    assert resp.status_code == 200
    pending.refresh_from_db()
    assert pending.status == Review.Status.PUBLISHED


def test_admin_bulk_publish_skips_already_terminal_invalid(client):
    """published → published is a no-op (counted as 0 transitioned, 0 skipped)."""
    staff = UserFactory(is_staff=True, is_superuser=True)
    pub = ReviewFactory(status=Review.Status.PUBLISHED)
    client.force_login(staff)
    resp = client.post(
        reverse("admin:reviews_review_changelist"),
        {"action": "publish_reviews", "_selected_action": [str(pub.pk)]},
        follow=True,
    )
    msgs = [str(m) for m in resp.context["messages"]]
    assert any("0 review" in m for m in msgs)
    pub.refresh_from_db()
    assert pub.status == Review.Status.PUBLISHED


def test_admin_bulk_hide_action(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    pub = ReviewFactory(status=Review.Status.PUBLISHED)
    client.force_login(staff)
    client.post(
        reverse("admin:reviews_review_changelist"),
        {"action": "hide_reviews", "_selected_action": [str(pub.pk)]},
    )
    pub.refresh_from_db()
    assert pub.status == Review.Status.HIDDEN
