import pytest
from django.core.management import call_command

from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


def _counts() -> tuple[int, int]:
    return Event.objects.count(), Category.objects.count()


def test_seed_populates_events_and_categories():
    call_command("seed_taxonomy")
    events, categories = _counts()
    assert events > 0
    assert categories > 0


def test_seed_is_idempotent():
    call_command("seed_taxonomy")
    first = _counts()
    call_command("seed_taxonomy")
    second = _counts()
    call_command("seed_taxonomy")
    third = _counts()
    assert first == second == third


def test_seed_creates_expected_event_hierarchy():
    call_command("seed_taxonomy")
    wedding = Event.objects.get(slug="wedding")
    assert wedding.is_group
    assert wedding.name_ar == "زواج"
    child_slugs = set(wedding.children.values_list("slug", flat=True))
    assert {"nikah", "walima"}.issubset(child_slugs)


def test_seed_creates_expected_category_hierarchy():
    call_command("seed_taxonomy")
    food = Category.objects.get(slug="food-and-catering")
    assert food.is_top_level
    assert food.applies_to == Category.AppliesTo.BOTH
    child_slugs = set(food.children.values_list("slug", flat=True))
    assert {"sweets-and-desserts", "full-catering"}.issubset(child_slugs)


def test_seed_propagates_applies_to_from_parent_to_children():
    """Sub-categories inherit their parent's applies_to — an MVP convention
    that keeps the admin hint consistent within a branch."""
    call_command("seed_taxonomy")
    clothing_children = Category.objects.filter(parent__slug="clothing-and-attire")
    assert clothing_children.exists()
    assert all(c.applies_to == Category.AppliesTo.PRODUCT for c in clothing_children)


def test_seed_updates_edited_fields_back_to_source_of_truth():
    """Seed is authoritative — an admin edit gets overwritten on next run,
    which is the intended behaviour for MVP seed data."""
    call_command("seed_taxonomy")
    wedding = Event.objects.get(slug="wedding")
    wedding.name_en = "Edited Locally"
    wedding.save()
    call_command("seed_taxonomy")
    wedding.refresh_from_db()
    assert wedding.name_en == "Wedding"
