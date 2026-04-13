# Implementation Plan

This plan sequences the build of the MVP defined in `mvp_scope.md` against the model in `domain_model.md` and the IA in `information_architecture.md`. It is intentionally incremental — each milestone leaves the repo in a working state.

## Current repository state (observed)

- Fresh `django-admin startproject` skeleton at the repo root.
- `manage.py` + `souk_muslim_marketplace/` package with default `settings.py`, `urls.py`, `asgi.py`, `wsgi.py`.
- Settings comment says **Django 6.0.4**, but product requirement is **Django 5.2 LTS** — we will pin 5.2 LTS in `requirements.txt` and regenerate/align the settings file.
- No apps, no templates, no static files, no docs (until this commit), no git, no virtualenv config, no `.env`, no `requirements.txt`, SQLite as default DB.
- No tests, no CI config.

This is a blank slate — good news, nothing to refactor around.

## Technology choices (locked)

| Area              | Choice                                                      | Notes                                                                 |
|-------------------|-------------------------------------------------------------|-----------------------------------------------------------------------|
| Framework         | Django 5.2 LTS                                              | Overwrite the 6.0.4-generated settings.                               |
| Database (local)  | **SQLite** through M0–M3                                    | Zero-config, Windows-friendly, no native deps. Swapped at M4.         |
| Database (M4+)    | PostgreSQL 16 + PostGIS 3                                   | Introduced only when GeoDjango is turned on.                          |
| Spatial           | `django.contrib.gis` (GeoDjango) — **activated at M4**      | `PointField`, `MultiPolygonField`, distance lookups. Not in INSTALLED_APPS before M4. |
| Auth              | `django-allauth`                                            | Email verification, password reset, future social providers.         |
| Forms             | `django-crispy-forms` + `crispy-tailwind`                   | Tailwind-native form rendering.                                      |
| Frontend CSS      | Tailwind CSS (via `django-tailwind` or standalone CLI)      | RTL plugin enabled.                                                  |
| Interactivity     | HTMX + Alpine.js (sparingly)                                | No SPA.                                                              |
| Images            | `Pillow` + `django-imagekit` (or `sorl-thumbnail`)          | Decide at milestone 3.                                               |
| Search            | Postgres `SearchVector` + `pg_trgm`                         | No Elasticsearch at MVP.                                             |
| Async jobs        | `django-q2` or `celery` + redis                             | Only introduced when email/notifications need it (milestone 5).      |
| I18n              | Django i18n + `django-modeltranslation`                     | `en`, `ar`, `fr` seeded.                                             |
| Env config        | `django-environ` + split settings (`base`/`dev`/`prod`)     |                                                                       |
| Testing           | `pytest-django` + `factory_boy` + `faker`                   |                                                                       |
| Lint / format     | `ruff` + `black` (or ruff-format)                           |                                                                       |
| Error tracking    | Sentry SDK (prod only)                                      |                                                                       |
| Deployment target | Dockerised; target stack Postgres+Gunicorn+Nginx            | Deployment provider TBD, not blocking MVP.                           |

## Recommended Django app boundaries

Split by **domain**, not by layer. Each app owns its models, admin, views, urls, templates, forms, tests.

```
souk_muslim_marketplace/     # project config
  settings/                  # base.py, dev.py, prod.py
  urls.py
apps/
  accounts/                  # User, UserProfile, auth flows (wraps allauth)
  providers/                 # ProviderProfile, verification, onboarding, provider dashboard
  taxonomy/                  # Event, Category (+ i18n), admin curation
  listings/                  # Listing, ListingImage, ListingEvent, lifecycle, listing admin
  geo/                       # StorefrontAddress, ServiceArea, distance utilities
  search/                    # search views, filters, ranking, HTMX endpoints
  engagement/                # Favorite, Review, Inquiry, QuoteRequest, notifications
  moderation/                # ReportFlag, AuditLog, admin moderation queues
  core/                      # shared base models, mixins, template tags, context processors
  seed/                      # management commands + fixtures for taxonomy + demo data
```

Rationale:
- `geo` is its own app because service-area logic is cross-cutting and non-trivial; isolating it avoids sprinkling PostGIS throughout `listings`.
- `search` is its own app to keep query/ranking logic out of view modules of other apps.
- `seed` as an app (rather than loose fixtures) lets us write idempotent `create_taxonomy`, `create_demo_providers`, `create_demo_listings` management commands.
- `core` is deliberately small — only genuinely shared primitives (TimeStamped abstract base, slug helpers, template tags). Avoid the "utils" dumping-ground anti-pattern.

### What *not* to split
- **Not** splitting `customers/` from `providers/` — a user is a user, role is a `ProviderProfile` presence check.
- **Not** making `events/` and `categories/` separate apps — they co-evolve as a taxonomy; one app (`taxonomy`) keeps them consistent.
- **Not** a `dashboard/` app — provider dashboard lives in `providers`, customer dashboard in `accounts`. Keeps ownership clear.

## Milestone plan (incremental, each ends shippable)

### M0 — Foundation (repo hygiene)
- Add `.gitignore`, `README.md`, `requirements.txt` / `pyproject.toml`.
- Pin Django 5.2 LTS; regenerate settings aligned to 5.2 conventions.
- Split settings into `base.py` / `dev.py` / `prod.py`; introduce `django-environ` + `.env.example`.
- Local DB is **SQLite**. `django.contrib.gis` / PostGIS are explicitly deferred to M4 to keep Windows dev friction-free — no Docker, no GDAL/GEOS native deps.
- Add `ruff`, `black`, `pytest-django`, `pre-commit`.
- Wire up `INSTALLED_APPS` for the empty `apps.*` skeleton (create empty apps with only `apps.py`). `apps.geo` exists as a placeholder but holds no models until M4.
- First `git init` + initial commit.

**Exit criteria**: `python manage.py migrate` succeeds on SQLite, `python manage.py runserver` boots, `pytest` runs (zero tests, but passes), `ruff check` passes.

### M1 — Accounts & core
- `apps.core`: `TimeStamped`, `UUIDPrimaryKey` abstract bases, slug utilities, base templates.
- `apps.accounts`: custom `User` model (email login), `UserProfile`, allauth wiring, auth templates.
- Base layout template (Tailwind compiled), nav bar, footer, auth pages.
- RTL-aware base template.
- Tests: signup, login, profile edit.

**Exit criteria**: a user can sign up, verify email, log in, edit their profile.

### M2 — Taxonomy
- `apps.taxonomy`: `Event`, `Category` with parent self-FK, i18n fields, admin with reorder/tree display.
- Seed command `python manage.py seed_taxonomy` loading the IA doc's events + categories in en/ar (fr later).
- Public pages `/events/`, `/events/<slug>/`, `/categories/`, `/categories/<slug>/` — empty listing grids for now.

**Exit criteria**: admin can curate events/categories; public can browse the taxonomy; URLs and slugs work.

### M3 — Providers & listings (no geo yet)
- `apps.providers`: `ProviderProfile`, onboarding wizard, dashboard shell, verification states, admin approval queue.
- `apps.listings`: `Listing`, `ListingImage`, lifecycle states, M2M to Event/Category, admin, CRUD in provider dashboard.
- Listing detail page (no map yet), provider profile page.
- Tests: provider onboarding, listing CRUD, state transitions.

**Exit criteria**: a provider can sign up, submit profile, get approved, create a listing, publish it; it appears on event/category pages.

### M4 — Geo
This is where GeoDjango is **first** introduced. Until this milestone, SQLite is fine; from here on, local dev switches to Postgres + PostGIS.

- Switch local `DATABASE_URL` to `postgis://…` (via the existing `docker-compose.yml`, or a host Postgres+PostGIS install).
- Add `django.contrib.gis` to `INSTALLED_APPS`.
- Install GDAL/GEOS locally (on Windows: OSGeo4W, or Conda-provided GDAL — documented at that milestone).
- Enable PostGIS in migrations.
- `apps.geo`: `StorefrontAddress`, `ServiceArea` (center + radius at MVP).
- Wire address/service-area into the listing create/edit form.
- Map widget on listing detail (Leaflet + OSM tiles — no Google dependency).
- Filter: `distance` slider on event landing, using user's browser geolocation / saved default.
- `apps.search`: combined query (`Distance` on storefront ∪ `dwithin` on service area), `SearchVector` + trigram free-text search.

**Exit criteria**: acceptance criteria 3 from `mvp_scope.md` works end-to-end.

### M5 — Engagement
- `apps.engagement`: Favorite, Inquiry, QuoteRequest, Review.
- HTMX favorite toggle, inquiry form, quote form.
- Email notifications (provider + customer). Introduce async worker only if sync sends are too slow.
- Customer dashboard pages (`/me/favorites/`, `/me/inquiries/`, `/me/quotes/`, `/me/reviews/`).
- Provider dashboard inboxes.

**Exit criteria**: full MVP acceptance loop (steps 1–6) passes on seeded data.

### M6 — Moderation & trust
- `apps.moderation`: ReportFlag (generic FK), AuditLog, admin queues.
- Report-a-listing / report-a-review flows.
- Review moderation toggle (auto-publish vs pre-moderation) as admin setting.

**Exit criteria**: acceptance criterion 7 passes.

### M7 — Polish & seed
- `apps.seed` demo-data command: ~30 providers, ~80 listings, realistic images, reviews, geographic spread in the launch region.
- SEO pass: sitemap, meta tags, JSON-LD, slug canonicalisation.
- Accessibility pass: keyboard nav, focus states, colour contrast, RTL regression check.
- Performance pass: `select_related` / `prefetch_related` audit, index tuning, image responsive sizes.
- Sentry + structured logging.

**Exit criteria**: MVP acceptance criteria all pass; site is demo-ready on seeded data.

## Risks and mitigations

| Risk                                                              | Mitigation                                                                 |
|-------------------------------------------------------------------|----------------------------------------------------------------------------|
| PostGIS setup friction (Windows dev environments)                 | Defer GeoDjango to M4; use SQLite for M0–M3 so contributors can run the app on Windows with no native deps. |
| Taxonomy churn after launch (events added/renamed)                | Events are slugged + parented; renames preserve slug; admin-curated.        |
| Arabic transliteration search misses (aqiqah vs aqeeqah)          | Trigram + unaccent + seeded synonyms list (later).                         |
| Service-area modelling complexity creeping in                     | MVP = center + radius only; defer polygons to phase 2.                     |
| Moderation burden at scale                                        | Pre-moderation on providers, post-moderation on reviews, report flows.     |
| Geolocation denied / missing on mobile                            | Fallback: city picker + saved default location on UserProfile.             |
| Image storage costs                                               | Enforce size limits + generate responsive renditions via imagekit.         |
| I18n drift between template strings and model translations        | Add a CI check that runs `makemessages --dry-run` and compares po diffs.   |

## Definition of "done" for each milestone
- Models have migrations; no model changes without a migration commit.
- Every new view has at least a happy-path test.
- `ruff check` and `pytest` green in CI.
- README updated with any new setup steps.
- No TODO/FIXME left in production code paths; use tickets instead.

## Not in this plan (intentionally)
- Deployment provider choice, CDN, email delivery provider — decided at M0/M5 when those surfaces are needed. Choosing now would be premature.
- Mobile apps, payments, chat — phase 2+.
