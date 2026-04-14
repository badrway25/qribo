from django.apps import AppConfig


class MarketsConfig(AppConfig):
    """Country / market landing pages.

    Pure view-layer app: no models of its own — it composes data from the
    providers, listings, and taxonomy apps. Exists because Belgium-first
    discovery needs its own URL root (``/belgique/``) that doesn't belong
    to any of those core apps.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.markets"
