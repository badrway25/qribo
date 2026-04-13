"""Development settings — safe defaults for local work."""
from .base import *  # noqa: F401,F403
from .base import env  # noqa: F401

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Console email backend so no real mail is ever sent from a dev box.
# allauth verification / password-reset links will print to the runserver console.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# allauth issues verification / reset links using this protocol.
ACCOUNT_DEFAULT_HTTP_PROTOCOL = "http"

INTERNAL_IPS = ["127.0.0.1"]
