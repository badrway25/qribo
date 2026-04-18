"""M15 - search proximity (radius + distance annotation) coverage."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.listings.factories import ListingFactory, ListingImageFactory
from apps.listings.models import Listing
from apps.providers.factories import ProviderProfileFactory
from apps.providers.models import ProviderProfile, ServiceArea
from apps.search.queries import (
    ALLOWED_RADII_KM,
    SearchParams,
    apply_proximity,
    search_listings,
)
from apps.taxonomy.models import Category

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Fixtures - two real coordinate pairs (Brussels / Antwerp) and a listing
# assigned to each. Published + approved so the visibility invariant holds.
# ---------------------------------------------------------------------------
BRUSSELS = (Decimal("50.846700"), Decimal("4.352500"))
ANTWERP = (Decimal("51.219400"), Decimal("4.402500"))
PARIS = (Decimal("48.856600"), Decimal("2.352200"))


def _approved():
    return ProviderProfileFactory(
        verification_state=ProviderProfile.VerificationState.APPROVED
    )


def _publish(listing):
    provider = listing.provider
    if not provider.is_approved:
        provider.verification_state = ProviderProfile.VerificationState.APPROVED
        provider.save()
    if not listing.categories.exists():
        listing.categories.add(
            Category.objects.create(name_en=f"Cat {listing.pk}")
        )
    if not listing.images.exists():
        ListingImageFactory(listing=listing)
    listing.transition_to(Listing.State.PUBLISHED)
    listing.refresh_from_db()
    return listing


def _area(slug, lat, lng, name=None):
    """Upsert a ServiceArea row with the given coords.

    The pre-M15 data migration in ``providers/0003_*`` seeds ``brussels`` /
    ``antwerp`` / etc. without coords. Re-using those slugs in a test is
    perfectly fine - we just need to upsert rather than insert, otherwise
    the unique-slug constraint bites.
    """
    area, _ = ServiceArea.objects.update_or_create(
        slug=slug,
        defaults=dict(
            name=name or slug.title(),
            kind=ServiceArea.Kind.CITY,
            country="be",
            latitude=lat,
            longitude=lng,
            is_active=True,
        ),
    )
    return area


# ---------------------------------------------------------------------------
# apply_proximity - annotation + radius filter + sort order.
# ---------------------------------------------------------------------------
def test_apply_proximity_noop_without_reference_point():
    brussels_area = _area("brussels", BRUSSELS[0], BRUSSELS[1])
    listing = _publish(ListingFactory(title_en="Test"))
    listing.provider.service_areas.add(brussels_area)
    qs = list(search_listings(SearchParams()))
    out = apply_proximity(qs, SearchParams())
    assert listing in out
    target = next(l for l in out if l.pk == listing.pk)
    assert target.distance_km is None
    assert target.nearest_area is None


def test_apply_proximity_annotates_and_sorts_by_distance():
    brussels_area = _area("brussels", BRUSSELS[0], BRUSSELS[1])
    antwerp_area = _area("antwerp", ANTWERP[0], ANTWERP[1])

    br_listing = _publish(ListingFactory(title_en="Brussels listing"))
    br_listing.provider.service_areas.add(brussels_area)
    aw_listing = _publish(ListingFactory(title_en="Antwerp listing"))
    aw_listing.provider.service_areas.add(antwerp_area)

    params = SearchParams(
        ref_lat=float(BRUSSELS[0]), ref_lng=float(BRUSSELS[1])
    )
    qs = list(search_listings(params))
    annotated = apply_proximity(qs, params)

    assert annotated[0].pk == br_listing.pk
    br_in = next(l for l in annotated if l.pk == br_listing.pk)
    aw_in = next(l for l in annotated if l.pk == aw_listing.pk)
    assert br_in.distance_km is not None and br_in.distance_km < 1.0
    assert aw_in.distance_km is not None and aw_in.distance_km > 30.0
    # Brussels <-> Antwerp ~= 42km; sanity-guard against a unit error.
    assert 30 < aw_in.distance_km < 60


def test_apply_proximity_radius_drops_far_listings():
    brussels_area = _area("brussels", BRUSSELS[0], BRUSSELS[1])
    antwerp_area = _area("antwerp", ANTWERP[0], ANTWERP[1])

    br_listing = _publish(ListingFactory(title_en="Brussels listing"))
    br_listing.provider.service_areas.add(brussels_area)
    aw_listing = _publish(ListingFactory(title_en="Antwerp listing"))
    aw_listing.provider.service_areas.add(antwerp_area)

    params = SearchParams(
        ref_lat=float(BRUSSELS[0]),
        ref_lng=float(BRUSSELS[1]),
        radius_km=25,
    )
    qs = list(search_listings(params))
    annotated = apply_proximity(qs, params)

    slugs = {l.pk for l in annotated}
    assert br_listing.pk in slugs
    assert aw_listing.pk not in slugs


def test_apply_proximity_radius_drops_listings_with_no_coord_area():
    brussels_area = _area("brussels", BRUSSELS[0], BRUSSELS[1])
    uncoord = _area("uncoord", None, None, name="Uncoord")

    near_listing = _publish(ListingFactory(title_en="Near"))
    near_listing.provider.service_areas.add(brussels_area)

    ghost = _publish(ListingFactory(title_en="Ghost"))
    ghost.provider.service_areas.add(uncoord)

    params = SearchParams(
        ref_lat=float(BRUSSELS[0]),
        ref_lng=float(BRUSSELS[1]),
        radius_km=50,
    )
    annotated = apply_proximity(list(search_listings(params)), params)
    pks = {l.pk for l in annotated}
    assert near_listing.pk in pks
    assert ghost.pk not in pks


# ---------------------------------------------------------------------------
# SearchParams contract.
# ---------------------------------------------------------------------------
def test_allowed_radii_contract():
    assert 5 in ALLOWED_RADII_KM
    assert 100 in ALLOWED_RADII_KM
    assert all(isinstance(r, int) for r in ALLOWED_RADII_KM)


def test_has_reference_point_flag():
    assert SearchParams().has_reference_point is False
    assert SearchParams(ref_lat=50.0, ref_lng=4.0).has_reference_point is True
    assert SearchParams(ref_lat=50.0).has_reference_point is False


# ---------------------------------------------------------------------------
# View integration - golden path: search with radius_km renders and filters.
# ---------------------------------------------------------------------------
def test_search_view_with_radius_filters(client):
    brussels_area = _area("brussels-view", BRUSSELS[0], BRUSSELS[1])
    paris_area = _area("paris-view", PARIS[0], PARIS[1])

    near = _publish(ListingFactory(title_en="BRRT-NEAR"))
    near.provider.service_areas.add(brussels_area)
    far = _publish(ListingFactory(title_en="PARIS-FAR"))
    far.provider.service_areas.add(paris_area)

    # Stamp coords cookie as if snap_city_view just ran in Brussels.
    import time as _time
    client.cookies["souk_coords"] = (
        f"{float(BRUSSELS[0])},{float(BRUSSELS[1])},{int(_time.time())}"
    )

    resp = client.get("/search/?radius_km=25")
    assert resp.status_code == 200
    assert b"BRRT-NEAR" in resp.content
    assert b"PARIS-FAR" not in resp.content


def test_search_view_without_reference_ignores_radius(client):
    brussels_area = _area("brussels-noref", BRUSSELS[0], BRUSSELS[1])
    paris_area = _area("paris-noref", PARIS[0], PARIS[1])
    near = _publish(ListingFactory(title_en="NOREF-NEAR"))
    near.provider.service_areas.add(brussels_area)
    far = _publish(ListingFactory(title_en="NOREF-FAR"))
    far.provider.service_areas.add(paris_area)

    resp = client.get("/search/?radius_km=25")
    assert resp.status_code == 200
    assert b"NOREF-NEAR" in resp.content
    assert b"NOREF-FAR" in resp.content
