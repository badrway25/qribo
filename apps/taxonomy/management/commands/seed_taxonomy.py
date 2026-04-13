"""Idempotent seed command for events + categories.

Sourced from ``docs/information_architecture.md``. Arabic and French
translations are provided where the term is a well-known loanword; the
rest are left blank (``name_*`` fields are ``blank=True``) and can be
filled by editors in the admin.

Running this twice is safe — ``update_or_create`` keyed on ``slug`` is
used throughout.
"""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.taxonomy.models import Category, Event

# ---------------------------------------------------------------------------
# Events: groups and their children.
# Each tuple = (slug, name_en, name_ar, name_fr).
# ---------------------------------------------------------------------------
EVENTS: list[dict] = [
    {
        "group": ("birth-and-family", "Birth & Family", "الولادة والعائلة", ""),
        "children": [
            ("newborn-welcome", "Newborn welcome", "استقبال المولود", ""),
            ("aqiqah", "Aqiqah", "عقيقة", ""),
            ("tahneek-gifts", "Tahneek gifts", "هدايا التحنيك", ""),
        ],
    },
    {
        "group": ("engagement", "Engagement", "الخطبة", "Fiançailles"),
        "children": [
            ("khitbah", "Khitbah", "خطبة", ""),
            ("henna-night-engagement", "Henna night (Engagement)", "ليلة الحناء (خطبة)", ""),
        ],
    },
    {
        "group": ("wedding", "Wedding", "زواج", "Mariage"),
        "children": [
            ("nikah", "Nikah", "نكاح", ""),
            ("walima", "Walima", "وليمة", ""),
            ("henna-night-wedding", "Henna night (Wedding)", "ليلة الحناء (زواج)", ""),
            ("pre-wedding-gifts", "Pre-wedding gifts", "هدايا ما قبل الزفاف", ""),
        ],
    },
    {
        "group": ("ramadan", "Ramadan", "رمضان", "Ramadan"),
        "children": [
            ("suhoor", "Suhoor", "سحور", ""),
            ("iftar", "Iftar", "إفطار", ""),
            ("ramadan-decor", "Ramadan decor", "ديكور رمضان", ""),
            ("ramadan-gifting", "Ramadan gifting", "هدايا رمضان", ""),
            ("taraweeh-essentials", "Taraweeh essentials", "مستلزمات التراويح", ""),
        ],
    },
    {
        "group": ("eid-al-fitr", "Eid al-Fitr", "عيد الفطر", "Aïd el-Fitr"),
        "children": [
            ("eid-gifts-fitr", "Eid gifts (Fitr)", "هدايا العيد (الفطر)", ""),
            ("eid-outfits-fitr", "Eid outfits (Fitr)", "ملابس العيد (الفطر)", ""),
            ("eid-sweets", "Eid sweets", "حلويات العيد", ""),
            ("eid-decor-fitr", "Eid decor (Fitr)", "ديكور العيد (الفطر)", ""),
        ],
    },
    {
        "group": ("eid-al-adha", "Eid al-Adha / Qurbani", "عيد الأضحى", "Aïd el-Adha"),
        "children": [
            ("qurbani-udhiya", "Qurbani / Udhiya", "قربان / أضحية", ""),
            ("eid-gifts-adha", "Eid gifts (Adha)", "هدايا العيد (الأضحى)", ""),
            ("eid-outfits-adha", "Eid outfits (Adha)", "ملابس العيد (الأضحى)", ""),
            ("family-gathering-catering", "Family gathering catering", "تموين التجمعات العائلية", ""),
        ],
    },
    {
        "group": ("community-and-guests", "Community & Guests", "المجتمع والضيوف", ""),
        "children": [
            ("majlis-hosting", "Majlis / hosting", "مجلس / ضيافة", ""),
            ("dinner-gatherings", "Dinner gatherings", "تجمعات العشاء", ""),
            ("welcoming-guests", "Welcoming guests", "استقبال الضيوف", ""),
        ],
    },
]

# ---------------------------------------------------------------------------
# Categories: top-level and their children.
# Each child tuple = (slug, name_en, name_ar, name_fr).
# ---------------------------------------------------------------------------
CATEGORIES: list[dict] = [
    {
        "parent": ("food-and-catering", "Food & Catering", "طعام وتموين", "Alimentation et traiteur"),
        "applies_to": Category.AppliesTo.BOTH,
        "children": [
            ("sweets-and-desserts", "Sweets & desserts", "حلويات", "Sucreries et desserts"),
            ("full-catering", "Full catering", "تموين كامل", "Traiteur complet"),
            ("butchery-qurbani-meat", "Butchery / Qurbani meat", "لحوم / قربان", ""),
            ("iftar-boxes", "Iftar boxes", "صناديق إفطار", ""),
            ("dates-and-ramadan-pantry", "Dates & Ramadan pantry", "تمور ومؤن رمضان", ""),
        ],
    },
    {
        "parent": ("beauty-and-adornment", "Beauty & Adornment", "جمال وزينة", "Beauté et parure"),
        "applies_to": Category.AppliesTo.BOTH,
        "children": [
            ("henna-artists", "Henna artists", "فنانو الحناء", ""),
            ("bridal-makeup", "Bridal makeup", "مكياج العرائس", "Maquillage de mariée"),
            ("hair-styling", "Hair styling", "تصفيف الشعر", "Coiffure"),
            ("skincare-and-perfumes", "Skincare & perfumes", "العناية بالبشرة والعطور", ""),
        ],
    },
    {
        "parent": ("clothing-and-attire", "Clothing & Attire", "ملابس وأزياء", "Vêtements et tenues"),
        "applies_to": Category.AppliesTo.PRODUCT,
        "children": [
            ("modest-fashion", "Modest fashion", "أزياء محتشمة", "Mode pudique"),
            ("abayas-and-jilbabs", "Abayas & jilbabs", "عبايات وجلابيب", ""),
            ("thobes", "Thobes", "ثياب", ""),
            ("kids-eid-outfits", "Kids' Eid outfits", "ملابس العيد للأطفال", ""),
            ("bridal-wear", "Bridal wear", "ملابس العروس", "Tenues de mariée"),
        ],
    },
    {
        "parent": ("gifts-and-keepsakes", "Gifts & Keepsakes", "هدايا وتذكارات", "Cadeaux et souvenirs"),
        "applies_to": Category.AppliesTo.PRODUCT,
        "children": [
            ("islamic-calligraphy", "Islamic calligraphy", "خط إسلامي", "Calligraphie islamique"),
            ("personalised-gifts", "Personalised gifts", "هدايا مخصصة", ""),
            ("gift-boxes", "Gift boxes", "صناديق هدايا", ""),
            ("prayer-essentials", "Prayer essentials", "مستلزمات الصلاة", ""),
        ],
    },
    {
        "parent": ("home-and-decor", "Home & Decor", "المنزل والديكور", "Maison et décoration"),
        "applies_to": Category.AppliesTo.BOTH,
        "children": [
            ("home-ramadan-decor", "Ramadan decor", "ديكور رمضان", ""),
            ("home-eid-decor", "Eid decor", "ديكور العيد", ""),
            ("wedding-decor", "Wedding decor", "ديكور الأعراس", "Décoration de mariage"),
            ("majlis-setup", "Majlis setup", "تجهيز المجلس", ""),
        ],
    },
    {
        "parent": ("events-and-entertainment", "Events & Entertainment", "فعاليات وترفيه", "Événements et animation"),
        "applies_to": Category.AppliesTo.SERVICE,
        "children": [
            ("officiants-and-reciters", "Officiants & reciters", "مأذونون وقراء", ""),
            ("photography-and-videography", "Photography & videography", "تصوير فوتوغرافي وفيديو", "Photographie et vidéographie"),
            ("event-planning", "Event planning", "تنظيم الفعاليات", "Organisation d'événements"),
            ("djs-nasheed-performers", "DJs / Nasheed performers", "منشدون", ""),
            ("kids-entertainment", "Kids' entertainment", "ترفيه الأطفال", ""),
        ],
    },
    {
        "parent": ("education-and-faith", "Education & Faith", "تعليم ودين", "Éducation et foi"),
        "applies_to": Category.AppliesTo.SERVICE,
        "children": [
            ("quran-tutors", "Quran tutors", "معلمو القرآن", ""),
            ("arabic-tutors", "Arabic tutors", "معلمو العربية", "Professeurs d'arabe"),
            ("islamic-coaching", "Islamic coaching", "إرشاد إسلامي", ""),
            ("nikah-counselling", "Nikah counselling", "إرشاد ما قبل الزواج", ""),
        ],
    },
    {
        "parent": ("travel-and-logistics", "Travel & Logistics", "سفر وخدمات لوجستية", "Voyage et logistique"),
        "applies_to": Category.AppliesTo.SERVICE,
        "children": [
            ("event-transport", "Event transport", "نقل الفعاليات", ""),
            ("accommodation-for-guests", "Accommodation for guests", "إقامة الضيوف", ""),
        ],
    },
]


def _fields(name_en: str, name_ar: str, name_fr: str) -> dict[str, str]:
    return {"name_en": name_en, "name_ar": name_ar, "name_fr": name_fr}


class Command(BaseCommand):
    help = "Seed (or re-sync) the Event and Category taxonomy. Idempotent."

    @transaction.atomic
    def handle(self, *args, **options):
        e_created, e_updated = self._seed_events()
        c_created, c_updated = self._seed_categories()
        self.stdout.write(
            self.style.SUCCESS(
                f"Events: {e_created} created, {e_updated} updated. "
                f"Categories: {c_created} created, {c_updated} updated."
            )
        )

    def _seed_events(self) -> tuple[int, int]:
        created = updated = 0
        for order, block in enumerate(EVENTS):
            g_slug, g_en, g_ar, g_fr = block["group"]
            group, was_created = Event.objects.update_or_create(
                slug=g_slug,
                defaults={**_fields(g_en, g_ar, g_fr), "group": None, "order": order, "is_active": True},
            )
            created += int(was_created)
            updated += int(not was_created)
            for child_order, (slug, en, ar, fr) in enumerate(block["children"]):
                _, child_created = Event.objects.update_or_create(
                    slug=slug,
                    defaults={
                        **_fields(en, ar, fr),
                        "group": group,
                        "order": child_order,
                        "is_active": True,
                    },
                )
                created += int(child_created)
                updated += int(not child_created)
        return created, updated

    def _seed_categories(self) -> tuple[int, int]:
        created = updated = 0
        for order, block in enumerate(CATEGORIES):
            p_slug, p_en, p_ar, p_fr = block["parent"]
            applies_to = block["applies_to"]
            parent, was_created = Category.objects.update_or_create(
                slug=p_slug,
                defaults={
                    **_fields(p_en, p_ar, p_fr),
                    "parent": None,
                    "applies_to": applies_to,
                    "order": order,
                    "is_active": True,
                },
            )
            created += int(was_created)
            updated += int(not was_created)
            for child_order, (slug, en, ar, fr) in enumerate(block["children"]):
                _, child_created = Category.objects.update_or_create(
                    slug=slug,
                    defaults={
                        **_fields(en, ar, fr),
                        "parent": parent,
                        "applies_to": applies_to,
                        "order": child_order,
                        "is_active": True,
                    },
                )
                created += int(child_created)
                updated += int(not child_created)
        return created, updated
