"""M9.15 — imagery curation tests.

These tests lock in the M9.15 routing decisions: new mosque photo for
prayer/umrah/hajj/imam families; differentiated Eid Fitr vs Eid Adha.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command

from apps.common.templatetags.imagery import topic_image
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — New curated asset lives on disk
# ---------------------------------------------------------------------------
def test_mosque_photo_shipped():
    base = Path(settings.BASE_DIR) / "static" / "img" / "curated"
    assert (base / "architecture" / "mosque.jpg").is_file()


# ---------------------------------------------------------------------------
# B — Prayer / Hajj / Umrah / Imam all route to the mosque photo
# ---------------------------------------------------------------------------
def test_prayer_essentials_routes_to_devotion_imagery():
    """M9.2 replaces the M9.15 mosque/architecture hero with a real
    prayer-rug Pexels photo — kept in M11.8 for the exact category.
    ``prayer-space-setup`` now resolves via the family rule to prayer-rug
    via substring match on ``prayer-space``."""
    assert "devotion/prayer-rug" in topic_image("prayer-essentials-cat")
    assert "devotion/prayer-rug" in topic_image("prayer-space-setup")


def test_umrah_hajj_essentials_route_to_kaaba():
    """M11.8 moves ``hajj-preparation`` / ``umrah-preparation`` to the
    real Pexels pilgrims-in-Ihram photo (more about the journey than the
    Kaaba silhouette). ``hajj-and-umrah`` top-level stays pointing at
    the pilgrims photo. ``hajj-essentials`` + ``umrah-essentials`` keep
    the Kaaba trust signal for the pilgrim-kit shopper."""
    assert "devotion/kaaba" in topic_image("umrah-essentials")
    assert "devotion/kaaba" in topic_image("hajj-essentials")
    assert "travel/pilgrims-ihram" in topic_image("hajj-and-umrah")
    assert "travel/pilgrims-ihram" in topic_image("hajj-preparation")
    assert "travel/pilgrims-ihram" in topic_image("umrah-preparation")


def test_imam_officiant_routes_to_imam_reciter_photo():
    """M9.2: real imam-on-minbar photo replaces the generic mosque hero."""
    assert "devotion/imam-reciter" in topic_image("imam-officiant-services")
    assert "devotion/imam-reciter" in topic_image("imam")


# ---------------------------------------------------------------------------
# C — Eid Fitr vs Eid Adha are now differentiated
# ---------------------------------------------------------------------------
def test_eid_al_fitr_uses_arabian_tea():
    """M11.8 gives Eid al-Fitr its own explicit shot — the Arabian tea
    still-life — instead of sharing the generic celebration photo with
    every other event hub."""
    assert "eid/arabian-tea" in topic_image("eid-al-fitr")


def test_eid_al_adha_now_routes_to_qurbani_lamb():
    """M11.8 upgrades Eid al-Adha from the shared mezze photo to a
    dedicated qurbani-lamb still-life so the two Eids read distinctly."""
    assert "eid/qurbani-lamb" in topic_image("eid-al-adha")


def test_eid_subtype_slugs_diversify():
    # eid-gifts gets the real Pexels Eid gift boxes; eid-sweets keeps the
    # samosa photo for the dessert-coded subfamily.
    assert "gifts/eid-boxes" in topic_image("eid-gifts")
    assert "food/samosa" in topic_image("eid-sweets")


# ---------------------------------------------------------------------------
# D — No more than 2 top-level categories should collapse onto the same image
# ---------------------------------------------------------------------------
def test_top_level_category_images_are_reasonably_diverse():
    """With the seed taxonomy loaded, re-check that the 10 top-level
    categories don't share a single hero image across 3+ rows."""
    call_command("seed_taxonomy")
    from collections import Counter
    parents = Category.objects.filter(parent__isnull=True, is_active=True)
    imgs = Counter(topic_image(c.slug) for c in parents)
    for path, n in imgs.items():
        assert n <= 2, f"{path} repeats {n}× across top-level categories"


# ---------------------------------------------------------------------------
# E — Event group diversity
# ---------------------------------------------------------------------------
def test_event_groups_have_diverse_imagery():
    call_command("seed_taxonomy")
    from collections import Counter
    groups = Event.objects.filter(group__isnull=True, is_active=True)
    imgs = Counter(topic_image(g.slug) for g in groups)
    # Before M9.15, Eid-al-Fitr + Eid-al-Adha both used celebration.jpg.
    # After M9.15, they diverge, so we expect each image used ≤2×.
    for path, n in imgs.items():
        assert n <= 2, f"{path} repeats {n}× across event groups"
