# UI System — Souk

Souk's visual system aims to feel **premium, warm, and modern** — heritage-adjacent without being folkloric. It pairs a deep emerald (`brand-primary`) with muted gold accents, warm sand backgrounds, and generous whitespace. This document is the source of truth for tokens, components, and image strategy.

---

## Design goals

- Feel like a modern, well-funded marketplace, not a Django admin.
- Respect the Muslim/Arab cultural context without clichés (no crescents, no arabesque wallpaper, no "mosque silhouette" imagery as decoration).
- Prioritise typographic hierarchy, spacing, and restraint over ornamentation.
- Be mobile-first, RTL-aware, and accessible (WCAG AA colour contrast, visible focus rings, logical focus order).
- Cache-friendly, no build step required in local dev.

---

## Technical foundations

| Layer              | Choice                                                                    |
|--------------------|---------------------------------------------------------------------------|
| CSS framework      | **Tailwind CSS**, compiled locally via the npm Tailwind CLI.              |
| Brand tokens       | `tailwind.config.js` at the repo root.                                    |
| Source stylesheet  | `static/src/tailwind.css` (base + `@layer components`).                    |
| Compiled output    | `static/css/tailwind.css` — minified, committed to the repo.              |
| Typography         | **Plus Jakarta Sans** (Latin) + **Amiri** (Arabic accent), from Google Fonts. |
| Icons              | **Lucide** SVGs inlined per use (no icon font, no CDN runtime).           |
| Interactions       | **Alpine.js 3.14.1** served locally from `static/js/alpine.min.js`.       |
| Carousels          | **Swiper 11** — served locally from `static/vendor/swiper/` via `npm run vendor`. Used on the listing detail gallery when ≥2 images. |
| Searchable selects | **Tom Select 2** — served locally from `static/vendor/tom-select/` via `npm run vendor`. Replaces the 50+-option event/category checkbox panels on the listing dashboard form with an auto-complete chip picker. |
| Date pickers       | **Flatpickr 4** — served locally from `static/vendor/flatpickr/` via `npm run vendor`. Used on the quote-request form's `event_date` field for a premium calendar experience that beats the bare `<input type="date">`. |
| Progressive enhancement | **HTMX** reserved for later milestones.                              |

### Why these libraries

- **Swiper** — the listing gallery is one of the highest-impact surfaces in any marketplace. Hand-rolling a touch-friendly, keyboard-accessible, RTL-aware carousel isn't worth the maintenance. Swiper is ~150 kB minified, zero runtime deps, works with server-rendered HTML.
- **Tom Select** — a searchable multi-select for 70+ categories/events is the difference between "provider fills the form" and "provider abandons the form". Tom Select is 40 kB minified, no framework deps, plays nicely with Django's standard `<select multiple>` element so we don't need custom form widgets.
- **Flatpickr** (added in M7.5) — the quote-request form has a single date input (`event_date`) that's the most important field on the page after the message. Native `<input type="date">` is functional but flat; Flatpickr's calendar overlay matches the premium feel everywhere else on the form (Tom Select chips for event/category, brand-tinted card shell). 12 KB minified, no framework deps, picks up the brand colors via a tiny inline CSS override.
- **We did not add**: Chart.js (dashboard analytics defer to richer data later), HTMX (no flow currently benefits materially from partial replacement over full-page reloads).

### Build pipeline

One-time setup:

```bash
npm install          # reads package.json, installs tailwindcss + plugins into node_modules/
```

Day-to-day:

```bash
npm run build-css    # one-shot minified build
npm run watch-css    # watch mode during development
```

The compiled output (`static/css/tailwind.css`) is **committed to the repo** so a fresh clone can run `python manage.py runserver` and see a fully-styled site without installing Node. CSS is rebuilt only when tokens or `@layer` blocks change. Day-to-day template work does not require a rebuild — Tailwind's JIT content scanning picks up every utility used in `templates/**/*.html`, `apps/**/templates/**/*.html`, and `apps/**/*.py`.

If you add a utility class that wasn't used before, run `npm run build-css` (or have `watch-css` running). A forgotten rebuild shows up visually as a missing style — safe to notice and fix.

### Alpine.js

Served locally from `static/js/alpine.min.js` (version 3.14.1, MIT licence). Upgrading is a two-step swap:

```bash
curl -sSL -o static/js/alpine.min.js https://cdn.jsdelivr.net/npm/alpinejs@<version>/dist/cdn.min.js
```

Then update the version mention in this file. There is no build step for Alpine.

---

## Brand tokens

### Colour

| Token              | Hex      | Usage                                                    |
|--------------------|----------|----------------------------------------------------------|
| `primary-50`       | #F3F8F5  | Faint wash backgrounds.                                  |
| `primary-100`      | #E1EEE6  | Soft badges, hover wash.                                 |
| `primary-200`      | #C3DDCE  | Borders on tinted panels.                                |
| `primary-500`      | #45855F  | Accents on dark backgrounds.                             |
| `primary-600`      | #336749  | Default hover for primary buttons.                       |
| `primary-700`      | #26513A  | **Primary brand tone** — buttons, key headings.          |
| `primary-800`      | #1C3E2D  | Dark surfaces, footer.                                   |
| `primary-900`      | #132D21  | Hero backdrops, deepest accents.                         |
| `accent-400`       | #D6AD63  | Accent highlights, stars, subtle CTAs.                   |
| `accent-500`       | #BE9140  | Accent hover / emphasis.                                 |
| `sand-50`          | #FDFAF3  | Page background (default).                               |
| `sand-100`         | #F7F0DF  | Card background on warm sections.                        |
| `ink-900`          | #1C1711  | Body text default.                                       |
| `ink-700`          | #3B332B  | Strong body text.                                        |
| `ink-500`          | #6D6457  | Secondary text, captions.                                |
| `ink-400`          | #8F8678  | Muted labels.                                            |
| `ink-200`          | #D8D1C3  | Dividers, outlines.                                      |
| `ink-100`          | #ECE6D9  | Subtle surfaces.                                         |

Contrast is validated for WCAG AA on all ink-on-sand, ink-on-primary, and primary-on-sand pairings.

### Typography scale

- Display (`font-display`): Plus Jakarta Sans 600/700, tight tracking (`-0.02em`).
- Body (`font-sans` default): Plus Jakarta Sans 400/500, regular tracking.
- Arabic calligraphic accent (`font-arabic`): Amiri 400/700 — used sparingly for decorative "بسم" / "Souk" logo accent only. **Body Arabic still uses `font-sans`** since Plus Jakarta Sans falls back cleanly via system Arabic fonts.

| Class       | Size / line-height | Use                                           |
|-------------|---------------------|-----------------------------------------------|
| `text-display-xl` | 3.5rem / 1.05 | Marketing hero only.                          |
| `text-display-lg` | 2.5rem / 1.1  | Page titles.                                  |
| `text-display-md` | 1.875rem / 1.2| Section headers.                              |
| `text-display-sm` | 1.375rem / 1.3| Card titles, sub-section titles.              |
| Tailwind default `text-base` / `text-sm` / `text-xs` for body and captions. |

### Spacing rhythm

Follow Tailwind's default 4 px base. Page containers use `max-w-7xl` with horizontal padding `px-6 lg:px-10`. Section verticals use `py-16 lg:py-24` for major sections, `py-10 lg:py-14` for secondary. Tiles have `p-6` to `p-8` depending on density.

### Radius

- `rounded-xl` (0.75 rem) — default for inputs, buttons.
- `rounded-2xl` (1 rem) — cards, tiles.
- `rounded-3xl` (1.5 rem) — hero surface, image frames.
- `rounded-full` — pills, badges, avatars.

### Shadows

- `shadow-soft` — subtle elevation for cards (`0 1px 2px rgba(0,0,0,.04), 0 8px 24px -12px rgba(28,23,17,.08)`).
- `shadow-raised` — hover/active elevation (`0 2px 4px rgba(0,0,0,.04), 0 24px 48px -24px rgba(28,23,17,.18)`).

### Motion

Default `transition duration-200 ease-out` for hovers. Card rise on hover: `hover:-translate-y-0.5`. Avoid bouncy easing; avoid anything >400 ms.

---

## Components (template partials)

Lightweight, Django-template-friendly, living in `templates/partials/`. Include them via `{% include "partials/_name.html" with foo=… %}`.

| Partial                        | Purpose                                             |
|--------------------------------|-----------------------------------------------------|
| `_header.html`                 | Site nav (responsive, Alpine-driven mobile drawer). |
| `_footer.html`                 | Footer with nav + "About Souk" block.               |
| `_messages.html`               | Flash messages (success/info/warning/error).        |
| `_breadcrumb.html`             | Accessible breadcrumb nav.                          |
| `_section_header.html`         | Eyebrow + title + optional description pattern.     |
| `_empty_state.html`            | Graceful placeholder for no-content states.         |
| `_event_tile.html`             | Event card used on /events/ and home page.          |
| `_category_tile.html`          | Category card used on /categories/ and home page.   |
| `_provider_summary.html`       | Compact provider card (dashboard + public page).    |
| `_state_badge.html`            | Verification-state pill for ProviderProfile.        |

### Utility classes (baseline)

Declared in `static/css/app.css`:

- `.btn`, `.btn-primary`, `.btn-secondary`, `.btn-ghost` — button system.
- `.input` — text/email/tel form fields.
- `.textarea` — multi-line form fields.
- `.card`, `.card-plain`, `.card-tinted` — card surfaces.
- `.chip` — small inline pill for tags/filters.
- `.prose-sand` — styled long-form content wrapper (for bios/descriptions).

All of these are thin wrappers that reach for Tailwind's utility layer via `@apply`. Templates can freely use raw Tailwind utilities too — the component classes exist for the most repeated patterns.

---

## Image / asset strategy

### Where assets live

```
static/
  css/
    tailwind.css                # compiled Tailwind output (committed)
  src/
    tailwind.css                # Tailwind source (edit here)
  js/
    alpine.min.js               # Alpine 3.14.1 (local)
  img/
    CREDITS.md                  # attribution + licence notes (MUST be kept current)
    placeholders/               # generic gradient SVGs for fallback surfaces
    curated/
      hero/celebration.svg      # home hero backdrop
      weddings/nikah.svg        # wedding / Nikah / Walima
      ramadan/iftar.svg         # Ramadan / iftar / lantern mood
      food/sweets.svg           # food & catering / desserts
      henna/artistry.svg        # henna & modest fashion
      family/gathering.svg      # family celebrations / hosting
```

### What ships in M3.6

The `curated/` tree above ships with **hand-authored premium SVG compositions** — not generic gradients. Each one targets a specific topic (wedding, Ramadan, etc.) with an intentional composition aligned to Souk's emerald-and-gold palette. They are project-owned, zero third-party rights, and sized at the aspect ratios actually used in the templates.

These SVGs are a **production-capable first layer** — the homepage hero, moments mosaic, and provider CTA look polished out of the box — but they are also **deliberately swappable** for real Unsplash photography on a file-by-file basis, without touching templates.

### Sourcing real photography

- **Preferred source: Unsplash** (<https://unsplash.com/license>). Licence allows free commercial + non-commercial use; attribution appreciated but not required.
- Secondary sources acceptable: **Pexels** (similar licence), **Pixabay** (CC0-like), and **photographer-supplied imagery** once real providers are onboarded.
- **Not acceptable**: Google Image Search results, stock sites with unclear licensing, AI-generated images (for our hero imagery we want real human photography), images with recognisable people who haven't consented to commercial use.

### Workflow for replacing a curated SVG with real photography

1. Download the full-resolution file from Unsplash.
2. Compress to ≤250 KB for hero widths (1920×), ≤100 KB for tile widths (800×) using `squoosh.app` or similar.
3. Export as JPEG at the same aspect ratio as the SVG it replaces (hero: 16:9, tiles: 4:3).
4. Place the file in `static/img/curated/{topic}/<name>.jpg`.
5. Update the template or the `moments_mosaic()` list in `apps/common/views.py` to reference the new filename. Because SVG/JPG filename extensions differ, the `{% static %}` reference has to change by one character.
6. Append a row to `static/img/CREDITS.md` with the filename, source URL, photographer, and licence.
7. Remove the old SVG if it's no longer referenced anywhere.

### Placeholder surfaces

User-facing fallbacks are now curated Pexels photos, not SVGs: `img/curated/hero/moroccan-tea.jpg` is the neutral resolver fallback for unknown slugs, and `img/curated/hero/celebration.jpg` is the provider-page hero fallback when no storefront cover is uploaded. The legacy `placeholders/hero-emerald.svg` and `placeholders/tile-sand.svg` gradients are retired from user-facing flows; the remaining SVGs in `placeholders/` (`tile-emerald.svg`, `pattern-dots.svg`) are decorative-only.

---

## RTL

The base layout uses logical CSS properties via Tailwind's logical-start/end classes (`ps-*`, `pe-*`, `ms-*`, `me-*`) wherever a side is directional. `<html dir="rtl">` is set when `LANGUAGE_CODE == 'ar'`, and the Arabic display font swaps in for the logo. Mirror-checking is still a manual pass when adding new components.

---

## Accessibility checklist for every new page

- Heading order: exactly one `<h1>`, then `<h2>` under it, etc. No skipping.
- All interactive elements keyboard-reachable; `:focus-visible` ring from Tailwind's `focus:ring-*` utilities.
- Link colour distinct from body text; never rely on colour alone.
- Images have meaningful `alt` text (or `alt=""` if decorative).
- Form fields have real `<label>` elements.
- Tap targets ≥ 44 × 44 px on mobile.
