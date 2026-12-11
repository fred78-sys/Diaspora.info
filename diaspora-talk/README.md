# Diaspora Talk

**The Headlines. The People. The Stories.**

Diaspora Talk is a Kenyan and African digital news and entertainment platform. It is designed for major headlines, breaking developments, politics, business, celebrity/public-figure coverage, entertainment, sports and diaspora stories, with human editorial oversight at every publication gate.

## Repository layout

- `web/` — Next.js 16 App Router frontend (Vercel deployment target).
- `api/` — FastAPI API, SQLAlchemy models, Alembic migrations, authentication, editorial workflow and provider adapters.
- `api/app/collectors/` — permission-conscious RSS/Atom metadata collection.
- `api/app/worker/` — Celery worker and scheduled collection.
- `docs/` — architecture, deployment, security, editorial policy, licensing and operations.
- `.github/workflows/` — backend CI workflow.

## Local development

1. Copy `.env.example` to `.env` and replace all development secrets before exposing services.
2. Run `docker compose up --build`.
3. Open the website at `http://localhost:3000`, API docs at `http://localhost:8000/docs`, and health check at `http://localhost:8000/health`.
4. Create the first administrator after migrations:

   `docker compose exec api python -m app.bootstrap --email editor@example.com --name "Managing Editor"`

   Use your own email and a unique password of at least 12 characters. The command prompts for the password without echoing it. Do not commit `.env`.

## Core capabilities in this development build

- Public homepage, categories, search, article detail pages, trending-by-recency list, SEO metadata, sitemap and robots rules.
- Role-gated newsroom login with hashed passwords, server-side sessions, HttpOnly cookies and CSRF protection on state-changing admin actions.
- Newsroom dashboard with draft creation/editing, review decisions, publication gate, source management and collection history.
- RSS/Atom metadata collector with HTTPS-only URL checks, public-IP validation, no redirects, bounded response size, deduplication and per-source collection intervals.
- RSS/Atom and manual reference sources start pending; management must review publisher terms and required permission evidence before a source can be attached to a story or activated for collection.
- Human editorial approval required before publication. High-impact and sensitive stories remain subject to human review.
- Editorial revision snapshots, reasoned change records, source attribution links, public correction notices and a retraction workflow with HTTP 410 notices.
- Provider-independent AI assistance through an OpenAI-compatible endpoint. AI can suggest summaries/headlines; it cannot verify facts, approve, or publish.
- Optional SMTP double-opt-in newsletter sign-up and unsubscribe flow. It remains unavailable until SMTP is configured.
- Kenya country, 47 counties and editorial category seed data are created when the first administrator is bootstrapped.

## Editorial and legal requirements

AI-generated copy is draft assistance only. RSS headlines and excerpts are leads, not proof. Celebrity coverage must distinguish public statements, established facts, allegations and rumours; do not publish unverified allegations or private personal information. Source metadata does not grant permission to republish full articles or photographs. Configure and review publisher permissions before activating each source.

The privacy, contact and legal publisher details still require review and completion by the operating organization. Media upload/storage, password recovery/MFA, claim-level verification records, newsletter campaign delivery, comprehensive monitoring and full security review remain launch requirements. See `docs/production-readiness.md`.

## Production architecture

Use GitHub as the monorepo, Vercel for `web/`, a separate API service and Celery worker/Beat outside Vercel, managed PostgreSQL, managed Redis, SMTP/email delivery and object storage if media is enabled. Production database credentials must never be placed in Vercel client environment variables. Follow `docs/github-vercel-database.md` and `docs/deployment.md`.

## Verification status

Python source compilation, SQLAlchemy mapper configuration, Alembic fresh/upgrade smoke tests through migration `0008` on SQLite, API editorial/newsletter smoke flows, eight focused unit tests, Docker Compose/package JSON parsing and TypeScript syntax parsing have been checked. Full dependency installation, the complete backend suite with real password/feed dependencies, frontend typecheck/lint/production build, migrations against PostgreSQL, live Redis/Celery operation, real SMTP/AI provider calls and deployment have not been verified here because package installation/network access was unavailable. See `docs/testing.md`. Do not treat this repository as production-certified until the remaining checks are run.
