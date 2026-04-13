# Souk — Muslim & Arab community marketplace

Event-driven local marketplace. Users start from a life/faith event (Aqiqah, Nikah, Ramadan, Eid, Qurbani…), narrow by need, then by proximity.

Product docs live in [`/docs`](./docs):

- [`product_vision.md`](./docs/product_vision.md)
- [`domain_model.md`](./docs/domain_model.md)
- [`mvp_scope.md`](./docs/mvp_scope.md)
- [`information_architecture.md`](./docs/information_architecture.md)
- [`implementation_plan.md`](./docs/implementation_plan.md)

---

## Current milestone

**M1 — Accounts & Core.** Custom email-login `User`, `UserProfile`, allauth-powered signup/login/logout/email-verification/password-reset, and a `/me/` dashboard shell. No marketplace domain models yet.

## Stack

- Python 3.12 (3.10+ supported)
- Django 5.2 LTS
- PostgreSQL 16 + PostGIS 3.4 (via Docker for local dev)
- `django-environ` for env-driven config
- `pytest` + `pytest-django`
- `ruff` for lint and format
- `pre-commit` for local hooks

## Repository layout

```
.
├── apps/                        # Domain apps (empty placeholders at M0)
│   ├── common/                  # Shared framework utilities (home view)
│   ├── core/                    # TimeStampedModel, slug helper
│   ├── accounts/                # User, UserProfile, dashboard, profile edit
│   ├── providers/               # Provider profiles (M3)
│   ├── catalog/                 # Events, categories, listings (M2–M3)
│   ├── geo/                     # Addresses and service areas (M4)
│   ├── inquiries/               # Inquiries and quote requests (M5)
│   ├── reviews/                 # Reviews (M5)
│   └── favorites/               # Saved listings (M5)
├── docs/                        # Product docs (vision, model, plan…)
├── requirements/                # Split requirements (base/dev/prod)
├── souk_muslim_marketplace/     # Django project package
│   ├── settings/                # base.py, dev.py, prod.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── templates/                   # Project-level templates
├── docker-compose.yml           # Local PostGIS service
├── manage.py
├── pyproject.toml               # ruff + pytest config
├── .pre-commit-config.yaml
├── .env.example
└── .gitignore
```

---

## Local setup

### 1. Clone and enter the repo

```bash
git clone <your-remote> souk_muslim_marketplace
cd souk_muslim_marketplace
```

### 2. Create a virtualenv

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (Git Bash)
source .venv/Scripts/activate
```

### 3. Install dev dependencies

```bash
pip install --upgrade pip
pip install -r requirements/dev.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` if you need to deviate from the defaults. The defaults match the
local `docker-compose` database service.

### 5. Start PostGIS via Docker

```bash
docker compose up -d db
```

The container exposes Postgres on `localhost:5432` with user/password/db all set to `souk`.

To stop:

```bash
docker compose down
```

To wipe the DB volume:

```bash
docker compose down -v
```

### 6. Install the pre-commit hooks

```bash
pre-commit install
```

### 7. Run migrations and start the dev server

```bash
python manage.py makemigrations accounts
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

`makemigrations accounts` is only needed the first time you clone — the custom
`User` and `UserProfile` migration isn't committed yet. After that, `migrate`
alone is enough on subsequent pulls.

Visit <http://127.0.0.1:8000/> — you should see the home page with a nav bar
exposing **Log in** / **Sign up**.

- Sign up at `/accounts/signup/` — email verification is **mandatory**; the
  verification link prints to the `runserver` console (dev email backend).
- Dashboard at `/me/` (after login).
- Profile edit at `/me/profile/`.
- Django admin at `/admin/` (log in with the superuser you just created).

---

## Common commands

| Task                     | Command                                              |
|--------------------------|------------------------------------------------------|
| Start dev server         | `python manage.py runserver`                         |
| Apply migrations         | `python manage.py migrate`                           |
| Make migrations          | `python manage.py makemigrations`                    |
| Run tests                | `pytest`                                             |
| Lint                     | `ruff check .`                                       |
| Format                   | `ruff format .`                                      |
| Run pre-commit over repo | `pre-commit run --all-files`                         |
| Open Django shell        | `python manage.py shell`                             |
| Start DB (docker)        | `docker compose up -d db`                            |
| Stop DB (docker)         | `docker compose down`                                |

## Settings selection

The default is development (`souk_muslim_marketplace.settings.dev`). Override via env for prod deploys:

```bash
export DJANGO_SETTINGS_MODULE=souk_muslim_marketplace.settings.prod
```

---

## Assumptions for M0 / M1

- **Python 3.12** is the target runtime. Django 5.2 supports 3.10+, but pinning ruff's `target-version = "py312"` keeps linting consistent.
- **Docker is available locally** for PostGIS. There is no SQLite fallback because GIS features depend on PostGIS; installing PostGIS on a host OS (especially Windows) is error-prone and discouraged.
- **No app Dockerfile at M0.** The app runs on the host venv; only the database is containerised. A full Dockerised app image belongs to the deployment milestone.
- **`.env` is authoritative** for local config. Entry points default `DJANGO_SETTINGS_MODULE` to `settings.dev` so `manage.py` works without any shell env mangling.
- **`apps/common` vs `apps/core`**: `common` holds framework-level utilities (context processors, template tags, base views); `core` holds shared domain primitives (abstract models, mixins such as `TimeStampedModel`).
- **Email is the sole login identifier.** `User` has no username field; allauth is configured with `ACCOUNT_LOGIN_METHODS = {"email"}`.
- **Email verification is mandatory** in every environment. In dev, verification links print to the `runserver` console via the console email backend.
- **`UserProfile` is auto-created** by a `post_save` signal on `User`, so every user has a profile from day one.

## What M1 intentionally does **not** include

- Provider onboarding and business profiles — M3.
- Event / Category / Listing models — M2–M3.
- Geo models, maps, search — M4.
- Tailwind pipeline, HTMX wiring — layered in M3+.
- Social-auth providers (Google/Apple/etc.) — allauth makes this trivial to add later.
- CI config, deployment config, Sentry — later.
