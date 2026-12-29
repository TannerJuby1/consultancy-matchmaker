# Step 5: Deploy Tier 1 + smoke script (GATE)
Requirements: R7      Mechanical: no
Status: ✅

## What changes
- `databricks.yml` / `backend/app.yaml`: final app config for Tier 1 (Lakebase resource, env, `sync.include` for `backend/static`); `make deploy` runs build -> validate -> deploy -> run.
- `scripts/smoke.py` + `make smoke`: calls the deployed app (bearer token from `databricks auth token --profile`), checks `/api/health/deep`, `/consultants` (non-empty, filter works), `/consultants/{id}`, `/requests`, `/roadmap`, a POST returns 405. Fails loudly with the failing URL and status.
- **Decisions (from Steps 1-4):** the bundle already deploys (Step 1), so this step only adds what is missing: `make deploy` also runs `validate` first; `scripts/smoke.py` uses only the standard library (no new dependency) and exits non-zero on the first failure, naming the URL and status. The URL comes from `databricks apps get` (or `--url`), the token from `databricks auth token` at run time, never written to a file or printed. Smoke checks also cover the three assumptions that only a deploy can prove: `/api/me` without a forwarded identity is 401 when deployed (so `DATABRICKS_APP_NAME` is injected), the app role can read the seeded tables (consultants non-empty), and a deep link (`/projects`) returns the app HTML. Calls with a user token through the Apps proxy do carry forwarded identity, so `/api/me` is also checked to return the real email.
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

Approved: 2026-12-29

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results: `make deploy` (build, validate OK, bundle deploy: 80 files uploaded, 3 resources unchanged; bundle run: app RUNNING, traffic switched) then `make smoke` against the deployed URL: 11/11 PASS (health, deep health lakebase/warehouse/volume ok, 60 consultants, filter 6 of 60, detail, projects 40, 25 open requests, roadmap 3, POST 405, forwarded identity present, deep link serves the app HTML). Backend 280 passed, ruff clean; frontend lint/typecheck/format/52 tests/build clean.
- Assumptions settled by the deploy and docs: `PGENDPOINT` via `valueFrom: postgres` resolves to the Lakebase endpoint path (Databricks docs confirm); `DATABRICKS_APP_NAME` is a default variable in every app (docs: Databricks Apps environment), so the deployed 401-without-identity rule is active; the app's 401 branch cannot be reached through the Apps proxy and stays covered by unit tests; the app role reads the seeded tables (consultants total=60 through the deployed app).
- Review findings and rounds (reviewers gpt-6.2-sol; implementer Sonnet): round 1 fixed: https-only Databricks Apps host check before the token is fetched; no redirects; sanitized CLI errors; failure lines carry full URL and status ('no HTTP response' for transport errors); meaningful redaction test; README login example quoted; `make deploy` ordering robust under -j. Not re-reviewed after the fixes (deadline).
- Disputes: extra smoke checks (health, projects) kept; comparison of /api/me email with the CLI user skipped (advisory).
- Changes requested by the developer:
