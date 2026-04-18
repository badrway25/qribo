"""Search query construction.

Pure data-layer module: takes a parsed query and returns a `QuerySet` of
publicly-visible `Listing` rows, ranked.

Implementation note: SQLite-only `icontains` union across every translated
column. This is correct and maintainable for the launch region's traffic
expectations. **TODO (post-launch / M-late):** swap the matching+ranking
logic for FTS5 (SQLite) or `SearchVector + SearchRank` (Postgres).
The view layer talks to ``search_listings`` only — that swap won't leak
beyond this module.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from django.db.models import Case, IntegerField, Prefetch, Q, QuerySet, Value, When

from apps.geo.distance import haversine_km
from apps.listings.models import Listing
from apps.providers.models import ProviderProfile, ServiceArea

# Score weights — declarative + testable from outside.
SCORE_TITLE_EXACT = 100
SCORE_TITLE_PARTIAL = 50
SCORE_DESCRIPTION = 25
SCORE_PROVIDER_NAME = 10


#: Radius steps surfaced in the segmented pill. Any value outside this set
#: is silently dropped by ``_parse_params`` so the UI never displays a
#: distance bucket the designer didn't anticipate.
ALLOWED_RADII_KM = (5, 10, 25, 50, 100)


@dataclass
class SearchParams:
    """Parsed, normalised query parameters consumed by `search_listings`.

    Lists are stored as plain Python lists (not querydicts) so callers can
    construct them directly in tests without faking a request.
    """

    q: str = ""
    event_slugs: list[str] = field(default_factory=list)
    category_slugs: list[str] = field(default_factory=list)
    types: list[str] = field(default_factory=list)
    city_slugs: list[str] = field(default_factory=list)
    country: str = ""
    universe_slugs: list[str] = field(default_factory=list)
    # M15 — proximity dimension. ``ref_lat`` / ``ref_lng`` are the visitor's
    # reference coords (either detected geolocation or the centroid of their
    # chosen city) and are resolved by the view from ``UserReference``.
    # ``radius_km`` is an optional hard filter: when set, results whose
    # nearest serviced city is further than ``radius_km`` are dropped.
    ref_lat: Optional[float] = None
    ref_lng: Optional[float] = None
    radius_km: Optional[int] = None

    @property
    def has_facets(self) -> bool:
        return bool(
            self.event_slugs
            or self.category_slugs
            or self.types
            or self.city_slugs
            or self.country
            or self.universe_slugs
            or self.radius_km is not None
        )

    @property
    def has_query(self) -> bool:
        return bool(self.q.strip())

    @property
    def has_reference_point(self) -> bool:
        return self.ref_lat is not None and self.ref_lng is not None


def _published_visible_qs() -> QuerySet[Listing]:
    """Base queryset enforcing the public visibility invariant.

    Centralised so every search path uses the same predicate — no leakage
    of draft/archived/non-approved listings is possible.
    """
    return Listing.objects.filter(
        state=Listing.State.PUBLISHED,
        provider__verification_state=ProviderProfile.VerificationState.APPROVED,
    )


def _build_text_match(q: str) -> Q:
    """OR together every per-language text column we want to match against.

    Iterates ``Listing.LANGS`` so adding a new language column requires no
    further edits here.
    """
    text = Q()
    for lang in Listing.LANGS:
        text |= Q(**{f"title_{lang}__icontains": q})
        text |= Q(**{f"description_{lang}__icontains": q})
    text |= Q(provider__business_name__icontains=q)
    for lang in Listing.LANGS:
        text |= Q(**{f"events__name_{lang}__icontains": q})
        text |= Q(**{f"categories__name_{lang}__icontains": q})
    return text


def _build_score(q: str) -> Case:
    """Annotation expression: first matching `When` wins.

    Order matters — higher-weight tiers come first so a row that satisfies
    multiple tiers gets the strongest score available to it.
    """
    cases = []
    for lang in Listing.LANGS:
        cases.append(When(**{f"title_{lang}__iexact": q}, then=Value(SCORE_TITLE_EXACT)))
    for lang in Listing.LANGS:
        cases.append(When(**{f"title_{lang}__icontains": q}, then=Value(SCORE_TITLE_PARTIAL)))
    for lang in Listing.LANGS:
        cases.append(When(**{f"description_{lang}__icontains": q}, then=Value(SCORE_DESCRIPTION)))
    cases.append(
        When(provider__business_name__icontains=q, then=Value(SCORE_PROVIDER_NAME))
    )
    return Case(*cases, default=Value(0), output_field=IntegerField())


def search_listings(params: SearchParams) -> QuerySet[Listing]:
    """Apply free-text + facets to the public-listings queryset.

    Returns a `QuerySet` (not a list) so the view can paginate cheaply.
    `.distinct()` is applied because M2M joins on events/categories
    duplicate rows.

    Note: the proximity dimension (``radius_km`` / ``ref_lat`` / ``ref_lng``)
    is handled *outside* this function by ``apply_proximity``. This keeps
    the pure-DB path testable in isolation — the proximity pass collapses
    the queryset into a list by design (Python post-filter + sort).
    """
    qs = _published_visible_qs().select_related("provider").prefetch_related(
        "images",
        # Prefetch only the seeded-coords service areas — the proximity
        # post-filter walks them in Python, so we want them ready without
        # an extra query per listing.
        Prefetch(
            "provider__service_areas",
            queryset=ServiceArea.objects.filter(
                is_active=True,
                latitude__isnull=False,
                longitude__isnull=False,
            ),
            to_attr="_coord_areas",
        ),
    )

    if params.has_query:
        q = params.q.strip()
        qs = qs.filter(_build_text_match(q)).annotate(score=_build_score(q))
        ordering = ("-score", "-updated_at")
    else:
        ordering = ("-updated_at",)

    if params.event_slugs:
        qs = qs.filter(events__slug__in=params.event_slugs)
    if params.category_slugs:
        qs = qs.filter(categories__slug__in=params.category_slugs)
    if params.types:
        qs = qs.filter(listing_type__in=params.types)
    if params.city_slugs:
        # City filter matches either the direct slug OR a child commune's
        # parent — "Brussels" should surface providers who serve any Brussels
        # commune. We OR the two conditions because ``provider__service_areas``
        # is an M2M already joined.
        qs = qs.filter(
            Q(provider__service_areas__slug__in=params.city_slugs)
            | Q(provider__service_areas__parent__slug__in=params.city_slugs)
        )
    if params.country:
        qs = qs.filter(provider__country=params.country)
    if params.universe_slugs:
        # Match either the explicit Listing.universes CSV or the
        # provider's universes CSV. Keeps legacy untagged listings
        # surfaceable via the provider's tagging.
        u_q = Q()
        for slug in params.universe_slugs:
            u_q |= Q(universes__icontains=slug) | Q(
                provider__universes__icontains=slug
            )
        qs = qs.filter(u_q)

    return qs.order_by(*ordering).distinct()


def apply_proximity(listings: list[Listing], params: SearchParams) -> list[Listing]:
    """Annotate every listing with ``.distance_km`` + ``.nearest_area`` and
    (optionally) drop rows outside ``radius_km``.

    Honesty model:

    * Distance is *city-centroid ↔ reference point* — never per-listing
      precision. We iterate the provider's active service areas, pick the
      closest one that has coords seeded, and stamp the pair.
    * When a listing has no coord-bearing service area, ``.distance_km``
      stays ``None`` and the UI falls back to the text-only city pill.
    * ``radius_km`` drops listings whose *nearest* service area is
      further than the radius. A listing with a single 200km-away area
      but a 3km-away secondary area stays in the 5km filter.

    Returns the mutated list in proximity order when a reference exists
    (and radius or not); otherwise the input list unchanged. We always
    return a list — this is the post-DB layer, pagination happens
    downstream with a ``Paginator`` that's fine with a list.
    """
    if not params.has_reference_point:
        # No reference point = no distance signal. Leave listings alone.
        # Callers can still read ``.distance_km`` (set to ``None`` below)
        # without having to branch on whether proximity ran.
        for listing in listings:
            listing.distance_km = None
            listing.nearest_area = None
        return listings

    ref_lat = float(params.ref_lat)
    ref_lng = float(params.ref_lng)

    annotated: list[Listing] = []
    for listing in listings:
        # The prefetch stamps ``_coord_areas``; fall back to a live fetch
        # for direct callers that skipped the prefetch (tests, etc.).
        areas = getattr(listing.provider, "_coord_areas", None)
        if areas is None:
            areas = [
                a for a in listing.provider.service_areas.filter(
                    is_active=True,
                    latitude__isnull=False,
                    longitude__isnull=False,
                )
            ]
        best_km: Optional[float] = None
        best_area: Optional[ServiceArea] = None
        for area in areas:
            coords = area.coords
            if coords is None:
                continue
            d = haversine_km(ref_lat, ref_lng, coords[0], coords[1])
            if best_km is None or d < best_km:
                best_km = d
                best_area = area
        listing.distance_km = best_km
        listing.nearest_area = best_area

        # Radius filter: drop rows whose nearest coord-bearing city is
        # further than the radius. A listing with NO coord-bearing areas
        # is also dropped because we can't honestly place it — surfacing
        # it inside a "25 km" filter would be a lie.
        if params.radius_km is not None:
            if best_km is None or best_km > params.radius_km:
                continue
        annotated.append(listing)

    # Sort by proximity ascending, with ``None`` (no coords) pinned to the
    # bottom. We only reach this branch when a reference point exists, so
    # there's a meaningful ordering to apply.
    annotated.sort(
        key=lambda listing: (
            listing.distance_km is None,
            listing.distance_km if listing.distance_km is not None else float("inf"),
        )
    )
    return annotated
