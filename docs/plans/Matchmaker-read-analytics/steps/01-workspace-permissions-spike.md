# Step 1: Workspace + permissions spike
Requirements: R4, R7      Mechanical: no
Status: ✅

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
- Verify results (after round 1 corrections): `ruff check` pass; `pytest` 10 passed; `databricks bundle validate -t dev --profile koantek` Validation OK. Deployed and local deep-health checks NOT yet run (developer, at validation).
- Review findings and rounds (reviewers: gpt-6.2-sol; implementer: Sonnet):
  - Round 1: step reviewer: spike unproven until deploy (expected); `PGENDPOINT` binding via `valueFrom: postgres` unverified; OpenAPI export/TS types not produced (Step 3 schedules them); aggregate `status` field is extra (kept, tested). Policy reviewer: TLS `require` does not verify (fixed: `ssl.create_default_context()`); thread timeouts (fixed with real SDK/connector timeouts, starvation test skipped as disproportionate); raw asyncpg vs injected session (disputed); explicit `status_code` (fixed); dependency rationale (added to docstring and ai-log); missing `PGENDPOINT` -> `not_configured` (added).
  - Round 2 (policy): TLS, status_code, not_configured accepted. Still blocking per reviewer: (a) raw asyncpg connection vs required injected async session; (b) OpenAPI export not re-run (exporter planned in Step 3); (c) dependency reason must be in the step plan.
- Dependency note (careful-dependencies): `databricks-sql-connector` 4.11.0 (pinned in `uv.lock`) is the official Databricks warehouse driver; chosen over the SDK Statement Execution API because Step 7's analytics layer reuses it. Transitive: thrift, pyjwt.
- Live verification (run by the assistant at the developer's request, profile koantek): `bundle deploy` created schema, volume, app; `bundle run` OK. First deployed `/api/health/deep` returned TypeError on all three (SDK timeout kwargs on WorkspaceClient; fixed via Config, plus offline test). Second: warehouse ok, volume ok, lakebase InvalidCatalogNameError (explicit `PGDATABASE valueFrom: postgres` overrode the injected value; line removed). Final deployed result: `{"status":"ok", lakebase ok, warehouse ok, volume ok}` (1.6s warm). Local `make dev-api`-style run against real Lakebase with env vars: all ok, so no local Postgres fallback needed. Unconfirmed: PGENDPOINT via `valueFrom: postgres` evidently worked (token mint succeeded and Lakebase ok); cold-warehouse behaviour (check 3) not exercised.
- Disputes: (a) no app session/engine exists until Step 2, and the probe must stay independent of it to report Lakebase failures. (b) the exporter does not exist yet; Step 3 owns it per the master plan. Both put to the developer.
- Changes requested by the developer:
