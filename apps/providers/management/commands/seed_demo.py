"""Seed a believable demo marketplace: 5 providers, 10 listings, real photos.

Idempotent — safe to run repeatedly. Looks up providers and listings by slug
and upserts.

Usage
-----
    python manage.py seed_demo

    # Skip listing image re-attachment (faster re-runs):
    python manage.py seed_demo --no-images

Design notes
------------
* Users are created with ``set_unusable_password()`` — these are display-only
  demo accounts. Don't log in as them in production.
* Listing photos reuse the M7.25 curated JPGs already in ``static/img/curated/``;
  we copy them into each listing's media folder so the file layout matches
  real provider uploads.
* Every provider is auto-approved (``APPROVED`` verification state) and marked
  onboarded (``onboarding_step = ONBOARDING_COMPLETE``) so the public site
  renders them immediately. This is safe because demo providers exist only
  for the seeded environment; real production data lives alongside them but
  isn't altered.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.listings.models import Listing, ListingImage
from apps.providers.models import ProviderProfile, ServiceArea
from apps.taxonomy.models import Category, Event

User = get_user_model()


# ---------------------------------------------------------------------------
# Demo data definitions — kept declarative so it's easy to see the whole
# fixture at a glance.
# ---------------------------------------------------------------------------
# M8.5: Belgium-first demo roster. Every provider operates in BE, with
# KBO/BCE + VAT samples, Brussels-oriented service areas, and a realistic
# languages-spoken mix (FR + NL with optional EN/AR).
PROVIDERS: list[dict] = [
    {
        "slug": "demo-dar-al-walima",
        "business_name": "Dar al-Walima — Traiteur",
        "bio": (
            "Traiteur walima et iftar piloté par un chef, nourri des cuisines du Levant et du Maghreb. "
            "Chaque mezze, riz et dessert est préparé le jour même — rien ne sort du congélateur. "
            "Basé à Bruxelles, nous intervenons en Wallonie et en Flandre."
        ),
        "public_email": "hello@dar-al-walima.demo",
        "public_phone": "+32 2 512 08 00",
        "whatsapp_number": "+32 470 12 34 56",
        "instagram_handle": "dar_al_walima",
        "country": "be",
        "legal_form": "srl_sprl",
        "company_number": "0811234567",
        "vat_number": "BE0811234567",
        "invoice_available": True,
        "languages_spoken": "fr,nl,ar,en",
        "service_area_slugs": ["brussels", "ixelles", "schaerbeek", "anderlecht", "antwerp"],
        "service_radius_km": 40,
        "offers_on_site": True,
        "offers_pickup": True,
        "offers_delivery": True,
        # M8.7 practical info
        "opening_hours": "Mar.–sam. 10h–19h · fermé dim. et lun.",
        "appointment_only": False,
        "lead_time_days": 14,
        "minimum_notice_days": 7,
        "typical_response_hours": 4,
        "women_only_service": False,
        "event_slugs": ["wedding", "walima", "ramadan", "iftar", "eid-al-fitr"],
        "category_slugs": ["food-and-catering", "sweets-and-desserts", "full-catering"],
        "universes": "marocain,oriental",
    },
    {
        "slug": "demo-zahra-henna",
        "business_name": "Atelier Zahra Henné",
        "bio": (
            "Henné de mariée au trait fin, à Bruxelles et Anvers. Les semaines de nikah "
            "se réservent trois mois à l'avance — les dates précoces sont privilégiées pour "
            "les motifs marocains-khaleejis les plus travaillés."
        ),
        "public_email": "studio@zahra-henna.demo",
        "public_phone": "+32 2 555 22 07",
        "whatsapp_number": "+32 470 80 02 07",
        "instagram_handle": "zahra.henna",
        "country": "be",
        "legal_form": "sole_trader",
        "company_number": "0768541203",
        "vat_number": "BE0768541203",
        "invoice_available": True,
        "languages_spoken": "fr,nl,ar",
        "service_area_slugs": ["brussels", "molenbeek-saint-jean", "schaerbeek", "antwerp"],
        "service_radius_km": 30,
        "offers_on_site": True,
        "offers_pickup": False,
        "offers_delivery": False,
        # M8.7 practical info — bridal henna is appointment-only and women-only.
        "opening_hours": "Sur rendez-vous — mer./ven./sam., soirées et week-ends",
        "appointment_only": True,
        "lead_time_days": 90,
        "minimum_notice_days": 30,
        "typical_response_hours": 24,
        "women_only_service": True,
        "event_slugs": ["wedding", "henna-night-wedding", "eid-al-fitr", "eid-al-adha"],
        "category_slugs": ["beauty-and-adornment"],
        "universes": "marocain,oriental",
    },
    {
        "slug": "demo-layla-couture",
        "business_name": "Maison Layla Couture",
        "bio": (
            "Atelier de couture pudique avant tout. Abayas doublées soie, tenues de walima "
            "sur mesure et hijabs finis à la main. Ateliers à Bruxelles (Ixelles) et à Liège."
        ),
        "public_email": "atelier@layla-couture.demo",
        "public_phone": "+32 2 260 13 90",
        "whatsapp_number": "+32 470 55 66 77",
        "instagram_handle": "layla_couture",
        "country": "be",
        "legal_form": "srl_sprl",
        "company_number": "0692384590",
        "vat_number": "BE0692384590",
        "invoice_available": True,
        "languages_spoken": "fr,en,ar",
        "service_area_slugs": ["brussels", "ixelles", "uccle", "liege"],
        "service_radius_km": 0,
        "offers_on_site": False,
        "offers_pickup": True,
        "offers_delivery": True,
        "event_slugs": ["wedding", "walima", "engagement", "eid-al-fitr"],
        "category_slugs": ["clothing-and-attire"],
        "universes": "oriental,marocain",
    },
    {
        "slug": "demo-nour-photography",
        "business_name": "Studio Nour — Photographie de mariage",
        "bio": (
            "Photographie de nikah et de walima en approche documentaire, tout en retenue. "
            "Deux photographes, une couverture sans précipitation et une galerie d'aperçu dans la semaine. "
            "Basés à Bruxelles, nous nous déplaçons dans toute la Belgique."
        ),
        "public_email": "studio@nour-photo.demo",
        "public_phone": "+32 2 794 13 01",
        "whatsapp_number": "+32 470 20 30 40",
        "instagram_handle": "nour.photo",
        "country": "be",
        "legal_form": "sole_trader",
        "company_number": "0756112244",
        "vat_number": "BE0756112244",
        "invoice_available": True,
        "languages_spoken": "fr,nl,en",
        "service_area_slugs": ["brussels", "ixelles", "schaerbeek", "antwerp", "liege", "ghent"],
        "service_radius_km": 120,
        "offers_on_site": True,
        "offers_pickup": False,
        "offers_delivery": False,
        "event_slugs": ["wedding", "nikah", "walima", "engagement"],
        "category_slugs": ["events-and-entertainment"],
        "universes": "",
    },
    {
        "slug": "demo-bayt-al-iftar",
        "business_name": "Bayt al-Iftar — Coffrets",
        "bio": (
            "Coffrets Ramadan et Eid composés avec soin. Dattes Medjool, oud en attar, "
            "carnets de calligraphie. Expéditions en Belgique et dans toute l'Union européenne "
            "dès la mi-Shaabane."
        ),
        "public_email": "salam@bayt-al-iftar.demo",
        "public_phone": "+32 2 388 46 10",
        "whatsapp_number": "+32 470 61 00 00",
        "instagram_handle": "bayt.al.iftar",
        "country": "be",
        "legal_form": "asbl",
        "company_number": "0847392015",
        "vat_number": "",  # ASBLs often skip the VAT line
        "invoice_available": False,
        "languages_spoken": "fr,nl",
        "service_area_slugs": ["brussels", "antwerp", "ghent", "liege", "charleroi"],
        "service_radius_km": 0,
        "offers_on_site": False,
        "offers_pickup": True,
        "offers_delivery": True,
        "event_slugs": ["ramadan", "iftar", "eid-al-fitr", "eid-al-adha"],
        "category_slugs": ["gifts-and-keepsakes"],
        "universes": "oriental,marocain",
    },
]


LISTINGS: list[dict] = [
    # Dar al-Walima
    {
        "provider_slug": "demo-dar-al-walima",
        "slug": "demo-walima-signature",
        "title_en": "Signature Walima Catering",
        "title_fr": "Traiteur walima signature",
        "title_ar": "ضيافة وليمة مميزة",
        "title_it": "Catering walima signature",
        "title_es": "Catering walima exclusivo",
        "description_en": (
            "Full-service walima catering for 80–300 guests. Hot mezze, two main proteins, "
            "aromatic rice, and a handmade dessert table. Chef on-site through service."
        ),
        "description_fr": (
            "Service traiteur walima à partir de 45 €/personne, pour 80–300 invités. "
            "Mezze chauds, deux viandes, riz parfumé et buffet de desserts artisanaux. Chef sur place."
        ),
        "description_it": (
            "Servizio di catering walima completo per 80–300 ospiti. Mezze caldi, due secondi, "
            "riso aromatico e dolci artigianali. Chef presente durante tutto il servizio."
        ),
        "description_es": (
            "Servicio completo de catering walima para 80–300 invitados. Mezze calientes, dos carnes, "
            "arroz aromático y mesa de postres artesanal. Chef presente durante todo el servicio."
        ),
        "listing_type": "service",
        "price_amount": "45",
        "currency_code": "EUR",
        "cover": "curated/food/mezze.jpg",
        "event_slugs": ["wedding", "walima"],
        "category_slugs": ["full-catering"],
        "universes": "marocain,oriental",
    },
    {
        "provider_slug": "demo-dar-al-walima",
        "slug": "demo-eid-dessert-table",
        "title_en": "Eid Dessert Table",
        "title_fr": "Table de desserts Eid",
        "title_ar": "طاولة حلويات العيد",
        "title_it": "Tavola di dolci per l'Eid",
        "title_es": "Mesa de postres para Eid",
        "description_en": (
            "A curated dessert table for Eid mornings. Baklava, kunafa, date truffles, "
            "mini basbousa, and a signature saffron rosewater drink."
        ),
        "description_fr": (
            "Une table de desserts soignée pour les matins d'Eid. Baklava, knefa, "
            "truffes aux dattes, mini basbousa et un sirop signature safran-rose."
        ),
        "description_it": (
            "Una tavola di dolci curata per le mattine di Eid. Baklava, kunafa, tartufi "
            "di datteri, mini basbousa e una bevanda signature allo zafferano e acqua di rose."
        ),
        "listing_type": "product",
        "price_amount": "180",
        "currency_code": "EUR",
        # M9.2: distinct Eid-coded dates still-life from Pexels.
        "cover": "curated/food/eid-dates.jpg",
        "event_slugs": ["eid-al-fitr"],
        "category_slugs": ["sweets-and-desserts"],
        "universes": "marocain,oriental",
    },
    # Zahra Henna
    {
        "provider_slug": "demo-zahra-henna",
        "slug": "demo-bridal-henna-session",
        "title_en": "Bridal Henna Session",
        "title_fr": "Séance de henné de mariée",
        "title_ar": "جلسة حناء العروس",
        "title_it": "Sessione di henné nuziale",
        "title_es": "Sesión de henna nupcial",
        "description_en": (
            "Three-hour bridal henna at your home or venue. Includes a consultation sketch, "
            "intricate hand + forearm + foot work, and a post-session lemon-sugar aftercare kit."
        ),
        "description_fr": (
            "Trois heures de henné de mariée à domicile ou sur le lieu du mariage. "
            "Esquisse préalable, motifs mains + avant-bras + pieds, kit de soin citron-sucre inclus."
        ),
        "listing_type": "service",
        "price_amount": "220",
        "currency_code": "EUR",
        # M9.2: Pexels intricate-henna close-up — the right visual for the
        # bridal henna session listing (was a wedding bouquet stand-in).
        "cover": "curated/beauty/henna-hands.jpg",
        "event_slugs": ["henna-night-wedding"],
        "category_slugs": ["beauty-and-adornment"],
        "universes": "marocain,oriental",
    },
    {
        "provider_slug": "demo-zahra-henna",
        "slug": "demo-eid-party-henna",
        "title_en": "Eid Party Henna",
        "title_fr": "Henné de fête de l'Eid",
        "title_it": "Henné per le feste di Eid",
        "title_es": "Henna para fiesta de Eid",
        "description_en": (
            "A lighter-pattern party session for Eid gatherings — 6 to 10 women, one flat fee. "
            "Perfect for family homes during the three Eid days."
        ),
        "description_fr": (
            "Séance de motifs légers pour les rassemblements de l'Eid — 6 à 10 personnes, "
            "forfait unique. Idéal pour les trois jours de l'Eid en famille."
        ),
        "listing_type": "service",
        "price_amount": "350",
        "currency_code": "EUR",
        "cover": "curated/hero/celebration.jpg",
        "event_slugs": ["eid-al-fitr"],
        "category_slugs": ["beauty-and-adornment"],
        "universes": "oriental",
    },
    # Layla Couture
    {
        "provider_slug": "demo-layla-couture",
        "slug": "demo-walima-abaya-collection",
        "title_en": "Walima Abaya Collection",
        "title_fr": "Collection d'abayas walima",
        "title_ar": "تشكيلة عبايات الوليمة",
        "title_it": "Collezione abaya per walima",
        "title_es": "Colección de abayas walima",
        "description_en": (
            "Hand-finished silk-crepe abayas, tailored to your walima palette. Two fittings "
            "included. Four-week lead time from first measurement."
        ),
        "description_fr": (
            "Abayas en crêpe de soie finies main, taillées à la palette de votre walima. "
            "Deux essayages inclus. Quatre semaines à partir des premières mesures."
        ),
        "listing_type": "product",
        "price_amount": "900",
        "currency_code": "EUR",
        "cover": "curated/clothing/rack.jpg",
        "event_slugs": ["walima"],
        "category_slugs": ["clothing-and-attire"],
        "universes": "oriental,marocain",
    },
    {
        "provider_slug": "demo-layla-couture",
        "slug": "demo-modest-silk-scarves",
        "title_en": "Hand-Printed Silk Scarves",
        "title_fr": "Foulards en soie imprimés à la main",
        "title_it": "Foulard di seta stampati a mano",
        "title_es": "Pañuelos de seda estampados a mano",
        "description_en": (
            "Limited-edition silk scarves in botanical and geometric prints. Gift-wrapped "
            "in marbled paper. Sized for hijab or shoulder styling."
        ),
        "description_fr": (
            "Foulards en soie en édition limitée, motifs botaniques et géométriques. "
            "Emballés dans du papier marbré. Taille hijab ou épaule."
        ),
        "listing_type": "product",
        "price_amount": "120",
        "currency_code": "EUR",
        "cover": "curated/clothing/rack.jpg",
        "event_slugs": ["eid-al-fitr"],
        "category_slugs": ["clothing-and-attire"],
        "universes": "oriental",
    },
    # Nour Photography
    {
        "provider_slug": "demo-nour-photography",
        "slug": "demo-nikah-day-photography",
        "title_en": "Nikah Day Photography",
        "title_fr": "Photographie du jour du nikah",
        "title_ar": "تصوير يوم النكاح",
        "title_it": "Fotografia del giorno del nikah",
        "title_es": "Fotografía del día del nikah",
        "description_en": (
            "Ten hours of two-photographer coverage across the nikah ceremony, family portraits, "
            "and evening walima. Same-week online preview; full gallery in four weeks."
        ),
        "description_fr": (
            "Dix heures avec deux photographes : cérémonie du nikah, portraits de famille, "
            "walima en soirée. Aperçu en ligne la semaine même ; galerie complète en quatre semaines."
        ),
        "listing_type": "service",
        "price_amount": "2400",
        "currency_code": "EUR",
        "cover": "curated/weddings/bouquet.jpg",
        "event_slugs": ["nikah", "walima"],
        "category_slugs": ["events-and-entertainment"],
        "universes": "",
    },
    {
        "provider_slug": "demo-nour-photography",
        "slug": "demo-pre-wedding-shoot",
        "title_en": "Pre-Wedding Couple Shoot",
        "title_fr": "Shooting pré-mariage",
        "title_it": "Servizio pre-matrimonio",
        "title_es": "Sesión pre-boda",
        "description_en": (
            "A relaxed 90-minute session at a location you love. 40 edited photos, a printable "
            "save-the-date, and an online share gallery for family far away."
        ),
        "description_fr": (
            "Une séance détendue de 90 minutes dans un lieu que vous aimez. 40 photos éditées, "
            "un save-the-date imprimable et une galerie partageable pour la famille au loin."
        ),
        "listing_type": "service",
        "price_amount": "450",
        "currency_code": "EUR",
        # M9.1: different from nikah-day listing to break repeated-cover fatigue
        "cover": "curated/family/outdoor.jpg",
        "event_slugs": ["engagement"],
        "category_slugs": ["events-and-entertainment"],
        "universes": "",
    },
    # Bayt al-Iftar
    {
        "provider_slug": "demo-bayt-al-iftar",
        "slug": "demo-iftar-gift-boxes",
        "title_en": "Curated Iftar Gift Boxes",
        "title_fr": "Coffrets cadeaux iftar",
        "title_ar": "علب هدايا الإفطار",
        "title_it": "Cofanetti regalo iftar curati",
        "title_es": "Cajas de regalo para iftar",
        "description_en": (
            "Medjool dates, Yemeni honey, saffron threads, and a hand-poured oud atar — all nestled "
            "in a gold-stamped keepsake box. Free UK shipping through Ramadan."
        ),
        "description_fr": (
            "Dattes Medjool, miel du Yémen, safran et un oud pressé à la main — le tout dans "
            "un coffret gravé à l'or. Livraison offerte en Belgique et dans l'Union européenne pendant Ramadan."
        ),
        "listing_type": "product",
        "price_amount": "58",
        "currency_code": "EUR",
        "cover": "curated/ramadan/sunset.jpg",
        "event_slugs": ["ramadan", "iftar"],
        "category_slugs": ["gifts-and-keepsakes"],
        "universes": "oriental,marocain",
    },
    {
        "provider_slug": "demo-bayt-al-iftar",
        "slug": "demo-ramadan-family-hamper",
        "title_en": "Ramadan Family Hamper",
        "title_fr": "Panier familial Ramadan",
        "title_it": "Cesto famiglia per Ramadan",
        "title_es": "Cesta familiar para Ramadán",
        "description_en": (
            "A larger share-box for suhoor and iftar across the month: dates, vermicelli, rose "
            "syrup, Moroccan tea, and a Qur'an bookmark kit for the kids."
        ),
        "description_fr": (
            "Un coffret familial pour suhoor et iftar durant tout le mois : dattes, vermicelles, "
            "sirop de rose, thé marocain et un kit de marque-pages du Coran pour les enfants."
        ),
        "listing_type": "product",
        "price_amount": "95",
        "currency_code": "EUR",
        # M9.1: distinct from iftar gift box (which keeps sunset.jpg).
        "cover": "curated/food/plated.jpg",
        "event_slugs": ["ramadan", "suhoor"],
        "category_slugs": ["gifts-and-keepsakes"],
        "universes": "marocain,oriental",
    },
]


class Command(BaseCommand):
    help = "Seed a believable demo marketplace: 5 providers, 10 listings, real photos."

    def add_arguments(self, parser):
        parser.add_argument(
            "--no-images",
            action="store_true",
            help="Skip attaching listing cover images (faster re-runs).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        skip_images = options["no_images"]

        providers = self._seed_providers()
        listings = self._seed_listings(providers)
        if not skip_images:
            self._attach_images(listings)
            # Publish after images are attached so can_publish() preconditions
            # pass. Listings were created as DRAFT above.
            self._publish_listings(listings)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(providers)} demo providers and {len(listings)} listings."
            )
        )

    # ------------------------------------------------------------------
    def _seed_providers(self) -> dict[str, ProviderProfile]:
        """Upsert the five demo providers. Returns slug → profile."""
        out: dict[str, ProviderProfile] = {}
        for spec in PROVIDERS:
            slug = spec["slug"]
            user, _ = User.objects.get_or_create(
                email=f"{slug}@souk.demo",
                defaults={"is_active": True},
            )
            if not user.has_usable_password():
                user.set_unusable_password()
                user.save(update_fields=["password"])

            profile, _ = ProviderProfile.objects.update_or_create(
                slug=slug,
                defaults={
                    "user": user,
                    "business_name": spec["business_name"],
                    "bio": spec["bio"],
                    "public_email": spec["public_email"],
                    "public_phone": spec["public_phone"],
                    "whatsapp_number": spec["whatsapp_number"],
                    "instagram_handle": spec["instagram_handle"],
                    "country": spec.get("country", "be"),
                    "legal_form": spec.get("legal_form", ""),
                    "company_number": spec.get("company_number", ""),
                    "vat_number": spec.get("vat_number", ""),
                    "invoice_available": spec.get("invoice_available", False),
                    "languages_spoken": spec.get("languages_spoken", ""),
                    "service_radius_km": spec.get("service_radius_km") or None,
                    "offers_on_site": spec.get("offers_on_site", True),
                    "offers_pickup": spec.get("offers_pickup", False),
                    "offers_delivery": spec.get("offers_delivery", False),
                    # M8.7 practical service info — all optional
                    "opening_hours": spec.get("opening_hours", ""),
                    "appointment_only": spec.get("appointment_only", False),
                    "lead_time_days": spec.get("lead_time_days") or None,
                    "minimum_notice_days": spec.get("minimum_notice_days") or None,
                    "typical_response_hours": spec.get("typical_response_hours") or None,
                    "women_only_service": spec.get("women_only_service", False),
                    # M10.5 — explicit universe tagging.
                    "universes": spec.get("universes", ""),
                    "verification_state": ProviderProfile.VerificationState.APPROVED,
                    "onboarding_step": ProviderProfile.ONBOARDING_COMPLETE,
                },
            )
            # M2M: resolve slugs to objects; silently skip any missing (keeps
            # seed resilient to a partial taxonomy).
            events = list(Event.objects.filter(slug__in=spec["event_slugs"], is_active=True))
            cats = list(Category.objects.filter(slug__in=spec["category_slugs"], is_active=True))
            profile.events_served.set(events)
            profile.categories_served.set(cats)
            areas = list(
                ServiceArea.objects.filter(
                    slug__in=spec.get("service_area_slugs", []), is_active=True
                )
            )
            profile.service_areas.set(areas)
            out[slug] = profile
            self.stdout.write(f"  provider: {profile.business_name}")
        return out

    def _seed_listings(self, providers: dict[str, ProviderProfile]) -> list[Listing]:
        """Upsert the ten demo listings. Returns the list in spec order."""
        out: list[Listing] = []
        for spec in LISTINGS:
            provider = providers[spec["provider_slug"]]
            listing, _ = Listing.objects.update_or_create(
                slug=spec["slug"],
                defaults={
                    "provider": provider,
                    "title_en": spec["title_en"],
                    "title_fr": spec.get("title_fr", ""),
                    "title_ar": spec.get("title_ar", ""),
                    "title_it": spec.get("title_it", ""),
                    "title_es": spec.get("title_es", ""),
                    "description_en": spec["description_en"],
                    "description_fr": spec.get("description_fr", ""),
                    "description_ar": spec.get("description_ar", ""),
                    "description_it": spec.get("description_it", ""),
                    "description_es": spec.get("description_es", ""),
                    "listing_type": spec["listing_type"],
                    "price_amount": spec.get("price_amount"),
                    "currency_code": spec.get("currency_code", "EUR"),
                    # M10.5 — explicit universe tagging.
                    "universes": spec.get("universes", ""),
                    # Start as draft; publishing happens after images are attached.
                    "state": Listing.State.DRAFT,
                },
            )
            listing.events.set(
                Event.objects.filter(slug__in=spec["event_slugs"], is_active=True)
            )
            listing.categories.set(
                Category.objects.filter(slug__in=spec["category_slugs"], is_active=True)
            )
            out.append(listing)
            self.stdout.write(f"    listing: {listing.title_en}")
        return out

    def _attach_images(self, listings: list[Listing]) -> None:
        """Copy curated photos into each listing's media folder.

        Idempotent: if an image with the same filename already exists on the
        listing, we leave it alone instead of duplicating it.
        """
        static_root = Path(settings.BASE_DIR) / "static" / "img"
        for spec in LISTINGS:
            cover = spec.get("cover")
            if not cover:
                continue
            source = static_root / cover
            if not source.exists():
                self.stdout.write(
                    self.style.WARNING(f"    missing source image: {source}")
                )
                continue
            listing = next(l for l in listings if l.slug == spec["slug"])
            expected_name = f"{listing.slug}-cover.jpg"
            if listing.images.filter(image__endswith=expected_name).exists():
                continue
            with source.open("rb") as fh:
                img = ListingImage(listing=listing, alt_text=listing.title_en, order=0)
                img.image.save(expected_name, File(fh), save=True)

    def _publish_listings(self, listings: list[Listing]) -> None:
        """Move to PUBLISHED when preconditions are met; leave as DRAFT otherwise."""
        for listing in listings:
            if listing.state == Listing.State.PUBLISHED:
                continue
            ok, _reasons = listing.can_publish()
            if ok:
                listing.transition_to(Listing.State.PUBLISHED)
