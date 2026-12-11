# File manifest

- Root: README, environment example, Docker Compose, gitignore.
- `api/`: FastAPI application, settings, SQLAlchemy schema, editorial policy, provider-independent AI and SMTP adapters, Celery worker, Alembic migrations and unit tests.
- `web/`: Next.js App Router application, public headline/category/county/article/search pages, newsroom dashboard, newsletter confirmation flows, metadata, sitemap/robots and Tailwind configuration.
- `docs/`: architecture, editorial policy, local setup, deployment, production readiness, security, source/media licensing and testing.
- `infrastructure/`: reserved for provider-specific deployment additions.
- `.github/workflows/`: reserved for CI workflow additions.

## Phase 3 additions
- `api/app/collectors/rss.py` — HTTPS RSS/Atom metadata collector and deduplication fingerprints.
- `api/app/worker/celery_app.py` — Celery worker and periodic task configuration.
- `api/app/worker/tasks.py` — isolated source collection tasks and retries.
- `api/migrations/versions/0003_collection_pipeline.py` — collection table migration.
- `api/tests/test_rss_collector.py` — collector helper tests.
- `docs/news-collection-pipeline.md` — collector operation and safety notes.

## Phase 4 additions
- `web/app/components/SiteHeader.tsx` — shared public navigation.
- `web/app/article/[slug]/page.tsx` — public article details and metadata.
- `web/app/category/[slug]/page.tsx` — category landing pages.
- `web/app/search/page.tsx` — published-story search UI.
- `api/app/routes.py` — public search and category endpoints.

## Phase 5 additions
- `api/app/services/ai.py` — OpenAI-compatible editorial drafting adapter with no verification/publishing capability.
- `api/app/services/email.py` — SMTP transactional email adapter.
- `api/migrations/versions/0004_newsletter_optin.py` — double-opt-in and unsubscribe fields.
- `api/migrations/versions/0005_county_story_links.py` — 47-county slug support and story county tagging.
- `api/migrations/versions/0006_source_attempt_timestamp.py` — prevents failed source collections from being rescheduled continuously.
- `api/migrations/versions/0007_story_revisions_corrections.py` — story revision snapshots, correction notices and retraction metadata.
- `api/migrations/versions/0008_source_rights_registry.py` — publisher terms and reuse-permission evidence fields for source approval.
- `web/app/admin/page.tsx` — newsroom dashboard for story review, drafting, source approvals and collection history.
- `web/app/counties/` and `web/app/county/[slug]/` — county directory and local-news pages.
- `web/app/newsletter/` — confirmation and unsubscribe pages.
- `web/app/editorial-policy/`, `web/app/privacy/`, `web/app/contact/` — public policy/contact pages.
- `web/app/sitemap.ts`, `web/app/robots.ts` — search engine discovery files.
- `docs/ai-and-editorial-assistance.md` — AI provider and newsroom use boundaries.
