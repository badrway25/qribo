# MVP Scope

The MVP ships the **discovery → inquiry** loop end-to-end, in one launch region, with enough polish to be credibly used by real providers and customers.

## Guiding rule
If a feature is not required for a customer to go from "I have an event coming up" to "I contacted a provider about it", it is **not MVP**.

---

## In scope (MVP)

### Accounts & roles
- Email/password sign-up and login (Django auth + a sensible package such as `django-allauth`).
- Single User model; becoming a provider is a separate onboarding flow that creates a `ProviderProfile`.
- Password reset, email verification.
- Basic user profile (display name, avatar, preferred language, default location).

### Provider onboarding
- Multi-step form: business info → contact channels → service type (product/service/hybrid) → location mode (storefront / service area / both) → submit for review.
- Admin approval queue.
- Provider dashboard: listings CRUD, inquiries inbox, quote requests inbox, profile edit.

### Listings
- Create / edit / publish / pause / archive.
- Required: title, description, type, pricing model + base price or "quote only", at least one image, at least one event, at least one category, location mode.
- Multiple images per listing (with cover).
- Multi-event and multi-category assignment.
- Storefront address OR service area (radius-based; polygon deferred to phase 2).
- Public listing detail page with gallery, description, provider snapshot, map, reviews, CTA.

### Event-driven discovery
- Home page: event grid as primary entry point + a secondary "browse by category" strip.
- Event landing page: hero + filter panel (category, distance, price range, service/product/hybrid) + results grid.
- Search flow: event → need/category → distance (the canonical journey).
- Free-text search across listing title, description, provider name (Postgres `trigram` or `SearchVector`).
- "Near me" using browser geolocation with graceful fallback to a saved default location or city picker.

### Geo search
- PostgreSQL + PostGIS.
- Distance ranking using `Distance` on `PointField`.
- Service-area match: listing appears if user's point is within `radius_km` of the service-area center.
- Combined query: `storefront within X km` ∪ `service_area covers user point`.

### Engagement
- Favorites (save for later; visible in user dashboard).
- Inquiry form on listing detail (auth required).
- Quote Request form for service/hybrid listings (structured: event date, guest count, budget, notes).
- Email notifications: provider gets inquiry/quote email; customer gets confirmation.
- Reviews: one review per (user, listing); provider may post a single reply; moderation queue.

### Moderation & admin
- Django admin with curated list views for Events, Categories, ProviderProfile approvals, Listing approvals, Reviews, Reports.
- Report-a-listing / report-a-review flow.
- Basic audit log for moderation actions.

### Content / taxonomy (seeded)
- Curated Events (see `information_architecture.md`).
- Curated Categories (see `information_architecture.md`).
- Professional seed data: ~30 providers, ~80 listings covering the main events, so the app feels alive on day one.

### I18n
- Interface strings in `en` at minimum; structure ready for `ar` and `fr` (models and templates RTL-aware).
- Taxonomy seeded with `en` + `ar` labels.

### Non-functional
- Responsive (mobile-first).
- Tailwind CSS.
- HTMX for list filtering, favorite toggling, inquiry submission — no SPA.
- Basic SEO: slugs, meta tags, sitemap, event/category canonical pages.
- Logging + error reporting wired up (Sentry-ready).
- Env-based settings (`base.py` / `dev.py` / `prod.py`).

---

## Out of scope (phase 2 and beyond)

### Phase 2 — commerce and depth
- In-platform payments / checkout.
- Listing variants and inventory.
- Service calendars / booking slots.
- Listing promotion (paid placement).
- Polygon-based service areas (only center + radius in MVP).
- Provider team accounts (multiple users per business).
- Provider analytics dashboard.

### Phase 3 — engagement and community
- Saved searches + alerts ("tell me when Qurbani listings open in my city").
- Follows / favourite providers.
- Wishlists / event-planning boards ("My Nikah plan").
- In-app chat.
- Loyalty / referral.
- Multi-region expansion.

### Phase 4 — adjacent
- Hajj / Umrah prep hub.
- Quran-completion and condolence-support verticals (sensitive UX; needs its own design pass).
- Community calendar integration (local events, prayer times).
- Mobile apps.

---

## MVP acceptance criteria (end-to-end)

A credible MVP means **all** of the following can happen on a clean database:

1. A provider signs up, submits a ProviderProfile, gets approved by an admin.
2. That provider creates one product listing (e.g. Eid chocolates, storefront address) and one service listing (e.g. henna artist, 20 km service area), each tagged to the right events and categories.
3. A customer in a different account visits the home page, taps "Eid al-Fitr", filters by "Sweets & Desserts", sorts by distance, sees the chocolate listing ranked by proximity.
4. The customer favorites the listing, then submits an inquiry.
5. The provider receives the inquiry by email and in their dashboard inbox, and replies.
6. The customer leaves a review after the interaction; the review appears on the listing after moderation (or auto-publishes with a report-a-review path).
7. An admin can reject a bad listing; it disappears from public search but remains auditable.

Ship when all seven work on seeded data without hand-holding.

---

## Explicit non-goals in MVP (to prevent scope creep)

- No payments.
- No real-time chat.
- No mobile app.
- No recommendation engine (beyond "same event, nearby").
- No social feed.
- No ads / paid placement.
- No multi-tenant / white-label.
