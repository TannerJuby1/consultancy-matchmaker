# Step 4: Tier 1 UI
Requirements: R1, R2, R3, R6      Mechanical: no
Status: ☐

## What changes
- Add deps `@tanstack/react-query`, `react-router`. `src/` layout per rules: `components/`, `features/{discover,consultant,projects,requests}/`, `lib/`.
- Layout with nav; pages: **Discover** (filters + results), **Consultant** profile, **Projects** (+ detail), **Requests**. Each page has a Roadmap panel (from `/api/roadmap`) with disabled write buttons labelled coming soon.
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

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
