# Step 2: Data model, canonical generator, Lakebase seed
Requirements: R1, R2      Mechanical: no
Status: ✅

## What changes
- `backend/app/models.py`: SQLAlchemy 2 models in schema `matchmaker` for consultant, skill, consultant_skill (proficiency 1-5, `years_experience`), client, project, assignment (role, dates, `allocation_pct`), request (kind session|review, status open|accepted|completed|declined, `created_at`, `responded_at`). Surrogate PKs, FKs with stated ON DELETE (join tables CASCADE, others RESTRICT), unique natural keys (email, skill name), indexes on every FK and on filter columns. Consultant carries office (US|India), time zone, working hours.
- `backend/app/db.py`: async engine, Lakebase OAuth-token connect hook (fresh token per new connection), `pool_pre_ping`, tolerant cold-start retry. `create_all` at seed time (noted tech debt).
- `backend/app/generate.py`: deterministic canonical generator (fixed seed, stdlib only): ~60 consultants, ~15 clients, ~40 projects, ~120 requests, years_experience 0-15+.
- `backend/app/seed.py` + `make seed`: manual, idempotent (reload inside one transaction), never run at startup. Locally it needs `PGHOST`/`PGUSER`/`PGENDPOINT` set (values from Step 1; a `make seed` helper reads them from your shell, not from git); in the app they are injected.
- **From the Step 1 spike:** reuse the same token-minting call as `deep_health.py` (`postgres.generate_database_credential(endpoint=...)`) and `ssl.create_default_context()`; the deployed app role has `CONNECT` and `CREATE` on the database, so `create_all` can make the `matchmaker` schema; **Ownership (changed during the build):** the developer seeds locally and owns the tables; the seed then grants `USAGE` on the schema and `SELECT` on its tables to the app role (its Postgres role is the app's service-principal client id, given as `APP_ROLE`). Read-only app, so SELECT is enough.

## Policies that apply
core/tests-in-the-step, core/no-secret-leakage, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, fastapi/async-all-the-way
Policies chosen from the enabled packs; the curator was not re-run because this step touches no new rule area. Look first: schema constraints, foreign keys, deterministic generation, idempotent seeding.

## Verification
- `cd backend && uv run pytest -q` -> generator deterministic (two runs equal); counts in ranges; all FKs resolve; proficiency in 1-5; some years_experience > 10; responded_at only on non-open requests; both offices present; seed twice leaves the same row counts; constraint violations rejected (SQLite in tests, schema translated away).
- `uv run ruff check .` -> clean.
- `make seed` against Lakebase -> prints row counts matching the generator.

## Functional checks (for the developer to try by hand)
1. `make seed` twice -> same counts, no errors.
2. In the Lakebase SQL editor: `select office, count(*) from matchmaker.consultant group by 1;` -> two offices.
3. `select status, count(*) from matchmaker.request group by 1;` -> all four statuses.
4. Try deleting a client that has projects -> blocked (RESTRICT).

Approved: 2026-12-29

## Implementation log
- Step recon: skipped a new recon; Step 1 inspected the same files and the scaffold is otherwise unchanged (`config.py`, `deep_health.py`, `main.py`).
- Not mine (changed before the step): none
- Verify results: `uv run ruff check .` clean; `uv run pytest -q` 46 passed. Live, with `APP_ROLE` set: `make seed` twice printed identical counts (client 15, consultant 60, skill 20, consultant_skill 315, project 40, request 120, assignment 69). In Lakebase: offices India 24 / US 36; request statuses accepted 19, completed 47, declined 12, open 42; `has_schema_privilege` and `has_table_privilege` for the app role true; deleting a client that has projects -> RestrictViolationError.
- Review findings and rounds (reviewers gpt-6.2-sol, implementer Sonnet):
  - Round 1 fixed: bare `make` reseeded (target moved); ownership/grants (seed grants to APP_ROLE); unplanned `client.industry` removed; reversed-date, token/retry and stored-value tests added; CreateSchema instead of f-string; years 0-15 and proficiency index.
  - Round 2: step reviewer's remaining blocker (live Lakebase verification) done above. Policy reviewer's five points: see Disputes.
- Disputes (accepted by the assistant, to be confirmed by the developer): (1) GRANT built as text: Postgres has no bind parameters for DDL; the role is escaped with the identifier quoting and tested against a hostile name. (2) `DATABASE_URL` override: test/local-dev hook only; nothing sets it deployed. (3) engine-level test for `make_engine` and a database-side failure for rollback: disproportionate; connect logic is tested at the driver boundary and rollback on real data. (4) tests-first: connection and reversed-date tests were written after the code; accepted deviation. (5) ownership: reconciled in the plan above. Deferred: consultant name-search index until Step 3 fixes the query.
- Changes requested by the developer:
