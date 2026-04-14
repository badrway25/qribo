"""Idempotent seed command for events + categories.

Sourced from ``docs/information_architecture.md``. Populates name fields in
all five supported languages (fr / it / ar / en / es). Translations are
filled where the term has a well-known equivalent in the target language;
empty strings are intentional and resolved by the
``apps.core.utils.localised`` fallback chain.

Running this twice is safe — ``update_or_create`` keyed on ``slug`` is
used throughout.
"""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.taxonomy.models import Category, Event

# ---------------------------------------------------------------------------
# Events: groups and their children.
# Each tuple = (slug, name_en, name_ar, name_fr, name_it, name_es).
# ---------------------------------------------------------------------------
EVENTS: list[dict] = [
    {
        "group": ("birth-and-family", "Birth & Family", "الولادة والعائلة",
                  "Naissance et famille", "Nascita e famiglia", "Nacimiento y familia"),
        "children": [
            ("newborn-welcome", "Newborn welcome", "استقبال المولود",
             "Accueil du nouveau-né", "Benvenuto al neonato", "Bienvenida al recién nacido"),
            ("aqiqah", "Aqiqah", "عقيقة", "Aqiqah", "Aqiqah", "Aqiqah"),
            ("tahneek-gifts", "Tahneek gifts", "هدايا التحنيك",
             "Cadeaux de Tahneek", "Regali di Tahneek", "Regalos de Tahneek"),
        ],
    },
    {
        "group": ("engagement", "Engagement", "الخطبة",
                  "Fiançailles", "Fidanzamento", "Compromiso"),
        "children": [
            ("khitbah", "Khitbah", "خطبة", "Khitbah", "Khitbah", "Khitbah"),
            ("henna-night-engagement", "Henna night (Engagement)", "ليلة الحناء (خطبة)",
             "Soirée du henné (Fiançailles)", "Serata dell'henné (Fidanzamento)",
             "Noche de henna (Compromiso)"),
        ],
    },
    {
        "group": ("wedding", "Wedding", "زواج",
                  "Mariage", "Matrimonio", "Boda"),
        "children": [
            ("nikah", "Nikah", "نكاح", "Nikah", "Nikah", "Nikah"),
            ("walima", "Walima", "وليمة", "Walima", "Walima", "Walima"),
            ("henna-night-wedding", "Henna night (Wedding)", "ليلة الحناء (زواج)",
             "Soirée du henné (Mariage)", "Serata dell'henné (Matrimonio)",
             "Noche de henna (Boda)"),
            ("pre-wedding-gifts", "Pre-wedding gifts", "هدايا ما قبل الزفاف",
             "Cadeaux de pré-mariage", "Regali pre-matrimonio", "Regalos prenupciales"),
        ],
    },
    {
        "group": ("ramadan", "Ramadan", "رمضان", "Ramadan", "Ramadan", "Ramadán"),
        "children": [
            ("suhoor", "Suhoor", "سحور", "Suhoor", "Suhoor", "Suhoor"),
            ("iftar", "Iftar", "إفطار", "Iftar", "Iftar", "Iftar"),
            ("ramadan-decor", "Ramadan decor", "ديكور رمضان",
             "Décoration du Ramadan", "Decorazioni del Ramadan", "Decoración de Ramadán"),
            ("ramadan-gifting", "Ramadan gifting", "هدايا رمضان",
             "Cadeaux du Ramadan", "Regali del Ramadan", "Regalos de Ramadán"),
            ("taraweeh-essentials", "Taraweeh essentials", "مستلزمات التراويح",
             "Essentiels du Tarawih", "Essenziali del Tarawih", "Esenciales para el Tarawih"),
        ],
    },
    {
        "group": ("eid-al-fitr", "Eid al-Fitr", "عيد الفطر",
                  "Aïd el-Fitr", "Eid al-Fitr", "Eid al-Fitr"),
        "children": [
            ("eid-gifts-fitr", "Eid gifts (Fitr)", "هدايا العيد (الفطر)",
             "Cadeaux de l'Aïd (Fitr)", "Regali dell'Eid (Fitr)", "Regalos del Eid (Fitr)"),
            ("eid-outfits-fitr", "Eid outfits (Fitr)", "ملابس العيد (الفطر)",
             "Tenues de l'Aïd (Fitr)", "Abiti dell'Eid (Fitr)", "Trajes del Eid (Fitr)"),
            ("eid-sweets", "Eid sweets", "حلويات العيد",
             "Pâtisseries de l'Aïd", "Dolci dell'Eid", "Dulces del Eid"),
            ("eid-decor-fitr", "Eid decor (Fitr)", "ديكور العيد (الفطر)",
             "Décoration de l'Aïd (Fitr)", "Decorazioni dell'Eid (Fitr)",
             "Decoración del Eid (Fitr)"),
        ],
    },
    {
        "group": ("eid-al-adha", "Eid al-Adha / Qurbani", "عيد الأضحى",
                  "Aïd el-Adha", "Eid al-Adha", "Eid al-Adha"),
        "children": [
            ("qurbani-udhiya", "Qurbani / Udhiya", "قربان / أضحية",
             "Qurbani / Udhiya", "Qurbani / Udhiya", "Qurbani / Udhiya"),
            ("eid-gifts-adha", "Eid gifts (Adha)", "هدايا العيد (الأضحى)",
             "Cadeaux de l'Aïd (Adha)", "Regali dell'Eid (Adha)", "Regalos del Eid (Adha)"),
            ("eid-outfits-adha", "Eid outfits (Adha)", "ملابس العيد (الأضحى)",
             "Tenues de l'Aïd (Adha)", "Abiti dell'Eid (Adha)", "Trajes del Eid (Adha)"),
            ("family-gathering-catering", "Family gathering catering",
             "تموين التجمعات العائلية",
             "Traiteur pour réunions familiales", "Catering per riunioni di famiglia",
             "Catering para reuniones familiares"),
        ],
    },
    {
        "group": ("community-and-guests", "Community & Guests", "المجتمع والضيوف",
                  "Communauté et invités", "Comunità e ospiti", "Comunidad e invitados"),
        "children": [
            ("majlis-hosting", "Majlis / hosting", "مجلس / ضيافة",
             "Majlis / réception", "Majlis / ricevimento", "Majlis / recepción"),
            ("dinner-gatherings", "Dinner gatherings", "تجمعات العشاء",
             "Dîners en groupe", "Cene di gruppo", "Cenas en grupo"),
            ("welcoming-guests", "Welcoming guests", "استقبال الضيوف",
             "Accueil des invités", "Accoglienza degli ospiti", "Bienvenida a los invitados"),
        ],
    },
    # -- M7.1: Hajj / Umrah preparation -----------------------------------
    {
        "group": ("hajj-and-umrah", "Hajj & Umrah", "الحج والعمرة",
                  "Hajj et Omra", "Hajj e Umrah", "Hayy y Umra"),
        "children": [
            ("hajj-preparation", "Hajj preparation", "تحضيرات الحج",
             "Préparation du Hajj", "Preparazione al Hajj", "Preparación del Hayy"),
            ("umrah-preparation", "Umrah preparation", "تحضيرات العمرة",
             "Préparation de la Omra", "Preparazione alla Umrah", "Preparación de la Umra"),
            ("homecoming-celebration", "Homecoming celebration",
             "حفل العودة من الحج",
             "Célébration du retour", "Celebrazione del ritorno",
             "Celebración de regreso"),
        ],
    },
    # -- M7.1: Quran milestones --------------------------------------------
    {
        "group": ("quran-milestones", "Quran milestones", "إنجازات القرآن",
                  "Étapes du Coran", "Traguardi del Corano", "Hitos del Corán"),
        "children": [
            ("khatm-celebration", "Khatm celebration", "حفل ختم القرآن",
             "Célébration du Khatm", "Celebrazione del Khatm",
             "Celebración del Jatm"),
            ("hifz-celebration", "Hifz celebration", "حفل حفظ القرآن",
             "Célébration du Hifz", "Celebrazione dell'Hifz",
             "Celebración del Hifz"),
            ("ijazah-celebration", "Ijazah celebration", "حفل الإجازة",
             "Célébration de l'Ijaza", "Celebrazione dell'Ijazah",
             "Celebración de la Iyaza"),
        ],
    },
]

# ---------------------------------------------------------------------------
# Categories: top-level and their children.
# Each tuple = (slug, name_en, name_ar, name_fr, name_it, name_es).
# ---------------------------------------------------------------------------
CATEGORIES: list[dict] = [
    {
        "parent": ("food-and-catering", "Food & Catering", "طعام وتموين",
                   "Alimentation et traiteur", "Cibo e catering", "Comida y catering"),
        "applies_to": Category.AppliesTo.BOTH,
        "children": [
            ("sweets-and-desserts", "Sweets & desserts", "حلويات",
             "Sucreries et desserts", "Dolci e dessert", "Dulces y postres"),
            ("full-catering", "Full catering", "تموين كامل",
             "Traiteur complet", "Catering completo", "Catering completo"),
            ("butchery-qurbani-meat", "Butchery / Qurbani meat", "لحوم / قربان",
             "Boucherie / viande Qurbani", "Macelleria / carne Qurbani",
             "Carnicería / carne Qurbani"),
            ("iftar-boxes", "Iftar boxes", "صناديق إفطار",
             "Box d'Iftar", "Box per Iftar", "Cajas para el Iftar"),
            ("dates-and-ramadan-pantry", "Dates & Ramadan pantry", "تمور ومؤن رمضان",
             "Dattes et garde-manger Ramadan", "Datteri e dispensa per Ramadan",
             "Dátiles y despensa de Ramadán"),
        ],
    },
    {
        "parent": ("beauty-and-adornment", "Beauty & Adornment", "جمال وزينة",
                   "Beauté et parure", "Bellezza e ornamento", "Belleza y adorno"),
        "applies_to": Category.AppliesTo.BOTH,
        "children": [
            ("henna-artists", "Henna artists", "فنانو الحناء",
             "Artistes du henné", "Artisti dell'henné", "Artistas de henna"),
            ("bridal-makeup", "Bridal makeup", "مكياج العرائس",
             "Maquillage de mariée", "Trucco da sposa", "Maquillaje de novia"),
            ("hair-styling", "Hair styling", "تصفيف الشعر",
             "Coiffure", "Acconciature", "Peluquería"),
            ("skincare-and-perfumes", "Skincare & perfumes", "العناية بالبشرة والعطور",
             "Soins de la peau et parfums", "Cura della pelle e profumi",
             "Cuidado de la piel y perfumes"),
            # -- M7.1 addition: women-only services --
            ("women-only-spa", "Women-only spa & bridal prep",
             "خدمات للنساء فقط",
             "Spa réservé aux femmes", "Spa solo per donne",
             "Spa solo para mujeres"),
        ],
    },
    {
        "parent": ("clothing-and-attire", "Clothing & Attire", "ملابس وأزياء",
                   "Vêtements et tenues", "Abbigliamento e tenute", "Ropa y trajes"),
        "applies_to": Category.AppliesTo.PRODUCT,
        "children": [
            ("modest-fashion", "Modest fashion", "أزياء محتشمة",
             "Mode pudique", "Moda modesta", "Moda modesta"),
            ("abayas-and-jilbabs", "Abayas & jilbabs", "عبايات وجلابيب",
             "Abayas et djilbabs", "Abaya e jilbab", "Abayas y yilbabs"),
            ("thobes", "Thobes", "ثياب", "Thobes", "Thobes", "Thobes"),
            ("kids-eid-outfits", "Kids' Eid outfits", "ملابس العيد للأطفال",
             "Tenues d'Aïd pour enfants", "Abiti per l'Eid per bambini",
             "Trajes de Eid para niños"),
            ("bridal-wear", "Bridal wear", "ملابس العروس",
             "Tenues de mariée", "Abiti da sposa", "Vestidos de novia"),
            # -- M7.1 additions --
            ("accessories-and-hijabs", "Accessories & hijabs", "إكسسوارات وحجابات",
             "Accessoires et hijabs", "Accessori e hijab", "Accesorios y hiyabs"),
        ],
    },
    {
        "parent": ("gifts-and-keepsakes", "Gifts & Keepsakes", "هدايا وتذكارات",
                   "Cadeaux et souvenirs", "Regali e ricordi", "Regalos y recuerdos"),
        "applies_to": Category.AppliesTo.PRODUCT,
        "children": [
            ("islamic-calligraphy", "Islamic calligraphy", "خط إسلامي",
             "Calligraphie islamique", "Calligrafia islamica", "Caligrafía islámica"),
            ("personalised-gifts", "Personalised gifts", "هدايا مخصصة",
             "Cadeaux personnalisés", "Regali personalizzati", "Regalos personalizados"),
            ("gift-boxes", "Gift boxes", "صناديق هدايا",
             "Coffrets cadeaux", "Cofanetti regalo", "Cajas de regalo"),
            ("prayer-essentials", "Prayer essentials", "مستلزمات الصلاة",
             "Essentiels de la prière", "Essenziali per la preghiera",
             "Esenciales para la oración"),
            # -- M7.1 additions --
            ("wedding-favors", "Wedding favors", "هدايا الزفاف",
             "Cadeaux d'invités (mariage)", "Bomboniere di matrimonio",
             "Detalles de boda"),
            ("event-packaging", "Event packaging & wraps", "تغليف الهدايا",
             "Emballage événementiel", "Confezionamento eventi",
             "Empaque para eventos"),
        ],
    },
    {
        "parent": ("home-and-decor", "Home & Decor", "المنزل والديكور",
                   "Maison et décoration", "Casa e decorazione", "Hogar y decoración"),
        "applies_to": Category.AppliesTo.BOTH,
        "children": [
            ("home-ramadan-decor", "Ramadan decor", "ديكور رمضان",
             "Décoration du Ramadan", "Decorazioni del Ramadan", "Decoración de Ramadán"),
            ("home-eid-decor", "Eid decor", "ديكور العيد",
             "Décoration de l'Aïd", "Decorazioni dell'Eid", "Decoración del Eid"),
            ("wedding-decor", "Wedding decor", "ديكور الأعراس",
             "Décoration de mariage", "Decorazioni di matrimonio",
             "Decoración de bodas"),
            ("majlis-setup", "Majlis setup", "تجهيز المجلس",
             "Aménagement du Majlis", "Allestimento del Majlis", "Montaje del Majlis"),
        ],
    },
    {
        "parent": ("events-and-entertainment", "Events & Entertainment", "فعاليات وترفيه",
                   "Événements et animation", "Eventi e intrattenimento",
                   "Eventos y entretenimiento"),
        "applies_to": Category.AppliesTo.SERVICE,
        "children": [
            ("officiants-and-reciters", "Officiants & reciters", "مأذونون وقراء",
             "Officiants et récitateurs", "Officianti e recitatori",
             "Oficiantes y recitadores"),
            ("photography-and-videography", "Photography & videography",
             "تصوير فوتوغرافي وفيديو",
             "Photographie et vidéographie", "Fotografia e videografia",
             "Fotografía y videografía"),
            ("event-planning", "Event planning", "تنظيم الفعاليات",
             "Organisation d'événements", "Organizzazione di eventi",
             "Organización de eventos"),
            ("djs-nasheed-performers", "DJs / Nasheed performers", "منشدون",
             "DJ / interprètes de nasheed", "DJ / interpreti di nasheed",
             "DJs / intérpretes de nasheed"),
            ("kids-entertainment", "Kids' entertainment", "ترفيه الأطفال",
             "Animation pour enfants", "Animazione per bambini",
             "Entretenimiento infantil"),
            # -- M7.1 additions --
            ("invitation-design", "Invitation design", "تصميم الدعوات",
             "Création de faire-part", "Design degli inviti",
             "Diseño de invitaciones"),
            ("event-coordinators", "Event coordinators", "منسقو الفعاليات",
             "Coordinateurs d'événements", "Coordinatori di eventi",
             "Coordinadores de eventos"),
        ],
    },
    {
        "parent": ("education-and-faith", "Education & Faith", "تعليم ودين",
                   "Éducation et foi", "Educazione e fede", "Educación y fe"),
        "applies_to": Category.AppliesTo.SERVICE,
        "children": [
            ("quran-tutors", "Quran tutors", "معلمو القرآن",
             "Professeurs de Coran", "Insegnanti di Corano", "Profesores de Corán"),
            ("arabic-tutors", "Arabic tutors", "معلمو العربية",
             "Professeurs d'arabe", "Insegnanti di arabo", "Profesores de árabe"),
            ("islamic-coaching", "Islamic coaching", "إرشاد إسلامي",
             "Coaching islamique", "Coaching islamico", "Coaching islámico"),
            ("nikah-counselling", "Nikah counselling", "إرشاد ما قبل الزواج",
             "Conseil prénuptial", "Consulenza prematrimoniale",
             "Consejería prenupcial"),
        ],
    },
    {
        "parent": ("travel-and-logistics", "Travel & Logistics", "سفر وخدمات لوجستية",
                   "Voyage et logistique", "Viaggi e logistica", "Viaje y logística"),
        "applies_to": Category.AppliesTo.SERVICE,
        "children": [
            ("event-transport", "Event transport", "نقل الفعاليات",
             "Transport pour événements", "Trasporto per eventi",
             "Transporte para eventos"),
            ("accommodation-for-guests", "Accommodation for guests", "إقامة الضيوف",
             "Hébergement des invités", "Alloggio per gli ospiti",
             "Alojamiento para invitados"),
            # -- M8.7 addition: Hajj / Umrah practical kit
            ("umrah-essentials", "Umrah essentials", "مستلزمات العمرة",
             "Essentiels pour la Omra", "Essenziali per la Umrah",
             "Esenciales para la Umra"),
            ("hajj-essentials", "Hajj essentials", "مستلزمات الحج",
             "Essentiels pour le Hajj", "Essenziali per il Hajj",
             "Esenciales para el Hayy"),
        ],
    },
    # -- M8.7: Islamic books — a new top-level category, with deep sub-tree --
    {
        "parent": ("islamic-books", "Islamic Books", "كتب إسلامية",
                   "Livres islamiques", "Libri islamici", "Libros islámicos"),
        "applies_to": Category.AppliesTo.PRODUCT,
        "children": [
            ("kids-islamic-books", "Children's Islamic books", "كتب إسلامية للأطفال",
             "Livres islamiques pour enfants", "Libri islamici per bambini",
             "Libros islámicos infantiles"),
            ("quran-stories", "Quran stories", "قصص القرآن",
             "Histoires du Coran", "Storie del Corano",
             "Historias del Corán"),
            ("prophet-stories", "Prophet stories", "قصص الأنبياء",
             "Histoires des Prophètes", "Storie dei Profeti",
             "Historias de los Profetas"),
            ("ramadan-activity-books", "Ramadan & Eid activity books",
             "كتب أنشطة رمضان والعيد",
             "Cahiers d'activités Ramadan et Aïd",
             "Quaderni di attività per Ramadan ed Eid",
             "Libros de actividades de Ramadán y Eid"),
            ("qaida-arabic-alphabet", "Qaida & Arabic alphabet",
             "القاعدة وحروف العربية",
             "Qaïda et alphabet arabe", "Qaida e alfabeto arabo",
             "Qaida y alfabeto árabe"),
            ("dua-salah-learning", "Learning duas & salah",
             "تعلم الأدعية والصلاة",
             "Apprentissage des doua et de la salat",
             "Apprendere du'a e salah",
             "Aprender duas y salat"),
        ],
    },
    # -- M8.7: Prayer essentials — devotional products for daily life --
    {
        "parent": ("prayer-essentials-cat", "Prayer Essentials", "مستلزمات الصلاة",
                   "Essentiels de la prière", "Essenziali per la preghiera",
                   "Esenciales para la oración"),
        "applies_to": Category.AppliesTo.PRODUCT,
        "children": [
            ("prayer-rugs", "Prayer rugs", "سجادات الصلاة",
             "Tapis de prière", "Tappeti da preghiera",
             "Alfombras de oración"),
            ("prayer-clothes", "Prayer clothes", "ملابس الصلاة",
             "Vêtements de prière", "Abiti per la preghiera",
             "Ropa para la oración"),
            ("tasbih-dhikr", "Tasbih & dhikr beads",
             "سبحة وأدوات الذكر",
             "Tasbih et grains de dhikr",
             "Tasbih e grani di dhikr",
             "Tasbih y cuentas de dhikr"),
            ("quran-holders-rehal", "Qur'an holders / Rehal",
             "حوامل القرآن / رحل",
             "Porte-Coran / Rehal", "Portacorano / Rehal",
             "Atriles para el Corán / Rehal"),
            ("islamic-gift-sets", "Islamic gift sets",
             "أطقم هدايا إسلامية",
             "Coffrets cadeaux islamiques",
             "Set regalo islamici",
             "Cajas de regalo islámicas"),
        ],
    },
]


# ---------------------------------------------------------------------------
# M8.7: New children added to *existing* parents. Kept separate from the
# main CATEGORIES list above so the existing seed remains stable + readable.
# Each entry: (parent_slug, child_tuple).
# ---------------------------------------------------------------------------
ADDITIONAL_CATEGORY_CHILDREN: list[tuple[str, tuple]] = [
    # Events & Entertainment — imam services + prayer-space setup
    ("events-and-entertainment", (
        "imam-officiant-services", "Imam / Officiant services",
        "خدمات الإمامة والعقد",
        "Services d'imam et d'officiant",
        "Servizi di imam e officiante",
        "Servicios de imán y oficiante",
    )),
    ("events-and-entertainment", (
        "prayer-space-setup", "Prayer-space setup", "تجهيز فضاءات الصلاة",
        "Aménagement d'espaces de prière",
        "Allestimento di spazi di preghiera",
        "Adecuación de espacios de oración",
    )),
    ("events-and-entertainment", (
        "event-signage", "Event signage & calligraphy",
        "لافتات الفعاليات والخط",
        "Signalétique et calligraphie événementielles",
        "Cartellonistica e calligrafia per eventi",
        "Señalización y caligrafía para eventos",
    )),
    # Food & Catering — explicit dessert-table specialists
    ("food-and-catering", (
        "dessert-table-specialists", "Dessert table specialists",
        "متخصصو طاولات الحلويات",
        "Spécialistes des tables de desserts",
        "Specialisti di tavole di dolci",
        "Especialistas en mesas de postres",
    )),
    # Clothing & Attire — kids' modest wear + accessories
    ("clothing-and-attire", (
        "kids-modest-wear", "Children's modest wear", "ملابس محتشمة للأطفال",
        "Mode pudique pour enfants",
        "Moda modesta per bambini",
        "Moda modesta para niños",
    )),
]


def _fields(name_en: str, name_ar: str, name_fr: str,
            name_it: str = "", name_es: str = "") -> dict[str, str]:
    return {
        "name_en": name_en,
        "name_ar": name_ar,
        "name_fr": name_fr,
        "name_it": name_it,
        "name_es": name_es,
    }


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
            g_slug, g_en, g_ar, g_fr, g_it, g_es = block["group"]
            group, was_created = Event.objects.update_or_create(
                slug=g_slug,
                defaults={
                    **_fields(g_en, g_ar, g_fr, g_it, g_es),
                    "group": None,
                    "order": order,
                    "is_active": True,
                },
            )
            created += int(was_created)
            updated += int(not was_created)
            for child_order, (slug, en, ar, fr, it, es) in enumerate(block["children"]):
                _, child_created = Event.objects.update_or_create(
                    slug=slug,
                    defaults={
                        **_fields(en, ar, fr, it, es),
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
            p_slug, p_en, p_ar, p_fr, p_it, p_es = block["parent"]
            applies_to = block["applies_to"]
            parent, was_created = Category.objects.update_or_create(
                slug=p_slug,
                defaults={
                    **_fields(p_en, p_ar, p_fr, p_it, p_es),
                    "parent": None,
                    "applies_to": applies_to,
                    "order": order,
                    "is_active": True,
                },
            )
            created += int(was_created)
            updated += int(not was_created)
            for child_order, (slug, en, ar, fr, it, es) in enumerate(block["children"]):
                _, child_created = Category.objects.update_or_create(
                    slug=slug,
                    defaults={
                        **_fields(en, ar, fr, it, es),
                        "parent": parent,
                        "applies_to": applies_to,
                        "order": child_order,
                        "is_active": True,
                    },
                )
                created += int(child_created)
                updated += int(not child_created)
        # ---- M8.7: extra children attached to existing parents.
        # We resolve the parent by slug (must already have been seeded above)
        # and inherit its ``applies_to``. Ordered after the parent's existing
        # children — order is stable across runs because the additions list
        # itself is stable.
        for parent_slug, (slug, en, ar, fr, it, es) in ADDITIONAL_CATEGORY_CHILDREN:
            try:
                parent = Category.objects.get(slug=parent_slug)
            except Category.DoesNotExist:
                # Skip if the parent isn't seeded — keeps the migration
                # robust for partial datasets.
                continue
            sibling_count = parent.children.count()
            _, child_created = Category.objects.update_or_create(
                slug=slug,
                defaults={
                    **_fields(en, ar, fr, it, es),
                    "parent": parent,
                    "applies_to": parent.applies_to,
                    "order": sibling_count,
                    "is_active": True,
                },
            )
            created += int(child_created)
            updated += int(not child_created)
        return created, updated
