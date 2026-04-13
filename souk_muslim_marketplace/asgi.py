"""ASGI entry point."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "souk_muslim_marketplace.settings.dev"
)

application = get_asgi_application()
