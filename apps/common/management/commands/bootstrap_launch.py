"""Idempotent launch bootstrap — migrate + seed taxonomy + seed cities.

Usage
-----
    python manage.py bootstrap_launch
    python manage.py bootstrap_launch --with-demo   # include demo providers/listings

Safe to re-run: every underlying command is idempotent.
"""
from __future__ import annotations

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run migrate + seed_taxonomy + seed_cities (optionally seed_demo). Idempotent."

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-demo",
            action="store_true",
            help="Also run seed_demo (5 providers + 10 listings). Off by default in production.",
        )
        parser.add_argument(
            "--skip-migrate",
            action="store_true",
            help="Skip the migrate step (use when the schema is already current).",
        )

    def handle(self, *args, **options):
        if not options["skip_migrate"]:
            self.stdout.write(self.style.MIGRATE_HEADING("Running migrate..."))
            call_command("migrate", interactive=False, verbosity=options["verbosity"])

        self.stdout.write(self.style.MIGRATE_HEADING("Seeding taxonomy..."))
        call_command("seed_taxonomy", verbosity=options["verbosity"])

        self.stdout.write(self.style.MIGRATE_HEADING("Seeding cities..."))
        call_command("seed_cities", verbosity=options["verbosity"])

        if options["with_demo"]:
            self.stdout.write(self.style.MIGRATE_HEADING("Seeding demo marketplace..."))
            call_command("seed_demo", verbosity=options["verbosity"])

        self.stdout.write(self.style.SUCCESS("bootstrap_launch complete."))
