"""M8.7 — imagery, EUR, taxonomy expansion, practical-info tests."""
from __future__ import annotations

import pytest
from django.core.management import call_command

from apps.common.templatetags.imagery import topic_image
from apps.listings.factories import ListingFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.taxonomy.models import Category

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — Imagery resolution for new families
# ---------------------------------------------------------------------------
def test_islamic_books_families_resolve_to_education_photos():
    """M13 splits ``islamic-books`` onto its own dedicated shot so the
    category tile no longer collides with ``education-and-faith`` on the
    library photo. Kids-oriented sub-families keep the child-reading-Quran
    photo — both Pexels, both dedicated."""
    assert "curated/education/islamic-books" in topic_image("islamic-books")
    assert "curated/education/child-quran" in topic_image("kids-islamic-books")
    assert "curated/education/child-quran" in topic_image("quran-stories")
    assert "curated/education/child-quran" in topic_image("prophet-stories")


def test_qaida_and_dua_resolve_to_study_photo():
    assert "curated/education/study" in topic_image("qaida-arabic-alphabet")
    assert "curated/education/study" in topic_image("dua-salah-learning")
    assert "curated/education/study" in topic_image("salah-learning")


def test_quran_milestones_route_to_child_quran_photo():
    """M11.8 moves milestone celebrations to the dedicated child+Quran
    Pexels photo. It reads literally as an achievement — more specific
    than the library shelves and impossible to mistake for study time."""
    assert "curated/education/child-quran" in topic_image("khatm-celebration")
    assert "curated/education/child-quran" in topic_image("hifz-celebration")
    assert "curated/education/child-quran" in topic_image("ijazah-celebration")


def test_prayer_essentials_resolves_to_devotion_photos():
    """M11.8: prayer-rugs keep the real rug shot; tasbih keeps the close-up;
    the rehal/quran-holder slug moves to the child-on-rehal photo — more
    literal than the lantern SVG."""
    assert "curated/devotion/prayer-rug" in topic_image("prayer-rugs")
    assert "curated/devotion/tasbih" in topic_image("tasbih-dhikr")
    assert "curated/education/child-quran" in topic_image("quran-holders-rehal")


def test_quran_tutors_resolves_to_study_photo():
    """Tutoring is studying together — gets the study photo."""
    assert "curated/education/study" in topic_image("quran-tutors")
    assert "curated/education/study" in topic_image("arabic-tutors")


# ---------------------------------------------------------------------------
# B — EUR defaults remain locked
# ---------------------------------------------------------------------------
def test_listing_factory_default_currency_is_eur():
    assert ListingFactory.build().currency_code == "EUR"


def test_listing_field_default_is_eur():
    assert Listing._meta.get_field("currency_code").default == "EUR"


# ---------------------------------------------------------------------------
# C — New taxonomy categories seeded
# ---------------------------------------------------------------------------
def test_islamic_books_taxonomy_seeded():
    call_command("seed_taxonomy")
    assert Category.objects.filter(slug="islamic-books", parent__isnull=True).exists()
    for slug in (
        "kids-islamic-books",
        "quran-stories",
        "prophet-stories",
        "ramadan-activity-books",
        "qaida-arabic-alphabet",
        "dua-salah-learning",
    ):
        assert Category.objects.filter(slug=slug, parent__slug="islamic-books").exists(), slug


def test_prayer_essentials_taxonomy_seeded():
    call_command("seed_taxonomy")
    parent = Category.objects.get(slug="prayer-essentials-cat")
    assert parent.parent is None
    for slug in (
        "prayer-rugs",
        "prayer-clothes",
        "tasbih-dhikr",
        "quran-holders-rehal",
        "islamic-gift-sets",
    ):
        assert Category.objects.filter(slug=slug, parent=parent).exists(), slug


def test_additional_children_attached_to_existing_parents():
    call_command("seed_taxonomy")
    assert Category.objects.filter(
        slug="imam-officiant-services", parent__slug="events-and-entertainment"
    ).exists()
    assert Category.objects.filter(
        slug="prayer-space-setup", parent__slug="events-and-entertainment"
    ).exists()
    assert Category.objects.filter(
        slug="dessert-table-specialists", parent__slug="food-and-catering"
    ).exists()
    assert Category.objects.filter(
        slug="kids-modest-wear", parent__slug="clothing-and-attire"
    ).exists()
    assert Category.objects.filter(
        slug="umrah-essentials", parent__slug="travel-and-logistics"
    ).exists()


def test_taxonomy_seed_remains_idempotent_after_m87():
    """Re-running the seed must not create duplicate rows."""
    call_command("seed_taxonomy")
    n1 = Category.objects.count()
    call_command("seed_taxonomy")
    n2 = Category.objects.count()
    assert n1 == n2


# ---------------------------------------------------------------------------
# D — Practical provider info
# ---------------------------------------------------------------------------
def test_practical_info_fields_default_safely():
    p = ProviderProfileFactory.build()
    assert p.opening_hours == ""
    assert p.appointment_only is False
    assert p.lead_time_days is None
    assert p.minimum_notice_days is None
    assert p.typical_response_hours is None
    assert p.women_only_service is False


def test_response_time_label_buckets():
    p = ProviderProfileFactory.build(typical_response_hours=2)
    assert "Fast" in p.response_time_label
    p.typical_response_hours = 8
    assert "Same day" in p.response_time_label
    p.typical_response_hours = 24
    assert "Next day" in p.response_time_label
    p.typical_response_hours = 48
    assert "2 days" in p.response_time_label
    p.typical_response_hours = 96
    assert "few days" in p.response_time_label.lower()


def test_response_time_label_returns_none_when_unset():
    p = ProviderProfileFactory.build()
    assert p.response_time_label is None


def test_has_practical_info_truthy_when_any_field_set():
    p = ProviderProfileFactory.build()
    assert p.has_practical_info is False
    p.opening_hours = "Mon–Fri"
    assert p.has_practical_info is True


def test_provider_public_page_renders_practical_info_when_set(client):
    p = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
        opening_hours="Mon–Sat 9–18",
        appointment_only=True,
        lead_time_days=14,
        women_only_service=True,
    )
    resp = client.get(p.get_absolute_url())
    assert resp.status_code == 200
    body = resp.content.decode()
    assert "Good to know" in body
    assert "Mon&#x2013;Sat 9&#x2013;18" in body or "Mon–Sat 9–18" in body
    assert "Appointment only" in body
    assert "Women-only service" in body


def test_provider_public_page_omits_practical_block_when_empty(client):
    p = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED,
    )
    resp = client.get(p.get_absolute_url())
    assert resp.status_code == 200
    assert b"Good to know" not in resp.content
