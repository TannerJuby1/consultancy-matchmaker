# Step 3: Read API + typed contract
Requirements: R1, R2, R3, R4, R5      Mechanical: no
Status: ✅

## What changes
- `backend/app/routers/`: one router per resource, all GET under `/api`: `/me`, `/consultants` (filters skill, min_proficiency, location, available, q; limit/offset with total), `/consultants/{id}` (404 if unknown), `/skills`, `/projects`, `/projects/{id}`, `/requests` (status, kind), `/roadmap` (static JSON of planned write features). `/health` and `/health/deep` stay.
- `backend/app/schemas.py`: Pydantic `XRead` models, `response_model` on every route; `app/deps.py`: `get_session`, `current_user` (forwarded headers, labelled dev fallback). Parameterized queries only.
- **Decisions (from Steps 1-2):** `get_session` uses `get_engine()` from `app/db.py` (tests override it with seeded SQLite). `available` = consultant has no assignment covering today with `allocation_pct` >= 100 (simple, stated in the docs string; Tier 3 refines it). `q` = case-insensitive match on name or skill name (`ILIKE`/`lower() LIKE`; the name-search index deferred from Step 2 is added only if the query needs it). `current_user` reads `X-Forwarded-Email` / `X-Forwarded-Preferred-Username`, never reads or logs `X-Forwarded-Access-Token`; header names are checked against the Databricks Apps docs while building. `/consultants/{id}` returns skills, assignments (with project and client) and requests (as requester and as expert). All list responses use `{items, total, limit, offset}`; `limit` is capped (max 100) and validated.
- Writes: no routes, so POST/PUT/PATCH/DELETE return 405 (tested).
- `backend/app/export_openapi.py` -> `backend/openapi.json`; `frontend/src/api/{schema.gen.ts,types.ts,client.ts}` generated/typed client; Makefile `api-types` target.

## Policies that apply
core/tests-in-the-step, core/no-secret-leakage, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, security/{validate-at-boundaries, authz-checked-server-side}, react/follow-existing-patterns, fastapi/{typed-api-contract, async-all-the-way}
Look first: typed response contracts, parameterized filters, identity handling, 405 behavior.

## Verification
- `cd backend && uv run pytest -q` -> real app + seeded SQLite: filters narrow correctly (including combined filters and no-match); full response bodies and status codes; unknown id 404; invalid filter 422; POST/DELETE 405; `/me` with and without forwarded headers.
- `uv run ruff check .`; `uv run python -m app.export_openapi && cd ../frontend && npm run gen:api && npm run typecheck` -> clean, no drift.

## Functional checks (for the developer to try by hand)
1. `make dev-api`, open `http://localhost:8000/docs` -> all GET routes listed with schemas.
2. `curl 'localhost:8000/api/consultants?skill=Delta%20Lake&min_proficiency=4'` -> only strong Delta Lake people.
3. `curl -X POST localhost:8000/api/consultants` -> 405.
4. `curl localhost:8000/api/me` -> labelled dev user.

Approved: 2026-12-29

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results: `uv run ruff check .` clean; `uv run pytest -q` 195 passed; `make api-types` regenerates openapi.json/schema.gen.ts with no drift on re-run; frontend lint, typecheck, format:check clean, `npm test` 7 passed. Live (local server against real Lakebase, read-only): /me (dev user), /skills, /consultants (plain, skill+min_proficiency, q+location+available), /consultants/1, /consultants/99999 -> 404, /projects, /projects/1, /requests (status+kind), /roadmap all 200 with real bodies; POST /consultants -> 405; no server errors.
- Review findings and rounds (reviewers gpt-6.2-sol; implementer Sonnet):
  - Round 1 fixed: Health model; App.tsx on the typed client; 405 for writes to any /api path; offset and id bounds; typed 404; team_size distinct people.
  - Round 2 fixed: /me dev fallback only when DATABRICKS_APP_NAME is unset (401 when deployed and no identity); NUL rejected in q/skill; 405 via HTTPException with ErrorRead.
  - Round 3 (cap reached): policy reviewer left four blocking points, put to the developer: (a) validate forwarded identity headers (length/characters); (b) sanitized 503 when Lakebase is unavailable after retries; (c) query models instead of individually typed query params; (d) write-rejection test should compare full resource state. Developer decisions: (a) skip with a KNOWN ISSUE/TODO comment in deps.py; (b), (c), (d) fix. Follow-up reviewer round 4 (503 on credential-mint errors, PageParams on /projects and /skills, recovery test) fixed in a final pass; no further review round was run (past correction_cap, diminishing returns near the deadline). Final: 240 backend tests, frontend 7 tests, ruff/oxlint/tsc/prettier clean; contract regenerates with no drift.
- Disputes: /roadmap keeps `{items}` (static list); no per-user filtering on reads (shared directory behind Databricks Apps auth; documented in deps.py and tested); aggregate counts kept for Step 4. Advisory accepted: offset cap documented.
- Changes requested by the developer:
