import pytest
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    client.force_login(staff)
    return client


def test_admin_changelist_accessible(staff_client):
    ProviderProfileFactory(business_name="Eid Gift Boxes")
    resp = staff_client.get(reverse("admin:providers_providerprofile_changelist"))
    assert resp.status_code == 200
    assert b"Eid Gift Boxes" in resp.content


def test_admin_changelist_filters_by_state(staff_client):
    ProviderProfileFactory(
        business_name="Approved Biz",
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    ProviderProfileFactory(
        business_name="Pending Biz",
        verification_state=ProviderProfile.VerificationState.PENDING,
    )
    url = (
        reverse("admin:providers_providerprofile_changelist")
        + "?verification_state__exact=approved"
    )
    resp = staff_client.get(url)
    assert resp.status_code == 200
    assert b"Approved Biz" in resp.content
    assert b"Pending Biz" not in resp.content


def test_admin_search_by_email(staff_client):
    user = UserFactory(email="findable@example.com")
    ProviderProfileFactory(user=user, business_name="Searchable Biz")
    url = (
        reverse("admin:providers_providerprofile_changelist")
        + "?q=findable@example.com"
    )
    resp = staff_client.get(url)
    assert resp.status_code == 200
    assert b"Searchable Biz" in resp.content


def test_admin_add_form_accessible(staff_client):
    resp = staff_client.get(reverse("admin:providers_providerprofile_add"))
    assert resp.status_code == 200


def test_admin_non_staff_blocked(client):
    # Regular authenticated user should not reach provider admin.
    client.force_login(UserFactory())
    resp = client.get(reverse("admin:providers_providerprofile_changelist"))
    # Django admin redirects to admin login for non-staff users.
    assert resp.status_code in (302, 403)
