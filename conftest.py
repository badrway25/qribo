"""Root pytest conftest.

M8.6: default to English for test assertions.

Reasoning: the M8.6 catalog now ships real French translations for most
visible UI strings, so tests that assert ``b"Provider dashboard"`` fail
because the rendered page actually reads ``Tableau de bord``. Rather than
rewrite every assertion to its French form, we activate the ``en`` locale
for every test by default — assertions against English msgids remain
stable and locale-independent.

Tests that specifically exercise language behaviour (see
``apps/common/tests/test_i18n.py``) explicitly activate their own language
via ``django.utils.translation.activate`` or the ``client.post`` to
``set_language``, overriding this default.
"""
from __future__ import annotations

import pytest
from django.conf import settings
from django.utils.translation import activate


@pytest.fixture(autouse=True)
def _default_test_language(client, settings):
    """Force every test to start in English.

    Two layers are needed: ``activate("en")`` for non-request code paths
    (model assertions, helper functions) and setting the language cookie on
    the test client so ``LocaleMiddleware`` honours it inside requests.
    Tests that need a different language call ``activate(...)`` or POST to
    ``/i18n/setlang/`` themselves.
    """
    activate("en")
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"
    yield
