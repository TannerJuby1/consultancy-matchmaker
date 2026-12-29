# Step 7: Analytics API + page (Tier 3 only if ahead)
Requirements: R9, R10      Mechanical: no
Status: ✅

## What changes
- `backend/app/warehouse.py`: one small query layer over `databricks-sql-connector` (token from the app identity; local from CLI profile), parameterized, with warming/timeout handling. Tests fake this single boundary.
- `/api/analytics/skill-coverage`, `/demand-supply`, `/collab-flow` with Pydantic models; regenerate OpenAPI and TS types.
- Analytics page: three recharts charts, each with loading/empty/error/warming states and a one-line plain-English caption; Roadmap panel.
- **Tier 3 (only if ahead of the Wednesday-midday cutoff):** utilization and time-zone overlap endpoints and charts using `allocation_pct` and working hours. Otherwise they are recorded as next steps for the deck.
- Extend `scripts/smoke.py` to the analytics endpoints.

- **Decisions (from Steps 1-6):**
  - *Tier 3 is cut:* utilization and time-zone overlap are recorded as next steps for the deck, not built. Reason: Tier 1 and the pipeline are live; the deck must start Wednesday midday. The schema already carries `allocation_pct` and working hours, so the story stays honest.
  - *Table names:* the gold tables live in the bundle schema (dev-prefixed). The warehouse layer derives `catalog.schema` from the existing `VOLUME_FULL_NAME` setting and binds it with `IDENTIFIER(:schema || '.gold_skill_coverage')`, the same pattern `verify_silver.py` already proved. Only the three fixed table names are allowed; no user input reaches SQL.
  - *Local runs:* add `WAREHOUSE_ID` and `VOLUME_FULL_NAME` to `backend/.env` / `.env.example` so `make dev-api` can reach the real warehouse; tests fake only the `app/warehouse.py` boundary.
  - *Errors:* a warehouse that is cold, slow (> ~60s) or unavailable returns the existing sanitized `503 {"detail": "Database unavailable"}`-style response (a separate `Warehouse unavailable` detail), so the page shows its warming/error state without breaking the rest of the app.
  - *Charts (recharts):* skill coverage = grouped bars of consultant count by skill per office; demand vs supply = paired bars per skill (request count vs supply count); collab flow = a small stacked bar or table by requester office to expert office and status. One-line caption under each chart stating the metric definition (location = office; supply = proficiency >= 3).
  - *Smoke:* `scripts/smoke.py` gets three analytics checks (non-empty lists; demand sums to 120; flow sums to 120) so a regression in grants or SQL shows at deploy time.

## Policies that apply
core/tests-in-the-step, core/no-secret-leakage, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, security/{validate-at-boundaries, careful-dependencies}, react/{follow-existing-patterns, typed-and-complete-ui}, fastapi/{typed-api-contract, async-all-the-way}
Look first: parameterized warehouse access, typed endpoint and chart data, empty/error/warming behavior.

## Verification
- `cd backend && uv run pytest -q` (fake warehouse: response shapes, warehouse failure -> clear 503, empty gold -> empty lists); `cd frontend && npm run lint && npm run typecheck && npm run format:check && npm test`.
- `make deploy && make smoke` -> analytics checks pass against the deployed app with the real warehouse (output shown).

## Functional checks (for the developer to try by hand)
1. Analytics page -> three charts render with real numbers.
2. Cross-check one bar against the SQL editor result for the same gold table.
3. Let the warehouse idle, reload -> warming state, then charts.
4. Stop the warehouse permanently -> page shows an error, rest of the app still works.

Approved: 2026-12-29

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results: backend ruff clean, 426 passed; frontend lint/typecheck/format clean, 63 tests, build OK; recharts 3.11.3 (npm audit clean). Live: `make deploy` then `make smoke` against the deployed app: 14/14 PASS, including analytics through the app identity and the real warehouse (skill coverage 40 rows, demand/supply 20 skills summing to 120 requests, collab flow 16 flows summing to 120). Local run against the real warehouse earlier: same numbers (consultant_count sums to 315).
- Review findings and rounds (reviewers gpt-6.2-sol, implementer Sonnet): round 1 fixed: a persistent 503 now ends in an 'unavailable' message with a Try again button instead of warming forever (all pages); gold response models constrained; wrong-width rows and invalid values give the sanitized 503; chart tests assert plotted values per series (mutation-checked); captions below charts; warehouse calls on a dedicated 4-thread pool with connector timeouts. No second review round (deadline); fixes verified by tests and a redeploy + smoke.
- Disputes: the 'Show data as a table' details view stays under each chart (accessibility fallback and the cross-check against the SQL editor). Tier 3 (utilization, time-zone overlap) is cut by decision and goes in the deck as next steps.
- Changes requested by the developer:
