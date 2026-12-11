# Testing and verification

## Checks run during this development pass

- Python syntax compilation across `api/app` and `api/migrations`.
- SQLAlchemy mapper configuration for all 16 model tables.
- Alembic upgrade to `0008_source_rights_registry` on a fresh SQLite database.
- Alembic upgrade from a simulated `0003_collection_pipeline` database to head, including county slug backfill, county tagging column and newsletter opt-in columns.
- FastAPI import and OpenAPI schema generation (with the unavailable password-hashing dependency stubbed only for import verification).
- API smoke checks for health/readiness, seeding 13 categories and all 47 counties, editorial draft → approval → publication → public article, correction/revision/retraction flow, and safe newsletter disablement when SMTP is absent.
- Newsletter double-opt-in and unsubscribe flow using a mocked SMTP sender.
- Source onboarding and rights gate: HTTPS terms URL required for approval, permission evidence required for licensed reuse, and manual source references can be attached to story drafts.
- Editorial policy unit tests: 4 passed.
- RSS helper unit tests: 4 passed; a lightweight import stub was used because `feedparser` could not be installed in this environment.
- Docker Compose YAML and frontend `package.json` parsing.
- TypeScript/TSX syntax transpilation: 20 files parsed with no syntax diagnostics.

These are useful smoke checks, not a substitute for the complete CI suite. Password hashing was not exercised with the real `pwdlib` implementation in the API smoke test.

## Remaining verification before launch

Generate/commit dependency lockfiles, install the actual dependencies with network access, and run from `api/`:

```bash
python -m pip install -e '.[dev]'
ruff check app tests
pytest
```

Run from `web/`:

```bash
npm install
npm run typecheck
npm run lint
npm run build
```

Then test migrations against PostgreSQL (both clean install and an upgrade copy), Redis/Celery operation, real SMTP delivery, AI provider behavior, role-based authorization, CSRF, rate limits, browser journeys and deployment previews. A production build and live deployment have not been run in this environment because dependency installation was blocked by unavailable network access.
