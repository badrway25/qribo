import pytest
from django.urls import reverse

from apps.accounts.factories import UserFactory
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client(client):
    staff = UserFactory(is_staff=True, is_superuser=True)
    client.force_login(staff)
    return client


def test_event_admin_changelist_accessible(staff_client):
    Event.objects.create(name_en="Wedding")
    resp = staff_client.get(reverse("admin:taxonomy_event_changelist"))
    assert resp.status_code == 200
    assert b"Wedding" in resp.content


def test_category_admin_changelist_accessible(staff_client):
    Category.objects.create(name_en="Food", applies_to=Category.AppliesTo.BOTH)
    resp = staff_client.get(reverse("admin:taxonomy_category_changelist"))
    assert resp.status_code == 200
    assert b"Food" in resp.content


def test_event_admin_add_form_accessible(staff_client):
    resp = staff_client.get(reverse("admin:taxonomy_event_add"))
    assert resp.status_code == 200


def test_category_admin_add_form_accessible(staff_client):
    resp = staff_client.get(reverse("admin:taxonomy_category_add"))
    assert resp.status_code == 200


def test_event_admin_search_works(staff_client):
    Event.objects.create(name_en="Nikah", name_ar="نكاح")
    Event.objects.create(name_en="Aqiqah")
    url = reverse("admin:taxonomy_event_changelist") + "?q=Nikah"
    resp = staff_client.get(url)
    assert resp.status_code == 200
    assert b"Nikah" in resp.content
