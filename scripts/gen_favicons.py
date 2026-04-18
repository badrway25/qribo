"""One-shot generator for the Qribo favicon set.

Source: static/img/logoQribo.png (horizontal wordmark with a stylized "Q"
glyph on the left). Wordmarks are illegible at 16-32 px, so the small PNG/ICO
variants crop to the Q glyph; the larger Apple/Android icons show the glyph
centered on a padded square to keep strong brand recognition on home screens.
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "static" / "img" / "logoQribo.png"
OUT = ROOT / "static" / "img" / "favicon"
OUT.mkdir(parents=True, exist_ok=True)

# Q-glyph bounding box inside logoQribo.png (derived by alpha-column scan).
Q_BOX = (402, 338, 700, 623)  # (left, top, right, bottom), 298x285 — Q glyph only
# Full "Qribo" wordmark is illegible at 16-32 px; the stylized Q carries the
# brand identity on its own. The orange star nestles against the "r" in the
# full wordmark, so dropping it with the text keeps the square icon clean.
BG_WHITE = (255, 255, 255, 255)


def load_glyph_square(padding_ratio: float = 0.12, bg=None) -> Image.Image:
    """Return a square RGBA image of the Q glyph with even padding.

    bg=None -> transparent canvas; otherwise a flat RGBA color.
    """
    src = Image.open(SRC).convert("RGBA")
    glyph = src.crop(Q_BOX)
    gw, gh = glyph.size
    # Square side = long edge of glyph + padding on both sides
    long_edge = max(gw, gh)
    pad = int(round(long_edge * padding_ratio))
    side = long_edge + pad * 2
    canvas = Image.new("RGBA", (side, side), bg if bg is not None else (0, 0, 0, 0))
    offset = ((side - gw) // 2, (side - gh) // 2)
    if bg is None:
        canvas.alpha_composite(glyph, dest=offset)
    else:
        # Composite glyph over the opaque background
        canvas.alpha_composite(glyph, dest=offset)
    return canvas


def resize(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.LANCZOS)


def save_png(img: Image.Image, name: str) -> Path:
    path = OUT / name
    img.save(path, format="PNG", optimize=True)
    return path


def main() -> None:
    transparent = load_glyph_square(padding_ratio=0.12, bg=None)
    white = load_glyph_square(padding_ratio=0.12, bg=BG_WHITE)

    outputs = []

    # Small PNG favicons - transparent background for clean tab rendering.
    for size in (16, 32, 48):
        p = save_png(resize(transparent, size), f"favicon-{size}.png")
        outputs.append(p)

    # Multi-size ICO bundling 16/32/48.
    ico_src = resize(transparent, 48)
    ico_path = OUT / "favicon.ico"
    ico_src.save(ico_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    outputs.append(ico_path)

    # Apple touch icon: 180x180, must not be transparent per Apple guidance.
    apple = resize(white, 180).convert("RGB")
    apple_path = OUT / "apple-touch-icon.png"
    apple.save(apple_path, format="PNG", optimize=True)
    outputs.append(apple_path)

    # Android Chrome icons: transparent PNGs accepted; keep alpha.
    for size in (192, 512):
        p = save_png(resize(transparent, size), f"android-chrome-{size}.png")
        outputs.append(p)

    # Webmanifest
    manifest = """{
  "name": "Qribo",
  "short_name": "Qribo",
  "icons": [
    {
      "src": "/static/img/favicon/android-chrome-192.png",
      "sizes": "192x192",
      "type": "image/png"
    },
    {
      "src": "/static/img/favicon/android-chrome-512.png",
      "sizes": "512x512",
      "type": "image/png"
    }
  ],
  "theme_color": "#132D21",
  "background_color": "#ffffff",
  "display": "standalone"
}
"""
    manifest_path = OUT / "site.webmanifest"
    manifest_path.write_text(manifest, encoding="utf-8")
    outputs.append(manifest_path)

    for p in outputs:
        print(f"{p.name:30s} {p.stat().st_size} bytes")


if __name__ == "__main__":
    main()
