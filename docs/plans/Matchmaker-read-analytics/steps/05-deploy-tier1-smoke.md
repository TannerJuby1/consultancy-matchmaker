# Step 5: Deploy Tier 1 + smoke script (GATE)
Requirements: R7      Mechanical: no
Status: ☐

## What changes
- `databricks.yml` / `backend/app.yaml`: final app config for Tier 1 (Lakebase resource, env, `sync.include` for `backend/static`); `make deploy` runs build -> validate -> deploy -> run.
- `scripts/smoke.py` + `make smoke`: calls the deployed app (bearer token from `databricks auth token --profile`), checks `/api/health/deep`, `/consultants` (non-empty, filter works), `/consultants/{id}`, `/requests`, `/roadmap`, a POST returns 405. Fails loudly with the failing URL and status.
- Docs: README deploy notes (24h app stop; restart before a demo).

## Policies that apply
core/tests-in-the-step, core/no-secret-leakage, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}
Look first: no credentials in deployment config; smoke failures name the exact URL and status.

## Verification
- `databricks bundle validate -t dev`, `make deploy`, `make smoke` -> real output shown; smoke passes against the deployed URL.
- `cd backend && uv run pytest -q`; `cd frontend && npm test && npm run build` -> pass.
- **Gate:** deployed URL opens from Compute > Apps and all four views work. Tier 2 starts only after this.

## Functional checks (for the developer to try by hand)
1. Open the deployed app, run a Discover search -> results.
2. Open a consultant, then Projects and Requests -> data shows.
3. Wait 10+ minutes idle, reload -> first load may be slow, shows warming, then recovers.
4. `make smoke` -> all green.

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
