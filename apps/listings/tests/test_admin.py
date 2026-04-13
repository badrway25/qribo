import pytest
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.listings.factories import ListingFactory
from apps.listings.models import Listing

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    client.force_login(staff)
    return client


def test_listing_admin_changelist_accessible(staff_client):
    ListingFactory(title_en="Henna Package")
    resp = staff_client.get(reverse("admin:listings_listing_changelist"))
    assert resp.status_code == 200
    assert b"Henna Package" in resp.content


def test_listing_admin_changelist_filters_by_state(staff_client):
    ListingFactory(title_en="Draft One", state=Listing.State.DRAFT)
    ListingFactory(title_en="Published One", state=Listing.State.PUBLISHED)
    url = (
        reverse("admin:listings_listing_changelist")
        + "?state__exact=published"
    )
    resp = staff_client.get(url)
    assert resp.status_code == 200
    assert b"Published One" in resp.content
    assert b"Draft One" not in resp.content


def test_listing_admin_add_form_accessible(staff_client):
    resp = staff_client.get(reverse("admin:listings_listing_add"))
    assert resp.status_code == 200


def test_listing_image_admin_changelist_accessible(staff_client):
    resp = staff_client.get(reverse("admin:listings_listingimage_changelist"))
    assert resp.status_code == 200


def test_listing_admin_non_staff_blocked(client):
    client.force_login(UserFactory())
    resp = client.get(reverse("admin:listings_listing_changelist"))
    assert resp.status_code in (302, 403)
