from django.urls import NoReverseMatch, reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView

from apps.taxonomy.models import Category, Event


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

        return ctx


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
