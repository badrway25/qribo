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
    # Hajj / Umrah
    ("hajj", "img/curated/hajj/journey.svg"),
    ("umrah", "img/curated/hajj/journey.svg"),
    # Calligraphy + invitations
    ("calligraphy", "img/curated/calligraphy/script.svg"),
    ("invitation", "img/curated/calligraphy/script.svg"),
    # Eid
    ("eid-al-fitr", "img/curated/eid/morning.svg"),
    ("eid-al-adha", "img/curated/eid/morning.svg"),
    ("eid", "img/curated/eid/morning.svg"),
    # Gifts / favors / packaging
    ("gift", "img/curated/gifts/boxes.svg"),
    ("favor", "img/curated/gifts/boxes.svg"),
    ("packag", "img/curated/gifts/boxes.svg"),
    ("keepsake", "img/curated/gifts/boxes.svg"),
    # Wedding family
    ("wedding", "img/curated/weddings/nikah.svg"),
    ("nikah", "img/curated/weddings/nikah.svg"),
    ("walima", "img/curated/weddings/nikah.svg"),
    ("engagement", "img/curated/weddings/nikah.svg"),
    ("khitbah", "img/curated/weddings/nikah.svg"),
    # Beauty & adornment
    ("henna", "img/curated/henna/artistry.svg"),
    ("modest", "img/curated/henna/artistry.svg"),
    ("beauty", "img/curated/beauty/adornment.svg"),
    ("adornment", "img/curated/beauty/adornment.svg"),
    ("bridal", "img/curated/beauty/adornment.svg"),
    ("makeup", "img/curated/beauty/adornment.svg"),
    ("hair", "img/curated/beauty/adornment.svg"),
    ("skincare", "img/curated/beauty/adornment.svg"),
    ("perfume", "img/curated/beauty/adornment.svg"),
    # Ramadan
    ("ramadan", "img/curated/ramadan/iftar.svg"),
    ("iftar", "img/curated/ramadan/iftar.svg"),
    ("suhoor", "img/curated/ramadan/iftar.svg"),
    ("taraweeh", "img/curated/ramadan/iftar.svg"),
    # Food
    ("food", "img/curated/food/sweets.svg"),
    ("sweet", "img/curated/food/sweets.svg"),
    ("dessert", "img/curated/food/sweets.svg"),
    ("catering", "img/curated/food/sweets.svg"),
    ("butcher", "img/curated/food/sweets.svg"),
    ("dates", "img/curated/food/sweets.svg"),
    ("pantry", "img/curated/food/sweets.svg"),
    ("qurbani", "img/curated/food/sweets.svg"),
    # Family / community
    ("family", "img/curated/family/gathering.svg"),
    ("community", "img/curated/family/gathering.svg"),
    ("guest", "img/curated/family/gathering.svg"),
    ("majlis", "img/curated/family/gathering.svg"),
    ("dinner", "img/curated/family/gathering.svg"),
    ("newborn", "img/curated/family/gathering.svg"),
    ("aqiqah", "img/curated/family/gathering.svg"),
    ("birth", "img/curated/family/gathering.svg"),
    ("tahneek", "img/curated/family/gathering.svg"),
    ("hosting", "img/curated/family/gathering.svg"),
    # Clothing & attire
    ("clothing", "img/curated/clothing/fabric.svg"),
    ("attire", "img/curated/clothing/fabric.svg"),
    ("abaya", "img/curated/clothing/fabric.svg"),
    ("jilbab", "img/curated/clothing/fabric.svg"),
    ("thobe", "img/curated/clothing/fabric.svg"),
    ("hijab", "img/curated/clothing/fabric.svg"),
    ("accessor", "img/curated/clothing/fabric.svg"),
    ("outfit", "img/curated/clothing/fabric.svg"),
    ("fashion", "img/curated/clothing/fabric.svg"),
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
    # Education & faith (Quran milestones use this image family)
    ("quran", "img/curated/education/quran.svg"),
    ("khatm", "img/curated/education/quran.svg"),
    ("hifz", "img/curated/education/quran.svg"),
    ("ijazah", "img/curated/education/quran.svg"),
    ("tutor", "img/curated/education/quran.svg"),
    ("coaching", "img/curated/education/quran.svg"),
    ("counselling", "img/curated/education/quran.svg"),
    ("education", "img/curated/education/quran.svg"),
    ("faith", "img/curated/education/quran.svg"),
    ("arabic-tutors", "img/curated/education/quran.svg"),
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
