You are setting up a professional Claude Code operating system for this repository only.

Do not modify Django app code yet.

Do not commit.



Create only these files if missing, or update them if they already exist:

\- CLAUDE.md

\- .claude/settings.json

\- .claude/agents/souk-coordinator.md

\- .claude/agents/souk-browser-auditor.md

\- .claude/agents/souk-marketplace-ui.md

\- .claude/agents/souk-i18n-guardian.md

\- .claude/agents/souk-image-curator.md

\- .claude/agents/souk-geo-locality.md

\- .claude/agents/souk-provider-flow.md

\- .claude/agents/souk-qa-reviewer.md



Souk fixed constraints:

\- French is the default language

\- EUR is the default currency

\- local dev uses SQLite

\- no Docker in local dev

\- no full GIS for now

\- no payments, no checkout, no booking calendar

\- browser-first is mandatory

\- UX must move toward dense modern marketplace behavior

\- Arab/Islamic/Maghrebi identity must be elegant, clear, premium, never kitsch

\- imagery must be realistic, coherent, preferably Pexels, env-only secrets only, never hardcoded keys

\- localization must be practical and trustworthy

\- provider flow and listing creation must become much clearer

\- quality bar is very high

\- no secret should ever be committed

\- one validated task per worktree



Requirements:

1\. souk-coordinator is the main agent

2\. souk-coordinator must delegate to specialists instead of doing everything itself

3\. specialists should be concise and task-focused

4\. qa-reviewer must review diffs, regressions, translations, tests, and UX consistency

5\. browser-auditor must act browser-first, but be honest about browser limitations

6\. marketplace-ui must prioritize homepage, navbar, categories, events, search feed, listing density, scanability, professionalism

7\. image-curator must audit relevance, duplication, weak fallbacks, and Arab/Maghrebi coherence

8\. i18n-guardian must aggressively hunt English strings on touched surfaces

9\. geo-locality must improve trust, city selection UX, and location messaging

10\. provider-flow must improve onboarding review, listing creation, approval clarity, and next steps

11\. keep all files practical and maintainable



Requirements for settings.json:

\- minimal, valid configuration only

\- add a PreToolUse hook for Bash or shell commands that blocks or warns on:

&#x20; - Docker / docker-compose

&#x20; - payment / checkout integrations

&#x20; - committing secrets

&#x20; - destructive repo-wide operations

\- do not invent unsupported settings keys



Requirements for CLAUDE.md:

\- concise, operational, reusable

\- include project truths, coding constraints, validation rules, and anti-drift rules

\- include M13 direction

\- include “do not introduce new backend systems”



At the end:

\- list created/updated files

\- explain each in one sentence

\- stop before any commit

