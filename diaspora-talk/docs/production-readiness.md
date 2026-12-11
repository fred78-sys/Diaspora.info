# Production readiness checklist

This project has a substantial development foundation, but it is not yet production-certified. Complete and record each item before opening the public platform.

## Implemented in the current codebase
- [x] FastAPI API, SQLAlchemy models and Alembic migration chain.
- [x] Login/session primitives, password hashing, HttpOnly session cookie and CSRF checks for state-changing newsroom endpoints.
- [x] Role checks on newsroom, source-management and publication actions.
- [x] Editorial decisions and audit records for core story/source actions.
- [x] Human approval gate before publishing; high-impact stories require human review.
- [x] HTTPS RSS/Atom metadata collector with DNS public-IP validation, redirects disabled, bounded payload, deduplication and collection logs.
- [x] Sources must be explicitly approved by management before they can be activated for collection; approval requires a publisher terms URL and permission evidence for licensed reuse.
- [x] Per-source collection intervals.
- [x] Provider-independent AI draft assistance that explicitly does not verify or publish.
- [x] Public categories, article pages, search, sitemap, robots and source attribution on article pages.
- [x] Optional SMTP double-opt-in newsletter confirmation and unsubscribe token workflow.
- [x] Seed data for Kenya, its 47 counties and core editorial categories.

## Required before launch
- [ ] Generate and commit reproducible Python/npm lockfiles, then run backend tests, frontend typecheck, lint and production build in CI.
- [ ] Run migrations against a clean PostgreSQL database and a realistic upgrade copy of an existing database; test backup and restore.
- [ ] Add password reset, MFA policy, session rotation, account-level lockout and admin account recovery. Redis-backed per-IP sign-in throttling is implemented, but bot mitigation and abuse monitoring remain.
- [ ] Complete a formal RBAC matrix for every role and endpoint; add automated authorization tests.
- [x] Story revision snapshots, reasoned edits, public correction notices and retraction handling are implemented.
- [ ] Add claim-level/source verification records, richer correction archive and tamper-evident audit retention.
- [ ] Review each source's terms, licensing, attribution and privacy requirements. Add provider-specific APIs only under approved terms.
- [ ] Harden collector egress at the infrastructure layer against DNS rebinding and SSRF; add allowlists, per-source quotas and rate limits.
- [ ] Add syndication clustering, similarity detection and robust duplicate handling across publishers.
- [ ] Implement media upload scanning, MIME/size validation, image rights records, object storage and delivery transformations.
- [ ] Complete newsletter campaign sending, templates, bounce handling, suppression lists and operational unsubscribe testing.
- [ ] Complete privacy notice, legal entity/publisher details, contact details, cookie policy and applicable data-protection review.
- [ ] Add API and frontend integration/E2E tests, accessibility review, load testing, dependency scanning, SAST/DAST and independent security review.
- [ ] Add structured monitoring, error reporting, alerting, audit retention, backup retention and restore drills.
- [ ] Configure production secrets, exact CORS origins, HTTPS, secure cookie settings, managed PostgreSQL/Redis, SMTP and service health checks.
- [ ] Verify AI provider data-retention terms and editorial prompts; test prompt injection, hallucination handling and sensitive-content escalation.
- [ ] Complete editorial tabletop exercises for breaking news, elections, deaths, allegations, celebrity rumours, corrections and takedowns.

Do not launch merely because the homepage builds. Production readiness includes editorial, legal, operational and security controls.
