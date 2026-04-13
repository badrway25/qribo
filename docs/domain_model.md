# Domain Model

This document defines the core entities, their relationships, and the modelling philosophy. It is deliberately framework-agnostic at the semantic level; Django app boundaries and ORM specifics live in `implementation_plan.md`.

## Design principles

1. **Listings are the atom.** Everything the customer searches, favorites, reviews, or inquires about is a `Listing`. Products, services, and hybrids are variants of the same entity, not separate tables.
2. **Events and Categories are taxonomies, not inheritance.** A `Listing` belongs to *many* events and *many* categories. Taxonomies evolve; inheritance doesn't.
3. **One account, many hats.** A `User` can be a customer, a provider, or both. Role is expressed by the presence of a `ProviderProfile`, not by a separate user type.
4. **Geo is first-class.** Every listing answers the question "can this reach me?" either through a physical address or a declared service area polygon/radius.
5. **Moderation is a state, not a soft-delete hack.** Listings and provider profiles move through an explicit lifecycle.

## Actors and roles

| Role          | How it's expressed                                               |
|---------------|------------------------------------------------------------------|
| Customer      | Any authenticated `User` (default). No extra record required.    |
| Provider      | `User` with an approved `ProviderProfile`.                       |
| Both          | Same `User` owns a `ProviderProfile` and still browses/favorites.|
| Admin / mod   | Django staff + permission groups.                                |

## Core entities

### User & profiles
- **User** — extends `AbstractUser`. Identity only (email as primary identifier, phone optional).
- **UserProfile** — 1:1 with User. Display name, avatar, preferred language, default location (for "near me" queries), notification prefs.
- **ProviderProfile** — 1:1 with User (optional). Business name, bio, logo, cover image, slug, verification state, contact channels (phone, WhatsApp, email), business hours, years active.
- **ProviderVerification** — audit trail of verification events (who, when, which documents, outcome). Keeps the profile record clean.

### Taxonomies
- **Event** — curated, admin-managed. Name (i18n), slug, icon, short description, parent (for hierarchy — e.g. "Wedding" > "Nikah" / "Walima" / "Henna night"), season/date hints (e.g. Ramadan shifts yearly), display order, is_active.
- **Category** — curated, admin-managed. Name (i18n), slug, icon, parent (for hierarchy), `applies_to` enum {product, service, both}, display order, is_active.
- **Tag** (phase 2) — free-form, user-generated discovery aid. Out of MVP.

Events and Categories are **independent dimensions**. A henna-night kit belongs to events {Engagement, Henna night, Wedding} and categories {Beauty > Henna, Event supplies}. Don't conflate the two.

### Listings
- **Listing** — the atom.
  - Core: title, slug, description (rich text), `listing_type` enum {product, service, hybrid}, `pricing_model` enum {fixed, starting_from, per_hour, per_person, quote_only}, base_price, currency, is_negotiable, availability window (optional `available_from`, `available_until` for seasonal items), status enum {draft, pending_review, published, paused, rejected, archived}, featured flag, view/inquiry counters.
  - Owner: FK → `ProviderProfile`.
  - Taxonomy: M2M → `Event` (through `ListingEvent` for ordering/notes), M2M → `Category`.
  - Location: see "Geo model" below.
- **ListingImage** — FK listing, image, alt_text, display_order, is_cover.
- **ListingVariant** (phase 2) — e.g. "Aqiqah package small/medium/large" or "henna hand vs full arm". MVP can use a single base listing + free-text description.
- **ListingAvailability** (phase 2) — calendar-level availability for services.

### Geo model
Two location modes on a listing, not mutually exclusive for hybrids:

- **StorefrontAddress** (for products / hybrids / services with a physical venue): street, city, region, country, postal_code, `point` (PostGIS `PointField`), show_public_address flag. If false, the listing shows only the city/area publicly but the `point` is still used for distance ranking.
- **ServiceArea** (for mobile services / delivery): `center` (PointField) + `radius_km`, OR a `polygon` (MultiPolygonField) for precise catchments. A listing may have multiple service areas (e.g. a calligrapher covers two cities).

Searches combine both: "show me listings whose storefront is within X km **or** whose service area contains my point."

### Engagement entities
- **Favorite** — (user, listing, created_at), unique together.
- **Review** — FK listing, FK author (User), rating (1–5), title, body, status {pending, published, hidden}, created_at. One review per (user, listing). Provider can post a single reply per review.
- **Inquiry** — lightweight contact message. FK listing, FK sender (nullable for guests? MVP: auth required), subject, message, contact_pref, status {new, read, replied, closed}.
- **QuoteRequest** — structured inquiry for service listings. FK listing, FK sender, event_date (optional), event_type FK → Event, guest_count / scale, budget_range, free-form requirements, status {new, quoted, accepted, declined, expired}.

### Moderation / trust
- **ReportFlag** — FK target (generic FK to listing/review/provider), reporter, reason enum, notes, status {open, resolved, dismissed}.
- **AuditLog** — who did what, when, on which object. Admin actions only at MVP.

## Relationships (summary)

```
User 1──1 UserProfile
User 1──0..1 ProviderProfile ──* Listing ──* ListingImage
                                  │
                                  ├── *──* Event         (through ListingEvent)
                                  ├── *──* Category
                                  ├── 0..1 StorefrontAddress
                                  └── *    ServiceArea

User *──* Listing (Favorite)
User *──* Listing (Review)
User *──* Listing (Inquiry / QuoteRequest)
```

## Listing philosophy — product vs service vs hybrid

| Aspect             | Product                         | Service                              | Hybrid                               |
|--------------------|----------------------------------|--------------------------------------|--------------------------------------|
| Example            | Eid chocolate box                | Nikah officiant                      | Aqiqah package (lamb + catering)     |
| Default pricing    | `fixed`                         | `quote_only` / `starting_from`       | `starting_from` / `per_person`       |
| Fulfilment         | Ships / pickup                   | Performed on a date                  | Mix                                   |
| Location semantic  | Storefront / pickup point        | Service area (travel radius)         | Both                                  |
| Primary CTA        | "Inquire" (MVP) / "Buy" (phase 2)| "Request a quote"                    | "Request a quote"                    |
| Review prompt      | Product quality                  | Professionalism, timeliness          | Both                                  |

A single `Listing` model carries a `listing_type` discriminator. Forms and templates adapt fields shown, but the schema is unified — this keeps search, favorites, and reviews trivially polymorphic.

## Lifecycle states

**Listing**: `draft → pending_review → published ⇄ paused; published → archived; pending_review → rejected`

**ProviderProfile**: `draft → pending_verification → verified ⇄ suspended; verified → deactivated`

Transitions are logged (AuditLog) and only admins or the owner (for owner-initiated transitions) can trigger them.

## I18n and locale
- All user-visible taxonomy fields (`Event.name`, `Category.name`, descriptions) must support at minimum `en`, `ar`, `fr`. Use `django-modeltranslation` or a dedicated translation table — decide in implementation plan.
- Currency is stored per listing; display conversion is a presentation concern.
- Arabic requires RTL-aware templates (handled in IA doc).

## Open questions captured as assumptions
- **Guest inquiries**: MVP requires auth to inquire. Revisit if conversion suffers.
- **One provider per user**: MVP enforces 1:1. Multi-business owners are rare and can be modelled later.
- **Payments**: explicitly out of MVP — all transactions happen off-platform via the inquiry/quote channel.
- **Variants**: deferred to phase 2; MVP uses free-text or multiple listings.
