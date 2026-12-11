# Deployment outline

## Vercel frontend

Import the GitHub monorepo and set Root Directory to `web`. Use the Node.js 22 runtime. Configure `NEXT_PUBLIC_API_URL` to the deployed API's HTTPS `/api/v1` URL and `NEXT_PUBLIC_SITE_URL` to the canonical public website URL. These values are embedded at build time; rebuild after changing them. Deploy preview and production environments separately.

## API service

Create a web service from the repository with Root Directory `api`, Docker runtime, and health check `/health`. Set production `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `CORS_ALLOWED_ORIGINS`, `APP_ENV=production`, `PUBLIC_SITE_URL`, and `LOG_LEVEL`. Run migrations as a controlled release/pre-deploy command: `alembic upgrade head`. The API Dockerfile exposes port 8000.

## Worker and scheduler

Create a separate Background Worker using the same `api` directory and Dockerfile. Worker start command: `celery -A app.worker.celery_app worker --loglevel=INFO`. Run Celery Beat as a separate process/service with `celery -A app.worker.celery_app beat --loglevel=INFO`. Set the same database and Redis environment variables. Do not run workers inside Vercel or inside multiple API web instances.

## PostgreSQL and Redis

Use managed PostgreSQL with automated backups and point-in-time recovery. Use managed Redis for Celery broker/backend. Keep the database separate from Vercel; never place database credentials in client-side environment variables. Restrict network access to the API and worker services.

## Email and AI (optional)

For double-opt-in newsletter confirmation, configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_FROM_NAME` and `PUBLIC_SITE_URL`. If SMTP is not configured, newsletter sign-ups are rejected rather than silently stored.

For AI draft assistance, configure `LLM_PROVIDER=openai_compatible`, `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`. The provider must be reviewed for privacy and data-retention terms. AI cannot verify, approve or publish content.

## Domains and security

Use actual DNS records supplied by Vercel and the API host; do not guess them. Configure HTTPS, exact CORS origins, secure cookies, strong secrets, egress restrictions, rate limiting, monitoring, object storage (if media is enabled), backups and restore drills. Review the privacy notice and publisher/contact information before launch.
