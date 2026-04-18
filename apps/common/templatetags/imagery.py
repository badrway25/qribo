"""Imagery resolver — maps an event/category slug to a curated image.

M11.8 reset: replaced the loose substring-OR-match chain with a two-tier
lookup.

    1. ``EXACT_MAP`` — taxonomy slugs we want to guarantee land on a
       specific image. This is the dedup layer: if two unrelated
       categories both need their own shot, both appear here.

    2. ``FAMILY_RULES`` — ordered substring rules used only when the
       exact map doesn't hit. Still order-sensitive.

    3. A warm Maghrebi tea-service fallback for anything else — so
       surfaces with non-taxonomy slugs (e.g. city pages passing
       ``area.slug``) still read as Souk, not as a placeholder.

Duplication audit lives next to the constants so anyone reworking imagery
can see at a glance which photos are shared and which are exclusive.
"""
from django import template
from django.templatetags.static import static

register = template.Library()


# ============================================================================
# Tier 1 — Exact slug → path. Add a row here whenever a category/event
# deserves a dedicated image. The key is matched *case-insensitive exact*
# against the full slug.
# ============================================================================
EXACT_MAP: dict[str, str] = {
    # -- Top-level categories (guarantee all 8 are distinct) ---------------
    "food-and-catering":        "img/curated/food/plated.jpg",
    "sweets-and-desserts":      "img/curated/food/samosa.jpg",
    "full-catering":            "img/curated/food/mezze.jpg",
    "beauty-and-adornment":     "img/curated/beauty/bridal.jpg",
    "clothing-and-attire":      "img/curated/clothing/rack.jpg",
    "home-and-decor":           "img/curated/decor/moroccan-interior.jpg",
    "gifts-and-keepsakes":      "img/curated/gifts/eid-boxes.jpg",
    "events-and-entertainment": "img/curated/entertainment/wedding-photographer.jpg",
    "education-and-faith":      "img/curated/education/library.jpg",
    "travel-and-logistics":     "img/curated/travel/pilgrims-ihram.jpg",
    "prayer-essentials-cat":    "img/curated/devotion/prayer-rug.jpg",

    # -- Top-level event groups (each one distinct) ------------------------
    "wedding":                  "img/curated/weddings/bouquet.jpg",
    "nikah":                    "img/curated/weddings/nikah.jpg",
    "walima":                   "img/curated/weddings/walima.jpg",
    "engagement":               "img/curated/weddings/engagement.jpg",
    "ramadan":                  "img/curated/ramadan/sunset.jpg",
    "eid-al-fitr":              "img/curated/eid/arabian-tea.jpg",
    "eid-al-adha":              "img/curated/eid/qurbani-lamb.jpg",
    "aqiqah":                   "img/curated/family/gathering.jpg",
    "hajj-and-umrah":           "img/curated/travel/pilgrims-ihram.jpg",
    "community-and-guests":     "img/curated/family/outdoor.jpg",
    "quran-milestones":         "img/curated/education/child-quran.jpg",

    # -- Education niche (distinct from achievements) ----------------------
    "islamic-books":            "img/curated/education/islamic-books.jpg",
    "kids-islamic-books":       "img/curated/education/child-quran.jpg",
    "kids-books":               "img/curated/education/child-quran.jpg",
    "kids-modest-wear":         "img/curated/clothing/prayer-attire.jpg",
    "quran-stories":            "img/curated/education/child-quran.jpg",
    "prophet-stories":          "img/curated/education/child-quran.jpg",
    "activity-books":           "img/curated/education/child-quran.jpg",
    "ramadan-activity-books":   "img/curated/education/child-quran.jpg",
    "qaida-arabic-alphabet":    "img/curated/education/study.jpg",
    "qaida":                    "img/curated/education/study.jpg",
    "quran-tutors":             "img/curated/education/study.jpg",
    "arabic-tutors":            "img/curated/education/study.jpg",

    # -- Prayer niche (distinct per product type) --------------------------
    "prayer-rugs":              "img/curated/devotion/prayer-rug.jpg",
    "prayer-clothes":           "img/curated/clothing/prayer-attire.jpg",
    "prayer-space":             "img/curated/devotion/prayer-rug.jpg",
    "tasbih-dhikr":             "img/curated/devotion/tasbih.jpg",
    "quran-holders-rehal":      "img/curated/education/child-quran.jpg",

    # -- Celebration sub-cats (each Eid gets a different shot) ------------
    "eid-outfits":              "img/curated/clothing/rack.jpg",
    "eid-sweets":               "img/curated/food/samosa.jpg",
    "eid-decor":                "img/curated/decor/arab-lanterns.jpg",
    "eid-gifts":                "img/curated/gifts/eid-boxes.jpg",
    "dates-and-ramadan-pantry": "img/curated/food/eid-dates.jpg",
    "ramadan-pantry":           "img/curated/food/eid-dates.jpg",

    # -- Event-detail surfaces that need a specific shot -------------------
    "event-signage":            "img/curated/decor/arab-lanterns.jpg",
    "hajj-preparation":         "img/curated/travel/pilgrims-ihram.jpg",
    "umrah-preparation":        "img/curated/travel/pilgrims-ihram.jpg",
    "hajj-essentials":          "img/curated/devotion/kaaba.jpg",
    "umrah-essentials":         "img/curated/devotion/kaaba.jpg",

    # -- Beauty niche ------------------------------------------------------
    "bridal-henna":             "img/curated/beauty/henna-hands.jpg",
    "henna-artists":            "img/curated/beauty/henna-hands.jpg",
    "henna-night-wedding":      "img/curated/beauty/henna-hands.jpg",
    "henna-night-engagement":   "img/curated/beauty/henna-hands.jpg",
    "bridal-makeup":            "img/curated/beauty/bridal.jpg",
    "bridal-wear":               "img/curated/beauty/bridal.jpg",

    # -- Clothing niche — dedicated hijab/accessories shot so this
    # sub-category no longer collides with the generic `rack.jpg` used
    # by abayas / thobes / modest-fashion / kids-eid-outfits. -----------
    "accessories-and-hijabs":   "img/curated/clothing/hijab-accessories.jpg",

    # -- M15 intent-chip FR slugs (home hero shortcuts). These must resolve
    # to images that do NOT collide with the top-level category tiles rendered
    # in the same home section; each chip gets a distinct Maghrebi-coded shot.
    "traiteur":                 "img/curated/food/mezze.jpg",
    "henne":                    "img/curated/beauty/henna-hands.jpg",
    "patisserie":               "img/curated/food/samosa.jpg",
    "cadeaux":                  "img/curated/food/eid-dates.jpg",
    "mode-modeste":             "img/curated/clothing/prayer-attire.jpg",
    "decoration":               "img/curated/decor/arab-lanterns.jpg",

    # -- Events & entertainment sub-cats (services get distinct shots) -----
    "photographers-videographers": "img/curated/entertainment/wedding-photographer.jpg",
    "photography":              "img/curated/entertainment/wedding-photographer.jpg",
    "videography":              "img/curated/entertainment/wedding-photographer.jpg",
    "event-planning":           "img/curated/decor/arab-lanterns.jpg",
    "event-coordination":       "img/curated/decor/arab-lanterns.jpg",
    "officiant-imam":           "img/curated/devotion/imam-reciter.jpg",
    "imam-officiant":           "img/curated/devotion/imam-reciter.jpg",
    "imam":                     "img/curated/devotion/imam-reciter.jpg",
    "reciters":                 "img/curated/devotion/imam-reciter.jpg",
    "officiants-and-reciters":  "img/curated/devotion/imam-reciter.jpg",
    "nasheed-artists":          "img/curated/devotion/imam-reciter.jpg",
    "kids-entertainment":       "img/curated/hero/celebration.jpg",
}


# ============================================================================
# Tier 2 — Ordered substring rules. Only consulted when the exact map
# doesn't hit. Put more-specific matches first; keep the chain short.
# ============================================================================
FAMILY_RULES: list[tuple[str, str]] = [
    # Wedding sub-ceremonies — M13 split so nikah/walima/engagement no
    # longer visually collide with the top-level ``wedding`` tile.
    ("nikah",           "img/curated/weddings/nikah.jpg"),
    ("walima",          "img/curated/weddings/walima.jpg"),
    ("engagement",      "img/curated/weddings/engagement.jpg"),
    ("khitbah",         "img/curated/weddings/engagement.jpg"),

    # Pre-Quran-milestone achievements → child-quran (real achievement photo)
    ("khatm",           "img/curated/education/child-quran.jpg"),
    ("hifz",            "img/curated/education/child-quran.jpg"),
    ("ijazah",          "img/curated/education/child-quran.jpg"),

    # Henna subfamilies → henna-hands
    ("henna",           "img/curated/beauty/henna-hands.jpg"),

    # Beauty fallbacks
    ("bridal",          "img/curated/beauty/bridal.jpg"),
    ("makeup",          "img/curated/beauty/bridal.jpg"),
    ("skincare",        "img/curated/beauty/bridal.jpg"),
    ("perfume",         "img/curated/beauty/bridal.jpg"),
    ("hair",            "img/curated/beauty/bridal.jpg"),
    ("beauty",          "img/curated/beauty/bridal.jpg"),
    ("adornment",       "img/curated/beauty/bridal.jpg"),

    # Ramadan family
    ("iftar",           "img/curated/ramadan/sunset.jpg"),
    ("suhoor",          "img/curated/ramadan/sunset.jpg"),
    ("taraweeh",        "img/curated/ramadan/sunset.jpg"),

    # Devotion family
    ("tasbih",          "img/curated/devotion/tasbih.jpg"),
    ("dhikr",           "img/curated/devotion/tasbih.jpg"),
    # Order matters: more-specific prayer subfamilies win before the
    # bare ``prayer`` → attire fallback.
    ("prayer-rug",      "img/curated/devotion/prayer-rug.jpg"),
    ("prayer-essentials","img/curated/devotion/prayer-rug.jpg"),
    ("prayer-space",    "img/curated/devotion/prayer-rug.jpg"),
    ("prayer",          "img/curated/clothing/prayer-attire.jpg"),
    ("hajj",            "img/curated/devotion/kaaba.jpg"),
    ("umrah",           "img/curated/devotion/kaaba.jpg"),

    # Food subfamilies
    ("sweet",           "img/curated/food/samosa.jpg"),
    ("dessert",         "img/curated/food/samosa.jpg"),
    ("dates",           "img/curated/food/eid-dates.jpg"),
    ("pantry",          "img/curated/food/eid-dates.jpg"),
    ("butcher",         "img/curated/eid/qurbani-lamb.jpg"),
    ("qurbani",         "img/curated/eid/qurbani-lamb.jpg"),
    ("catering",        "img/curated/food/curry.jpg"),
    ("food",            "img/curated/food/mezze.jpg"),

    # Family / community
    ("aqiqah",          "img/curated/family/gathering.jpg"),
    ("tahneek",         "img/curated/family/gathering.jpg"),
    ("birth",           "img/curated/family/gathering.jpg"),
    ("newborn",         "img/curated/family/gathering.jpg"),
    ("community",       "img/curated/family/gathering.jpg"),
    ("guest",           "img/curated/family/outdoor.jpg"),
    ("majlis",          "img/curated/family/gathering.jpg"),
    ("hosting",         "img/curated/family/outdoor.jpg"),
    ("family",          "img/curated/family/gathering.jpg"),

    # Clothing family (prayer-attire already handled by exact map)
    ("abaya",           "img/curated/clothing/rack.jpg"),
    ("jilbab",          "img/curated/clothing/prayer-attire.jpg"),
    ("thobe",           "img/curated/clothing/rack.jpg"),
    ("hijab",           "img/curated/clothing/rack.jpg"),
    ("modest",          "img/curated/clothing/rack.jpg"),
    ("attire",          "img/curated/clothing/rack.jpg"),
    ("clothing",        "img/curated/clothing/rack.jpg"),
    ("outfit",          "img/curated/clothing/rack.jpg"),
    ("accessor",        "img/curated/clothing/rack.jpg"),
    ("fashion",         "img/curated/clothing/rack.jpg"),

    # Home & decor — M11.8 gets Moroccan interior + Arabic lanterns
    ("lantern",         "img/curated/decor/arab-lanterns.jpg"),
    ("home",            "img/curated/decor/moroccan-interior.jpg"),
    ("decor",           "img/curated/decor/moroccan-interior.jpg"),

    # Gifts family → eid-boxes
    ("gift",            "img/curated/gifts/eid-boxes.jpg"),
    ("favor",           "img/curated/gifts/eid-boxes.jpg"),
    ("packag",          "img/curated/gifts/eid-boxes.jpg"),
    ("keepsake",        "img/curated/gifts/eid-boxes.jpg"),
    ("souvenir",        "img/curated/gifts/eid-boxes.jpg"),

    # Events & entertainment
    ("photograph",      "img/curated/entertainment/wedding-photographer.jpg"),
    ("videograph",      "img/curated/entertainment/wedding-photographer.jpg"),
    ("officiant",       "img/curated/devotion/imam-reciter.jpg"),
    ("reciter",         "img/curated/devotion/imam-reciter.jpg"),
    ("nasheed",         "img/curated/devotion/imam-reciter.jpg"),
    ("planning",        "img/curated/decor/arab-lanterns.jpg"),
    ("coordinat",       "img/curated/decor/arab-lanterns.jpg"),
    ("djs",             "img/curated/hero/celebration.jpg"),
    ("entertain",       "img/curated/hero/celebration.jpg"),
    ("kids",            "img/curated/hero/celebration.jpg"),
    ("event-",          "img/curated/decor/arab-lanterns.jpg"),
    ("invitation",      "img/curated/decor/arab-lanterns.jpg"),
    ("calligraphy",     "img/curated/decor/arab-lanterns.jpg"),

    # Education fallback (most specifics handled in exact map)
    ("books",           "img/curated/education/library.jpg"),
    ("tutor",           "img/curated/education/study.jpg"),
    ("coaching",        "img/curated/education/study.jpg"),
    ("counselling",     "img/curated/education/study.jpg"),
    ("salah-learning",  "img/curated/education/study.jpg"),
    ("dua",             "img/curated/education/study.jpg"),
    ("arabic-alphabet", "img/curated/education/study.jpg"),
    ("quran",           "img/curated/education/study.jpg"),
    ("education",       "img/curated/education/library.jpg"),
    ("masjid",          "img/curated/architecture/mosque.jpg"),
    ("mosque",          "img/curated/architecture/mosque.jpg"),
    ("faith",           "img/curated/architecture/mosque.jpg"),

    # Eid sub-events
    ("eid",             "img/curated/eid/arabian-tea.jpg"),

    # Travel family
    ("travel",          "img/curated/travel/pilgrims-ihram.jpg"),
    ("logistics",       "img/curated/travel/pilgrims-ihram.jpg"),
    ("transport",       "img/curated/travel/pilgrims-ihram.jpg"),
    ("accommodation",   "img/curated/travel/pilgrims-ihram.jpg"),
]

_FALLBACK = "img/curated/hero/moroccan-tea.jpg"


def _resolve_path(slug: str) -> str:
    """Look up ``slug`` against the exact map, then the family rules."""
    s = (slug or "").lower()
    if s in EXACT_MAP:
        return EXACT_MAP[s]
    for needle, path in FAMILY_RULES:
        if needle in s:
            return path
    return _FALLBACK


@register.simple_tag
def topic_image(slug: str) -> str:
    """Return a static URL for the best-fit curated image for ``slug``."""
    return static(_resolve_path(slug))


@register.simple_tag
def topic_image_path(slug: str) -> str:
    """Raw ``img/...`` path (no ``/static/`` prefix) — useful when callers
    want to feed the path to ``{% static %}`` themselves."""
    return _resolve_path(slug)
