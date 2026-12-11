# Architecture

## Service boundaries
The Next.js 16 application is deployed independently to Vercel. FastAPI exposes a versioned REST API. Celery workers run separately from HTTP services and use Redis as broker/backend. PostgreSQL is the system of record. SMTP is an optional transactional email adapter for newsletter double opt-in. AI assistance is an optional server-side OpenAI-compatible adapter.

## Implemented content lifecycle
Add source -> management approval -> activate -> collect RSS/Atom metadata -> fingerprint/deduplicate within source -> create `needs_verification` lead -> human source review and copy editing -> record editorial approval -> managing editor/admin publishes -> audit decision. Public endpoints return only stories with `published` status.

## Planned editorial capabilities
Cross-publisher syndication clustering, claim-level verification records, AI-assisted claim extraction, story revision history, correction notices, scheduling, richer source rights registry and analytics remain future work. Do not represent these as already implemented.

## Content types
`content_type` distinguishes news, breaking, entertainment, celebrity, opinion, explainer and sports. Categories and county tags are separate dimensions. Do not conflate celebrity coverage with unverified allegations.

## Trust and independence
A source trust classification is an editorial assessment, not a guarantee. Syndicated copies must be marked non-independent in `story_sources` and cannot count as corroboration. The current collector records source links but does not automatically determine whether sources are independent.

## Scaling
Run multiple API instances behind a managed ingress; scale Celery queues independently; use managed PostgreSQL with backups and connection pooling; use object storage/CDN for approved media. Add observability before launch.
