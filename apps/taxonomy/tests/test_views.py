import pytest
from django.urls import reverse

from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


@pytest.fixture
def wedding_tree():
    wedding = Event.objects.create(name_en="Wedding", name_ar="زواج")
    nikah = Event.objects.create(name_en="Nikah", group=wedding)
    walima = Event.objects.create(name_en="Walima", group=wedding)
    return wedding, nikah, walima


@pytest.fixture
def food_tree():
    food = Category.objects.create(name_en="Food", applies_to=Category.AppliesTo.BOTH)
    sweets = Category.objects.create(
        name_en="Sweets", parent=food, applies_to=Category.AppliesTo.BOTH
    )
    return food, sweets


# ---------------------------------------------------------------------------
# Event pages
# ---------------------------------------------------------------------------
def test_event_list_renders(client, wedding_tree):
    wedding, nikah, _ = wedding_tree
    resp = client.get(reverse("taxonomy:event_list"))
    assert resp.status_code == 200
    assert b"Wedding" in resp.content
    # Child event listed under its group
    assert b"Nikah" in resp.content


def test_event_detail_renders_for_group(client, wedding_tree):
    wedding, nikah, walima = wedding_tree
    resp = client.get(wedding.get_absolute_url())
    assert resp.status_code == 200
    assert b"Wedding" in resp.content
    assert b"Nikah" in resp.content
    assert b"Walima" in resp.content


def test_event_detail_renders_for_child(client, wedding_tree):
    _, nikah, _ = wedding_tree
    resp = client.get(nikah.get_absolute_url())
    assert resp.status_code == 200
    assert b"Nikah" in resp.content
    # Empty-state listing placeholder should be present.
    assert b"Listings" in resp.content


def test_event_detail_404_for_inactive(client):
    hidden = Event.objects.create(name_en="Hidden", is_active=False)
    resp = client.get(hidden.get_absolute_url())
    assert resp.status_code == 404


def test_event_detail_404_for_unknown_slug(client):
    resp = client.get("/events/does-not-exist/")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Category pages
# ---------------------------------------------------------------------------
def test_category_list_renders(client, food_tree):
    food, sweets = food_tree
    resp = client.get(reverse("taxonomy:category_list"))
    assert resp.status_code == 200
    assert b"Food" in resp.content
    assert b"Sweets" in resp.content


def test_category_detail_renders_for_top_level(client, food_tree):
    food, sweets = food_tree
    resp = client.get(food.get_absolute_url())
    assert resp.status_code == 200
    assert b"Food" in resp.content
    assert b"Sweets" in resp.content


def test_category_detail_renders_for_sub(client, food_tree):
    _, sweets = food_tree
    resp = client.get(sweets.get_absolute_url())
    assert resp.status_code == 200
    assert b"Sweets" in resp.content


def test_category_detail_404_for_inactive(client):
    hidden = Category.objects.create(name_en="Hidden", is_active=False)
    resp = client.get(hidden.get_absolute_url())
    assert resp.status_code == 404
