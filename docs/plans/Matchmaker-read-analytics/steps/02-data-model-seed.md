# Step 2: Data model, canonical generator, Lakebase seed
Requirements: R1, R2      Mechanical: no
Status: ☐

## What changes
- `backend/app/models.py`: SQLAlchemy 2 models in schema `matchmaker` for consultant, skill, consultant_skill (proficiency 1-5, `years_experience`), client, project, assignment (role, dates, `allocation_pct`), request (kind session|review, status open|accepted|completed|declined, `created_at`, `responded_at`). Surrogate PKs, FKs with stated ON DELETE (join tables CASCADE, others RESTRICT), unique natural keys (email, skill name), indexes on every FK and on filter columns. Consultant carries office (US|India), time zone, working hours.
- `backend/app/db.py`: async engine, Lakebase OAuth-token connect hook (fresh token per new connection), `pool_pre_ping`, tolerant cold-start retry. `create_all` at seed time (noted tech debt).
- `backend/app/generate.py`: deterministic canonical generator (fixed seed, stdlib only): ~60 consultants, ~15 clients, ~40 projects, ~120 requests, years_experience 0-15+.
- `backend/app/seed.py` + `make seed`: manual, idempotent (reload inside one transaction), never run at startup.

## Policies that apply
core/tests-in-the-step, core/no-secret-leakage, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, fastapi/async-all-the-way
Look first: schema constraints, foreign keys, deterministic generation, idempotent seeding.

## Verification
- `cd backend && uv run pytest -q` -> generator deterministic (two runs equal); counts in ranges; all FKs resolve; proficiency in 1-5; some years_experience > 10; responded_at only on non-open requests; both offices present; seed twice leaves the same row counts; constraint violations rejected (SQLite in tests, schema translated away).
- `uv run ruff check .` -> clean.
- `make seed` against Lakebase -> prints row counts matching the generator.

## Functional checks (for the developer to try by hand)
1. `make seed` twice -> same counts, no errors.
2. In the Lakebase SQL editor: `select office, count(*) from matchmaker.consultant group by 1;` -> two offices.
3. `select status, count(*) from matchmaker.request group by 1;` -> all four statuses.
4. Try deleting a client that has projects -> blocked (RESTRICT).

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
