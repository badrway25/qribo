import pytest
from django.db import IntegrityError
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.favorites.factories import FavoriteFactory
from apps.favorites.models import Favorite
from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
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
# Model
# ---------------------------------------------------------------------------
def test_unique_constraint_on_user_listing_pair():
    user = UserFactory()
    listing = ListingFactory()
    Favorite.objects.create(user=user, listing=listing)
    with pytest.raises(IntegrityError):
        Favorite.objects.create(user=user, listing=listing)


def test_str_includes_user_and_listing():
    fav = FavoriteFactory(user=UserFactory(email="x@example.com"))
    s = str(fav)
    assert "x@example.com" in s
    assert fav.listing.title_en in s


# ---------------------------------------------------------------------------
# Toggle endpoint — auth, idempotency, on/off
# ---------------------------------------------------------------------------
def test_toggle_requires_login(client):
    listing = ListingFactory()
    resp = client.post(reverse("favorites:toggle", kwargs={"slug": listing.slug}))
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url
    assert Favorite.objects.count() == 0


def test_toggle_get_not_allowed(client):
    user = UserFactory()
    listing = ListingFactory()
    client.force_login(user)
    resp = client.get(reverse("favorites:toggle", kwargs={"slug": listing.slug}))
    assert resp.status_code == 405


def test_toggle_creates_favorite_first_time(client):
    user = UserFactory()
    listing = ListingFactory()
    client.force_login(user)
    resp = client.post(reverse("favorites:toggle", kwargs={"slug": listing.slug}))
    assert resp.status_code == 302
    assert Favorite.objects.filter(user=user, listing=listing).exists()


def test_toggle_removes_favorite_second_time(client):
    user = UserFactory()
    listing = ListingFactory()
    FavoriteFactory(user=user, listing=listing)
    client.force_login(user)
    resp = client.post(reverse("favorites:toggle", kwargs={"slug": listing.slug}))
    assert resp.status_code == 302
    assert Favorite.objects.filter(user=user, listing=listing).count() == 0


def test_toggle_is_idempotent_back_to_off(client):
    """on, off, on, off — final state is off, no duplicates ever."""
    user = UserFactory()
    listing = ListingFactory()
    client.force_login(user)
    url = reverse("favorites:toggle", kwargs={"slug": listing.slug})
    for _ in range(4):
        client.post(url)
    assert Favorite.objects.filter(user=user, listing=listing).count() == 0


def test_toggle_404_for_unknown_slug(client):
    client.force_login(UserFactory())
    resp = client.post(reverse("favorites:toggle", kwargs={"slug": "nope"}))
    assert resp.status_code == 404


def test_toggle_redirects_to_next_when_provided(client):
    user = UserFactory()
    listing = ListingFactory()
    client.force_login(user)
    resp = client.post(
        reverse("favorites:toggle", kwargs={"slug": listing.slug}),
        {"next": "/me/favorites/"},
    )
    assert resp.status_code == 302
    assert resp.url == "/me/favorites/"


# ---------------------------------------------------------------------------
# /me/favorites/ list view
# ---------------------------------------------------------------------------
def test_my_favorites_requires_login(client):
    resp = client.get("/me/favorites/")
    assert resp.status_code == 302
    assert "/accounts/login/" in resp.url


def test_my_favorites_lists_publicly_visible_listings(client):
    user = UserFactory()
    listing = _publish(ListingFactory(title_en="Visible Fave"))
    FavoriteFactory(user=user, listing=listing)
    client.force_login(user)
    resp = client.get("/me/favorites/")
    assert resp.status_code == 200
    assert b"Visible Fave" in resp.content


def test_my_favorites_hides_listings_no_longer_public(client):
    """Historical Favorite rows can outlive a listing's public visibility.
    The favorites page should silently skip them so the user never sees a
    broken link or a 'forbidden' tile."""
    user = UserFactory()
    visible = _publish(ListingFactory(title_en="Still Visible"))
    draft_listing = ListingFactory(title_en="Now Hidden Draft")
    archived_listing = _publish(ListingFactory(title_en="Now Hidden Archived"))
    archived_listing.transition_to(Listing.State.ARCHIVED)
    FavoriteFactory(user=user, listing=visible)
    FavoriteFactory(user=user, listing=draft_listing)
    FavoriteFactory(user=user, listing=archived_listing)

    client.force_login(user)
    resp = client.get("/me/favorites/")
    assert resp.status_code == 200
    assert b"Still Visible" in resp.content
    assert b"Now Hidden Draft" not in resp.content
    assert b"Now Hidden Archived" not in resp.content


def test_my_favorites_only_shows_own_favorites(client):
    me = UserFactory()
    other = UserFactory()
    mine_listing = _publish(ListingFactory(title_en="Mine Fave"))
    theirs_listing = _publish(ListingFactory(title_en="Theirs Fave"))
    FavoriteFactory(user=me, listing=mine_listing)
    FavoriteFactory(user=other, listing=theirs_listing)
    client.force_login(me)
    resp = client.get("/me/favorites/")
    assert b"Mine Fave" in resp.content
    assert b"Theirs Fave" not in resp.content


def test_my_favorites_empty_state(client):
    client.force_login(UserFactory())
    resp = client.get("/me/favorites/")
    assert resp.status_code == 200
    assert b"No favorites yet" in resp.content


# ---------------------------------------------------------------------------
# Heart button rendering on the public listing page
# ---------------------------------------------------------------------------
def test_listing_detail_shows_heart_for_authenticated_user(client):
    user = UserFactory()
    listing = _publish(ListingFactory())
    client.force_login(user)
    resp = client.get(listing.get_absolute_url())
    assert resp.status_code == 200
    assert reverse("favorites:toggle", kwargs={"slug": listing.slug}).encode() in resp.content


def test_listing_detail_omits_heart_for_anonymous(client):
    listing = _publish(ListingFactory())
    resp = client.get(listing.get_absolute_url())
    assert resp.status_code == 200
    # No favorite-toggle form for anonymous viewers.
    assert reverse("favorites:toggle", kwargs={"slug": listing.slug}).encode() not in resp.content


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------
def test_favorite_admin_changelist_accessible(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    FavoriteFactory()
    client.force_login(staff)
    resp = client.get(reverse("admin:favorites_favorite_changelist"))
    assert resp.status_code == 200
