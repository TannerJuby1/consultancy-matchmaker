# FastAPI conventions

- All routes live under `/api` (the SPA owns every other path). One `APIRouter` per resource in `app/routers/`, included in `app/main.py`.
- **Pydantic models for every request and response** (`response_model=` always set). Separate `XCreate` / `XUpdate` / `XRead` schemas; never return ORM objects directly.
- The OpenAPI spec is the contract: it feeds the frontend's generated types. Give routes `summary`, `tags`, and explicit `status_code`. After any API change, re-export the spec (`uv run python -m app.export_openapi`) and regenerate frontend types.
- Use `async def` handlers with the async SQLAlchemy session from a `Depends(get_session)` dependency. Never block the event loop (no sync DB calls, no `requests`).
- Errors: raise `HTTPException` with a specific status and message (404 missing, 409 conflict, 422 validation via Pydantic). No bare `500`s for expected cases.
- Caller identity comes from one dependency (`current_user`) reading the Databricks forwarded headers, with a dev fallback. Handlers never parse headers themselves.
- Tests use `httpx.AsyncClient` / `TestClient` against the real app with a throwaway database (SQLite via aiosqlite or local Postgres). Test status codes and full response bodies.
