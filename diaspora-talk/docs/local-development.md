# Local development

1. Install Docker Desktop and Git.
2. From repository root, copy `.env.example` to `.env`.
3. Keep the local-only database credentials and change `SECRET_KEY` to a long random development secret.
4. Run `docker compose up --build`.
5. Visit `http://localhost:3000`, API docs at `http://localhost:8000/docs`, and readiness at `http://localhost:8000/ready`.
6. Create the first administrator after the API has applied migrations:

   `docker compose exec api python -m app.bootstrap --email editor@example.com --name "Managing Editor"`

   The command securely prompts for the password twice. Use a unique password of at least 12 characters.

Stop services with `docker compose down`. To remove local database data too, use `docker compose down -v` (destructive).

The API container applies Alembic migrations on startup for local development. Production deployments should run migrations as a controlled release/pre-deploy step, not from every API replica.
