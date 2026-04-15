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
    # M9.2 — Pexels-sourced real photography replaces the previous
    # abstract SVG / architecture fallback for every devotional family.
    # Each route below points at a specific, contextually chosen shot.
    ("prayer-rugs", "img/curated/devotion/prayer-rug.jpg"),
    ("prayer-rug", "img/curated/devotion/prayer-rug.jpg"),
    ("prayer-clothes", "img/curated/clothing/rack.jpg"),
    ("tasbih-dhikr", "img/curated/devotion/tasbih.jpg"),
    ("tasbih", "img/curated/devotion/tasbih.jpg"),
    ("dhikr", "img/curated/devotion/tasbih.jpg"),
    # Prayer essentials parent + space setup: the man-on-rug shot reads as
    # "this is what you'd be buying for" — warmer than the Kaaba shot.
    ("prayer-essentials", "img/curated/devotion/prayer-rug.jpg"),
    ("prayer-space", "img/curated/devotion/prayer-rug.jpg"),
    # Imam / officiant / reciters get the imam-on-minbar photo — ceremonial,
    # dignified, unambiguous.
    ("imam-officiant", "img/curated/devotion/imam-reciter.jpg"),
    ("imam", "img/curated/devotion/imam-reciter.jpg"),
    ("officiants-and-reciters", "img/curated/devotion/imam-reciter.jpg"),
    # M11.6 — event signage gets the real wedding-bouquet shot rather than
    # an abstract calligraphy SVG; signage is hung *at* an event, so an
    # event-coded photo reads better than a script glyph.
    ("event-signage", "img/curated/weddings/bouquet.jpg"),
    ("dessert-table", "img/curated/food/samosa.jpg"),
    # Umrah + Hajj essentials + the whole hajj-and-umrah group get the
    # Kaaba photo — the most trust-signalling image for a pilgrim-kit
    # shopper. Parent group + preparation sub-events all share this.
    ("umrah-essentials", "img/curated/devotion/kaaba.jpg"),
    ("hajj-essentials", "img/curated/devotion/kaaba.jpg"),
    ("hajj-and-umrah", "img/curated/devotion/kaaba.jpg"),
    ("hajj-preparation", "img/curated/devotion/kaaba.jpg"),
    ("umrah-preparation", "img/curated/devotion/kaaba.jpg"),
    ("hajj", "img/curated/devotion/kaaba.jpg"),
    ("umrah", "img/curated/devotion/kaaba.jpg"),
    ("islamic-gift-sets", "img/curated/gifts/boxes.svg"),
    # Dates + Ramadan pantry get the dates-with-tasbih still life — more
    # evocative than the curry/samosa food photos.
    ("dates-and-ramadan-pantry", "img/curated/food/eid-dates.jpg"),
    ("dates", "img/curated/food/eid-dates.jpg"),
    ("ramadan-pantry", "img/curated/food/eid-dates.jpg"),
    # =====================================================================
    # Original (M3 / M7.x) rules below — order preserved for back-compat.
    # =====================================================================
    # Hajj / Umrah (retained as belt-and-braces; preempted by top block).
    ("hajj", "img/curated/hajj/journey.svg"),
    ("umrah", "img/curated/hajj/journey.svg"),
    # Calligraphy + invitations
    ("calligraphy", "img/curated/calligraphy/script.svg"),
    ("invitation", "img/curated/calligraphy/script.svg"),
    # Eid — M9.15 differentiates the two Eid families:
    # Fitr evokes morning sweets + warm celebration → reuse celebration.jpg.
    # Adha centres on qurbani / meat sharing → route to the mezze photo so
    # the page reads as food/community, not sweets.
    ("eid-al-fitr", "img/curated/hero/celebration.jpg"),
    ("eid-al-adha", "img/curated/food/mezze.jpg"),
    ("eid-outfits", "img/curated/clothing/rack.jpg"),
    ("eid-sweets", "img/curated/food/samosa.jpg"),
    ("eid-decor", "img/curated/decor/lanterns.svg"),
    ("eid-gifts", "img/curated/gifts/boxes.svg"),
    ("eid", "img/curated/hero/celebration.jpg"),
    # Gifts / favors / packaging
    ("gift", "img/curated/gifts/boxes.svg"),
    ("favor", "img/curated/gifts/boxes.svg"),
    ("packag", "img/curated/gifts/boxes.svg"),
    ("keepsake", "img/curated/gifts/boxes.svg"),
    # Beauty & adornment — M9.2 Pexels photography.
    # MUST come before the wedding rules: slugs like "henna-night-wedding"
    # contain "wedding" as a substring, and we want the henna-specific route
    # to win the match.
    ("henna-night-wedding", "img/curated/beauty/henna-hands.jpg"),
    ("henna-night-engagement", "img/curated/beauty/henna-hands.jpg"),
    ("henna-artists", "img/curated/beauty/henna-hands.jpg"),
    ("henna", "img/curated/beauty/henna-hands.jpg"),
    # Wedding family — real bouquet close-up with warm backlight
    ("wedding", "img/curated/weddings/bouquet.jpg"),
    ("nikah", "img/curated/weddings/bouquet.jpg"),
    ("walima", "img/curated/weddings/bouquet.jpg"),
    ("engagement", "img/curated/weddings/bouquet.jpg"),
    ("khitbah", "img/curated/weddings/bouquet.jpg"),
    ("modest", "img/curated/clothing/rack.jpg"),
    # Bridal/makeup/adornment: the hands-in-lace photo fits everywhere.
    ("bridal-makeup", "img/curated/beauty/bridal.jpg"),
    ("bridal-wear", "img/curated/beauty/bridal.jpg"),
    ("bridal", "img/curated/beauty/bridal.jpg"),
    ("beauty-and-adornment", "img/curated/beauty/bridal.jpg"),
    ("beauty", "img/curated/beauty/bridal.jpg"),
    ("adornment", "img/curated/beauty/bridal.jpg"),
    ("makeup", "img/curated/beauty/bridal.jpg"),
    ("hair", "img/curated/beauty/bridal.jpg"),
    ("skincare", "img/curated/beauty/bridal.jpg"),
    ("perfume", "img/curated/beauty/bridal.jpg"),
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
    # M11.6 — home & decor reroutes from the abstract lanterns SVG to the
    # warm Taj-Mahal interior shot (Pexels). Reads as "premium decor for a
    # gathering", which is what these slugs really cover.
    ("home", "img/curated/architecture/mosque.jpg"),
    ("decor", "img/curated/architecture/mosque.jpg"),
    # Events & entertainment — M11.6: every photograph/videograph/officiant
    # routes to the bouquet shot (event-coded, warm, premium). Family +
    # community planners route to the gathering photo. The stage SVG was
    # too abstract to read as a real service.
    ("photograph", "img/curated/weddings/bouquet.jpg"),
    ("videograph", "img/curated/weddings/bouquet.jpg"),
    ("officiant", "img/curated/devotion/imam-reciter.jpg"),
    ("reciter", "img/curated/devotion/imam-reciter.jpg"),
    ("entertain", "img/curated/family/gathering.jpg"),
    ("planning", "img/curated/family/gathering.jpg"),
    ("coordinat", "img/curated/family/gathering.jpg"),
    ("djs", "img/curated/family/gathering.jpg"),
    ("nasheed", "img/curated/devotion/imam-reciter.jpg"),
    ("kids", "img/curated/family/gathering.jpg"),
    ("event-", "img/curated/family/gathering.jpg"),
    # Education & faith — Quran milestones (Khatm / Hifz / Ijazah) keep the
    # ceremonial calligraphy/script SVG — those are achievement events, not
    # study time. Tutoring + general Quran/Arabic falls to the quiet-study
    # photo via the M8.7 top-block rules above.
    # M11.6 — Quran milestones (Khatm/Hifz/Ijazah) get the real library
    # photo. Achievement events deserve a photograph, not a glyph.
    ("khatm", "img/curated/education/library.jpg"),
    ("hifz", "img/curated/education/library.jpg"),
    ("ijazah", "img/curated/education/library.jpg"),
    ("quran-tutors", "img/curated/education/study.jpg"),
    ("arabic-tutors", "img/curated/education/study.jpg"),
    ("tutor", "img/curated/education/study.jpg"),
    ("coaching", "img/curated/education/study.jpg"),
    ("counselling", "img/curated/education/study.jpg"),
    ("quran", "img/curated/education/study.jpg"),
    ("education", "img/curated/education/library.jpg"),
    ("faith", "img/curated/education/study.jpg"),
    # M11.6 — travel/logistics route to the architectural mosque shot —
    # signals "trip to the holy lands", which is what these categories are
    # really about, instead of a sand-dunes SVG.
    ("travel", "img/curated/architecture/mosque.jpg"),
    ("logistics", "img/curated/architecture/mosque.jpg"),
    ("transport", "img/curated/architecture/mosque.jpg"),
    ("accommodation", "img/curated/architecture/mosque.jpg"),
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
