# Step 3: Read API + typed contract
Requirements: R1, R2, R3, R4, R5      Mechanical: no
Status: ☐

## What changes
- `backend/app/routers/`: one router per resource, all GET under `/api`: `/me`, `/consultants` (filters skill, min_proficiency, location, available, q; limit/offset with total), `/consultants/{id}` (404 if unknown), `/skills`, `/projects`, `/projects/{id}`, `/requests` (status, kind), `/roadmap` (static JSON of planned write features). `/health` and `/health/deep` stay.
- `backend/app/schemas.py`: Pydantic `XRead` models, `response_model` on every route; `app/deps.py`: `get_session`, `current_user` (forwarded headers, labelled dev fallback). Parameterized queries only.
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

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
