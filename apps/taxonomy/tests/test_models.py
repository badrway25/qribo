import pytest
from django.db import IntegrityError
from django.utils import translation

from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Slug behaviour
# ---------------------------------------------------------------------------
def test_event_slug_auto_generated_from_name_en():
    event = Event.objects.create(name_en="Nikah")
    assert event.slug == "nikah"


def test_event_slug_collisions_are_resolved():
    Event.objects.create(name_en="Henna Night")
    second = Event.objects.create(name_en="Henna Night")
    third = Event.objects.create(name_en="Henna Night")
    assert second.slug == "henna-night-2"
    assert third.slug == "henna-night-3"


def test_explicit_slug_is_respected():
    event = Event.objects.create(slug="my-custom", name_en="Something Else")
    assert event.slug == "my-custom"


def test_duplicate_explicit_slug_raises():
    Event.objects.create(slug="unique-slug", name_en="A")
    with pytest.raises(IntegrityError):
        Event.objects.create(slug="unique-slug", name_en="B")


def test_event_and_category_slugs_do_not_collide():
    """Each model has its own slug namespace — same text is fine across models."""
    Event.objects.create(slug="wedding", name_en="Wedding")
    Category.objects.create(slug="wedding", name_en="Wedding")  # should not raise


# ---------------------------------------------------------------------------
# Hierarchy
# ---------------------------------------------------------------------------
def test_event_group_child_relationship():
    wedding = Event.objects.create(name_en="Wedding")
    nikah = Event.objects.create(name_en="Nikah", group=wedding)
    assert nikah.is_group is False
    assert wedding.is_group is True
    assert list(wedding.children.all()) == [nikah]


def test_category_parent_child_relationship():
    food = Category.objects.create(name_en="Food")
    sweets = Category.objects.create(name_en="Sweets", parent=food)
    assert sweets.is_top_level is False
    assert food.is_top_level is True
    assert list(food.children.all()) == [sweets]


# ---------------------------------------------------------------------------
# i18n: name / description properties
# ---------------------------------------------------------------------------
def test_name_falls_back_to_english_when_translation_missing():
    event = Event.objects.create(name_en="Wedding", name_ar="")
    with translation.override("ar"):
        assert event.name == "Wedding"


def test_name_prefers_active_language_when_present():
    event = Event.objects.create(name_en="Wedding", name_ar="زواج", name_fr="Mariage")
    with translation.override("ar"):
        assert event.name == "زواج"
    with translation.override("fr"):
        assert event.name == "Mariage"
    with translation.override("en"):
        assert event.name == "Wedding"


def test_category_applies_to_defaults_to_both():
    category = Category.objects.create(name_en="Misc")
    assert category.applies_to == Category.AppliesTo.BOTH


# ---------------------------------------------------------------------------
# Ordering
# ---------------------------------------------------------------------------
def test_default_ordering_by_order_then_name():
    Event.objects.create(name_en="B", order=1)
    Event.objects.create(name_en="A", order=1)
    Event.objects.create(name_en="C", order=0)
    names = list(Event.objects.values_list("name_en", flat=True))
    assert names == ["C", "A", "B"]
