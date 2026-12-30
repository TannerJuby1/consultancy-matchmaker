# Step 4: Tier 1 UI
Requirements: R1, R2, R3, R6      Mechanical: no
Status: ✅

## What changes
- Add deps `@tanstack/react-query`, `react-router`. `src/` layout per rules: `components/`, `features/{discover,consultant,projects,requests}/`, `lib/`.
- Layout with nav; pages: **Discover** (filters + results), **Consultant** profile, **Projects** (+ detail), **Requests**. Each page has a Roadmap panel (from `/api/roadmap`) with disabled write buttons labelled coming soon.
- **Decisions (from Step 3):** filters live in the URL query string (`/?skill=Delta%20Lake&min_proficiency=4`) so back/forward keeps them and links are shareable. Routes: `/` Discover, `/consultants/:id`, `/projects`, `/projects/:id`, `/requests`. A shared `useApiQuery` wrapper over TanStack Query turns client results into data or a typed error; the API's `503 Database unavailable` and any request taking over ~4s show the **warming up** message (the database scales to zero). Roadmap panel = one shared component fed by `/api/roadmap`, with `<button disabled>` plus a "Coming soon" label and title. A small header shows `/api/me` (the dev user is labelled). No charts yet (Step 7).
- Every data screen has loading, empty, error, and a "warming up" state for slow cold starts. Plain CSS, no polish. All calls through the typed client.

## Policies that apply
core/tests-in-the-step, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, security/careful-dependencies, react/{follow-existing-patterns, typed-and-complete-ui}
Look first: every data view's loading, empty, error and warming states.

## Verification
- `cd frontend && npm run lint && npm run typecheck && npm run format:check && npm test` -> pass. Tests (mocked API client only): filtering updates results; empty result message; error message; loading state; profile shows skills and requests; write buttons are disabled; Roadmap lists items.
- `npm run build` -> builds into `backend/static`.

## Functional checks (for the developer to try by hand)
1. `make dev-api` + `make dev-ui`: search "Delta Lake", min proficiency 4 -> only matching consultants.
2. Click a consultant -> profile with skills, assignments, requests; back keeps the filters.
3. Filter Requests by status -> list changes.
4. Click a disabled "Request session" button -> nothing happens, tooltip says coming soon.
5. Stop the API -> pages show an error state, not a blank screen.

Approved: 2026-12-29

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results: frontend lint, typecheck, format:check clean; `npm test` 52 passed; `npm run build` OK. Backend ruff clean, 251 passed. Built app served by the backend against real Lakebase: `/`, `/projects`, `/consultants/5`, `/requests` -> 200 html; `/assets/missing.js` and `/api/nope` -> 404 json; `/api/me` 200.
- Deps (careful-dependencies): @tanstack/react-query 5.109.0, react-router 8.5.5 (both decided in design.md); `npm audit` 0 vulnerabilities.
- Review findings and rounds (reviewers gpt-6.2-sol; implementer Sonnet):
  - Round 1 fixed: SPA fallback for deep links/reload (real bug), per-request warming timer, stale-data error notice, header warming state, skills dropdown status, out-of-range offset page, scoped network-failure test, tri-state availability, quicker network retries.
  - Round 2 fixed: offline state, stale-data notices in header and skills dropdown, retry test on production defaults, SPA tests through the real app factory (`create_app`), POST to a page exactly 405.
  - Developer found 58 'possibly undefined' errors in the editor: `strict` was missing from tsconfig.app.json/tsconfig.node.json (rule requires it). Enabled strict; fixed in `QueryState` types (render callbacks now get `NonNullable<T>`); 0 errors, no casts. Also added backend/.env + .env.example (local settings, gitignored) and `databricks_config_profile` setting so `make dev-api` needs no exported variables.
  - No third review round was run (developer time/deadline); the round-2 fixes are verified by tests only, not re-reviewed.
- Disputes: none.
- Changes requested by the developer:
