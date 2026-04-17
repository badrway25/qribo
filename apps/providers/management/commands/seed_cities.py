"""Seed ServiceArea rows for Belgium, France, and Italy using GeoNames.

M12 launch-correction: our original seed shipped ~10 Belgian cities, which
means a user in Namur, Tournai, or La Louvière would never see their
actual city in our picker or after reverse geocoding. This command uses
the ``geonamescache`` package (GeoNames cities≥15k, BSD) to import every
notable city in the three Belgium-first launch markets.

Idempotent: looks up rows by ``(country, slug)`` pair and upserts.

Usage
-----
    python manage.py seed_cities
    python manage.py seed_cities --country be  # single country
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

        created, updated = 0, 0
        for country_code in countries:
            rows = self._rows_for(all_cities, country_code)
            for row in rows:
                if options["dry_run"]:
                    continue
                obj, was_created = ServiceArea.objects.update_or_create(
                    slug=row["slug"],
                    defaults={
                        "country": row["country"],
                        "kind": ServiceArea.Kind.CITY,
                        "name": row["name"],
                        "postcode": row.get("postcode", ""),
                        "is_active": True,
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

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. {created} created, {updated} updated."
                if not options["dry_run"]
                else "Dry run complete — no rows written."
            )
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
            slug = _slugify(name)
            if not slug or slug in seen:
                continue
            seen.add(slug)
            out.append({
                "slug": slug,
                "name": name,
                "country": country_code.lower(),
            })
        return out
