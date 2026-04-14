"""Imagery resolver — maps an event/category slug to the best-fit curated
image under `static/img/curated/`. Falls back to the neutral sand gradient.

Used by event and category tile partials to give each taxonomy family a
visually distinct tile without hand-assigning images in the template.
"""
from django import template
from django.templatetags.static import static

register = template.Library()


# Ordered rules: the first slug-substring match wins. Order matters — put
# more-specific terms before broader ones.
_RULES: list[tuple[str, str]] = [
    # =====================================================================
    # M8.7 — Most-specific rules MUST come first so older generic rules
    # (e.g. ``kids`` → entertainment, ``quran`` → study) don't pre-empt them.
    # =====================================================================
    ("kids-islamic-books", "img/curated/education/library.jpg"),
    ("kids-modest-wear", "img/curated/clothing/rack.jpg"),
    ("kids-books", "img/curated/education/library.jpg"),
    ("ramadan-activity-books", "img/curated/education/library.jpg"),
    ("activity-books", "img/curated/education/library.jpg"),
    ("prophet-stories", "img/curated/education/library.jpg"),
    ("quran-stories", "img/curated/education/library.jpg"),
    ("quran-holders-rehal", "img/curated/decor/lanterns.svg"),
    ("quran-holders", "img/curated/decor/lanterns.svg"),
    ("rehal", "img/curated/decor/lanterns.svg"),
    ("islamic-books", "img/curated/education/library.jpg"),
    ("books", "img/curated/education/library.jpg"),
    ("qaida-arabic-alphabet", "img/curated/education/study.jpg"),
    ("qaida", "img/curated/education/study.jpg"),
    ("arabic-alphabet", "img/curated/education/study.jpg"),
    ("salah-learning", "img/curated/education/study.jpg"),
    ("dua-salah-learning", "img/curated/education/study.jpg"),
    ("dua-learning", "img/curated/education/study.jpg"),
    ("dua", "img/curated/education/study.jpg"),
    ("prayer-rug", "img/curated/decor/lanterns.svg"),
    ("prayer-clothes", "img/curated/clothing/rack.jpg"),
    ("tasbih", "img/curated/decor/lanterns.svg"),
    ("dhikr", "img/curated/decor/lanterns.svg"),
    ("prayer-essentials", "img/curated/decor/lanterns.svg"),
    ("prayer-space", "img/curated/decor/lanterns.svg"),
    ("imam-officiant", "img/curated/calligraphy/script.svg"),
    ("imam", "img/curated/calligraphy/script.svg"),
    ("event-signage", "img/curated/calligraphy/script.svg"),
    ("dessert-table", "img/curated/food/samosa.jpg"),
    ("umrah-essentials", "img/curated/hajj/journey.svg"),
    ("hajj-essentials", "img/curated/hajj/journey.svg"),
    ("islamic-gift-sets", "img/curated/gifts/boxes.svg"),
    # =====================================================================
    # Original (M3 / M7.x) rules below — order preserved for back-compat.
    # =====================================================================
    # Hajj / Umrah
    ("hajj", "img/curated/hajj/journey.svg"),
    ("umrah", "img/curated/hajj/journey.svg"),
    # Calligraphy + invitations
    ("calligraphy", "img/curated/calligraphy/script.svg"),
    ("invitation", "img/curated/calligraphy/script.svg"),
    # Eid — real celebration-table photo doubles for eid's "warm morning" mood
    ("eid-al-fitr", "img/curated/hero/celebration.jpg"),
    ("eid-al-adha", "img/curated/hero/celebration.jpg"),
    ("eid", "img/curated/hero/celebration.jpg"),
    # Gifts / favors / packaging
    ("gift", "img/curated/gifts/boxes.svg"),
    ("favor", "img/curated/gifts/boxes.svg"),
    ("packag", "img/curated/gifts/boxes.svg"),
    ("keepsake", "img/curated/gifts/boxes.svg"),
    # Wedding family — real bouquet close-up with warm backlight
    ("wedding", "img/curated/weddings/bouquet.jpg"),
    ("nikah", "img/curated/weddings/bouquet.jpg"),
    ("walima", "img/curated/weddings/bouquet.jpg"),
    ("engagement", "img/curated/weddings/bouquet.jpg"),
    ("khitbah", "img/curated/weddings/bouquet.jpg"),
    # Beauty & adornment
    ("henna", "img/curated/henna/artistry.svg"),
    ("modest", "img/curated/clothing/rack.jpg"),
    ("beauty", "img/curated/beauty/adornment.svg"),
    ("adornment", "img/curated/beauty/adornment.svg"),
    ("bridal", "img/curated/beauty/adornment.svg"),
    ("makeup", "img/curated/beauty/adornment.svg"),
    ("hair", "img/curated/beauty/adornment.svg"),
    ("skincare", "img/curated/beauty/adornment.svg"),
    ("perfume", "img/curated/beauty/adornment.svg"),
    # Ramadan — warm golden-hour sunset, the moment iftar breaks
    ("ramadan", "img/curated/ramadan/sunset.jpg"),
    ("iftar", "img/curated/ramadan/sunset.jpg"),
    ("suhoor", "img/curated/ramadan/sunset.jpg"),
    ("taraweeh", "img/curated/ramadan/sunset.jpg"),
    # Food — three real shots; pick the most specific match first
    ("sweet", "img/curated/food/samosa.jpg"),
    ("dessert", "img/curated/food/samosa.jpg"),
    ("dates", "img/curated/food/samosa.jpg"),
    ("pantry", "img/curated/food/samosa.jpg"),
    ("butcher", "img/curated/food/mezze.jpg"),
    ("qurbani", "img/curated/food/mezze.jpg"),
    ("catering", "img/curated/food/curry.jpg"),
    ("food", "img/curated/food/mezze.jpg"),
    # Family / community — real mother + child, warm light
    ("family", "img/curated/family/gathering.jpg"),
    ("community", "img/curated/family/gathering.jpg"),
    ("guest", "img/curated/family/gathering.jpg"),
    ("majlis", "img/curated/family/gathering.jpg"),
    ("dinner", "img/curated/family/gathering.jpg"),
    ("newborn", "img/curated/family/gathering.jpg"),
    ("aqiqah", "img/curated/family/gathering.jpg"),
    ("birth", "img/curated/family/gathering.jpg"),
    ("tahneek", "img/curated/family/gathering.jpg"),
    ("hosting", "img/curated/family/gathering.jpg"),
    # Clothing & attire — real clothing rack in muted tones
    ("clothing", "img/curated/clothing/rack.jpg"),
    ("attire", "img/curated/clothing/rack.jpg"),
    ("abaya", "img/curated/clothing/rack.jpg"),
    ("jilbab", "img/curated/clothing/rack.jpg"),
    ("thobe", "img/curated/clothing/rack.jpg"),
    ("hijab", "img/curated/clothing/rack.jpg"),
    ("accessor", "img/curated/clothing/rack.jpg"),
    ("outfit", "img/curated/clothing/rack.jpg"),
    ("fashion", "img/curated/clothing/rack.jpg"),
    # Home & decor
    ("home", "img/curated/decor/lanterns.svg"),
    ("decor", "img/curated/decor/lanterns.svg"),
    # Events & entertainment
    ("entertain", "img/curated/entertainment/stage.svg"),
    ("officiant", "img/curated/entertainment/stage.svg"),
    ("reciter", "img/curated/entertainment/stage.svg"),
    ("photograph", "img/curated/entertainment/stage.svg"),
    ("videograph", "img/curated/entertainment/stage.svg"),
    ("planning", "img/curated/entertainment/stage.svg"),
    ("coordinat", "img/curated/entertainment/stage.svg"),
    ("djs", "img/curated/entertainment/stage.svg"),
    ("nasheed", "img/curated/entertainment/stage.svg"),
    ("kids", "img/curated/entertainment/stage.svg"),
    ("event-", "img/curated/entertainment/stage.svg"),
    # Education & faith — Quran milestones (Khatm / Hifz / Ijazah) keep the
    # ceremonial calligraphy/script SVG — those are achievement events, not
    # study time. Tutoring + general Quran/Arabic falls to the quiet-study
    # photo via the M8.7 top-block rules above.
    ("khatm", "img/curated/calligraphy/script.svg"),
    ("hifz", "img/curated/calligraphy/script.svg"),
    ("ijazah", "img/curated/calligraphy/script.svg"),
    ("quran-tutors", "img/curated/education/study.jpg"),
    ("arabic-tutors", "img/curated/education/study.jpg"),
    ("tutor", "img/curated/education/study.jpg"),
    ("coaching", "img/curated/education/study.jpg"),
    ("counselling", "img/curated/education/study.jpg"),
    ("quran", "img/curated/education/study.jpg"),
    ("education", "img/curated/education/library.jpg"),
    ("faith", "img/curated/education/study.jpg"),
    # Travel & logistics
    ("travel", "img/curated/travel/path.svg"),
    ("logistics", "img/curated/travel/path.svg"),
    ("transport", "img/curated/travel/path.svg"),
    ("accommodation", "img/curated/travel/path.svg"),
]

_FALLBACK = "img/placeholders/tile-sand.svg"


def _resolve_path(slug: str) -> str:
    s = (slug or "").lower()
    for needle, path in _RULES:
        if needle in s:
            return path
    return _FALLBACK


@register.simple_tag
def topic_image(slug: str) -> str:
    """Returns an absolute static URL for the best-fit curated image."""
    return static(_resolve_path(slug))
