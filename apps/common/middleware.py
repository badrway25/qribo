"""Project-wide middleware for nav/i18n polish.

``DefaultLocaleMiddleware`` enforces the product rule codified in
``CLAUDE.md``: the site defaults to **French**, and the language only
changes through an explicit user action (the language switcher, which
posts to ``/i18n/setlang/`` and stamps the ``django_language`` cookie).

Without this middleware, Django's stock ``LocaleMiddleware`` honours
the browser ``Accept-Language`` header — so a fresh visitor whose
browser reports ``en`` lands on an English-chrome Souk, which breaks
the "Default language: French" contract and surprises users coming
from a French-speaking market.

Placed **before** ``django.middleware.locale.LocaleMiddleware`` in
``MIDDLEWARE``, this component strips the ``HTTP_ACCEPT_LANGUAGE``
header whenever no explicit language choice is present in session or
cookie. ``LocaleMiddleware`` then falls through to ``LANGUAGE_CODE``
(``fr``) for first-time visitors, while still honouring the user's
stored choice on subsequent requests.
"""
from __future__ import annotations

from django.conf import settings
from django.utils.deprecation import MiddlewareMixin


class DefaultLocaleMiddleware(MiddlewareMixin):
    """Ignore ``Accept-Language`` until the user explicitly picks a language.

    Detection of an "explicit choice":
      * ``django_language`` cookie is set (the language switcher writes
        it via Django's ``set_language`` view), OR
      * session carries ``_language`` / ``django_language`` (same key
        used by ``translation.LANGUAGE_SESSION_KEY``).

    In either case we leave the header alone so ``LocaleMiddleware``
    behaves normally. Otherwise we wipe ``HTTP_ACCEPT_LANGUAGE`` so
    Django falls through to ``settings.LANGUAGE_CODE``.
    """

    def process_request(self, request) -> None:
        cookie_name = getattr(settings, "LANGUAGE_COOKIE_NAME", "django_language")
        if request.COOKIES.get(cookie_name):
            return
        session = getattr(request, "session", None)
        if session is not None and session.get("_language"):
            return
        if "HTTP_ACCEPT_LANGUAGE" in request.META:
            del request.META["HTTP_ACCEPT_LANGUAGE"]
