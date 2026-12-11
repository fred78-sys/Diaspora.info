# GitHub, Vercel and separate database deployment

This is the permanent deployment target for Diaspora Talk.

## GitHub monorepo

Create one repository named `diaspora-talk` and push the repository root, not only `web/`. Keep the API, worker, docs and infrastructure in the same repository. Never commit `.env`, credentials, production database URLs or provider tokens.

## Vercel frontend

Import the GitHub repository into Vercel. Set the project Root Directory to `web` and framework to Next.js. Configure build-time environment variables:

- `NEXT_PUBLIC_API_URL=https://api.your-domain.example/api/v1`
- `NEXT_PUBLIC_SITE_URL=https://www.your-domain.example`

Use separate Preview and Production environment variables. Rebuild after changing `NEXT_PUBLIC_*` values. Set API CORS to exact trusted frontend origins.

Use custom `www` and `api` subdomains under the same registrable domain where possible. The API uses an HttpOnly `SameSite=Lax` session cookie; unrelated Vercel and API-host domains can be treated as cross-site and may block cookie-based admin sessions in browsers.

## Separate PostgreSQL database

Provision managed PostgreSQL independently of Vercel (for example, managed PostgreSQL on Render, Neon, Supabase or another provider). Use its production connection string as `DATABASE_URL` on the API and worker services only. Use the provider's pooled connection string if required by connection limits. Enable TLS/SSL according to provider instructions, backups and point-in-time recovery where available.

Do not expose the database URL as a `NEXT_PUBLIC_*` variable. The browser must never connect directly to PostgreSQL.

## API, worker and scheduler

Deploy `api/` as a Docker Web Service. Set health check path `/ready` for database readiness. Run Alembic migrations as a controlled release/pre-deploy command: `alembic upgrade head`.

Deploy a separate background worker using the same API image and command:

`celery -A app.worker.celery_app worker --loglevel=INFO`

Deploy Celery Beat as its own single instance:

`celery -A app.worker.celery_app beat --loglevel=INFO`

Both services connect to the same managed PostgreSQL database and managed Redis instance. Do not run Celery worker or Beat inside Vercel or multiple Beat schedulers for the same queue.

## Email and AI

For double-opt-in newsletter confirmation, configure the SMTP variables documented in `deployment.md`. If SMTP is absent, the API rejects sign-ups rather than storing addresses without a confirmation path.

AI drafting is optional. Keep provider keys on the API/worker only and review the provider's retention and privacy terms.

## DNS

Configure DNS using the exact records supplied by Vercel and the API host:
- `www` -> Vercel
- apex/root -> redirect to `www` or configure as Vercel's primary domain
- `api` -> API host

DNS record types and values vary by provider and are intentionally not hardcoded here.
