"""M6.5 — i18n foundation tests.

Exercises:
- LANGUAGE_CODE / LANGUAGES wiring
- `apps.core.utils.localised` fallback chain (active → fr → en → any)
- TaxonomyNode and Listing properties resolve through the helper
- Language switcher endpoint flips the cookie + survives GET-after-POST
- Public pages still render under fr / ar / en
"""
import pytest
from django.conf import settings
from django.urls import reverse
from django.utils import translation

from apps.core.utils import DEFAULT_LANGS, localised
from apps.listings.factories import ListingFactory
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
def test_default_language_is_french():
    assert settings.LANGUAGE_CODE == "fr"


def test_supported_languages_are_five():
    codes = [c for c, _ in settings.LANGUAGES]
    assert codes == ["fr", "it", "ar", "en", "es"]


def test_lang_codes_constant_matches_languages():
    codes = tuple(c for c, _ in settings.LANGUAGES)
    assert settings.LANG_CODES == codes


def test_rtl_languages_includes_arabic():
    assert "ar" in settings.RTL_LANGUAGES


def test_locale_middleware_is_installed():
    assert "django.middleware.locale.LocaleMiddleware" in settings.MIDDLEWARE
    # And ordered after Session and before Common.
    idx = settings.MIDDLEWARE.index("django.middleware.locale.LocaleMiddleware")
    sess = settings.MIDDLEWARE.index("django.contrib.sessions.middleware.SessionMiddleware")
    common = settings.MIDDLEWARE.index("django.middleware.common.CommonMiddleware")
    assert sess < idx < common


# ---------------------------------------------------------------------------
# `localised()` helper — pure unit tests
# ---------------------------------------------------------------------------
class _Bag:
    """Stand-in struct supporting per-language `<field>_<lang>` attributes."""
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def test_localised_returns_active_language_when_present():
    bag = _Bag(name_fr="Mariage", name_en="Wedding", name_ar="", name_it="", name_es="")
    with translation.override("fr"):
        assert localised(bag, "name") == "Mariage"


def test_localised_falls_back_to_french_when_active_is_empty():
    bag = _Bag(name_fr="Mariage", name_en="Wedding", name_ar="", name_it="", name_es="")
    with translation.override("es"):
        assert localised(bag, "name") == "Mariage"


def test_localised_falls_back_to_english_when_french_is_empty():
    bag = _Bag(name_fr="", name_en="Wedding", name_ar="", name_it="", name_es="")
    with translation.override("es"):
        assert localised(bag, "name") == "Wedding"


def test_localised_falls_back_to_any_non_empty_when_fr_and_en_empty():
    bag = _Bag(name_fr="", name_en="", name_ar="نكاح", name_it="", name_es="")
    with translation.override("es"):
        assert localised(bag, "name") == "نكاح"


def test_localised_returns_empty_when_all_empty():
    bag = _Bag(name_fr="", name_en="", name_ar="", name_it="", name_es="")
    with translation.override("fr"):
        assert localised(bag, "name") == ""


def test_localised_handles_unknown_active_language():
    """An unconfigured `de` request still returns something via the fr/en fallback."""
    bag = _Bag(name_fr="Mariage", name_en="Wedding", name_ar="", name_it="", name_es="")
    with translation.override("de"):
        assert localised(bag, "name") == "Mariage"


def test_localised_respects_custom_langs_subset():
    bag = _Bag(name_en="Only EN")
    with translation.override("fr"):
        assert localised(bag, "name", langs=("en",)) == "Only EN"


# ---------------------------------------------------------------------------
# Model integration — TaxonomyNode + Listing resolve through `localised`
# ---------------------------------------------------------------------------
def test_event_name_returns_active_language():
    event = Event.objects.create(
        name_en="Wedding", name_fr="Mariage", name_it="Matrimonio",
        name_ar="زواج", name_es="Boda",
    )
    with translation.override("it"):
        assert event.name == "Matrimonio"
    with translation.override("es"):
        assert event.name == "Boda"
    with translation.override("ar"):
        assert event.name == "زواج"


def test_event_name_falls_back_when_active_lang_empty():
    """Active lang empty → French; French empty → English; etc."""
    event = Event.objects.create(name_en="Wedding", name_fr="Mariage")
    with translation.override("es"):
        assert event.name == "Mariage"
    with translation.override("it"):
        assert event.name == "Mariage"


def test_category_description_uses_localised():
    cat = Category.objects.create(
        name_en="Food", description_en="EN body", description_fr="Corps FR",
    )
    with translation.override("fr"):
        assert cat.description == "Corps FR"
    with translation.override("es"):
        assert cat.description == "Corps FR"


def test_listing_title_uses_localised():
    listing = ListingFactory(
        title_en="Wedding Cakes", title_fr="Gâteaux de mariage",
        title_it="Torte di matrimonio",
    )
    with translation.override("it"):
        assert listing.title == "Torte di matrimonio"
    with translation.override("es"):
        # Falls through to French.
        assert listing.title == "Gâteaux de mariage"
    with translation.override("ar"):
        # ar empty → fr present → returns French.
        assert listing.title == "Gâteaux de mariage"


def test_models_use_5_lang_constant():
    assert Event.LANGS == DEFAULT_LANGS
    assert Category.LANGS == DEFAULT_LANGS
    from apps.listings.models import Listing
    assert Listing.LANGS == DEFAULT_LANGS


# ---------------------------------------------------------------------------
# Seed populates 5-language values
# ---------------------------------------------------------------------------
def test_seed_populates_five_languages_for_known_event():
    from django.core.management import call_command
    call_command("seed_taxonomy")
    wedding = Event.objects.get(slug="wedding")
    assert wedding.name_fr == "Mariage"
    assert wedding.name_it == "Matrimonio"
    assert wedding.name_ar == "زواج"
    assert wedding.name_en == "Wedding"
    assert wedding.name_es == "Boda"


def test_seed_populates_five_languages_for_known_category():
    from django.core.management import call_command
    call_command("seed_taxonomy")
    food = Category.objects.get(slug="food-and-catering")
    assert food.name_fr == "Alimentation et traiteur"
    assert food.name_it == "Cibo e catering"
    assert food.name_ar == "طعام وتموين"
    assert food.name_en == "Food & Catering"
    assert food.name_es == "Comida y catering"


def test_seed_idempotent_with_5_lang_payload():
    """Re-running the seed must not duplicate or drift."""
    from django.core.management import call_command
    call_command("seed_taxonomy")
    e_count = Event.objects.count()
    c_count = Category.objects.count()
    call_command("seed_taxonomy")
    assert Event.objects.count() == e_count
    assert Category.objects.count() == c_count


# ---------------------------------------------------------------------------
# Language switcher endpoint
# ---------------------------------------------------------------------------
def test_set_language_endpoint_exists(client):
    """`django.conf.urls.i18n` is mounted under /i18n/."""
    url = reverse("set_language")
    assert url == "/i18n/setlang/"


def test_language_switcher_changes_active_language(client, settings):
    # Default language is French — override the conftest's default-to-EN.
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "fr"
    resp1 = client.get("/")
    assert b'<html lang="fr"' in resp1.content

    # Switch to Italian via the canonical Django endpoint.
    resp2 = client.post(
        reverse("set_language"),
        {"language": "it", "next": "/"},
    )
    assert resp2.status_code == 302

    # Subsequent requests render in Italian.
    resp3 = client.get("/")
    assert b'<html lang="it"' in resp3.content


def test_language_switcher_arabic_sets_rtl(client):
    client.post(reverse("set_language"), {"language": "ar", "next": "/"})
    resp = client.get("/")
    assert b'<html lang="ar"' in resp.content
    assert b'dir="rtl"' in resp.content


def test_language_switcher_widget_in_header(client):
    """Header renders the switcher form on every page."""
    resp = client.get("/")
    assert resp.status_code == 200
    assert b'action="/i18n/setlang/"' in resp.content


# ---------------------------------------------------------------------------
# Public pages render under multiple languages
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("lang", ["fr", "ar", "en"])
def test_home_renders_under_each_language(client, lang):
    client.post(reverse("set_language"), {"language": lang, "next": "/"})
    resp = client.get("/")
    assert resp.status_code == 200


@pytest.mark.parametrize("lang", ["fr", "ar", "en"])
def test_event_list_renders_under_each_language(client, lang):
    Event.objects.create(name_en="Wedding")
    client.post(reverse("set_language"), {"language": lang, "next": "/"})
    resp = client.get(reverse("taxonomy:event_list"))
    assert resp.status_code == 200


def test_event_detail_renders_french_name_under_french(client):
    """Smoke: with active=fr and a French name set, the page shows it."""
    Event.objects.create(name_en="Wedding", name_fr="Mariage Test")
    client.post(reverse("set_language"), {"language": "fr", "next": "/"})
    resp = client.get("/events/wedding/")
    assert resp.status_code == 200
    assert b"Mariage Test" in resp.content


def test_event_detail_falls_back_to_english_when_active_lang_empty(client):
    """An Italian visitor on an event with only English populated should see
    English (after the fr-then-en fallback)."""
    Event.objects.create(name_en="OnlyEnglish", slug="only-english")
    client.post(reverse("set_language"), {"language": "it", "next": "/"})
    resp = client.get("/events/only-english/")
    assert resp.status_code == 200
    assert b"OnlyEnglish" in resp.content
