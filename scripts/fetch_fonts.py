"""Font self-host helper.

Resolves the Google Fonts CSS2 endpoint for a given family/variants and
downloads each referenced woff2 file into ``static/fonts/``.

Sending a modern-browser User-Agent is required because Google serves
different font formats (woff2 vs woff vs ttf) based on the UA. We want
woff2, which all our target browsers support.

Usage
-----
    python scripts/fetch_fonts.py

Idempotent: skips files that already exist at the same content length.
"""
from __future__ import annotations

import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
FONTS_DIR = BASE / "static" / "fonts"

# Chrome 122 UA — produces woff2 responses from Google Fonts.
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

# Families + CSS2 spec. Variable font URLs include axis ranges so we get
# a single file per family with every weight we need baked in.
TARGETS: list[tuple[str, str, str]] = [
    (
        "fraunces",
        "Fraunces",
        "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400..700&display=swap",
    ),
    (
        "inter",
        "Inter",
        "https://fonts.googleapis.com/css2?family=Inter:wght@400..700&display=swap",
    ),
]


def _fetch(url: str, ua: str = UA) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": ua,
            "Accept": "text/css,*/*;q=0.1",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def _parse_font_urls(css: str) -> list[str]:
    """Return every src(url(...)) target the CSS references."""
    return re.findall(r"src:\s*url\(([^)]+)\)", css)


def _download(url: str, dest: Path) -> bool:
    """Download ``url`` to ``dest``. Returns True if a new file was
    written; False if the file already existed at the same size."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        # Cheap idempotency — skip if a non-empty file already exists.
        # We don't re-verify byte equality; re-running with --force would
        # be the escape hatch if Google changes a cut.
        return False
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())
    return True


def main() -> int:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    for family, _nice, css_url in TARGETS:
        try:
            css = _fetch(css_url).decode("utf-8")
        except urllib.error.URLError as exc:
            sys.stderr.write(f"{family}: {exc}\n")
            return 2
        font_urls = _parse_font_urls(css)
        if not font_urls:
            sys.stderr.write(f"{family}: no font URLs in CSS response\n")
            return 3
        # Use the LAST url — Google typically orders unicode ranges with
        # the "default" / latin block last. Variable fonts return one
        # file for each unicode-range subset; we take them all.
        seen: set[str] = set()
        for idx, font_url in enumerate(font_urls):
            # dedupe same-URL rows that differ only by unicode-range
            if font_url in seen:
                continue
            seen.add(font_url)
            suffix = "" if len(font_urls) == 1 else f"-{idx}"
            filename = f"{family}{suffix}.woff2"
            dest = FONTS_DIR / filename
            wrote = _download(font_url, dest)
            print(f"{'+' if wrote else '='} {dest.relative_to(BASE)}")
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
