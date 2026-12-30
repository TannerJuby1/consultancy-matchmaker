# Recon: Matchmaker-read-analytics (facts only)

## Toolchain (this machine)
- uv 0.14.0, node v26.14.0, npm 11.21.3, system python3 3.9.6 (backend uses uv-managed 3.11).
- **Databricks CLI not installed. No `~/.databrickscfg`. No workspace login yet.**
- `backend/.venv` and `frontend/node_modules` exist and are populated. `backend/static`, `.venv`, `__pycache__` are ignored by `backend/.gitignore`.

## Backend (`backend/`)
- `app/main.py`: only `GET /api/health`; mounts `static/` at `/`. `app/config.py`: pydantic-settings with `PG*` fields, no DB code.
- `app.yaml`: uvicorn on 8000; only `PGDATABASE` via `valueFrom: postgres`. `PGHOST/PGUSER/PGSSLMODE` not declared.
- Deps: fastapi, sqlalchemy[asyncio], asyncpg, databricks-sdk, pydantic-settings, uvicorn. Dev: aiosqlite, httpx, pytest(+asyncio), ruff. No alembic, no `databricks-sql-connector`.
- Tests: one (`tests/test_health.py`).

## Frontend (`frontend/`)
- React 19, Vite 8, TS 5.9, openapi-fetch, openapi-typescript, Vitest + Testing Library, oxlint, prettier. No TanStack Query, no router, no chart library, no browser e2e runner.
- `src/`: `App.tsx` (raw fetch of health), one test. No `src/api/`.
- `npm run gen:api` reads `backend/openapi.json`, which does not exist.

## Bundle (`databricks.yml`)
- App `matchmaker` + `postgres` resource using variables `lakebase_branch`/`lakebase_database` (empty placeholders). Target `dev`.
- **No** SQL warehouse, catalog/schema/volume, job, or pipeline resources. No `app.yaml` entries for a warehouse.

## Missing versus the rules
- `backend/app/seed.py`, `app/export_openapi.py`, `backend/openapi.json`, `frontend/src/api/{client,types,schema.gen}.ts`.
- No `current_user` dependency (forwarded headers), no models, no Lakebase token-refresh connect hook.
- Makefile: no validate / export / gen targets; its `lint` omits `format:check` (config.yaml's lint includes it).

## Platform facts (Free Edition docs, fetched 2026-12-28)
- Serverless only; one 2X-Small SQL warehouse; one Lakebase project (scale-to-zero); max 3 apps, each auto-stops after 24h; 5 concurrent job tasks; one active Lakeflow pipeline per type; online tables and CDC connectors unsupported; limited outbound internet.

## Not verified
- Whether the Free Edition workspace exists yet, its catalog name, and whether Lakebase project exists. Recon agent could not run shell checks; the checks above were run by the main session.
