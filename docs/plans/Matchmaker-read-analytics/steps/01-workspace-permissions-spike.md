# Step 1: Workspace + permissions spike
Requirements: R4, R7      Mechanical: no
Status: 📝

## What changes
- **Hand-done by you, guided by me (nothing is created by code):** sign up for Databricks Free Edition; `brew install databricks/tap/databricks`; `databricks auth login --host <your workspace URL> --profile koantek`; create the one Lakebase project in the UI (Compute > Lakebase); look up its branch/database paths and the existing SQL warehouse (`databricks postgres list-projects`, `databricks warehouses list`). Profile name and URLs stay out of git.
- `databricks.yml`: variables for Lakebase branch/database, warehouse name (looked up to an id), catalog (`workspace`) and schema (`matchmaker`); a bundle-managed UC `schema` and `volume` (raw extracts); app resources for `postgres`, `sql_warehouse` (CAN_USE) and `uc_securable` (volume, READ_VOLUME). `backend/app.yaml`: env via `valueFrom`.
- `backend/app/deep_health.py` + route `GET /api/health/deep`: read-only checks that report ok/error per component: Lakebase `SELECT 1`, warehouse `SELECT 1`, list the Volume. Reused later by the smoke script and the cold-start warm-up. Adds `databricks-sql-connector`.
- `Makefile`: `validate` target. `docs/ai-log.md`: spike findings.
- **Deferred on purpose:** the pipeline's own Volume access is proven in Step 6 (the pipeline runs as you, the owner, so risk is low).

## Policies that apply
core/tests-in-the-step, core/no-secret-leakage, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, security/careful-dependencies, fastapi/{typed-api-contract, async-all-the-way}
Look first: credential handling and independent deep-health failure behavior.

## Verification
- `databricks current-user me --profile koantek` -> prints your user.
- `databricks bundle validate -t dev` -> passes; `bundle deploy -t dev` and `bundle run matchmaker -t dev` output shown.
- `cd backend && uv run pytest -q && uv run ruff check .` -> pass (deep-health test with each boundary failing independently: that component reports error, others still report).
- Deployed `GET /api/health/deep` -> lakebase, warehouse, volume all `ok`. Same locally via `make dev-api` (if local Lakebase fails, record it and switch to local Postgres per design).

## Functional checks (for the developer to try by hand)
1. Open Compute > Apps, open the app URL -> you see the placeholder page (after signing in).
2. Visit `<app url>/api/health/deep` -> three components `ok`.
3. Stop the warehouse in the UI, reload deep health -> first call is slow or reports warming, then recovers.
4. Open Compute > Lakebase -> your project is there, scale-to-zero shown.

Approved: 2026-12-28

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
