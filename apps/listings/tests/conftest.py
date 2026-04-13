"""Shared fixtures for listings tests."""
import tempfile
from pathlib import Path

import pytest
from django.test import override_settings


@pytest.fixture(autouse=True, scope="session")
def _isolated_media_root():
    """Redirect MEDIA_ROOT to a per-run temp dir so ImageField uploads from
    tests don't pollute the repo's `media/` tree."""
    tmp = tempfile.mkdtemp(prefix="souk-listings-media-")
    with override_settings(MEDIA_ROOT=tmp):
        yield
    # Best-effort cleanup; not critical if it lingers.
    try:
        for p in Path(tmp).rglob("*"):
            if p.is_file():
                p.unlink(missing_ok=True)
    except Exception:
        pass
