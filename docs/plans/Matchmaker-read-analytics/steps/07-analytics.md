# Step 7: Analytics API + page (Tier 3 only if ahead)
Requirements: R9, R10      Mechanical: no
Status: ☐

## What changes
- `backend/app/warehouse.py`: one small query layer over `databricks-sql-connector` (token from the app identity; local from CLI profile), parameterized, with warming/timeout handling. Tests fake this single boundary.
- `/api/analytics/skill-coverage`, `/demand-supply`, `/collab-flow` with Pydantic models; regenerate OpenAPI and TS types.
- Analytics page: three recharts charts, each with loading/empty/error/warming states and a one-line plain-English caption; Roadmap panel.
- **Tier 3 (only if ahead of the Wednesday-midday cutoff):** utilization and time-zone overlap endpoints and charts using `allocation_pct` and working hours. Otherwise they are recorded as next steps for the deck.
- Extend `scripts/smoke.py` to the analytics endpoints.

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

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
