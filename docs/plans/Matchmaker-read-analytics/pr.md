Skill & Knowledge Matchmaker: read-and-analyze platform on Databricks (Free Edition)

## Intent
A take-home for Koantek (App Dev FDE): a deployed, explainable Skill & Knowledge Matchmaker that helps a consultant on one client "island" find an expert on another. It is read-and-analyze only. Tier 1 is a Lakebase-backed discovery app; Tier 2 consolidates four messy departmental extracts with a Lakeflow SQL pipeline and serves three analytics from a SQL warehouse. A deck for non-technical and technical audiences is included.

## Major changes
- **Tier 1 app:** FastAPI read API with a typed OpenAPI contract, a React/TypeScript UI (Discover, profile, Projects, Requests), and a deterministic generator plus idempotent seed into Lakebase (7 tables).
- **Deployment:** everything is in one Declarative Automation Bundle (app, schema, volume, pipeline, grants), with `make deploy` and a post-deploy smoke script (15 checks, token-safe).
- **Tier 2 pipeline:** four messy extracts in a Unity Catalog volume, bronze (Auto Loader), silver (cleaning, 19 expectations, `silver_rejects`) and three gold views; `verify-silver` proves silver equals the original data.
- **Analytics:** warehouse query layer, three `/api/analytics/*` endpoints and an Analytics page with three charts.
- **Personal Home:** the signed-in developer is seeded from a gitignored `.env` (no personal data in git); `/api/me/profile`, a Home page with allocation timeline, and in-place "coming soon" dialogs replacing the Roadmap panel.
- **Deck:** 41 slides (main, technical deep dive, backup) built from one content file, with a PDF export, plus `docs/ai-log.md` on where AI helped and where I intervened.

## Functional testing
1. Open the deployed app URL from Compute > Apps and sign in → Home shows your name, skills, projects, requests sent and waiting, and an allocation chart.
2. Click Accept on a waiting request, or Request a session in Discover → a "coming soon" dialog opens; Esc closes it; nothing changes.
3. Discover: search a skill with minimum proficiency 4 → only matching consultants; open one → profile with skills, assignments and requests.
4. Projects and Requests: open a project, filter requests by status → lists change.
5. Analytics → three charts with real numbers; open "Show data as a table" and cross-check one value in the SQL editor against `gold_*`.
6. `make smoke` → all 15 checks PASS against the deployed app.
7. In the workspace open the matchmaker pipeline → bronze, silver and gold graph; `select * from <schema>.silver_rejects` → 8 rows, each with a reason; `make verify-silver` → silver equals canonical.
8. `make deck` (or `make deck-pdf`) → rebuilds `docs/presentation/matchmaker.pptx` and the PDF.

## Notes
- **Skips:** none in `.sdlc/config.yaml` or the story front matter.
- **Cut by decision:** Tier 3 (utilization and time-zone overlap) and all write workflows; both are listed as next steps in the deck.
- **Known gaps:** forwarded identity header values are not fully validated for display (`KNOWN ISSUE / TODO` in `deps.py`); the pipeline does not deduplicate HR, project and request rows if the same data arrives twice under new file names; the main JavaScript bundle is large (757 kB) and not code-split.
- **Deck:** 41 slides (19 main, 13 technical deep dive, 9 backup) with the 10 real screenshots from the deployed app, rendered and checked with LibreOffice; `docs/presentation/matchmaker.pdf` is the PDF export (`make deck-pdf`). Emails were redacted in the screenshots; the presenter's own name appears on Home by choice. The ChatGPT study guide could not be read, so the deep dive draws on the repo and Databricks docs.
- **Review process:** a different model family reviewed each step, but several late fixes (Steps 3 to 9) were verified by tests, redeploy and smoke rather than a final re-review; the review loop passed the 3-round cap by developer decision in Step 3.
- **Amended during the build:** spec R3 (write actions became enabled buttons that open a dialog) and R12 (personal home) were added with the developer's approval.
- **Accepted risks:** the first production bundle is 757 kB (code-splitting is a next step); the app stops after about 24 hours on Free Edition and needs a restart before a demo.

Details: docs/plans/Matchmaker-read-analytics/

---
## Commit log   (generated from git; stop reading here)
Plan: Matchmaker-read-analytics
---
Plan: step plans, step status marks, plan-or-skip prompt, handoff

- Step plans for all 8 MasterPlan steps (only Step 1 approved).
- Step marks (todo / plan approved / done) in master-plan.md, kept equal to
  each step file's Status line; /sdlc-status checks the sync.
- /sdlc-implement-step asks whether to plan or skip when no step plan exists.
- AGENTS.md status and master-plan session log updated so a new session can
  start with /sdlc-implement-step 1.
---
Step 1: deep health endpoint and bundle resources for warehouse and volume (TDD)

Proves the deployed app reaches Lakebase, the SQL warehouse and a UC Volume, each probed independently, and puts those resources in the bundle.

**databricks.yml / app.yaml:**
- Variables for Lakebase branch/database, warehouse (looked up by name), catalog, schema; managed UC schema and volume; app resources postgres, sql_warehouse (CAN_USE), uc_securable (READ_VOLUME)
- PGHOST/PGUSER/PGDATABASE are auto-injected by the postgres resource; PGENDPOINT, WAREHOUSE_ID, VOLUME_FULL_NAME via valueFrom

**GET /api/health/deep:**
- Read-only Lakebase SELECT 1 (verified TLS), warehouse SELECT 1 (databricks-sql-connector 4.11.0), Volume listing; errors report class name only, one failure never hides the others
- Makefile validate target; ai-log entry

**Verification:**
- cd backend && uv run ruff check . && uv run pytest -q → pass, 11 tests
- databricks bundle validate -t dev → Validation OK
- bundle deploy + run → schema, volume, app created; deployed /api/health/deep → lakebase, warehouse, volume all ok; same locally against real Lakebase
- Developer hand-checks (placeholder page, deep health, warehouse stop/reload, Lakebase UI) → passed

**Deviations/findings:**
- Live deploy found two bugs unit tests missed: SDK timeouts passed to WorkspaceClient instead of Config; PGDATABASE valueFrom overrode the injected db name. Both fixed; offline client test added
- Accepted Disputes: raw asyncpg connection instead of injected session (no app engine until Step 2; probe must be independent); OpenAPI export deferred to Step 3
- Thread-starvation test skipped as disproportionate for a spike
---
Step 2: data model, deterministic generator, idempotent Lakebase seed (TDD)

Adds the seven-table schema, a fixed-seed fake dataset and a manual seed that loads it into Lakebase and grants the app role read access.

**Models and DB (models.py, db.py):**
- 7 entities in schema `matchmaker` with CHECK constraints, FK ON DELETE (join tables CASCADE, others RESTRICT), unique natural keys, indexes on FKs and filter columns
- Async engine: fresh OAuth token per new Lakebase connection, verified TLS, cold-start retry; SQLite mode for tests

**Generator and seed (generate.py, seed.py, make seed):**
- Stdlib-only deterministic data: 60 consultants (36 US, 24 India), 15 clients, 40 projects, 120 requests, 315 consultant skills, 69 assignments
- One-transaction delete-and-reload, never at startup; grants USAGE/SELECT to optional APP_ROLE

**Verification:**
- cd backend && uv run ruff check . && uv run pytest -q → clean, 46 passed
- make seed twice against Lakebase → identical counts (15/60/20/315/40/120/69)
- Lakebase queries: offices India 24 / US 36; all four request statuses; app role has USAGE and SELECT; deleting a client with projects → RestrictViolationError

**Deviations/findings:**
- Ownership changed from the plan: developer seeds and owns tables, seed grants SELECT to the app role (plan updated)
- Accepted Disputes: GRANT as quoted text (no bind params for DDL); DATABASE_URL test override kept; no engine-level/DB-side-failure tests; connection and reversed-date tests written after the code
- Deferred: consultant name-search index until Step 3 fixes the query
---
Step 3: read API and typed contract (TDD)

GET-only /api over the seeded data, with Pydantic response models, an exported OpenAPI contract and a generated typed frontend client.

**Routes (app/routers, schemas.py, filters.py, deps.py):**
- /me, /consultants (skill, min_proficiency, location, available, q, paging), /consultants/{id}, /skills, /projects, /projects/{id}, /requests (status, kind), /roadmap; /health now typed
- Filters are Pydantic query models with bounds; NUL rejected; ids and offset bounded; typed 404 and 503
- Writes to any /api path return 405 via a catch-all; sanitized 503 when the database is unavailable
- /me reads Databricks forwarded headers; labelled dev user only when DATABRICKS_APP_NAME is unset (401 when deployed with no identity)

**Contract:**
- export_openapi -> backend/openapi.json; openapi-typescript -> src/api/schema.gen.ts; typed openapi-fetch client; App.tsx uses it; `make api-types`

**Verification:**
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 240 passed
- frontend: lint, typecheck, format:check clean; npm test 7 passed
- make api-types twice -> no drift
- Local server against real Lakebase: all read routes 200 with real data, 404/422/405 as expected

**Deviations/findings:**
- Identity header validation skipped (KNOWN ISSUE/TODO comment in deps.py)
- /roadmap keeps {items} only; no per-user filtering on reads (shared directory behind Databricks Apps auth)
- Review loop went past the 3-round cap by developer decision; no final review after the last polish pass
- Not verified: deployed DATABRICKS_APP_NAME behavior (Step 5 smoke test); real database outage
---
Step 4: Tier 1 UI: discover, profile, projects, requests, roadmap (TDD)

A plain React UI over the typed read API, with filters kept in the URL and a distinct state for every way a screen can be waiting or broken.

**Pages (react-router, TanStack Query):**
- Discover (skill, min proficiency, location, availability, text search, paging), consultant profile, projects list and detail, requests (status, kind)
- Header shows /api/me with the dev user labelled; one shared Roadmap panel with disabled "Coming soon" buttons

**States (R6):**
- Loading, empty, error, stale-data notice, offline, and "warming up" for 503 or slow (>4s) requests, tracked per request; out-of-range pages offer "Back to first page"

**Backend support:**
- SPA fallback so deep links and reloads serve the app (create_app, SpaStaticFiles); /api behavior unchanged
- Local settings via backend/.env (gitignored) with a committed .env.example; CLI profile passed to the SDK explicitly

**Verification:**
- cd frontend && npm run lint && typecheck && format:check && npm test && npm run build -> clean, 52 tests
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 253 passed
- Built app served by the backend against real Lakebase: /, /projects, /consultants/5, /requests -> 200 html; /api/nope -> 404 json
- Developer hand-checks passed

**Deviations/findings:**
- Enabled TypeScript `strict` (missing from both tsconfigs; the editor showed 58 errors); fixed in QueryState types, no casts
- Deps: @tanstack/react-query 5.109.0, react-router 8.5.5; npm audit 0 vulnerabilities
- Review: two rounds (gpt-6.2-sol), all findings fixed; no third round, so the last fixes are test-verified only
- Not verified: a real browser visual pass beyond the developer's hand-checks; deployed behavior (Step 5)
---
Step 5: deploy Tier 1 and post-deploy smoke script (TDD)

Tier 1 is live in the workspace, and one command proves it works end to end.

**scripts/smoke.py + make smoke:**
- Stdlib-only; token from the CLI at run time, never printed or written; https-only Databricks Apps host, no redirects, sanitized CLI errors
- Checks health, deep health (lakebase, warehouse, volume), consultants and filter, detail, projects, open requests, roadmap, POST -> 405, forwarded identity, deep link serves the app
- Failures name the full URL and HTTP status ("no HTTP response" for transport errors)

**Makefile / README:**
- make deploy = build -> validate -> bundle deploy -> run (ordering robust under -j); Makefile loads backend/.env so no `export` is needed
- README deploy notes, including the ~24h app stop

**Verification:**
- make deploy -> validate OK, 80 files uploaded, app RUNNING, traffic switched
- make smoke against the deployed URL -> 11/11 PASS
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 280 passed; frontend lint/typecheck/format clean, 52 tests, build OK
- Developer hand-checks on the deployed app -> passed

**Deviations/findings:**
- Deploy settled assumptions: PGENDPOINT via valueFrom resolves to the endpoint path; DATABRICKS_APP_NAME is injected in every app (docs); app role reads the seeded tables
- Deployed 401-without-identity cannot be reached through the Apps proxy; covered by unit tests
- Smoke script was written before its tests (no true red run); mutation check used instead
- Review fixes after round 1 were not re-reviewed (deadline); /api/me vs CLI user comparison skipped
---
Step 6: Tier 2 extracts, Lakeflow SQL pipeline and silver verification (TDD)

Four deliberately messy departmental files are consolidated by a bundle-managed Lakeflow pipeline, and a check proves silver equals the canonical dataset.

**Extracts (app/extracts.py, make extracts / upload-extracts):**
- HR roster CSV, project/PSA JSON lines, skills survey CSV (1-10 scale, name variants, stale duplicates), request log CSV (two date formats, planted unknown requester/expert rows); deterministic, with expected reject and stale-row stats
- A pure-Python reference normalizer is the executable spec of the SQL (round-trip test)

**Pipeline (pipelines/matchmaker, databricks.yml):**
- Serverless bundle pipeline: bronze via Auto Loader, silver with expectations and silver_rejects (unknown_requester/expert/skill, bad_timestamp), three gold tables
- Schema grants give the app service principal USE_SCHEMA and SELECT

**Verification (scripts/verify_silver.py, make pipeline / verify-silver):**
- Compares silver to generate() by natural keys through the warehouse; fails on orphan or extra rows, checks (request_id, reason) pairs and the observed stale-row count; schema bound with IDENTIFIER(:schema)

**Verification run:**
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 336 passed
- make deploy, make upload-extracts, make pipeline -> all flows COMPLETED (twice)
- make verify-silver -> silver equals canonical (60/20/315/15/40/69/120), silver_rejects 8, stale rows dropped 477 of 477, gold sums 120
- Developer hand-checks -> passed

**Deviations/findings:**
- First deploy rejected the single-star glob (now **); upload needed fs mkdirs first
- Survey duplicates differ in rating and years as well as date (plan text updated); unknown_skill reject is defensive and not exercised by the generated data
- Review round 1 fixes were verified by the live run, not re-reviewed (deadline)
---
Step 7: analytics API over the SQL warehouse and Analytics page (TDD)

Three analytics endpoints read the pipeline's gold tables through the SQL warehouse, and an Analytics page charts them.

**Backend (warehouse.py, routers/analytics.py):**
- Allow-listed gold tables, schema bound via IDENTIFIER(:schema), dedicated 4-thread pool with connector timeouts; one fakeable boundary
- /api/analytics/skill-coverage, /demand-supply, /collab-flow with constrained Pydantic models; cold, slow, failing or malformed warehouse data -> sanitized 503 "Warehouse unavailable"
- OpenAPI and TypeScript types regenerated

**Frontend (features/analytics, recharts 3.11.3):**
- Three charts with a caption below each, summaries, a data-table fallback and loading/empty/error/warming states; Analytics nav link
- Shared fix: a persistent 503 now ends in an "unavailable" message with a Try again button instead of warming forever

**Verification:**
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 426 passed; frontend lint/typecheck/format clean, 63 tests, build OK; npm audit 0 vulnerabilities
- make deploy + make smoke against the deployed app -> 14/14 PASS, including analytics via the app identity (skill coverage 40 rows; demand/supply 20 skills = 120 requests; collab flow 16 flows = 120 requests)
- Developer hand-checks -> passed

**Deviations/findings:**
- Tier 3 (utilization, time-zone overlap) cut by decision; goes in the deck as next steps
- "Show data as a table" kept under each chart (accessibility, SQL cross-check)
- Review round 1 fixes were verified by tests, mutation checks and a redeploy + smoke, not re-reviewed (deadline)
- Not verified: browser visual pass; long warehouse outage timing
---
Step 9: personal Home, seeded identity and in-place coming-soon actions (TDD)

You now land on your own page, and the actions the app cannot do yet sit where they would go and open a "coming soon" dialog.

**Seeded identity (no personal data in git):**
- SEED_ME_NAME / SEED_ME_EMAIL come from the gitignored backend/.env and rename generated consultant 60 only, so every count is unchanged; seed, extracts and verify_silver share the same value, validated and never echoed

**GET /api/me/profile:**
- The caller's email (from the forwarded identity, validated) matches a consultant; returns skills, assignments, requests sent and received, pending counts, and allocation (current, capacity, 12-month timeline, as_of); 404 with a friendly message when unmatched

**Home page and dialogs:**
- Home at /, Discover at /discover; at-a-glance cards, tables and an allocation chart with a data-table fallback
- ComingSoonButton opens a native dialog (text from /api/roadmap) for Request a session, Accept, Decline and Update my skills; the Roadmap side panel is removed; writes are still 405

**Verification:**
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 491 passed; frontend lint, strict tsc, format clean, 88 tests, build OK; npm audit 0
- make seed, extracts + upload, pipeline full refresh, make verify-silver -> silver equals canonical (counts unchanged)
- make deploy + make smoke -> 15/15 PASS including my_profile (7 skills)
- Developer hand-checks -> passed

**Deviations/findings:**
- Spec R3 amended (enabled buttons that open a dialog, not disabled) and R12 added, by developer decision; design.md updated
- Process env vars override .env (standard precedence); /me/profile returns all received requests and Home filters open ones
- Review round 1 fixes were verified by tests, a redeploy and smoke, not re-reviewed (deadline)
- Not verified: real-browser dialog focus and layout beyond the developer's hand-checks
---
Step 8: presentation deck with technical deep dive (placeholders for screenshots)

A 33-slide deck for non-technical stakeholders, with a technical deep dive for the layer-by-layer questions, built from one editable content file.

**Deck (scripts/build_deck.py, deck_content.py, make deck):**
- Main (13 slides): problem, goals, how it works, how I worked, four decisions with options and tradeoffs, walkthrough, what was cut, next steps
- Technical deep dive (13 slides): system design, live request path, data path, data models by stage (app tables, raw files, bronze, silver, gold, API shapes), Databricks features and why, why these choices, UI components, API design
- Backup (7 slides): pipeline and screens, security and testing, review loop in numbers, where AI helped vs where I intervened, requirements R1-R12
- Speaker notes with likely naive questions on every slide; docs/ai-log.md gains rows for Steps 2-9

**Verification:**
- cd backend && uv run ruff check . && uv run pytest -q -> clean, 517 passed (deck tests tie slides to the real models, SQL and OpenAPI; R1-R12 and every cut item named; no email-like text)
- pptx skill validate.py -> passed; python-pptx 1.0.2 added as a dev dependency

**Deviations/findings:**
- The 10 screenshots are placeholders until taken from the deployed app (docs/presentation/screenshots/README.md lists them; no email visible); rebuild with make deck
- Not rendered in a real PowerPoint/LibreOffice yet; layouts checked with an approximate renderer
- The developer's ChatGPT study guide could not be read (share link loads blank); the deep dive uses the repo and Databricks docs
- Developer to review the new ai-log rows; the review round for the last wording fixes was not repeated
---
Step 8 follow-up: real screenshots, readable screenshot slides and PDF export

The deck now carries the ten real screenshots from the deployed app, checked in a real renderer, with a PDF export.

**Deck (scripts/build_deck.py, deck_content.py):**
- 41 slides: 19 main, 13 technical deep dive, 9 backup. Screenshot slides use one large, cropped image with callouts, so the text on screen is legible; crops are cut before embedding so hidden pixels are not in the file
- `make deck-pdf` exports docs/presentation/matchmaker.pdf (LibreOffice); label split on the UI slide fixed

**Screenshots (docs/presentation/screenshots/):**
- Ten PNGs from the deployed app. Emails were redacted with gray bars (header, profile line) and the schema name carrying the username was redacted in 10-silver-rejects; the presenter's own name on Home is kept by choice

**Verification:**
- cd backend && uv run ruff check . && uv run ruff check ../scripts && uv run pytest -q -> clean, 525 passed
- Rendered with LibreOffice and viewed: no overflow or overlap, screenshots legible; text scan of the PDF, the deck text and notes, and all tracked files found no email or username

**Deviations/findings:**
- The ChatGPT study guide could not be read; the technical section uses the repo and Databricks docs
- Developer still to read the new docs/ai-log.md rows
---
Story complete: mark master plan complete and refresh AGENTS.md status

Steps 1-9 are done and deployed; the deck has real screenshots and a PDF. Open items (identity-header validation, pipeline dedup, bundle size, ai-log read-through) are listed in AGENTS.md and pr.md.
