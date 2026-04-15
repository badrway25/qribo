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

from django.db.models import Case, IntegerField, Q, QuerySet, Value, When

from apps.listings.models import Listing
from apps.providers.models import ProviderProfile

# Score weights — declarative + testable from outside.
SCORE_TITLE_EXACT = 100
SCORE_TITLE_PARTIAL = 50
SCORE_DESCRIPTION = 25
SCORE_PROVIDER_NAME = 10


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

    @property
    def has_facets(self) -> bool:
        return bool(
            self.event_slugs
            or self.category_slugs
            or self.types
            or self.city_slugs
            or self.country
            or self.universe_slugs
        )

    @property
    def has_query(self) -> bool:
        return bool(self.q.strip())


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
    """
    qs = _published_visible_qs().select_related("provider").prefetch_related("images")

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
