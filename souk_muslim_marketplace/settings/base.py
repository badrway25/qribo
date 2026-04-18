"""
Base settings — shared defaults for all environments.

Environment-specific overrides live in ``dev.py`` / ``prod.py``.
Secrets and deployment-dependent values come from environment variables
(see ``.env.example``). ``DJANGO_SETTINGS_MODULE`` selects the environment.
"""
from pathlib import Path

import environ

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# BASE_DIR points at the repository root (the folder containing manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
env = environ.Env(
    DEBUG=(bool, False),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="django-insecure-change-me-via-env")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    # NOTE: django.contrib.gis is intentionally NOT enabled at M0/M1.
    # GeoDjango / PostGIS is deferred to M4 (proximity search) to keep
    # local dev friction-free on Windows without GDAL/GEOS native deps.
]

THIRD_PARTY_APPS: list[str] = [
    "allauth",
    "allauth.account",
]

LOCAL_APPS = [
    "apps.common",
    "apps.core",
    "apps.accounts",
    "apps.taxonomy",
    "apps.providers",
    "apps.listings",
    "apps.search",
    "apps.catalog",
    "apps.geo",
    "apps.inquiries",
    "apps.reviews",
    "apps.favorites",
    "apps.markets",
    "apps.approvals",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ---------------------------------------------------------------------------
# Middleware / URLs / WSGI / ASGI
# ---------------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    # M15 — enforce "French default, switched only by explicit user
    # action". Strips Accept-Language before LocaleMiddleware sees it
    # when no session/cookie language preference exists, so a fresh
    # visitor whose browser advertises ``en`` still lands on FR chrome.
    "apps.common.middleware.DefaultLocaleMiddleware",
    # LocaleMiddleware MUST sit after Session and before Common — it reads
    # the user's language from the session/cookie/Accept-Language header
    # and activates it for the request thread.
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "souk_muslim_marketplace.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # M11 — exposes ``remembered_city`` (ServiceArea | None) to
                # every template based on the ``souk_city`` cookie.
                "apps.common.context_processors.city_memory",
                # M11.6 — supplies ``nav_city_choices`` to the new location
                # chip dropdown in the navbar.
                "apps.common.context_processors.nav_chrome",
            ],
        },
    },
]

WSGI_APPLICATION = "souk_muslim_marketplace.wsgi.application"
ASGI_APPLICATION = "souk_muslim_marketplace.asgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
# Default to SQLite for frictionless local dev on Windows (no native deps,
# no services to run). Override via DATABASE_URL for Postgres in prod or
# when PostGIS is enabled in M4.
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
    ),
}

# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_REDIRECT_URL = "accounts:dashboard"
LOGOUT_REDIRECT_URL = "home"

# ---------------------------------------------------------------------------
# Sites / allauth
# ---------------------------------------------------------------------------
SITE_ID = 1

# Modern allauth configuration (0.63+). Email is the sole login identifier.
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_SESSION_REMEMBER = True
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_USER_MODEL_EMAIL_FIELD = "email"

DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Qribo <no-reply@qribo.local>")

# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "fr"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Order here is the dropdown order in the UI language switcher.
# `LANG_CODES` is the canonical tuple consumed by structured-content fallback
# (apps.core.utils.localised) and by every model that exposes per-language
# fields. Keep the two aligned.
LANGUAGES = [
    ("fr", "Français"),
    ("it", "Italiano"),
    ("ar", "العربية"),
    ("en", "English"),
    ("es", "Español"),
]
LANG_CODES = tuple(code for code, _ in LANGUAGES)

# RTL languages — used by base.html to pick `dir="rtl"`.
RTL_LANGUAGES = {"ar"}

LOCALE_PATHS = [BASE_DIR / "locale"]

# ---------------------------------------------------------------------------
# Static & media
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
