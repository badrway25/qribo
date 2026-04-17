"""Declarative registry of Arab/Maghrebi "universe" hubs.

Each universe is a curated cultural lens onto the marketplace: a title,
an editorial framing, a hero photo, plus the category/event/keyword slugs
we want that universe page to surface. No database model — the registry
is small, editorial, and benefits from being in code review.

The hub view (``apps/markets/views.py::universe_hub``) resolves the slugs
below to live ``Category`` / ``Event`` rows and uses the keywords to
boost-filter listings when the catalog supports it. Missing taxonomy rows
are silently skipped so a partially-seeded environment still renders.

French is the editorial source. Other languages flow through Django's
``gettext_lazy`` / the existing translation catalog.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class Universe:
    slug: str
    label: str           # short name ("Univers marocain")
    headline: str        # hero h1
    subtitle: str        # hero supporting line
    editorial: str       # longer paragraph shown above the grid
    country_chip: str    # single emoji or symbol for the hero pill
    hero_image: str      # relative path under static/
    category_slugs: tuple[str, ...]   # curated categories (top picks first)
    event_slugs: tuple[str, ...]      # curated events
    # Free-text keywords used as a listing-title boost filter. Kept small
    # so ``icontains`` queries stay fast on SQLite.
    keywords: tuple[str, ...] = field(default_factory=tuple)


UNIVERSES: dict[str, Universe] = {
    "marocain": Universe(
        slug="marocain",
        label=_("Moroccan universe"),
        headline=_("The Moroccan universe — from mint tea to walima."),
        subtitle=_(
            "Pâtisseries marocaines, traiteurs, caftans, henné et décor inspirés "
            "du Maroc — choisis chez des prestataires qui vivent la tradition."
        ),
        editorial=_(
            "The Moroccan table speaks in mint tea, warm spices, and soft "
            "threads of gold. Our Moroccan universe gathers bakers, caterers, "
            "caftan tailors, henna artists, and decorators who carry that "
            "heritage forward — curated so your next celebration feels "
            "authentic, not generic."
        ),
        country_chip="🇲🇦",
        hero_image="img/curated/universes/morocco.jpg",
        category_slugs=(
            "sweets-and-desserts",
            "full-catering",
            "clothing-and-attire",
            "beauty-and-adornment",
            "home-and-decor",
            "gifts-and-keepsakes",
        ),
        event_slugs=("wedding", "walima", "nikah", "eid-al-fitr", "ramadan"),
        keywords=("marocain", "moroccan", "maroc", "morocco", "tagine", "caftan", "menthe"),
    ),
    "algerien": Universe(
        slug="algerien",
        label=_("Algerian universe"),
        headline=_("The Algerian universe — family tables, big welcomes."),
        subtitle=_(
            "Couscous, gâteaux algériens, robes traditionnelles, accueil familial — "
            "trouvez des prestataires qui font honneur à l'hospitalité algérienne."
        ),
        editorial=_(
            "The Algerian celebration is generous, unhurried, rooted in family. "
            "This universe brings together caterers of couscous and mechoui, "
            "pastry chefs of baklawa and makrout, tailors of karakou and chedda, "
            "and hosting experts who know how to welcome a room full of guests."
        ),
        country_chip="🇩🇿",
        hero_image="img/curated/universes/algeria.jpg",
        category_slugs=(
            "full-catering",
            "sweets-and-desserts",
            "clothing-and-attire",
            "home-and-decor",
            "events-and-entertainment",
            "gifts-and-keepsakes",
        ),
        event_slugs=("wedding", "walima", "nikah", "aqiqah", "eid-al-adha"),
        keywords=("algerien", "algerian", "algerie", "algeria", "couscous", "karakou", "mechoui"),
    ),
    "tunisien": Universe(
        slug="tunisien",
        label=_("Tunisian universe"),
        headline=_("The Tunisian universe — refined sweets, gentle hospitality."),
        subtitle=_(
            "Pâtisseries, baklava, cadeaux et décor inspirés de la Tunisie — "
            "des prestataires attachés au savoir-faire tunisien."
        ),
        editorial=_(
            "Tunisian celebrations turn sweetness into an art form: baklava "
            "nests, samsa, kaak warka, orange-blossom everything. This universe "
            "gathers pastry specialists, gift-box curators, caterers and "
            "decorators whose craft carries the Tunisian eye for detail."
        ),
        country_chip="🇹🇳",
        hero_image="img/curated/universes/tunisia.jpg",
        category_slugs=(
            "sweets-and-desserts",
            "gifts-and-keepsakes",
            "full-catering",
            "home-and-decor",
            "beauty-and-adornment",
        ),
        event_slugs=("wedding", "walima", "eid-al-fitr", "ramadan", "engagement"),
        keywords=("tunisien", "tunisian", "tunisie", "tunisia", "baklava", "samsa", "fleur d'oranger"),
    ),
    "oriental": Universe(
        slug="oriental",
        label=_("Oriental universe"),
        headline=_("The Oriental universe — spices, dates, and refined gifting."),
        subtitle=_(
            "Épices, dattes, tenues khaleeji, parfums oud et coffrets cérémoniels — "
            "l'Orient pour vos événements les plus importants."
        ),
        editorial=_(
            "From the souqs of the Gulf to Levantine hospitality, the Oriental "
            "universe is built around abundance and refinement: oud perfumes, "
            "premium dates, khaleeji abayas, and gift boxes made to be passed "
            "from host to guest. Curated for the big, formal moments."
        ),
        country_chip="OR",
        hero_image="img/curated/universes/orient.jpg",
        category_slugs=(
            "gifts-and-keepsakes",
            "beauty-and-adornment",
            "clothing-and-attire",
            "home-and-decor",
            "prayer-essentials-cat",
            "food-and-catering",
        ),
        event_slugs=("wedding", "walima", "nikah", "eid-al-adha", "eid-al-fitr"),
        keywords=("oriental", "khaleeji", "gulf", "arabian", "oud", "dates"),
    ),
}


# Back-compat slug aliases. The URL scheme is ``/univers/<slug>/`` but an
# older build or an accidental English request might use these — resolve
# them to the canonical French slug.
ALIASES: dict[str, str] = {
    "moroccan": "marocain",
    "maroc": "marocain",
    "algerian": "algerien",
    "algerie": "algerien",
    "tunisian": "tunisien",
    "tunisie": "tunisien",
    "orient": "oriental",
}


def resolve(slug: str) -> Universe | None:
    """Return the ``Universe`` for a slug (canonical or alias)."""
    canonical = ALIASES.get(slug.lower(), slug.lower())
    return UNIVERSES.get(canonical)


def all_universes() -> list[Universe]:
    """Stable ordering matches the home-page tile row: MA, DZ, TN, ✧."""
    return [UNIVERSES[s] for s in ("marocain", "algerien", "tunisien", "oriental")]
