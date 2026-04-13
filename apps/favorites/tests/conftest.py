"""Shared media isolation for favorites tests (mirrors apps.listings.tests)."""
import tempfile
from pathlib import Path

import pytest
from django.test import override_settings


@pytest.fixture(autouse=True, scope="session")
def _isolated_media_root():
    tmp = tempfile.mkdtemp(prefix="souk-favorites-media-")
    with override_settings(MEDIA_ROOT=tmp):
        yield
    try:
        for p in Path(tmp).rglob("*"):
            if p.is_file():
                p.unlink(missing_ok=True)
    except Exception:
        pass
