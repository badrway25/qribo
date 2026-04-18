# Image credits and licensing

This file records the provenance and licence of every curated image shipped in `static/img/`. Keep it current — it's both a licensing audit trail and a contributor onboarding aid.

## Placeholders — generic

| File                                     | Source          | Licence                                              |
|------------------------------------------|-----------------|------------------------------------------------------|
| `placeholders/hero-emerald.svg`          | Hand-authored   | Project-owned, no third-party content.               |
| `placeholders/tile-sand.svg`             | Hand-authored   | Project-owned, no third-party content.               |
| `placeholders/tile-emerald.svg`          | Hand-authored   | Project-owned, no third-party content.               |
| `placeholders/pattern-dots.svg`          | Hand-authored   | Project-owned, no third-party content.               |

Neutral gradient SVGs authored for Souk. No third-party rights.

## Curated — topic illustrations (M3.6 first set)

| File                                       | Source          | Topic                                          | Licence                                      |
|--------------------------------------------|-----------------|------------------------------------------------|----------------------------------------------|
| `curated/hero/celebration.svg`             | Hand-authored   | Home hero backdrop (warm emerald, gold glow)   | Project-owned, no third-party content.       |
| `curated/weddings/nikah.svg`               | Hand-authored   | Wedding / Nikah / Walima mood                  | Project-owned, no third-party content.       |
| `curated/ramadan/iftar.svg`                | Hand-authored   | Ramadan / Iftar / lantern evening palette      | Project-owned, no third-party content.       |
| `curated/food/sweets.svg`                  | Hand-authored   | Food & catering / sweets (baklava lattice)     | Project-owned, no third-party content.       |
| `curated/henna/artistry.svg`               | Hand-authored   | Henna artistry / modest fashion                | Project-owned, no third-party content.       |
| `curated/family/gathering.svg`             | Hand-authored   | Family gatherings / hosting (golden hour)      | Project-owned, no third-party content.       |
| `curated/eid/morning.svg`                  | Hand-authored   | Eid al-Fitr / Eid al-Adha morning palette      | Project-owned, no third-party content.       |
| `curated/gifts/boxes.svg`                  | Hand-authored   | Gifts & packaging / favors                     | Project-owned, no third-party content.       |
| `curated/calligraphy/script.svg`           | Hand-authored   | Calligraphy / invitations / Quran milestones   | Project-owned, no third-party content.       |
| `curated/hajj/journey.svg`                 | Hand-authored   | Hajj / Umrah preparation                       | Project-owned, no third-party content.       |
| `curated/beauty/adornment.svg`             | Hand-authored   | Beauty & adornment — bridal, makeup, hair      | Project-owned, no third-party content.       |
| `curated/clothing/fabric.svg`              | Hand-authored   | Clothing & attire — abayas, modest fashion     | Project-owned, no third-party content.       |
| `curated/decor/lanterns.svg`               | Hand-authored   | Home & decor — suspended lanterns motif        | Project-owned, no third-party content.       |
| `curated/entertainment/stage.svg`          | Hand-authored   | Events & entertainment — spotlight/stage       | Project-owned, no third-party content.       |
| `curated/education/quran.svg`              | Hand-authored   | Education & faith / Quran milestones            | Project-owned, no third-party content.       |
| `curated/travel/path.svg`                  | Hand-authored   | Travel & logistics — sand dunes at sunset      | Project-owned, no third-party content.       |

These illustrations are composed specifically for Souk's emerald/gold palette and aspect ratios. They are intentionally **swappable** — see `docs/ui_system.md` §"Workflow for replacing a curated SVG with real photography".

## Curated — real photography (M7.25)

Eight real photographs added during M7.25 to replace the most abstract SVGs on
the highest-impact discovery surfaces (home hero, wedding, ramadan, food,
clothing, family). The rest of the curated library remains hand-authored SVG
to keep the palette coherent and the download budget tight.

All photos sourced from Unsplash under the [Unsplash Licence](https://unsplash.com/license),
which permits free commercial use with no attribution required. Attribution is
provided here anyway as a matter of craft. File IDs below are the stable
Unsplash CDN IDs (`https://images.unsplash.com/photo-{ID}`) — the public photo
page may be reached at `https://unsplash.com/photos/{ID}`.

| File path                             | Unsplash photo ID                     | Topic family                       | Licence           | Added on    |
|---------------------------------------|---------------------------------------|------------------------------------|-------------------|-------------|
| `curated/hero/celebration.jpg`        | `1519225421980-715cb0215aed`          | Home hero — wedding table + florals| Unsplash Licence  | 2026-04-14  |
| `curated/weddings/bouquet.jpg`        | `1519741497674-611481863552`          | Wedding / Nikah / Walima — bouquet | Unsplash Licence  | 2026-04-14  |
| `curated/ramadan/sunset.jpg`          | `1586348943529-beaae6c28db9`          | Ramadan / Iftar — warm sunset      | Unsplash Licence  | 2026-04-14  |
| `curated/food/mezze.jpg`              | `1555939594-58d7cb561ad1`             | Food / catering — grilled mezze    | Unsplash Licence  | 2026-04-14  |
| `curated/food/samosa.jpg`             | `1601050690597-df0568f70950`          | Food / sweets — samosas            | Unsplash Licence  | 2026-04-14  |
| `curated/food/curry.jpg`              | `1585937421612-70a008356fbe`          | Food / catering — curry + rice     | Unsplash Licence  | 2026-04-14  |
| `curated/clothing/rack.jpg`           | `1578932750294-f5075e85f44a`          | Clothing / attire — rack in muted tones | Unsplash Licence  | 2026-04-14  |
| `curated/family/gathering.jpg`        | `1531983412531-1f49a365ffed`          | Family / aqiqah — mother + child   | Unsplash Licence  | 2026-04-14  |

The existing SVG for each of these families is retained on disk as a coherent
fallback; `topic_image` prefers the `.jpg` when it exists.

## Curated — real photography (M8.7 additions)

Two photos added during M8.7 to give education / Islamic-books / Quran-tutoring
families a real-photo backdrop instead of the calligraphy SVG. All photos
sourced from Unsplash under the [Unsplash Licence](https://unsplash.com/license).

| File path                              | Unsplash photo ID                | Topic family                              | Licence           | Added on    |
|----------------------------------------|----------------------------------|-------------------------------------------|-------------------|-------------|
| `curated/education/library.jpg`        | `1481627834876-b7833e8f5570`     | Education — bookshelves with warm lights  | Unsplash Licence  | 2026-04-14  |
| `curated/education/study.jpg`          | `1519682577862-22b62b24e493`     | Quiet study — open book with tea + flowers| Unsplash Licence  | 2026-04-14  |

The existing `curated/education/quran.svg` is retained on disk as a coherent
fallback; `topic_image` prefers the new `.jpg` for islamic-books / kids-books /
quran-tutors / qaida slugs and the existing `quran.svg` continues to serve
the more abstract education families.

## Curated — real photography (M9.1 additions)

Two photos added during M9.1 to break repeated-cover fatigue on demo listings.
Sourced from Unsplash under the [Unsplash Licence](https://unsplash.com/license).

| File path                              | Unsplash photo ID                | Reassigned listing                   | Licence           | Added on    |
|----------------------------------------|----------------------------------|--------------------------------------|-------------------|-------------|
| `curated/family/outdoor.jpg`           | `1542037104857-ffbb0b9155fb`     | `demo-pre-wedding-shoot`             | Unsplash Licence  | 2026-04-14  |
| `curated/food/plated.jpg`              | `1476224203421-9ac39bcb3327`     | `demo-ramadan-family-hamper`         | Unsplash Licence  | 2026-04-14  |

Before M9.1 the pre-wedding shoot shared its cover with the nikah-day
photography listing (both used `curated/weddings/bouquet.jpg`), and the
Ramadan family hamper shared its cover with the iftar gift boxes (both
used `curated/ramadan/sunset.jpg`). Each reassigned listing now has a
distinct cover; the formerly-shared photos stay bound to the other listing
in each pair.

## Curated — real photography (M9.15 additions)

One photo added during M9.15 to give prayer-essentials / umrah / hajj /
imam-officiant surfaces a real architectural hero instead of sand-dunes or
calligraphy SVG fallbacks.

| File path                                   | Unsplash photo ID                | Topic family                              | Licence           | Added on    |
|---------------------------------------------|----------------------------------|-------------------------------------------|-------------------|-------------|
| `curated/architecture/mosque.jpg`           | `1524492412937-b28074a5d7da`     | Islamic architecture — Taj Mahal symmetry | Unsplash Licence  | 2026-04-15  |

Routes applied in `apps/common/templatetags/imagery.py`:
`prayer-essentials`, `prayer-space`, `imam-officiant`, `imam`,
`umrah-essentials`, `hajj-essentials` — all now land on this hero.

## Curated — real photography (M9.2 — Pexels overhaul)

Seven photos sourced from Pexels via `scripts/pexels_fetch.py`. All sit under
the [Pexels Licence](https://www.pexels.com/license/) (free commercial use,
attribution encouraged; attribution captured below). Fetched on 2026-04-15.

| File path                                   | Pexels photo ID  | Photographer               | Source family                                    |
|---------------------------------------------|------------------|----------------------------|--------------------------------------------------|
| `curated/beauty/henna-hands.jpg`            | 28496968         | Sabir Khan Shourov         | Intricate bridal mehndi on bride's hands         |
| `curated/beauty/bridal.jpg`                 | 14255459         | IN STORY                   | Bride's hands in lace with beaded adornment      |
| `curated/devotion/prayer-rug.jpg`           | 7957070          | Thirdman                   | Man in prayer on rug with Ramadan calligraphy    |
| `curated/devotion/tasbih.jpg`               | 36160369         | AZiZ AL-MLK                | Wooden prayer beads on warm leather              |
| `curated/devotion/imam-reciter.jpg`         | 8164720          | Alena Darmel               | Imam reading Quran on carved wooden minbar       |
| `curated/devotion/kaaba.jpg`                | 27490072         | KOFS 24                    | Kaaba with pilgrims during Hajj                  |
| `curated/food/eid-dates.jpg`                | 7428090          | khats cassim               | Bowl of dates on Islamic cloth with ornament     |

Routes applied in `apps/common/templatetags/imagery.py` — the ``henna``
and ``beauty`` families no longer rely on hand-authored SVGs; ``prayer-*``
/ ``tasbih`` / ``imam`` / ``umrah-essentials`` / ``hajj-essentials`` / the
``hajj-and-umrah`` event group / ``dates-*`` / ``ramadan-pantry`` all now
route to real Pexels photography.

Demo listing cover reassignments:
* `demo-bridal-henna-session` → `curated/beauty/henna-hands.jpg`
  (was sharing `curated/weddings/bouquet.jpg` with the nikah photographer)
* `demo-eid-dessert-table` → `curated/food/eid-dates.jpg`
  (was sharing `curated/food/samosa.jpg` with the catering listings)

## Curated — real photography (M9.3 — Arab/Maghrebi universes)

Four Pexels photos powering the new "Par univers" home section — each one
fronts one of the four cultural universes the marketplace highlights.

| File path                                   | Pexels photo ID  | Photographer               | Universe  |
|---------------------------------------------|------------------|----------------------------|-----------|
| `curated/universes/morocco.jpg`             | 30906049         | Moussa Idrissi             | Maroc     |
| `curated/universes/algeria.jpg`             | 36916123         | BOCHRA bouneb              | Algérie   |
| `curated/universes/tunisia.jpg`             | 29114977         | Raouf Djaiz                | Tunisie   |
| `curated/universes/orient.jpg`              | 30156546         | ANTOINE CHOUEIRI           | Orient    |

All sourced via `scripts/pexels_fetch.py`; Pexels licence, attribution given
above. Wired into `apps/common/views.py::_universes()` and — from M10 —
also used as the hero backdrop on each `/univers/<slug>/` hub page
(`templates/markets/universe.html`).

## Curated — real photography (M11.8 — image coherence reset)

Nine photos added during M11.8 to give categories and events that previously
shared or mismatched imagery their own literal photograph. Sourced via
`scripts/pexels_fetch.py`; Pexels licence.

| File path                                         | Pexels photo ID  | Photographer                         | Surface / why                                  |
|---------------------------------------------------|------------------|--------------------------------------|------------------------------------------------|
| `curated/gifts/eid-boxes.jpg`                     | 7249190          | RDNE Stock project                   | Gifts category (replaces SVG)                  |
| `curated/decor/moroccan-interior.jpg`             | 9143738          | Moussa Idrissi                       | Home & decor (replaces mosque misuse)          |
| `curated/decor/arab-lanterns.jpg`                 | 19934783         | EL HOUCEIN OUAKOUZ                   | Event signage + Eid decor                      |
| `curated/travel/pilgrims-ihram.jpg`               | 30637793         | Şevval Pirinççi                      | Travel & logistics + Hajj/Umrah preparation    |
| `curated/eid/arabian-tea.jpg`                     | 28161238         | Halid Elosman                        | Eid al-Fitr (replaces generic celebration)     |
| `curated/eid/qurbani-lamb.jpg`                    | 29908554         | Snappr                               | Eid al-Adha (replaces duplicate mezze)         |
| `curated/education/child-quran.jpg`               | 8164736          | Alena Darmel                         | Kids-books + Quran milestones (dedup library)  |
| `curated/entertainment/wedding-photographer.jpg`  | 33072063         | Nguyễn Tiến Thịnh                    | Photography service (replaces bouquet dup)     |
| `curated/clothing/prayer-attire.jpg`              | 36211965         | Rizky Sabriansyah                    | Prayer clothes (distinct from generic rack)    |

The imagery matrix in `apps/common/templatetags/imagery.py` was restructured
into a two-tier lookup (`EXACT_MAP` → `FAMILY_RULES` → placeholder) that
guarantees every top-level category and event hub resolves to a distinct
photograph.

## Curated — real photography (M12 — launch-correction)

One photo added during M12 to give the homepage hero a genuinely
Arab/Maghrebi-coded feel (the previous generic celebration table didn't
communicate the product's identity strongly enough).

| File path                              | Pexels photo ID  | Photographer        | Surface                            |
|----------------------------------------|------------------|---------------------|------------------------------------|
| `curated/hero/moroccan-tea.jpg`        | 30726848         | Moussa Idrissi      | Homepage hero (replaces celebration) |

Sourced via `scripts/pexels_fetch.py`; Pexels licence.

## Curated — real photography (M15 — accessories & hijabs dedup)

One photo added during M15 so `accessories-and-hijabs` no longer shares
`curated/clothing/rack.jpg` with the other five clothing sub-categories
(`abayas-and-jilbabs`, `thobes`, `modest-fashion`, `kids-eid-outfits`,
plus the `clothing-and-attire` parent tile). Warm-toned mosque interior
with three women in varied-colour hijabs (orange, white, teal) — reads
unambiguously as modest-women's styling rather than generic fashion.

| File path                                   | Pexels photo ID  | Photographer   | Surface                                       |
|---------------------------------------------|------------------|----------------|-----------------------------------------------|
| `curated/clothing/hijab-accessories.jpg`    | 8164804          | Alena Darmel   | `accessories-and-hijabs` category tile + hero |

Pexels licence. Source page: https://www.pexels.com/photo/8164804/

## Curated — real photography (M16 — hero + universe coherence)

Three photos swapped in M16 to make the top-of-homepage read embodied
(people + craft in action) instead of still-life, and to break both
Algeria and Tunisia universe tiles away from food-only imagery so the
4-up "Par univers" row no longer reads homogeneous. All sourced via
`scripts/pexels_fetch.py`; Pexels licence
(https://www.pexels.com/license/). Fetched on 2026-04-19.

| File path                              | Pexels photo ID | Photographer      | Source / surface                                           |
|----------------------------------------|-----------------|-------------------|------------------------------------------------------------|
| `curated/hero/moroccan-tea.jpg`        | 30563520        | Moussa Idrissi    | Moroccan wood-carver hands shaping an arabesque panel (Fès workshop); replaces the silver-teapot still-life that echoed the Maroc universe tile. Lives on the homepage hero and anywhere `topic_image` falls back on the hero. Source page: https://www.pexels.com/photo/intricate-wood-carving-in-fes-morocco-workshop-30563520/ |
| `curated/universes/algeria.jpg`        | 12559391        | Samer Bououd      | Algerian woman in traditional karakou attire with gold coin-veil and embroidered caftan, seated on steps against an ochre door; replaces the couscous bowl. Homepage universe 4-up + `/univers/algerien/` hero. Source page: https://www.pexels.com/photo/woman-wearing-ornate-algerian-outfit-sitting-on-stairs-12559391/ |
| `curated/universes/tunisia.jpg`        | 32494417        | Reyyan            | Sidi Bou Said blue moucharabieh balcony with pink bougainvillea; replaces the baklava tray. Homepage universe 4-up + `/univers/tunisien/` hero. Source page: https://www.pexels.com/photo/charming-blue-balconies-of-sidi-bou-said-32494417/ |

Filenames preserved on purpose: every template reference
(`static 'img/curated/hero/moroccan-tea.jpg'`,
`static 'img/curated/universes/algeria.jpg'`,
`static 'img/curated/universes/tunisia.jpg'`) continues to resolve. No
settings, view, or model churn — purely a file-content swap. The
previous hero (Moussa Idrissi ID 30726848, still-life teapot) now lives
only at `curated/universes/morocco.jpg`, which was its intended home.
The former Algeria (couscous) and Tunisia (baklava) photos are not
retained on disk — they were displaced by files with the same name, and
no other surface referenced them.

Images processed before commit: EXIF stripped via Pillow, re-saved as
sRGB progressive JPEG, longest-edge clamped to ~1200 px for tiles and
~2000 px for the hero, quality tuned so tiles ≤ 200 KB and hero ≤ 350
KB.

## Demo fixtures (M8) — reuse of the M7.25 photo set

The M8 `seed_demo` management command (`apps/providers/management/commands/seed_demo.py`)
attaches the M7.25 photos as cover images on its 10 demo listings. No new
files are shipped — the seeder copies each source JPG into the listing's
media folder (`MEDIA_ROOT/listings/<slug>/<slug>-cover.jpg`) so the layout
matches real provider uploads. See the command docstring for the slug→photo
mapping.
