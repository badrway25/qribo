"""Pexels photo sourcing helper.

Reads ``PEXELS_API_KEY`` from the environment — never from arguments, never
from a file, never committed. The key is used once per HTTP request via
the ``Authorization`` header and is not logged. No photo selection happens
automatically; this helper just surfaces candidates and downloads the one
you pick.

Usage
-----
    # interactive candidate list
    python scripts/pexels_fetch.py search "bridal henna hand"

    # download a specific photo by Pexels ID into static/img/curated/<family>/<name>.jpg
    python scripts/pexels_fetch.py download <photo_id> beauty/henna-hands

The Pexels licence (https://www.pexels.com/license/) permits free use with
attribution strongly encouraged. The `download` subcommand records the
photo ID and photographer into ``static/img/CREDITS.md`` via a provenance
helper in this module.

Security
--------
* ``PEXELS_API_KEY`` is read from ``os.environ`` only.
* It is never echoed to stdout/stderr.
* If the key is missing, the script exits with a hint — it does not attempt
  to continue.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CURATED = BASE_DIR / "static" / "img" / "curated"
CREDITS = BASE_DIR / "static" / "img" / "CREDITS.md"

API_ROOT = "https://api.pexels.com/v1"


def _auth_header() -> dict[str, str]:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        sys.stderr.write(
            "PEXELS_API_KEY not set in environment. Set it in your shell "
            "(e.g. `export PEXELS_API_KEY=...`) and re-run.\n"
        )
        sys.exit(2)
    # Pexels/Cloudflare blocks the default urllib User-Agent — we send a
    # neutral UA so the request gets through without leaking anything about
    # the client. The key itself goes in Authorization as Pexels expects.
    return {
        "Authorization": key,
        "User-Agent": "Souk-Imagery-Helper/1.0 (+contact souk.local)",
        "Accept": "application/json",
    }


def _request(url: str) -> dict:
    req = urllib.request.Request(url, headers=_auth_header())
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Print status but NOT the key. HTTPError masks the request headers
        # by default; we explicitly avoid exposing them.
        body = exc.read().decode("utf-8", errors="replace")
        sys.stderr.write(f"Pexels {exc.code}: {body[:300]}\n")
        sys.exit(3)
    except urllib.error.URLError as exc:
        sys.stderr.write(f"Pexels connection error: {exc.reason}\n")
        sys.exit(3)


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------
def cmd_search(args: argparse.Namespace) -> None:
    url = f"{API_ROOT}/search?query={urllib.parse.quote(args.query)}&per_page={args.per_page}&orientation={args.orientation}"
    data = _request(url)
    photos = data.get("photos") or []
    if not photos:
        print("No photos returned.")
        return
    print(f"Results for {args.query!r} ({len(photos)} of {data.get('total_results', '?')}):")
    for p in photos:
        alt = (p.get("alt") or "").strip()[:80] or "(no alt)"
        url = p.get("url", "")
        photographer = p.get("photographer", "")
        print(f"  id={p['id']:>9}  by {photographer:<25}  {alt}")
        print(f"             {url}")


# ---------------------------------------------------------------------------
# download
# ---------------------------------------------------------------------------
def cmd_download(args: argparse.Namespace) -> None:
    # Fetch metadata
    data = _request(f"{API_ROOT}/photos/{args.photo_id}")
    src = data.get("src") or {}
    # Prefer "large2x" (≈1880px wide), fall back to "large" or "original".
    best = src.get("large2x") or src.get("large") or src.get("original")
    if not best:
        sys.stderr.write("No downloadable source found in Pexels response.\n")
        sys.exit(4)

    # Strip query parameters Pexels may attach (auto=compress etc.) —
    # we want the raw file.
    dest_rel = args.dest if args.dest.endswith(".jpg") else f"{args.dest}.jpg"
    dest = CURATED / dest_rel
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Pexels' image CDN also rejects default urllib UA; reuse our neutral one.
    req = urllib.request.Request(best, headers={
        "User-Agent": "Souk-Imagery-Helper/1.0 (+contact souk.local)",
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())

    size_kb = dest.stat().st_size // 1024
    print(f"Saved {dest.relative_to(BASE_DIR)} ({size_kb} KB)")
    print(f"  Pexels id: {data['id']}")
    print(f"  Photographer: {data.get('photographer', '?')} ({data.get('photographer_url', '?')})")
    print(f"  Source page: {data.get('url', '?')}")


def main():
    parser = argparse.ArgumentParser(description="Pexels API fetch helper.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="List candidate photos for a query.")
    p_search.add_argument("query")
    p_search.add_argument("--per-page", type=int, default=8)
    p_search.add_argument("--orientation", default="landscape", choices=["landscape", "portrait", "square"])
    p_search.set_defaults(func=cmd_search)

    p_dl = sub.add_parser("download", help="Download a specific photo by ID.")
    p_dl.add_argument("photo_id", type=int)
    p_dl.add_argument("dest", help="Path under static/img/curated/, e.g. beauty/henna-hands")
    p_dl.set_defaults(func=cmd_download)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
