# Information Architecture

This document defines taxonomy, navigation, URL structure, and search flow. It is the source of truth for sitemaps, seed data, and the nav bar.

## Navigation model — event-first

The primary axis is **event**. Category is a secondary filter *within* an event. Distance and price are tertiary filters. This is the inverse of Amazon/Etsy and is the product's core differentiation.

```
Event  →  Category within event  →  Distance / price / type filters  →  Listing
```

Secondary navigation paths (all supported, none primary):
- **By category** — for users who know what they want but not the event.
- **By provider** — from a review, favorite, or direct link.
- **By search** — free-text across listings, providers, events, categories.
- **Near me** — event-agnostic geo browse.

## Event taxonomy (MVP seed)

Events are **two-level**: group → specific event. Users primarily browse groups on the home page; the group page surfaces specific events + a merged listing feed.

| Group                  | Specific events (seeded)                                                  | Season / timing        |
|------------------------|---------------------------------------------------------------------------|------------------------|
| **Birth & Family**     | Newborn welcome, Aqiqah, Tahneek gifts                                    | Year-round             |
| **Engagement**         | Khitbah, Henna night (for engagement)                                     | Year-round             |
| **Wedding**            | Nikah, Walima, Henna night (for wedding), Pre-wedding gifts               | Year-round             |
| **Ramadan**            | Suhoor, Iftar, Ramadan decor, Ramadan gifting, Taraweeh essentials        | Ramadan (hijri)        |
| **Eid al-Fitr**        | Eid gifts, Eid outfits, Eid sweets, Eid decor                             | Shawwal 1              |
| **Eid al-Adha / Qurbani** | Qurbani / Udhiya, Eid gifts, Eid outfits, Family gathering catering    | Dhul Hijjah 10         |
| **Community & Guests** | Majlis / hosting, Dinner gatherings, Welcoming guests                      | Year-round             |

Deferred to phase 2 (listed here so seed data can anticipate them):
- Hajj / Umrah prep
- Quran completion (Khatm / Ijazah)
- Condolence support (`ta'ziya`) — needs careful UX review
- Graduation & academic milestones
- New home / housewarming

**Modelling note**: groups are parent `Event` rows; specific events are children. A listing can attach to either a group or a specific event — both are valid and searchable.

## Category taxonomy (MVP seed)

Categories are **two-level** and tagged `applies_to` = {product, service, both}.

| Top-level                | Sub-categories (seeded)                                                    | Applies to |
|--------------------------|----------------------------------------------------------------------------|------------|
| **Food & Catering**      | Sweets & desserts, Full catering, Butchery / Qurbani meat, Iftar boxes, Dates & Ramadan pantry | both |
| **Beauty & Adornment**   | Henna artists, Bridal makeup, Hair styling, Skincare & perfumes            | both |
| **Clothing & Attire**    | Modest fashion, Abayas & jilbabs, Thobes, Kids' Eid outfits, Bridal wear   | product    |
| **Gifts & Keepsakes**    | Islamic calligraphy, Personalised gifts, Gift boxes, Prayer essentials     | product    |
| **Home & Decor**         | Ramadan decor, Eid decor, Wedding decor, Majlis setup                      | both       |
| **Events & Entertainment** | Officiants & reciters, Photography & videography, Event planning, DJs/Nasheed performers, Kids' entertainment | service |
| **Education & Faith**    | Quran tutors, Arabic tutors, Islamic coaching, Nikah counselling           | service    |
| **Travel & Logistics**   | Event transport, Accommodation for guests (phase 2: Hajj/Umrah)            | service    |

Rules:
- A listing **must** have at least one category.
- `applies_to` is an admin-only hint to keep provider onboarding coherent; the system does not block a hybrid listing from using a product-only category if the admin allows overrides.

## Page map

### Public pages
- `/` — Home: event group grid, featured listings, "near me" prompt, seasonal spotlight (auto-surfaces current Ramadan/Eid if within window), category strip.
- `/events/` — All events (group + specific), browsable.
- `/events/<event-slug>/` — Event landing: hero, description, filter sidebar, listings grid, map view toggle.
- `/categories/` — All categories.
- `/categories/<category-slug>/` — Category landing: similar to event landing but category-first.
- `/listings/<listing-slug>/` — Listing detail: gallery, description, provider snapshot, map (storefront or service-area ring), reviews, CTA (Inquire / Request quote), related listings.
- `/providers/<provider-slug>/` — Provider profile: hero, bio, location mode, listings grid, reviews aggregate.
- `/search/?q=...` — Free-text search results.
- `/near-me/` — Event-agnostic geo browse.
- `/about/`, `/how-it-works/`, `/trust-and-safety/`, `/terms/`, `/privacy/`.

### Auth pages
- `/accounts/signup/`, `/login/`, `/logout/`, `/password-reset/`, `/email-verify/`.

### Customer dashboard (`/me/`)
- `/me/` — overview.
- `/me/favorites/`, `/me/inquiries/`, `/me/quotes/`, `/me/reviews/`, `/me/profile/`.

### Provider dashboard (`/dashboard/`)
- `/dashboard/` — overview (inquiries count, listing stats, verification state).
- `/dashboard/listings/`, `/dashboard/listings/new/`, `/dashboard/listings/<slug>/edit/`.
- `/dashboard/inquiries/`, `/dashboard/quotes/`, `/dashboard/reviews/`.
- `/dashboard/profile/` — business profile edit.
- `/dashboard/onboarding/` — first-time setup wizard.

### Admin
- `/admin/` — Django admin, with curated model admins and moderation queues.

## URL conventions
- kebab-case slugs, ASCII-folded from Arabic/French where needed (e.g. `henna-night`, `aqiqah`, `qurbani`).
- Plural resource collections (`/events/`, `/listings/`) — Django default.
- No trailing IDs in public URLs — slugs everywhere, enforced at model level.
- Language prefix `/ar/`, `/fr/` handled by Django i18n patterns.

## Search & filter flow

### Home → results
1. User lands on `/`, sees event group grid.
2. Taps "Wedding". Routes to `/events/wedding/`.
3. Event landing shows all child events (Nikah, Walima, Henna night) as chips and a merged listings grid.
4. User taps "Nikah" chip → `/events/nikah/`.
5. User opens the filter panel: category (multi-select), distance (slider, needs location), price range, listing type (product/service/hybrid), verified-only toggle.
6. Results update via HTMX without a full page reload.
7. Sort options: Relevance (default), Distance, Newest, Rating, Price.

### Near-me flow
1. On first filter-by-distance interaction, browser prompts for geolocation.
2. Fallback: user picks a city or postcode from a searchable dropdown; stored on `UserProfile.default_location` once signed in.
3. Distance is computed as `Distance('point', user_point)` for storefronts, and `ST_Contains(service_area, user_point)` or `ST_DWithin(service_area_center, user_point, radius_km)` for service areas.

### Free-text search
- Postgres `SearchVector` on listing title + description + provider name + event/category names.
- Trigram similarity as fallback for typo tolerance (especially important for Arabic transliterations: "aqiqa", "aqeeqah", "aqiqah").

## Cultural & accessibility considerations
- **RTL** — templates use logical CSS properties (`padding-inline-start` etc.); Tailwind RTL plugin enabled.
- **Hijri dates** — where a date is tied to an Islamic event (Ramadan, Eid), display both Gregorian and Hijri.
- **Imagery** — seed images must be respectful, diverse, non-stereotyping. Avoid exoticising decor; show real providers where possible.
- **Arabic script search** — use `unaccent` + trigram; ensure inputs normalise alif variants (`ا / أ / إ / آ`).
- **No alcohol / haram imagery** — a content policy note for moderators, enforced via reports and admin review.

## SEO shape
- One canonical URL per listing, event, category, provider.
- `sitemap.xml` partitioned by entity.
- JSON-LD: `Product` / `Service` / `LocalBusiness` schemas as appropriate.
- Event landing pages are the key SEO real estate ("Nikah photographer near me", "Qurbani service London").
