"""WSGI entry point."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "souk_muslim_marketplace.settings.dev"
)

application = get_wsgi_application()
