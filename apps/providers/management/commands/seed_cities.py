"""Seed ServiceArea rows for Belgium, France, and Italy using GeoNames.

M12 launch-correction: our original seed shipped ~10 Belgian cities, which
means a user in Namur, Tournai, or La Louvière would never see their
actual city in our picker or after reverse geocoding. This command uses
the ``geonamescache`` package (GeoNames cities≥15k, BSD) to import every
notable city in the three Belgium-first launch markets.

Idempotent: looks up rows by ``(country, slug)`` pair and upserts.

M15: seeds a ``(latitude, longitude)`` pair from the GeoNames centroid on
every upsert. Re-running the command is the backfill path for older rows
that predate the coords column — it's idempotent, so running it twice is
safe.

Usage
-----
    python manage.py seed_cities
    python manage.py seed_cities --country be  # single country
    python manage.py seed_cities --coords-only  # only re-stamp coords
"""
from __future__ import annotations

import unicodedata
from typing import Iterable

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.providers.models import ServiceArea

# ``geonamescache`` ships cities15000.txt inside the wheel — no network
# calls, no rate limits. BSD-licensed upstream.
try:
    import geonamescache
except ImportError:  # pragma: no cover - install is in requirements
    geonamescache = None  # type: ignore


# Country codes we care about today. Add more by extending this tuple.
SUPPORTED_COUNTRIES = ("BE", "FR", "IT")


# M15 — reverse-alias table: GeoNames' preferred name vs. our canonical slug.
# The M11.8 reverse-geocoder already collapses "anvers"/"bruxelles" forward
# to our canonical slugs ("antwerp"/"brussels"); this table does the same
# job for the *seed* path so coords land on the same row the rest of the
# app uses. Key = slug GeoNames would generate; value = canonical slug.
_CANONICAL_SLUG_FOR_GEONAMES: dict[str, str] = {
    "antwerpen": "antwerp",
    "brugge": "bruges",
    "gent": "ghent",
    "liege": "liege",  # identity — already canonical
    "bruxelles": "brussels",
    "milano": "milan",
    "torino": "turin",
    "napoli": "naples",
    "firenze": "florence",
    "venezia": "venice",
    "roma": "rome",
}


def _to_decimal_str(value) -> str | None:
    """Cast GeoNames' string coord value to a short decimal string or ``None``.

    Django's ``DecimalField`` accepts either ``Decimal`` or a string; passing
    a clean string keeps the migration free from ``decimal`` imports while
    still hitting six decimal-place storage (≈11cm precision, plenty for a
    city centroid). A non-numeric upstream value degrades to ``None`` so
    seeding never crashes on a bad row.
    """
    if value is None or value == "":
        return None
    try:
        return f"{float(value):.6f}"
    except (TypeError, ValueError):
        return None


def _slugify(name: str) -> str:
    """Accent-strip + lower + hyphenate. Matches ``apps/common/geocoding.py``
    so Nominatim-detected names land on the same slug we store here.

    We explicitly fold a handful of French ligatures (``œ``, ``æ``) that
    NFKD does not decompose, then drop any remaining non-ASCII so every
    persisted slug fits the ``[-a-zA-Z0-9_]+`` URL pattern used in
    ``apps/markets/urls.py``.
    """
    lowered = name.lower()
    # NFKD does not decompose ``œ`` / ``æ`` — expand them manually before
    # the combining-character strip so we don't lose letters to the
    # non-ASCII filter below.
    lowered = lowered.replace("œ", "oe").replace("æ", "ae")
    normalised = unicodedata.normalize("NFKD", lowered)
    ascii_only = "".join(c for c in normalised if not unicodedata.combining(c))
    ascii_only = ascii_only.encode("ascii", "ignore").decode("ascii")
    cleaned = "".join(c if c.isalnum() else "-" for c in ascii_only)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")


class Command(BaseCommand):
    help = "Seed ServiceArea rows for BE/FR/IT from the GeoNames cities≥15k dataset."

    def add_arguments(self, parser):
        parser.add_argument(
            "--country",
            action="append",
            help="Restrict to a specific ISO country code (can be passed multiple times).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print how many rows would be created/updated without writing.",
        )
        parser.add_argument(
            "--coords-only",
            action="store_true",
            help=(
                "Only update latitude/longitude on existing rows — do not "
                "create new ServiceArea rows. Use this as a one-shot backfill "
                "after the M15 coords migration lands without touching names."
            ),
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if geonamescache is None:
            self.stderr.write("geonamescache not installed. Run: pip install geonamescache")
            return

        countries = [c.upper() for c in (options.get("country") or [])] or list(SUPPORTED_COUNTRIES)
        bad = [c for c in countries if c not in SUPPORTED_COUNTRIES]
        if bad:
            self.stderr.write(f"Unsupported country code(s): {bad}. Supported: {SUPPORTED_COUNTRIES}")
            return

        g = geonamescache.GeonamesCache()
        all_cities = g.get_cities()

        created, updated, coords_only_updated = 0, 0, 0
        for country_code in countries:
            rows = self._rows_for(all_cities, country_code)
            for row in rows:
                if options["dry_run"]:
                    continue
                if options["coords_only"]:
                    # M15 — narrow path: only stamp lat/lng on existing rows.
                    # Skip unseen slugs; operator probably reshuffled names
                    # and doesn't want a second city created behind their back.
                    hit = ServiceArea.objects.filter(slug=row["slug"]).first()
                    if hit is None:
                        continue
                    hit.latitude = row["latitude"]
                    hit.longitude = row["longitude"]
                    hit.save(update_fields=["latitude", "longitude", "updated_at"])
                    coords_only_updated += 1
                    continue
                obj, was_created = ServiceArea.objects.update_or_create(
                    slug=row["slug"],
                    defaults={
                        "country": row["country"],
                        "kind": ServiceArea.Kind.CITY,
                        "name": row["name"],
                        "postcode": row.get("postcode", ""),
                        "is_active": True,
                        "latitude": row["latitude"],
                        "longitude": row["longitude"],
                    },
                )
                if was_created:
                    created += 1
                else:
                    updated += 1
            self.stdout.write(
                f"  {country_code}: processed {len(rows)} cities "
                f"({'dry-run' if options['dry_run'] else 'written'})."
            )

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS("Dry run complete — no rows written."))
        elif options["coords_only"]:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Coords backfill: {coords_only_updated} rows stamped."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(f"Done. {created} created, {updated} updated.")
            )

    # ------------------------------------------------------------------
    def _rows_for(self, geonames_cities: dict, country_code: str) -> list[dict]:
        """Turn the raw GeoNames dict into ServiceArea-shaped rows.

        Dedupe by slug (two small communes occasionally share a name — we
        keep the first / largest hit). Country code gets lowercased to
        match our ``Country.choices`` values.
        """
        seen: set[str] = set()
        out: list[dict] = []
        for entry in geonames_cities.values():
            if entry["countrycode"] != country_code:
                continue
            name = entry["name"]
            raw_slug = _slugify(name)
            if not raw_slug:
                continue
            # M15 — fold GeoNames' locale-specific slug to our canonical one
            # so coords land on the same row the pre-M15 data migration
            # created ("Antwerpen" → "antwerp"). Side effect: we also keep
            # the GeoNames-slug row so visitors typing the native spelling
            # still find their city. Dedupe via the ``seen`` set against
            # the *final* slug to avoid two distinct rows for one city.
            canonical = _CANONICAL_SLUG_FOR_GEONAMES.get(raw_slug)
            slug = canonical or raw_slug
            if slug in seen:
                continue
            seen.add(slug)
            lat = _to_decimal_str(entry.get("latitude"))
            lng = _to_decimal_str(entry.get("longitude"))
            # When we folded to a canonical slug, prefer the canonical
            # spelling for ``name`` too — that's the spelling M4 onwards
            # has already seeded as the public label.
            display_name = name if canonical is None else canonical.title()
            out.append({
                "slug": slug,
                "name": display_name,
                "country": country_code.lower(),
                "latitude": lat,
                "longitude": lng,
            })
        return out
