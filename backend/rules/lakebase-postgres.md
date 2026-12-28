# Lakebase (PostgreSQL) access

- Lakebase Autoscaling is plain Postgres with OAuth auth. Connection details arrive as env vars (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGSSLMODE`) from the `postgres` app resource.
- **Password = short-lived OAuth token**, not a static secret. Generate it via the Databricks SDK (`WorkspaceClient`) and refresh it before expiry (~1h). Use an `asyncpg` connect hook / `creator` so every new pooled connection gets a fresh token. Local dev may use `PGPASSWORD`.
- Free Edition compute scales to zero: the first request after idle can be slow or fail. Use `pool_pre_ping=True`, a short retry on connect, and keep startup tolerant of a cold database.
- Schema: SQLAlchemy 2.x models + **Alembic migrations** (or, for the skeleton phase, idempotent `create_all` on startup, noted as tech debt). Use a dedicated schema, not `public`, once tables exist.
- Model with real relational structure: surrogate PK, foreign keys with `ON DELETE` behavior stated, unique constraints for natural keys, indexes on every FK and on columns used in search filters. Be ready to explain every relation.
- Many-to-many via explicit association tables (they usually grow attributes like proficiency level).
- Queries: parameterized only (SQLAlchemy Core/ORM). No string-built SQL.
- Seed data lives in a script (`app/seed.py`), is idempotent, and is never run automatically in production.
