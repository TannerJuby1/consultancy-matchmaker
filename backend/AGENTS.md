# Backend (FastAPI)
Read `rules/*.md` in this folder first (`python-tooling`, `fastapi`, `lakebase-postgres`), plus `../rules/*.md`.
- Run from `backend/` with uv. Checks: `uv run ruff check . && uv run pytest -q`.
- `app/main.py` mounts `/api` routers and serves `static/` (the React build).
- `app.yaml` is the Databricks App run config; resources are bound in `../databricks.yml`.
