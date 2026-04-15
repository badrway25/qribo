"""M9.2 — Pexels imagery overhaul + API-key hygiene tests."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings

from apps.common.templatetags.imagery import topic_image

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# A — All M9.2 Pexels photos are on disk
# ---------------------------------------------------------------------------
PEXELS_ASSETS = [
    "beauty/henna-hands.jpg",
    "beauty/bridal.jpg",
    "devotion/prayer-rug.jpg",
    "devotion/tasbih.jpg",
    "devotion/imam-reciter.jpg",
    "devotion/kaaba.jpg",
    "food/eid-dates.jpg",
]


@pytest.mark.parametrize("rel_path", PEXELS_ASSETS)
def test_pexels_asset_exists_on_disk(rel_path):
    p = Path(settings.BASE_DIR) / "static" / "img" / "curated" / rel_path
    assert p.is_file(), f"{rel_path} missing — re-run scripts/pexels_fetch.py"


# ---------------------------------------------------------------------------
# B — Family routes point to the new photos
# ---------------------------------------------------------------------------
def test_henna_routes_to_pexels_henna_hands():
    assert "beauty/henna-hands" in topic_image("henna-artists")
    assert "beauty/henna-hands" in topic_image("henna-night-wedding")
    assert "beauty/henna-hands" in topic_image("henna-night-engagement")


def test_beauty_routes_to_pexels_bridal():
    assert "beauty/bridal" in topic_image("beauty-and-adornment")
    assert "beauty/bridal" in topic_image("bridal-makeup")
    assert "beauty/bridal" in topic_image("bridal-wear")


def test_prayer_essentials_routes_to_pexels_prayer_rug():
    assert "devotion/prayer-rug" in topic_image("prayer-essentials-cat")
    assert "devotion/prayer-rug" in topic_image("prayer-rugs")
    assert "devotion/prayer-rug" in topic_image("prayer-space-setup")


def test_tasbih_routes_to_pexels_tasbih():
    assert "devotion/tasbih" in topic_image("tasbih-dhikr")
    assert "devotion/tasbih" in topic_image("tasbih")


def test_imam_routes_to_pexels_imam_reciter():
    assert "devotion/imam-reciter" in topic_image("imam-officiant-services")
    assert "devotion/imam-reciter" in topic_image("officiants-and-reciters")


def test_hajj_umrah_essentials_keep_pexels_kaaba():
    """M11.8: the specific ``*-essentials`` slugs keep the Kaaba (pilgrim
    kit signalling) but the top-level + preparation surfaces move to the
    dedicated pilgrims-in-Ihram photo that communicates the journey."""
    assert "travel/pilgrims-ihram" in topic_image("hajj-and-umrah")
    assert "travel/pilgrims-ihram" in topic_image("hajj-preparation")
    assert "travel/pilgrims-ihram" in topic_image("umrah-preparation")
    assert "devotion/kaaba" in topic_image("hajj-essentials")
    assert "devotion/kaaba" in topic_image("umrah-essentials")


def test_dates_ramadan_pantry_routes_to_pexels_eid_dates():
    assert "food/eid-dates" in topic_image("dates-and-ramadan-pantry")


# ---------------------------------------------------------------------------
# C — Pexels API key never leaks into committed source
# ---------------------------------------------------------------------------
def test_no_pexels_api_key_in_repo():
    """Hard guarantee that we don't commit an API key.

    Scans all .py/.html/.md files under BASE_DIR for anything that looks
    like a Pexels API key. Pexels keys are 56-character alphanumeric
    strings; we flag anything suspicious.
    """
    import re
    base = Path(settings.BASE_DIR)
    # Look for 40+ char alnum strings next to an Authorization/Pexels marker.
    pattern = re.compile(r"PEXELS[_-]?API[_-]?KEY.{0,10}[=:].{0,4}['\"]?([A-Za-z0-9]{40,})")
    suspicious: list[str] = []
    for ext in ("py", "html", "md", "po", "txt"):
        for p in base.rglob(f"*.{ext}"):
            # Skip the virtualenv, node_modules, locale, playwright, git, media.
            rel = p.relative_to(base).as_posix()
            if any(rel.startswith(skip) for skip in (
                ".venv/", "node_modules/", ".playwright-mcp/", ".git/",
                "media/", "locale/",
            )):
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except (OSError, UnicodeDecodeError):
                continue
            if pattern.search(text):
                suspicious.append(rel)
    assert not suspicious, f"Potential API key leak in: {suspicious}"


# ---------------------------------------------------------------------------
# D — Demo listing covers updated to the new Pexels photos
# ---------------------------------------------------------------------------
def test_demo_bridal_henna_uses_henna_hands_cover():
    from apps.providers.management.commands.seed_demo import LISTINGS
    bridal = next(l for l in LISTINGS if l["slug"] == "demo-bridal-henna-session")
    assert bridal["cover"].endswith("beauty/henna-hands.jpg")


def test_demo_eid_dessert_table_uses_eid_dates_cover():
    from apps.providers.management.commands.seed_demo import LISTINGS
    eid = next(l for l in LISTINGS if l["slug"] == "demo-eid-dessert-table")
    assert eid["cover"].endswith("food/eid-dates.jpg")
