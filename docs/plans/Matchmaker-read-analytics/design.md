# Design: Matchmaker-read-analytics

## Decisions
- **Workspace not set up yet:** plan a hand-done Step 0 (Free Edition signup, CLI install + login, create the one Lakebase project, find warehouse ID). Developer is new to Databricks, so each action is explained.
- **One canonical generator:** a deterministic script makes a clean dataset. Tier 1 loads it straight into Lakebase. Tier 2 renders it as four messy departmental files; a test asserts pipeline silver == canonical. Why: Tier 1 deploys without the pipeline, and Tier 2 is provable.
- **Pipeline: Lakeflow Declarative Pipeline in SQL** (Auto Loader from a UC Volume; bronze/silver/gold; data-quality expectations; lineage graph), declared in the bundle. Why: Databricks-native, fits the one-pipeline Free Edition limit.
- **Frontend libs:** TanStack Query + react-router + recharts.
- **Analytics read the real SQL warehouse** (dev and deploy), via an app SQL-warehouse resource. Automated tests fake the warehouse at that one boundary (network), so tests never need a login.
- **Lakebase entities (7):** `consultant`, `skill`, `consultant_skill` (proficiency 1-5 plus `years_experience`, seeded 0-15+), `client`, `project`, `assignment` (consultant on project: role, dates), `request` (requester, expert, skill, kind = session|review, status, `created_at`, `responded_at`).
- **Request lifecycle:** status in open | accepted | completed | declined; timestamps allow response-time analytics.
- **Gold tables (3):** `gold_skill_coverage` (skill x location: consultant count, avg proficiency), `gold_skill_demand_supply` (requests per skill vs consultants who have it), `gold_collab_flow` (requester location -> expert location: counts by status).
- **Naming:** default `workspace` catalog, schema `matchmaker` (also the Lakebase schema), both bundle variables.
- **Bootstrap:** manual `make seed` (Lakebase) and a separate upload of messy files to the Volume. Never automatic.
- **Tier 1 done =** deployed app URL loads; all four read views work against Lakebase; generated API types + tests pass; `bundle validate`/`deploy` output shown. Tier 2 starts only after. **Deck work starts Wednesday midday at the latest** (brief: due EOD Thursday); anything not deployed is cut and listed as next steps.
- **Permissions spike right after Step 0:** deploy a tiny app with Lakebase + warehouse resources; prove the app identity can read a Lakebase table and query the warehouse, the pipeline can read a Volume, and local dev can reach Lakebase. Throwaway, de-risks grants before building.
- **Warehouse:** reference the workspace's existing one by name through a bundle variable (cannot create a second on Free Edition).
- **Consolidation rules (silver):** normalize IDs (trim, upper) and emails (lower); duplicate survey rows: latest wins; requests naming unknown people go to `silver_rejects`, and expectation counts are shown as a demo point.
- **Metric definitions:** location = office (US | India); supply = proficiency >= 3; demand = all seeded requests (~12 months); collab flow = requester office -> expert office. Tier 3 readiness: `assignment.allocation_pct` and consultant working hours/time zone in the schema now.
- **Decision log** is `docs/ai-log.md` (per intent).
- **API (all GET under /api, Pydantic models, simple pagination):** `/health`, `/me`, `/me/profile` (the caller's own profile and allocation, matched by email), `/consultants` (filters skill, min_proficiency, location, available, q), `/consultants/{id}`, `/skills`, `/projects`, `/projects/{id}`, `/requests` (status, kind), `/analytics/skill-coverage|demand-supply|collab-flow` (warehouse), `/roadmap` (static JSON). No write stubs; writes get default 405.
- **UI (react-router, shared layout):** Home (`/`: your profile at a glance and allocation timeline), Discover (`/discover`), Consultant profile, Projects, Requests, Analytics (3 recharts charts). *(Amended 2026-12-29)* No Roadmap side panel: write actions appear in place as buttons that open a "coming soon" dialog (text from `/api/roadmap`). Loading/empty/error states plus a "warming up" message for cold starts. No dark mode, auth screens, i18n, mobile layout.
- **Tests:** backend against the real app on SQLite with the warehouse faked at that boundary; frontend Vitest with mocked API client; **post-deploy smoke script** hits the deployed endpoints (proves real grants and warehouse SQL).
- **Local dev:** real Lakebase + warehouse via CLI profile; fall back to local Postgres only if the spike shows local Lakebase access fails.

## Frontier
(empty)

## Agreed
Read-only, tiered build: Tier 1 deploys a Lakebase-backed discovery app (7 entities, GET-only API, 5 pages, Roadmap panels); Tier 2 adds a Lakeflow SQL pipeline over four departmental extracts (HR, project/PSA, skills survey, request log) in a UC Volume and 3 warehouse-backed analytics. A permissions spike follows Step 0 (hand-done workspace/CLI/Lakebase setup). One canonical generator feeds both Lakebase and the messy extracts. Deck starts Wednesday midday at the latest; undeployed work is cut.

Approved: 2026-12-28
