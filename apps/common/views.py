from django.http import HttpResponseRedirect
from django.urls import NoReverseMatch, reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from apps.common.city_memory import forget as forget_city, get_remembered_city
from apps.taxonomy.models import Category, Event
from apps.listings.models import Listing
from apps.providers.models import ProviderProfile, ServiceArea


class HomeView(TemplateView):
    """Landing page.

    Pulls a curated slice of the live taxonomy (event groups + top-level
    categories) to populate the hero + discovery sections. When the
    taxonomy isn't seeded yet, the template gracefully falls back to
    empty-state blocks.
    """

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tones = ["sand", "emerald", "sand", "emerald"]
        featured = list(
            Event.objects.filter(is_active=True, group__isnull=True)
            .order_by("order", "name_en")[:4]
        )
        for i, event in enumerate(featured):
            event.tone = tones[i % len(tones)]
        ctx["featured_events"] = featured

        ctx["featured_categories"] = (
            Category.objects.filter(is_active=True, parent__isnull=True)
            .order_by("order", "name_en")[:6]
        )

        ctx["trust_strip"] = [
            {"value": "7", "label": _("curated event hubs")},
            {"value": "25+", "label": _("specific moments")},
            {"value": "8", "label": _("category families")},
            {"value": "100%", "label": _("manually vetted")},
        ]

        ctx["eyebrow_events"] = _("Event-first discovery")
        ctx["events_title"] = _("Every moment, handled with care.")
        ctx["events_description"] = _(
            "The Muslim and Arab calendar is full of defining events. "
            "Start with the moment, and let the right providers come to you."
        )
        ctx["empty_events_title"] = _("Taxonomy not seeded yet")
        ctx["empty_events_message"] = _(
            "Run python manage.py seed_taxonomy to populate the event hubs."
        )

        ctx["eyebrow_cats"] = _("Explore by need")
        ctx["cats_title"] = _("From a single dish to a full celebration.")
        ctx["cats_description"] = _(
            "Browse by category when you already know what you're after — food, "
            "beauty, attire, decor, gifts, or the people who make events happen."
        )
        ctx["empty_cats_title"] = _("No categories yet")
        ctx["empty_cats_message"] = _(
            "Run python manage.py seed_taxonomy to see the category tree."
        )

        ctx["eyebrow_moments"] = _("Moments that matter")
        ctx["moments_title"] = _("Curated for the celebrations you know by heart.")
        ctx["moments_description"] = _(
            "A growing library of trusted providers across every defining moment "
            "in the Muslim and Arab calendar."
        )
        ctx["moments"] = _moments_mosaic()

        ctx["eyebrow_trust"] = _("Why Souk")
        ctx["trust_title"] = _("Quality, community, and cultural fluency.")
        ctx["trust_description"] = _(
            "We manually review every provider. No generic marketplace noise — "
            "just people who understand the moments we're all building toward."
        )
        ctx["quality_pillars"] = _quality_pillars()

        # M9.3 — repositioning: Arab/Maghrebi universes + themed quick-browse
        # strip. These live as structured context so translations plug in
        # cleanly and so the template stays declarative.
        ctx["universes"] = _universes()
        ctx["themed_browse"] = _themed_browse()
        ctx["eyebrow_universes"] = _("Find your universe")
        ctx["universes_title"] = _("The Arab and Maghrebi world, curated.")
        ctx["universes_description"] = _(
            "Moroccan sweets, Algerian catering, Tunisian pastry, Oriental gifting — "
            "discover providers who live these traditions, close to home."
        )
        ctx["eyebrow_themed"] = _("Shop by need")
        ctx["themed_title"] = _("What are you looking for today?")
        ctx["themed_description"] = _(
            "Direct shortcuts to the most-searched categories — tap, scroll, decide."
        )

        # M10.5 — local-marketplace feed teasers.
        # M11 — slide the "near you" feed to the remembered city when present.
        remembered = get_remembered_city(self.request)
        ctx["belgium_cities"] = _belgium_city_shortcuts()
        ctx["popular_near_you"] = _popular_near_brussels(remembered=remembered)
        ctx["eyebrow_cities"] = _("Browse by city")
        ctx["cities_title"] = _("Wherever you're based in Belgium.")
        ctx["cities_description"] = _(
            "Tap a city to see providers who cover it — from Brussels and Antwerp "
            "to Liège, Ghent and Charleroi."
        )
        ctx["eyebrow_near_you"] = _("Popular near you")
        if remembered is not None:
            ctx["near_you_title"] = _("Fresh picks around %(city)s.") % {
                "city": remembered.localised_name
            }
        else:
            ctx["near_you_title"] = _("Fresh picks around Brussels.")
        ctx["near_you_description"] = _(
            "A fast peek at what buyers nearby are browsing this week."
        )

        return ctx


def _belgium_city_shortcuts() -> list[dict]:
    """Top Belgian cities for the home-page quick-browse strip."""
    slugs = ["brussels", "antwerp", "ghent", "liege", "charleroi", "bruges"]
    by_slug = {
        a.slug: a
        for a in ServiceArea.objects.filter(
            country="be",
            is_active=True,
            kind=ServiceArea.Kind.CITY,
            slug__in=slugs,
        )
    }
    out: list[dict] = []
    for slug in slugs:
        area = by_slug.get(slug)
        if not area:
            continue
        try:
            url = reverse("markets:country_city", kwargs={"country": "belgique", "slug": slug})
        except NoReverseMatch:
            continue
        out.append({
            "slug": slug,
            "label": area.localised_name,
            "postcode": area.postcode,
            "url": url,
        })
    return out


def _popular_near_brussels(remembered=None) -> list[Listing]:
    """Six most-recent published listings whose provider serves the
    remembered city (or Brussels by default).

    M11: when the user has a remembered city cookie, the slice slides to
    that city automatically. Brussels-area + its inner communes stays as
    the fallback so a fresh visitor still sees a populated feed.
    """
    if remembered is not None:
        target_slugs = [remembered.slug]
        # Include any sub-areas (commune children) so e.g. selecting
        # "Brussels" still surfaces Ixelles/Schaerbeek listings.
        target_slugs += list(remembered.children.values_list("slug", flat=True))
    else:
        target_slugs = ["brussels", "ixelles", "schaerbeek"]
    return list(
        Listing.objects.filter(
            state=Listing.State.PUBLISHED,
            provider__verification_state=ProviderProfile.VerificationState.APPROVED,
            provider__service_areas__slug__in=target_slugs,
        )
        .select_related("provider")
        .prefetch_related("images", "categories", "events")
        .order_by("-updated_at")
        .distinct()[:6]
    )


# ---------------------------------------------------------------------------
# M11 — clear the city-memory cookie. POST-only to keep it CSRF-protected.
# ---------------------------------------------------------------------------
@require_POST
def forget_city_view(request):
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    response = HttpResponseRedirect(next_url)
    forget_city(response)
    return response


# ---------------------------------------------------------------------------
# M11.6 — browser geolocation: snap a (lat, lng) to the nearest seeded
# Belgian city centroid and stamp the souk_city cookie.
#
# Hand-curated centroids: cheap, exact for the six markets we surface, and
# avoids pulling in a GIS engine for a feature that just needs "which of
# these six cities is closest". Coordinates are city-hall centres.
# ---------------------------------------------------------------------------
_BE_CITY_CENTROIDS: dict[str, tuple[float, float]] = {
    "brussels":  (50.8467, 4.3525),
    "antwerp":   (51.2194, 4.4025),
    "ghent":     (51.0543, 3.7174),
    "liege":     (50.6326, 5.5797),
    "charleroi": (50.4108, 4.4446),
    "bruges":    (51.2093, 3.2247),
}


def _haversine_km(a_lat: float, a_lng: float, b_lat: float, b_lng: float) -> float:
    """Distance between two (lat, lng) pairs in kilometres."""
    from math import asin, cos, radians, sin, sqrt

    R = 6371.0
    lat1, lat2 = radians(a_lat), radians(b_lat)
    dlat = lat2 - lat1
    dlng = radians(b_lng - a_lng)
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    return 2 * R * asin(sqrt(h))


def _nearest_seeded_city(lat: float, lng: float) -> str | None:
    """Return the slug of the seeded BE city centroid closest to ``(lat, lng)``,
    or ``None`` when the input is plainly out of any plausible range."""
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    nearest, best = None, float("inf")
    for slug, (clat, clng) in _BE_CITY_CENTROIDS.items():
        d = _haversine_km(lat, lng, clat, clng)
        if d < best:
            nearest, best = slug, d
    return nearest


@require_POST
def snap_city_view(request):
    """Pick the seeded city closest to the browser-supplied coordinates and
    drop the souk_city cookie. Always redirects — never returns JSON — so
    the navbar form-submit flow stays no-JS-friendly after the geolocation
    callback fires."""
    from apps.common.city_memory import remember as remember_city
    from apps.providers.models import ServiceArea

    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    try:
        lat = float(request.POST.get("lat"))
        lng = float(request.POST.get("lng"))
    except (TypeError, ValueError):
        return HttpResponseRedirect(next_url)

    slug = _nearest_seeded_city(lat, lng)
    if not slug:
        return HttpResponseRedirect(next_url)
    # Verify the seeded row exists + is active so we never write a slug
    # the rest of the system will resolve as None.
    if not ServiceArea.objects.filter(
        slug=slug, country="be", is_active=True, kind=ServiceArea.Kind.CITY
    ).exists():
        return HttpResponseRedirect(next_url)
    response = HttpResponseRedirect(next_url)
    remember_city(response, slug)
    return response


def _universes() -> list[dict]:
    """Four cultural universes, each pointing at a dedicated hub.

    M10: tiles route to ``/univers/<canonical>/`` rather than a search
    shim, so each universe is a real curated destination. The home-tile
    slugs (maroc/algerie/tunisie/orient) stay stable for template parity;
    the ``hub_slug`` field carries the canonical registry slug used by
    ``apps.markets.urls``.
    """
    def _hub(canonical: str) -> str:
        return reverse("markets:universe", kwargs={"slug": canonical})

    return [
        {
            "slug": "maroc",
            "hub_slug": "marocain",
            "label": _("Moroccan world"),
            "lead": _("Mint tea, tagines, Moroccan sweets, and traditional attire."),
            "image": "img/curated/universes/morocco.jpg",
            "country_chip": "🇲🇦",
            "url": _hub("marocain"),
        },
        {
            "slug": "algerie",
            "hub_slug": "algerien",
            "label": _("Algerian world"),
            "lead": _("Couscous, wedding catering, and family celebration traditions."),
            "image": "img/curated/universes/algeria.jpg",
            "country_chip": "🇩🇿",
            "url": _hub("algerien"),
        },
        {
            "slug": "tunisie",
            "hub_slug": "tunisien",
            "label": _("Tunisian world"),
            "lead": _("Pâtisseries, baklava, and refined hosting traditions."),
            "image": "img/curated/universes/tunisia.jpg",
            "country_chip": "🇹🇳",
            "url": _hub("tunisien"),
        },
        {
            "slug": "orient",
            "hub_slug": "oriental",
            "label": _("Oriental world"),
            "lead": _("Spices, dates, Khaleeji attire, and ceremonial gifting."),
            "image": "img/curated/universes/orient.jpg",
            "country_chip": "✧",
            "url": _hub("oriental"),
        },
    ]


def _themed_browse() -> list[dict]:
    """Six themed shortcuts for the quick-browse strip under the hero.

    Each one resolves to a real discovery page — either a category detail or
    a search facet — so the chips feel live, not decorative.
    """
    def _cat(slug: str, fallback: str) -> str:
        return _category_url_or(slug, fallback)

    from django.urls import reverse
    cats_index = reverse("taxonomy:category_list")
    return [
        {
            "label": _("Moroccan sweets"),
            "icon": "🍯",
            "url": _cat("sweets-and-desserts", cats_index),
        },
        {
            "label": _("Halal catering"),
            "icon": "🍽",
            "url": _cat("full-catering", cats_index),
        },
        {
            "label": _("Henna & beauty"),
            "icon": "✦",
            "url": _cat("beauty-and-adornment", cats_index),
        },
        {
            "label": _("Nikah & wedding"),
            "icon": "◈",
            "url": _event_url_or("wedding", reverse("taxonomy:event_list")),
        },
        {
            "label": _("Islamic books"),
            "icon": "📖",
            "url": _cat("islamic-books", cats_index),
        },
        {
            "label": _("Prayer essentials"),
            "icon": "☾",
            "url": _cat("prayer-essentials-cat", cats_index),
        },
    ]


def _event_url_or(fallback_slug: str, absolute_fallback: str) -> str:
    """Return the event-detail URL for ``fallback_slug`` if the event exists,
    otherwise return ``absolute_fallback`` (usually /events/ or /categories/).
    Keeps the moments-mosaic links meaningful whether or not the taxonomy is
    seeded."""
    if Event.objects.filter(slug=fallback_slug, is_active=True).exists():
        try:
            return reverse("taxonomy:event_detail", kwargs={"slug": fallback_slug})
        except NoReverseMatch:
            pass
    return absolute_fallback


def _category_url_or(fallback_slug: str, absolute_fallback: str) -> str:
    if Category.objects.filter(slug=fallback_slug, is_active=True).exists():
        try:
            return reverse("taxonomy:category_detail", kwargs={"slug": fallback_slug})
        except NoReverseMatch:
            pass
    return absolute_fallback


def _moments_mosaic() -> list[dict]:
    """Six curated tiles on the home page, each pointing at a live taxonomy
    page when its slug is present, otherwise falling back to the relevant
    index page. Imagery lives in ``static/img/curated/``."""
    events_index = reverse("taxonomy:event_list")
    categories_index = reverse("taxonomy:category_list")
    return [
        {
            "eyebrow": _("Wedding"),
            "title": _("Nikah & Walima"),
            "description": _("Officiants, catering, photography, and decor."),
            "image": "img/curated/weddings/bouquet.jpg",
            "url": _event_url_or("wedding", events_index),
        },
        {
            "eyebrow": _("Ramadan"),
            "title": _("Iftar tables & gifting"),
            "description": _("Dates, catering boxes, lanterns, and gifts."),
            "image": "img/curated/ramadan/sunset.jpg",
            "url": _event_url_or("ramadan", events_index),
        },
        {
            "eyebrow": _("Food"),
            "title": _("Sweets & full catering"),
            "description": _("From single-dish desserts to end-to-end catering."),
            "image": "img/curated/food/mezze.jpg",
            "url": _category_url_or("food-and-catering", categories_index),
        },
        {
            "eyebrow": _("Adornment"),
            "title": _("Henna artists & modest fashion"),
            "description": _("Bridal henna, makeup, abayas, and attire."),
            "image": "img/curated/clothing/rack.jpg",
            "url": _category_url_or("beauty-and-adornment", categories_index),
        },
        {
            "eyebrow": _("Family"),
            "title": _("Gatherings & hosting"),
            "description": _("Majlis setup, hosting, and welcoming guests."),
            "image": "img/curated/family/gathering.jpg",
            "url": _event_url_or("community-and-guests", events_index),
        },
        {
            "eyebrow": _("Eid"),
            "title": _("Eid outfits & gifts"),
            "description": _("Outfits, sweets, decor, and thoughtful gifts."),
            "image": "img/curated/hero/celebration.jpg",
            "url": _event_url_or("eid-al-fitr", events_index),
        },
    ]


def _quality_pillars() -> list[dict]:
    """SVG icons + copy for the 'Why Souk' block."""
    check = mark_safe(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>'
    )
    heart = mark_safe(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67 '
        '10.94 4.6a5.5 5.5 0 0 0-7.78 7.78l1.06 1.07L12 21l7.78-7.78 '
        '1.06-1.07a5.5 5.5 0 0 0 0-7.54z"/></svg>'
    )
    globe = mark_safe(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true"><circle cx="12" cy="12" r="10"/>'
        '<line x1="2" y1="12" x2="22" y2="12"/>'
        '<path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 '
        '15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>'
    )
    sparkles = mark_safe(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true"><path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l'
        '-1.9-4.6L5.5 9.5l4.6-1.9L12 3z"/></svg>'
    )
    return [
        {
            "icon": check,
            "title": _("Vetted providers"),
            "body": _(
                "Every provider is manually approved before they appear. We "
                "prioritise craft, responsiveness, and community fit."
            ),
        },
        {
            "icon": heart,
            "title": _("Built around your moments"),
            "body": _(
                "Discovery starts with the event — Nikah, Eid, Ramadan — so "
                "you see providers ready for what you actually need."
            ),
        },
        {
            "icon": globe,
            "title": _("Arabic, English, French"),
            "body": _(
                "Providers and browsers meet in their own language. The site "
                "is right-to-left ready from day one."
            ),
        },
        {
            "icon": sparkles,
            "title": _("Local and trusted"),
            "body": _(
                "Proximity matters. Providers who serve your area surface "
                "first, with clear contact and a reputation that travels."
            ),
        },
    ]
