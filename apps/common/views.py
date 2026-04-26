from datetime import date, timedelta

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


# ---------------------------------------------------------------------------
# M15 — date-aware featured-event filter.
#
# The Event taxonomy rows don't carry a date field: they're category-like
# hubs (Ramadan, Eid, Wedding, Birth…). But the home page would lie if it
# told a visitor in July that "Ramadan" is the featured moment.
#
# The table below maps time-bound religious events to an approximate
# Gregorian window for the next several years. Evergreen life events
# (wedding, birth, community, hajj-prep…) aren't listed — they always
# qualify.
#
# Windows come from the standard Islamic-calendar observance dates
# (sources: Astronomical Applications Dept., HM Nautical Almanac).
# Add new rows as the calendar advances. A missing future year just
# means that event drops off the featured row once we roll past its last
# known occurrence — conservative and honest.
# ---------------------------------------------------------------------------
_DATED_EVENT_WINDOWS: dict[str, list[tuple[date, date]]] = {
    "ramadan": [
        (date(2026, 2, 17), date(2026, 3, 18)),
        (date(2027, 2, 7), date(2027, 3, 8)),
        (date(2028, 1, 27), date(2028, 2, 25)),
    ],
    "eid-al-fitr": [
        (date(2026, 3, 19), date(2026, 3, 22)),
        (date(2027, 3, 9), date(2027, 3, 12)),
        (date(2028, 2, 26), date(2028, 3, 1)),
    ],
    "eid-al-adha": [
        (date(2026, 5, 26), date(2026, 5, 30)),
        (date(2027, 5, 16), date(2027, 5, 20)),
        (date(2028, 5, 5), date(2028, 5, 9)),
    ],
    "hajj-and-umrah": [
        # Hajj core window. Umrah is year-round — we include it here only
        # because the hub mixes both; Umrah-prep always surfaces via the
        # evergreen path (no entry => never blocked).
        (date(2026, 5, 25), date(2026, 5, 30)),
        (date(2027, 5, 15), date(2027, 5, 20)),
    ],
}


def _next_window(slug: str, today: date) -> tuple[date, date] | None:
    """Return the next (start, end) window for a dated event, or ``None``
    when the event has no more seeded occurrences in the future or is
    currently ongoing."""
    for start, end in _DATED_EVENT_WINDOWS.get(slug, []):
        if end >= today:
            return (start, end)
    return None


def _days_until(slug: str, today: date) -> int | None:
    """Days from today to the next occurrence (0 = ongoing, negative not
    returned). ``None`` when we don't have a future window seeded."""
    window = _next_window(slug, today)
    if window is None:
        return None
    start, end = window
    if start <= today <= end:
        return 0
    return (start - today).days


def _filter_upcoming_events(events: list[Event], *, window_days: int, today: date | None = None) -> list[Event]:
    """Keep evergreen events + dated events whose next occurrence is within
    ``window_days`` of ``today`` (inclusive of currently-ongoing windows).

    Preserves the incoming order, so the caller can pre-sort by
    ``order, name_en`` and we simply thin the list.
    """
    today = today or date.today()
    out: list[Event] = []
    for event in events:
        if event.slug not in _DATED_EVENT_WINDOWS:
            out.append(event)  # evergreen
            continue
        days = _days_until(event.slug, today)
        if days is None:
            continue  # no future window seeded — safer to drop than fake
        if days <= window_days:
            out.append(event)
    return out


def _soonest_dated_event(events: list[Event], *, window_days: int, today: date | None = None) -> Event | None:
    """Pick the nearest time-bound event starting within ``window_days``.

    Evergreen events are intentionally excluded — this is the signal the
    navbar Browse panel uses to say "happening soon", so ongoing
    categories like "Wedding" would dilute the message.
    """
    today = today or date.today()
    scored: list[tuple[int, Event]] = []
    for event in events:
        days = _days_until(event.slug, today)
        if days is None:
            continue
        if days <= window_days:
            scored.append((days, event))
    if not scored:
        return None
    scored.sort(key=lambda pair: pair[0])
    best_days, best = scored[0]
    # Attach a plain-int ``days_until`` so templates can say
    # "ongoing" / "in N days" without recomputing.
    best.days_until = best_days
    return best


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
        # M15 — the "featured events" strip must never push a time-bound
        # religious event out of its actual window (e.g. surfacing Ramadan
        # in July). Evergreen life events (wedding, birth, community)
        # always qualify; Ramadan / Eid / Hajj only qualify when their
        # next occurrence is within ``_FEATURED_EVENT_WINDOW_DAYS``.
        featured_pool = list(
            Event.objects.filter(is_active=True, group__isnull=True)
            .order_by("order", "name_en")
        )
        featured = _filter_upcoming_events(featured_pool, window_days=90)[:4]
        for i, event in enumerate(featured):
            event.tone = tones[i % len(tones)]
        ctx["featured_events"] = featured
        # ``featured_upcoming_event`` — the soonest dated event in-window,
        # or ``None``. Wired into the navbar Browse mega-panel by the
        # marketplace-ui slice so the panel never advertises a moment
        # that already passed.
        ctx["featured_upcoming_event"] = _soonest_dated_event(featured_pool, window_days=90)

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
        ctx["empty_events_title"] = _("Bientôt disponible")
        ctx["empty_events_message"] = _(
            "Les événements arrivent très bientôt."
        )

        ctx["eyebrow_cats"] = _("Explore by need")
        ctx["cats_title"] = _("From a single dish to a full celebration.")
        ctx["cats_description"] = _(
            "Browse by category when you already know what you're after — food, "
            "beauty, attire, decor, gifts, or the people who make events happen."
        )
        ctx["empty_cats_title"] = _("Bientôt disponible")
        ctx["empty_cats_message"] = _(
            "Nos catégories seront publiées très prochainement."
        )

        ctx["eyebrow_moments"] = _("Moments that matter")
        ctx["moments_title"] = _("Curated for the celebrations you know by heart.")
        ctx["moments_description"] = _(
            "A growing library of trusted providers across every defining moment "
            "in the Muslim and Arab calendar."
        )
        ctx["moments"] = _moments_mosaic()

        ctx["eyebrow_trust"] = _("Why Qribo")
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
        # M15 — when we have a detected coordinate reference, rank by
        # actual city-centroid distance so the "near you" row reflects
        # physical proximity rather than a coarse slug match.
        from apps.common.user_reference import get_user_reference

        remembered = get_remembered_city(self.request)
        user_ref = get_user_reference(self.request)
        ctx["belgium_cities"] = _belgium_city_shortcuts()
        ctx["popular_near_you"] = _popular_near_city(
            remembered=remembered, user_reference=user_ref
        )
        ctx["user_reference"] = user_ref
        ctx["eyebrow_cities"] = _("Browse by city")
        ctx["cities_title"] = _("Wherever you're based in Belgium.")
        ctx["cities_description"] = _(
            "Tap a city to see providers who cover it — from Brussels and Antwerp "
            "to Liège, Ghent and Charleroi."
        )
        if remembered is not None:
            ctx["eyebrow_near_you"] = _("Popular near you")
            ctx["near_you_title"] = _("Fresh picks around %(city)s.") % {
                "city": remembered.localised_name
            }
            ctx["near_you_description"] = _(
                "A fast peek at what buyers nearby are browsing this week."
            )
        else:
            # M13 — no remembered city. Do NOT imply we know where the
            # visitor is. The grid still renders (with the Brussels-triad
            # fallback inside _popular_near_city) but the heading above
            # must stay location-neutral and honest.
            ctx["eyebrow_near_you"] = _("Popular right now")
            ctx["near_you_title"] = _("Selected right now on Qribo.")
            ctx["near_you_description"] = _(
                "Pick a city to see what's trending near you."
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


def _popular_near_city(remembered=None, user_reference=None) -> list[Listing]:
    """Six most-recent published listings whose provider serves the
    remembered city, or — when nothing is remembered — a technical
    content fallback so the grid isn't empty.

    M11: first honoured a remembered_city cookie.
    M11.9: renamed from ``_popular_near_brussels``.
    M13: the Brussels-triad stays as a *content* fallback but the UI
    above no longer claims "around Brussels" when we don't know the
    visitor's city — see ``HomeView`` where the title goes generic.
    M15: when ``user_reference`` is provided we re-rank the shortlist by
    city-centroid distance and stamp ``.distance_label`` on each tile so
    the home grid can surface honest "~12 km" sub-labels.
    """
    if remembered is not None:
        target_slugs = [remembered.slug]
        # Include any sub-areas (commune children) so e.g. selecting
        # "Brussels" still surfaces Ixelles/Schaerbeek listings.
        target_slugs += list(remembered.children.values_list("slug", flat=True))
    else:
        # Technical fallback — purely to keep the grid populated on a
        # first-visit. The visible heading stays location-neutral.
        target_slugs = ["brussels", "ixelles", "schaerbeek"]

    listings = list(
        Listing.objects.filter(
            state=Listing.State.PUBLISHED,
            provider__verification_state=ProviderProfile.VerificationState.APPROVED,
            provider__service_areas__slug__in=target_slugs,
        )
        .select_related("provider")
        .prefetch_related("images", "categories", "events", "provider__service_areas")
        .order_by("-updated_at")
        .distinct()[:24]  # wider shortlist — we may re-rank below
    )

    if user_reference is not None:
        from apps.geo.distance import format_distance_km, haversine_km, same_city_label

        ref_lat, ref_lng = user_reference.lat, user_reference.lng
        for listing in listings:
            best_km = None
            best_area = None
            for area in listing.provider.service_areas.all():
                coords = area.coords
                if coords is None:
                    continue
                d = haversine_km(ref_lat, ref_lng, coords[0], coords[1])
                if best_km is None or d < best_km:
                    best_km = d
                    best_area = area
            listing.distance_km = best_km
            listing.nearest_area = best_area
            if best_km is None:
                listing.distance_label = None
            elif best_km < 1.0:
                listing.distance_label = same_city_label()
            else:
                listing.distance_label = format_distance_km(best_km)
        listings.sort(
            key=lambda lst: (
                lst.distance_km is None,
                lst.distance_km if lst.distance_km is not None else float("inf"),
            )
        )

    return listings[:6]


# ---------------------------------------------------------------------------
# M11 — clear the city-memory cookie. POST-only to keep it CSRF-protected.
# ---------------------------------------------------------------------------
@require_POST
def forget_city_view(request):
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    response = HttpResponseRedirect(next_url)
    forget_city(response)
    # M11.8 — also drop the detected-note cookie so the ribbon clears fully.
    response.delete_cookie(CITY_NOTE_COOKIE, path="/")
    # M15 — drop the short-TTL coords cookie too; once the visitor actively
    # clears their city we shouldn't keep using yesterday's coords to rank
    # nearby results. They can re-opt-in via "Use my current location".
    from apps.common.user_reference import forget_coords
    forget_coords(response)
    return response


# ---------------------------------------------------------------------------
# M11.9 — "Request this city" — a lightweight signal when the geocoder
# detected a real city we don't seed yet. Writes a ``CityRequest`` row
# that staff can browse from the Django admin. Clears the detected-note
# cookie on success so the ribbon doesn't keep pestering the user.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# M12 — city autocomplete JSON API.
#
# Used by the onboarding + listing forms' Tom Select pickers so providers
# can type any Belgian commune / French town / Italian comune and find
# their city in a couple of keystrokes.
# ---------------------------------------------------------------------------
def cities_api(request):
    """Return up to 20 cities matching ``?q=…&country=…``.

    Public, cache-friendly (no auth-bound state, no CSRF). Response is
    JSON: ``{"cities": [{"slug":…, "name":…, "country":…, "postcode":…}, …]}``.
    """
    from django.http import JsonResponse
    from apps.providers.models import ServiceArea

    q = (request.GET.get("q") or "").strip()
    country = (request.GET.get("country") or "").strip().lower()

    qs = ServiceArea.objects.filter(is_active=True, kind=ServiceArea.Kind.CITY)
    if country and len(country) == 2:
        qs = qs.filter(country=country)
    if q:
        # Typeahead: prefix-match on both the localised name and the
        # accent-free slug so a user typing "liege" still finds "Liège".
        # Fall back to ``icontains`` once the prefix tier runs out.
        from django.db.models import Q
        from apps.common.geocoding import alias_for

        # M15 — honour locale-specific city-name aliases (milano→milan,
        # bruxelles→brussels, roma→rome) so visitors searching in their
        # native spelling find the canonical row.
        alias_slug = alias_for(q.lower())
        prefix_q = Q(name__istartswith=q) | Q(slug__istartswith=q.lower())
        if alias_slug:
            prefix_q = prefix_q | Q(slug=alias_slug)
        prefix = list(qs.filter(prefix_q)[:20])
        cities = prefix
        if len(cities) < 20:
            extra_needed = 20 - len(cities)
            seen = {c.pk for c in cities}
            contains_q = Q(name__icontains=q) | Q(slug__icontains=q.lower())
            for row in qs.filter(contains_q).exclude(pk__in=seen)[:extra_needed]:
                cities.append(row)
    else:
        # No query → return a small sample so the dropdown isn't empty
        # on focus. Cheap and predictable.
        cities = list(qs.order_by("name")[:20])

    payload = [
        {
            "pk": c.pk,
            "slug": c.slug,
            "name": c.name,
            "country": c.country,
            "postcode": c.postcode or "",
        }
        for c in cities
    ]
    return JsonResponse({"cities": payload})


@require_POST
def request_city_view(request):
    from django.contrib import messages
    from apps.markets.models import CityRequest

    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    slug = (request.POST.get("slug") or "").strip().lower()
    display_name = (request.POST.get("display_name") or "").strip()[:120]
    email = (request.POST.get("email") or "").strip()[:254]
    note = (request.POST.get("note") or "").strip()[:500]

    # Be strict on slug to keep the table clean. Missing slug → silent
    # no-op redirect: a bot pinging the endpoint without state shouldn't
    # write rows.
    if not slug or len(slug) > 120 or not all(c.isalnum() or c == "-" for c in slug):
        return HttpResponseRedirect(next_url)

    # Display name falls back to the slug when the ribbon didn't send one.
    if not display_name:
        display_name = slug.replace("-", " ").title()

    CityRequest.objects.create(
        slug=slug,
        display_name=display_name,
        country=(request.POST.get("country") or "be")[:2].lower(),
        user=request.user if request.user.is_authenticated else None,
        email=email,
        note=note,
    )

    response = HttpResponseRedirect(next_url)
    # Drop the detected-note cookie so the ribbon stops nudging. The
    # remembered city cookie stays — the user still browses the snapped
    # market until we actually seed theirs.
    response.delete_cookie(CITY_NOTE_COOKIE, path="/")
    messages.success(
        request,
        _("Thanks — we've flagged %(city)s for an upcoming launch.")
        % {"city": display_name},
    )
    return response


# ---------------------------------------------------------------------------
# Browser geolocation: snap a (lat, lng) to a city slug and stamp souk_city.
#
# M11.8 upgrades the M11.6 six-city haversine snap to a two-stage flow:
#
#   1. Reverse-geocode via Nominatim (free, no API key, ~1s) to get the
#      *exact* city/commune name for the user's coordinates. This is what
#      turns "Namur" into "namur" instead of the old "nearest of six → brussels".
#
#   2. Confirm the slug exists as an active ServiceArea. If yes, we stamp
#      the cookie with the real slug + a note explaining this is their
#      detected city.
#
#   3. If the detected city isn't a seeded market (e.g. "Tournai"), we
#      fall back to the nearest seeded centroid and stamp the cookie with
#      BOTH the resolved slug AND a separate ``souk_city_note`` cookie
#      explaining "detected Tournai, showing Charleroi" — never silent.
#
#   4. If Nominatim is unreachable, we fall back to the pure centroid
#      haversine so the flow never dies on network blips.
# ---------------------------------------------------------------------------
_BE_CITY_CENTROIDS: dict[str, tuple[float, float]] = {
    "brussels":  (50.8467, 4.3525),
    "antwerp":   (51.2194, 4.4025),
    "ghent":     (51.0543, 3.7174),
    "liege":     (50.6326, 5.5797),
    "charleroi": (50.4108, 4.4446),
    "bruges":    (51.2093, 3.2247),
}

# The separate note cookie: stores "detected_slug" when the user's real
# city was resolved but is not a seeded market, so the template can render
# "Detected Namur, showing Charleroi" etc.
CITY_NOTE_COOKIE = "souk_city_note"
CITY_NOTE_MAX_AGE = 60 * 60 * 24 * 90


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
    """Resolve the browser-supplied ``(lat, lng)`` to a seeded city and
    stamp the souk_city cookie. Always redirects — never returns JSON — so
    the navbar form flow stays no-JS-friendly after the browser
    geolocation callback fires."""
    from apps.common.city_memory import remember as remember_city
    from apps.common.geocoding import reverse_city
    from apps.providers.models import ServiceArea

    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    try:
        lat = float(request.POST.get("lat"))
        lng = float(request.POST.get("lng"))
    except (TypeError, ValueError):
        return HttpResponseRedirect(next_url)

    # ---- Step 1: Nominatim reverse geocode -----------------------------
    detected_slug = reverse_city(lat, lng)
    resolved_slug: str | None = None
    note_slug: str | None = None

    if detected_slug:
        # Happy path — Nominatim gave us an exact slug.
        exists_active = ServiceArea.objects.filter(
            slug=detected_slug, is_active=True, kind=ServiceArea.Kind.CITY
        ).exists()
        if exists_active:
            resolved_slug = detected_slug
            # M13 — detected city IS a seeded market, do NOT stamp the
            # note cookie: there's nothing to "request", the user is
            # already in a city we cover.
        else:
            # M12 — try a known-name alias before we fall back. Handles
            # Italian FR spellings (milano→milan) and FR-Dutch swaps in BE.
            from apps.common.geocoding import alias_for

            alias_slug = alias_for(detected_slug)
            if alias_slug and ServiceArea.objects.filter(
                slug=alias_slug, is_active=True, kind=ServiceArea.Kind.CITY
            ).exists():
                # Alias resolved to a seeded market — also no note: the
                # visitor's city *is* covered, just under a different slug.
                resolved_slug = alias_slug
            else:
                # Not a seeded market. Snap to the nearest seeded centroid
                # and carry the detected slug forward as a transparency note.
                nearest = _nearest_seeded_city(lat, lng)
                if nearest and ServiceArea.objects.filter(
                    slug=nearest, is_active=True, kind=ServiceArea.Kind.CITY
                ).exists():
                    resolved_slug = nearest
                    note_slug = detected_slug

    if not resolved_slug:
        # ---- Step 2: fallback — pure centroid haversine ---------------
        # Fires when Nominatim is unreachable OR returned a slug we can't
        # even nearest-snap from (shouldn't normally happen).
        nearest = _nearest_seeded_city(lat, lng)
        if nearest and ServiceArea.objects.filter(
            slug=nearest, is_active=True, kind=ServiceArea.Kind.CITY
        ).exists():
            resolved_slug = nearest

    response = HttpResponseRedirect(next_url)
    if resolved_slug:
        remember_city(response, resolved_slug)
        # M15 — also stamp the short-TTL coords cookie so the proximity
        # layer can flag this session as ``mode=detected`` and compute
        # honest "near me" distances. Coords are rounded to 3 decimals
        # inside ``remember_coords`` for privacy.
        from apps.common.user_reference import remember_coords
        remember_coords(response, lat, lng)
        if note_slug and note_slug != resolved_slug:
            response.set_cookie(
                CITY_NOTE_COOKIE,
                note_slug,
                max_age=CITY_NOTE_MAX_AGE,
                samesite="Lax",
                path="/",
            )
        else:
            # Clear any stale note if the user re-snaps and this time hits
            # a seeded market exactly.
            response.delete_cookie(CITY_NOTE_COOKIE, path="/")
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
            "country_chip": "OR",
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
    """SVG icons + copy for the 'Why Qribo' block."""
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


class LabV2HomeView(TemplateView):
    """Isolated `/lab/v2/` — "Atrium Profondo" concept. Deep-ink chrome
    as frame, ivory search console floating at fold centre, zellige/
    moucharabieh/arch system as structural ornament. No hero photo, no
    geo, no magazine logic. Marketplace-first, search-first.

    Fully standalone: no base.html, no tailwind.css, no ``q-*`` classes,
    no ``lab-*`` (v1) classes. Own prefix ``atr-*``. Dummy data only —
    the concept is judgable as a fresh binary.
    """

    template_name = "lab/v2/home.html"
