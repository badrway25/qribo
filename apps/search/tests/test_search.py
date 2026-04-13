"""M7 — Search & Discovery tests."""
import pytest
from django.utils import translation

from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile
from apps.search.queries import (
    SCORE_DESCRIPTION,
    SCORE_PROVIDER_NAME,
    SCORE_TITLE_EXACT,
    SCORE_TITLE_PARTIAL,
    SearchParams,
    search_listings,
)
from apps.taxonomy.models import Category, Event

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _approved():
    return ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )


def _publish(listing: Listing, *, with_image: bool = True, with_cat: bool = True) -> Listing:
    if not listing.provider.is_approved:
        listing.provider.verification_state = ProviderProfile.VerificationState.APPROVED
        listing.provider.save()
    if with_cat and not listing.categories.exists():
        listing.categories.add(Category.objects.create(name_en=f"Cat {listing.pk}"))
    if with_image and not listing.images.exists():
        ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)
    listing.refresh_from_db()
    return listing


def _params(**kw) -> SearchParams:
    return SearchParams(**kw)


# ===========================================================================
# Free-text matching across all 5 languages
# ===========================================================================
@pytest.mark.parametrize(
    "lang, term",
    [
        ("en", "Wedding-EN-Marker"),
        ("fr", "Mariage-FR-Marker"),
        ("it", "Matrimonio-IT-Marker"),
        ("ar", "الزواج-AR-Marker"),
        ("es", "Boda-ES-Marker"),
    ],
)
def test_free_text_matches_title_in_each_language(lang, term):
    fields = {f"title_{lang}": term, "title_en": term if lang == "en" else "Generic EN"}
    listing = _publish(ListingFactory(**fields))
    qs = search_listings(_params(q=term))
    assert listing in qs


@pytest.mark.parametrize(
    "lang, term",
    [
        ("en", "EN-DESC-MATCH"),
        ("fr", "FR-DESC-MATCH"),
        ("it", "IT-DESC-MATCH"),
        ("ar", "AR-DESC-MATCH"),
        ("es", "ES-DESC-MATCH"),
    ],
)
def test_free_text_matches_description_in_each_language(lang, term):
    fields = {f"description_{lang}": f"Some long body containing {term} inside.",
              "title_en": "Anything"}
    listing = _publish(ListingFactory(**fields))
    qs = search_listings(_params(q=term))
    assert listing in qs


def test_free_text_matches_provider_business_name():
    provider = _approved()
    provider.business_name = "Halal-Catering-Marker"
    provider.save()
    listing = _publish(ListingFactory(provider=provider, title_en="Anything"))
    qs = search_listings(_params(q="Halal-Catering-Marker"))
    assert listing in qs


def test_free_text_matches_event_name_in_any_language():
    event = Event.objects.create(name_en="Wedding", name_fr="Marriage-FR-Test", slug="wed-x")
    listing = _publish(ListingFactory(title_en="Generic"))
    listing.events.add(event)
    qs = search_listings(_params(q="Marriage-FR-Test"))
    assert listing in qs


def test_free_text_matches_category_name_in_any_language():
    cat = Category.objects.create(name_en="Catering", name_es="Catering-ES-Marker", slug="cat-x")
    listing = _publish(ListingFactory(title_en="Generic"))
    listing.categories.add(cat)
    qs = search_listings(_params(q="Catering-ES-Marker"))
    assert listing in qs


def test_search_empty_query_returns_all_visible_listings():
    a = _publish(ListingFactory(title_en="A"))
    b = _publish(ListingFactory(title_en="B"))
    qs = search_listings(_params(q=""))
    assert {a, b}.issubset(set(qs))


# ===========================================================================
# Visibility invariant — no leakage
# ===========================================================================
def test_draft_listing_excluded():
    ListingFactory(title_en="DraftZ", state=Listing.State.DRAFT)
    qs = search_listings(_params(q="DraftZ"))
    assert qs.count() == 0


def test_archived_listing_excluded():
    p = _approved()
    listing = _publish(ListingFactory(provider=p, title_en="ArchZ"))
    listing.transition_to(Listing.State.ARCHIVED)
    qs = search_listings(_params(q="ArchZ"))
    assert qs.count() == 0


def test_published_but_pending_provider_excluded():
    """DB-forced edge case: a row that's `published` but whose provider is
    pending must still be invisible to search."""
    pending = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.PENDING
    )
    ListingFactory(
        provider=pending, title_en="HiddenZ", state=Listing.State.PUBLISHED
    )
    qs = search_listings(_params(q="HiddenZ"))
    assert qs.count() == 0


def test_published_but_suspended_provider_excluded():
    sus = ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.SUSPENDED
    )
    ListingFactory(
        provider=sus, title_en="SuspZ", state=Listing.State.PUBLISHED
    )
    qs = search_listings(_params(q="SuspZ"))
    assert qs.count() == 0


# ===========================================================================
# Facet narrowing
# ===========================================================================
def test_event_facet_narrows():
    event_a = Event.objects.create(name_en="EvtA", slug="evt-a")
    event_b = Event.objects.create(name_en="EvtB", slug="evt-b")
    in_a = _publish(ListingFactory(title_en="In-A"))
    in_a.events.add(event_a)
    in_b = _publish(ListingFactory(title_en="In-B"))
    in_b.events.add(event_b)
    qs = search_listings(_params(event_slugs=["evt-a"]))
    assert in_a in qs
    assert in_b not in qs


def test_category_facet_narrows():
    cat_a = Category.objects.create(name_en="CatA", slug="cat-a")
    cat_b = Category.objects.create(name_en="CatB", slug="cat-b")
    # Attach the right category BEFORE publishing — `transition_to(PUBLISHED)`
    # requires at least one category as a precondition.
    in_a = ListingFactory(title_en="In-CA")
    in_a.categories.add(cat_a)
    _publish(in_a, with_cat=False)
    in_b = ListingFactory(title_en="In-CB")
    in_b.categories.add(cat_b)
    _publish(in_b, with_cat=False)
    qs = search_listings(_params(category_slugs=["cat-a"]))
    assert in_a in qs
    assert in_b not in qs


def test_type_facet_narrows():
    p = _publish(ListingFactory(title_en="P", listing_type=Listing.Type.PRODUCT))
    s = _publish(ListingFactory(title_en="S", listing_type=Listing.Type.SERVICE))
    h = _publish(ListingFactory(title_en="H", listing_type=Listing.Type.HYBRID))
    qs = search_listings(_params(types=[Listing.Type.SERVICE]))
    assert s in qs
    assert p not in qs
    assert h not in qs


def test_multiple_facets_AND_together():
    """Selecting an event AND a type narrows to rows matching both."""
    event = Event.objects.create(name_en="EvtAND", slug="evt-and")
    target = _publish(ListingFactory(title_en="Target", listing_type=Listing.Type.SERVICE))
    target.events.add(event)
    decoy_event_only = _publish(
        ListingFactory(title_en="DecoyEvt", listing_type=Listing.Type.PRODUCT)
    )
    decoy_event_only.events.add(event)
    decoy_type_only = _publish(
        ListingFactory(title_en="DecoyType", listing_type=Listing.Type.SERVICE)
    )

    qs = search_listings(
        _params(event_slugs=["evt-and"], types=[Listing.Type.SERVICE])
    )
    assert target in qs
    assert decoy_event_only not in qs
    assert decoy_type_only not in qs


def test_facets_compose_with_text_query():
    event = Event.objects.create(name_en="EvtFTX", slug="evt-ftx")
    yes = _publish(ListingFactory(title_en="MARKER"))
    yes.events.add(event)
    no_event = _publish(ListingFactory(title_en="MARKER"))
    qs = search_listings(_params(q="MARKER", event_slugs=["evt-ftx"]))
    assert yes in qs
    assert no_event not in qs


# ===========================================================================
# Ranking
# ===========================================================================
def test_exact_title_match_outranks_partial_title_match():
    exact = _publish(ListingFactory(title_en="UniqueTermZ"))
    partial = _publish(ListingFactory(title_en="Some UniqueTermZ thing"))
    results = list(search_listings(_params(q="UniqueTermZ")))
    assert results.index(exact) < results.index(partial)


def test_partial_title_match_outranks_description_match():
    title_match = _publish(ListingFactory(title_en="X RareWord Y"))
    desc_match = _publish(
        ListingFactory(title_en="Plain", description_en="body with RareWord inside")
    )
    results = list(search_listings(_params(q="RareWord")))
    assert results.index(title_match) < results.index(desc_match)


def test_description_match_outranks_provider_name_match():
    p = _approved()
    p.business_name = "ProviderXY"
    p.save()
    desc = _publish(ListingFactory(title_en="A", description_en="ProviderXY content here"))
    prov = _publish(ListingFactory(provider=p, title_en="B"))
    results = list(search_listings(_params(q="ProviderXY")))
    assert results.index(desc) < results.index(prov)


def test_score_constants_are_strictly_decreasing():
    """Sanity guard against accidental score reordering."""
    assert SCORE_TITLE_EXACT > SCORE_TITLE_PARTIAL > SCORE_DESCRIPTION > SCORE_PROVIDER_NAME > 0


# ===========================================================================
# Cross-language matching is independent of UI language
# ===========================================================================
@pytest.mark.parametrize("ui_lang", ["fr", "ar", "en", "it", "es"])
def test_active_ui_language_does_not_affect_match_set(ui_lang):
    """A query that matches a column in language X must succeed regardless of
    which UI language is currently active — search is intentionally
    cross-language."""
    listing = _publish(ListingFactory(title_it="OnlyItalianTerm-IT", title_en="A"))
    with translation.override(ui_lang):
        qs = search_listings(_params(q="OnlyItalianTerm-IT"))
    assert listing in qs


# ===========================================================================
# View / template integration
# ===========================================================================
def test_search_view_renders(client):
    resp = client.get("/search/")
    assert resp.status_code == 200


def test_search_view_with_query_renders_results(client):
    _publish(ListingFactory(title_en="QueryableMarker"))
    resp = client.get("/search/?q=QueryableMarker")
    assert resp.status_code == 200
    assert b"QueryableMarker" in resp.content


def test_search_view_shows_query_text_in_heading(client):
    resp = client.get("/search/?q=specialterm")
    assert b'specialterm' in resp.content


def test_search_view_empty_state_renders_suggestions(client):
    """Zero results → headline + suggested top events/categories."""
    Event.objects.create(name_en="SuggestedEvt", slug="suggested-evt")
    Category.objects.create(name_en="SuggestedCat", slug="suggested-cat")
    resp = client.get("/search/?q=zzz_nothing_matches_zzz")
    assert resp.status_code == 200
    assert b"No results" in resp.content
    assert b"SuggestedEvt" in resp.content
    assert b"SuggestedCat" in resp.content


def test_search_view_facets_are_visible(client):
    Event.objects.create(name_en="FacetEventVis", slug="facet-evt-vis")
    Category.objects.create(name_en="FacetCatVis", slug="facet-cat-vis")
    resp = client.get("/search/")
    assert b"FacetEventVis" in resp.content
    assert b"FacetCatVis" in resp.content


def test_search_view_event_filter_link_preserves_query(client):
    """Toggling an event facet must keep `q=` intact in the generated URL."""
    Event.objects.create(name_en="EFLP", slug="ef-lp")
    resp = client.get("/search/?q=foo")
    assert resp.status_code == 200
    # Generated href contains both q and the new facet.
    assert b"q=foo" in resp.content
    assert b"event=ef-lp" in resp.content


def test_search_view_category_filter_link_preserves_query(client):
    Category.objects.create(name_en="CFLP", slug="cf-lp")
    resp = client.get("/search/?q=bar")
    assert b"q=bar" in resp.content
    assert b"category=cf-lp" in resp.content


def test_search_view_unknown_type_silently_dropped(client):
    """Garbage `type=` doesn't 400 — page renders normally."""
    resp = client.get("/search/?type=nonsense")
    assert resp.status_code == 200


# ===========================================================================
# Header search input
# ===========================================================================
def test_header_search_form_present_on_home(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b'action="/search/"' in resp.content
    assert b'name="q"' in resp.content


def test_header_search_form_present_on_search_page(client):
    resp = client.get("/search/")
    assert b'action="/search/"' in resp.content
    assert b'name="q"' in resp.content


# ===========================================================================
# Distinct (no row duplication despite M2M joins)
# ===========================================================================
def test_results_are_deduplicated_across_m2m_joins():
    """A listing with multiple matching events/categories must appear once."""
    event_a = Event.objects.create(name_en="DupTermA", slug="dup-evt-a")
    event_b = Event.objects.create(name_en="DupTermA-also", slug="dup-evt-b")
    listing = _publish(ListingFactory(title_en="Dup target"))
    listing.events.add(event_a, event_b)
    qs = search_listings(_params(q="DupTermA"))
    assert list(qs).count(listing) == 1
