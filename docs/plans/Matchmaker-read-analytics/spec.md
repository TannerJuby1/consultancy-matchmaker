# Spec: Matchmaker-read-analytics

## Problem
Koantek consultants work on isolated engagements. The take-home needs a deployed, explainable Skill & Knowledge Matchmaker on Databricks Free Edition that consolidates scattered data and lets people find experts and see analytics. Writes are out of scope.

## Solution
One Databricks App (React + TS, FastAPI) reading Lakebase for entities and a SQL warehouse for gold analytics, built by a Lakeflow SQL pipeline over four departmental extracts. All defined in a DAB. A customer-style deck documents it. See `design.md`.

## Requirements
### R1. Discovery (Tier 1)
- Given seeded data, when a user filters consultants by skill, min proficiency, location, availability or text, then only matching consultants return with their skills and location.
- Given a consultant id, when opened, then the profile shows skills (proficiency, years), assignments, and requests. Unknown id returns 404.
### R2. Projects and requests views (Tier 1)
- Given seeded data, when a user opens Projects or Requests, then lists (with detail for projects) show; requests filter by status and kind.
### R3. Read-only with Roadmap
- Given any page, then each write action appears in place as a clearly labelled button that opens a "coming soon" dialog and changes nothing, `/api/roadmap` lists the planned actions, and any POST/PUT/PATCH/DELETE to `/api/*` returns 405. *(Amended 2026-12-29: was "write controls are disabled"; no Roadmap side panel.)*
### R12. Personal home (added 2026-12-29)
- Given a signed-in user whose email matches a consultant, when Home opens, then it shows their skills, projects, requests sent and requests waiting for them, current allocation and an allocation timeline; the seeded developer identity comes from `backend/.env`, never from git. Given no match, then a clear "no profile yet" state, and `/api/me/profile` returns 404.
### R4. Identity and security
- Given forwarded Databricks headers, when `/api/me` is called, then it returns that user; locally it returns a clearly labelled dev user. No secrets, tokens or `.databrickscfg` committed.
### R5. Typed contract
- Given any API change, then `backend/openapi.json` is re-exported and `src/api/schema.gen.ts` regenerated; the frontend uses only the typed client; typecheck passes.
### R6. States
- Given loading, empty, error or a cold database/warehouse, then each page shows a distinct, readable state.
### R7. Deployment (Tier 1 gate)
- Given the bundle, when `databricks bundle validate -t dev` and `deploy` run, then the app is reachable in the workspace and a post-deploy smoke script passes against it. Real command output is shown.
### R8. Consolidation pipeline (Tier 2)
- Given four messy extracts in a Volume, when the pipeline runs, then bronze, silver and gold build; IDs/emails normalize; latest survey wins; unmatched requests land in `silver_rejects`; and silver equals the canonical dataset (test).
### R9. Analytics (Tier 2)
- Given gold tables, when the analytics endpoints are called, then skill coverage by office, demand vs supply (supply = proficiency >= 3), and requester->expert office flow return and render as charts.
### R10. Tier 3 (stretch, cut first)
- Utilization/availability and time-zone overlap, using `allocation_pct` and working hours already in the schema.
### R11. Presentation
- Given the deployed app, then `docs/presentation/*.pptx` has goals, process, decisions with options/tradeoffs, screenshots, next steps, plus backup slides (UI map, ERD, API, pipeline). Built last.

## Decisions
See `design.md` Decisions (all of them apply).

## Latitude
Chart styling, table layout, copy, column names beyond the entities listed, file/folder layout inside the rules, seed volumes within the intent's ranges.

## Testing decisions
Per `design.md`: real-app backend tests on SQLite with a faked warehouse; Vitest with mocked client; post-deploy smoke script; the permissions spike proves grants. Every step ships its own tests.

## Out of scope
Any create/update flow, login screens, AI/BI dashboard, Genie, Lakebase->Delta sync, real Koantek data, UI polish, `GET /canary` (not a requirement).

## Risk profile
- Packs that apply: karpathy, tdd, security, react, fastapi (plus core `tests-in-the-step`, `no-secret-leakage`)
- Stakes: curator said **high** (deployment, identity/security, data access, analytics correctness). Planner's note: data is fake and no real PII is involved, so real-world stakes are closer to **medium**; the genuine risk is deployment and permissions, covered by the spike and smoke script. Reviews should still apply the full packs.
- Concerns no policy covers: Databricks/Lakebase/warehouse permissions, pipeline data-quality correctness, metric-definition validity. Covered by the permissions spike, the silver==canonical test, and the metric definitions in `design.md`.

Approved: 2026-12-28
