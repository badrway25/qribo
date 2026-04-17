# Souk Muslim Marketplace - Claude Operating Instructions

Operational project memory. Keep this file short, durable, and reusable across tasks.

## 1. Project truths

- Django marketplace for Muslim/Maghrebi providers, events, and listings.
- Apps live under `apps/` (`accounts`, `approvals`, `catalog`, `common`, `core`, `favorites`, `geo`, `inquiries`, `listings`, `markets`, `providers`, `reviews`, `search`, `taxonomy`).
- Default language: **French**. Default currency: **EUR**.
- Local dev: **SQLite**, `manage.py`, no Docker, no container orchestration.
- No full GIS stack - plain lat/lng + city table is enough.
- Out of scope for M13: payments, checkout, booking calendar, full auth rewrite, new async infra.
- Identity: Arab / Islamic / Maghrebi - elegant, premium, trustworthy. **Never kitsch.**
- Imagery: realistic, coherent, Pexels-first. Secrets only through env. Never hardcode keys.
- Localization must be practical and trust-building; French first, Arabic where it adds trust.

## 2. M13 direction and order of execution

M13 is the **launch polish pass**. No new backend systems. No speculative features.

Priority order when given an ambiguous request:

1. **Marketplace density** - homepage, navbar, categories, events, search feed, card scanability.
2. **Provider clarity** - onboarding review, listing creation, approval status, next steps.
3. **Geo/locality trust** - city picker, location messaging, distance signals.
4. **Identity and imagery** - Arab/Maghrebi coherence, no weak fallbacks, no duplicates.
5. **i18n** - French completeness on every touched surface; Arabic where it helps trust.
6. **QA** - regressions, tests, translations, UX consistency before declaring done.

## 3. Coding constraints

- Do not introduce new backend systems (no Celery/Redis/RabbitMQ/Kafka, no Docker, no microservices, no GIS extensions).
- Do not add payment, checkout, or booking-calendar code paths.
- Do not hardcode API keys or secrets. Use env vars; read them through Django settings.
- Do not commit generated audit screenshots or local SQLite DBs.
- Prefer editing existing code over introducing new abstractions.
- Default to no comments. Comment only when the *why* is non-obvious.
- Use existing `apps/` structure; do not create new top-level apps without explicit approval.
- Templates are the UX surface - keep them server-rendered, dense, and accessible.
- Translations flow through Django `.po`/`.mo`. Do not ship `fuzzy` entries to production (msgfmt skips them silently - memory: `feedback_translations_fuzzy_flag.md`).

## 4. Validation rules (before declaring a task done)

- **Browser-first**: open the changed surface in a real browser (use the `playwright-cli` skill). Screenshots or a snapshot are stronger than "it looks right".
- **Golden path + one edge case** - test both.
- **No English leaking** on touched French surfaces. Grep touched templates and views for untranslated literals.
- **No duplicate images** on a page, no placeholder fallbacks visible in flows a real visitor hits.
- **i18n test discipline**: if the task touched translated UI (templates, views, forms, error messages) or runs i18n-sensitive tests, run `python manage.py compilemessages -l fr -l it -l ar -l en` **before** pytest. `.mo` files are gitignored and must never be committed — recompile locally each time the `.po` files change. Skip compilemessages only when the task is strictly non-UI and no translated surface is exercised by the tests.
- **Tests pass** for the app you touched. If you skip tests, say so explicitly in the report.
- **Diff reviewed** by `souk-qa-reviewer` (agent) before claiming done.

## 5. Anti-drift rules

- Prefer **specialist agents** over solving everything in one thread. The coordinator is not a solo worker.
- If the request spans UI + i18n + imagery, delegate each slice to the matching `souk-*` agent and merge their findings.
- Do not expand scope. A bug fix does not become a refactor. A polish pass does not become a redesign.
- Do not add "just in case" validation, fallbacks, or feature flags. Trust internal contracts.
- Do not invent new settings keys, new Django apps, or new service layers.
- If blocked, stop and ask - do not route around by disabling hooks, skipping `--no-verify`, or resetting history.
- Destructive git/filesystem ops require explicit user confirmation **every time**. Prior approval does not carry forward.
- One validated task per worktree. Do not chain unrelated work into the same branch.

## 6. Agents - prefer delegation

Main orchestrator: `souk-coordinator`. It routes work and merges results. It does not do specialist work itself.

| Agent | Use when... |
|---|---|
| `souk-coordinator` | Request spans multiple concerns or you need to plan + dispatch. |
| `souk-browser-auditor` | You need to confirm something in the browser (homepage, flows, regressions). |
| `souk-marketplace-ui` | Homepage, navbar, category/event pages, search feed, card density. |
| `souk-i18n-guardian` | French completeness, untranslated strings, `.po` hygiene. |
| `souk-image-curator` | Imagery relevance, duplicates, Maghrebi coherence, Pexels sourcing. |
| `souk-geo-locality` | City picker, location trust, distance messaging. |
| `souk-provider-flow` | Onboarding review, listing creation UX, approval clarity. |
| `souk-qa-reviewer` | Diff review, regressions, translations, tests, UX consistency. |

Ask the coordinator first for any task larger than a single surface.

## 7. Tooling

- Browser work: use the `playwright-cli` skill (`.claude/skills/playwright-cli/SKILL.md`). Prefer snapshots over screenshots for fast iteration.
- Python/Django: `python manage.py ...` from repo root. SQLite only locally.
- Do not install packages without justification; local `requirements/` is authoritative.
- Running tests on Windows: the venv lives one level above the repo. Prefer `C:\tmp\islamMarcket\.venv\Scripts\python.exe -m pytest ...` or `python -m pytest ...` over bare `pytest` so the correct interpreter and site-packages are used.
- Before any i18n-sensitive pytest run: `python manage.py compilemessages -l fr -l it -l ar -l en`. `.mo` files stay gitignored.

## 8. Never

- Never commit secrets, `.env`, or anything matching `sk_live_`, `pk_live_`, `AKIA...`, private key blocks.
- Never run `docker`, `docker-compose`, Stripe/PayPal integration code, or add checkout routes.
- Never run `rm -rf /`, `git reset --hard`, `git clean -fd`, `git push --force`, or `--no-verify` without explicit user instruction in-session.
- Never claim a task done without a browser check on the touched surface.
