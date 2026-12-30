---
kind: story
branch: Matchmaker-read-analytics
story_id:
epic:
epic_step:
skip: []
---
# MasterPlan: Matchmaker-read-analytics
Status: approved

## Summary
A read-only Skill & Knowledge Matchmaker on Databricks Free Edition: Lakebase-backed discovery app (Tier 1), Lakeflow pipeline over four departmental extracts with warehouse analytics (Tier 2), stretch analytics (Tier 3), and a customer-style deck. See `intent.md`, `design.md`, `spec.md`.

## Goals and non-negotiables
- Deployed on Free Edition as one app, everything in the DAB; no write endpoints; no secrets committed.
- Tier 1 deployed before Tier 2 starts. Deck work starts Wed midday at the latest; undeployed work is cut.
- Every step ships its own tests and logs notable AI-vs-me decisions in `docs/ai-log.md`.
- I (the developer) can explain every layer; each step ends with a short "explain it" note in the session log.

## Steps
Marks: ☐ not planned yet · 📝 step plan approved (ready to build) · ✅ done (committed)
1. ✅ **Workspace + permissions spike**  (requirements: R4, R7)
   - Change: hand-done setup (Free Edition signup, install CLI, `databricks auth login`, create Lakebase project; I guide each action). Fill bundle variables; reference the existing warehouse by name; deploy a throwaway app version that proves: app identity reads a Lakebase table, queries the warehouse, pipeline can read a Volume, local dev reaches Lakebase.
   - Verify: `databricks current-user me`; `bundle validate -t dev` and `deploy` output; spike results written to session log (fall back to local Postgres if local Lakebase fails).
2. ✅ **Data model, canonical generator, Lakebase seed**  (requirements: R1, R2)
   - Change: 7 SQLAlchemy models in schema `matchmaker`; deterministic generator (~60 consultants, ~15 clients, ~40 projects, ~120 requests); `make seed` (manual, idempotent); Lakebase connect hook with token refresh.
   - Verify: tests (generator deterministic, constraints hold, seed idempotent); `make seed` against Lakebase shows expected row counts.
3. ✅ **Read API + typed contract**  (requirements: R1–R5)
   - Change: GET routers (`/health /me /consultants /consultants/{id} /skills /projects /requests /roadmap`), `current_user` dependency, 405 on writes, OpenAPI export, generated TS types and typed client.
   - Verify: `uv run pytest -q` (real app on SQLite, status codes and full bodies); `uv run ruff check .`; `npm run gen:api && npm run typecheck`.
4. ✅ **Tier 1 UI**  (requirements: R1, R2, R3, R6)
   - Change: router + layout, TanStack Query, Discover, Consultant, Projects, Requests pages, Roadmap panels with disabled buttons, loading/empty/error/warming states.
   - Verify: `npm run lint && typecheck && format:check && npm test`; manual walk-through locally against real Lakebase.
5. ✅ **Deploy Tier 1 + smoke script (GATE)**  (requirements: R7)
   - Change: finish bundle (app resources, env, sync of `backend/static`), `make deploy`, post-deploy smoke script hitting the deployed endpoints.
   - Verify: real CLI output for validate/deploy/run; smoke script passes against the deployed URL; app opens from Compute > Apps. Tier 2 starts only after this.
6. ✅ **Tier 2: extracts + Lakeflow pipeline**  (requirements: R8)
   - Change: renderer writes four messy extracts (HR, project/PSA, skills survey, requests) to a UC Volume; bundle-managed Lakeflow SQL pipeline (bronze, silver with expectations and `silver_rejects`, gold x3); grants.
   - Verify: pipeline run succeeds from the bundle; test proves silver equals canonical; reject and expectation counts visible; gold tables queryable in the warehouse.
7. ✅ **Tier 2: analytics API + page; Tier 3 if time**  (requirements: R9, R10)
   - Change: warehouse query layer (fake at the boundary in tests), three `/analytics/*` endpoints, Analytics page with three charts, redeploy. Tier 3 (utilization, time-zone overlap) only if ahead of the Wed cutoff; otherwise recorded as next steps.
   - Verify: tests; regenerate types; smoke script extended to analytics and passes on deploy.
8. ☐ **Presentation deck**  (requirements: R11)  [mechanical]
   - Change: `.pptx` in `docs/presentation/` from the plans and `docs/ai-log.md`: goals, process, decisions with options and tradeoffs, screenshots from the deployed app, next steps, plus backup slides (UI map, ERD, API, pipeline).
   - Verify: file opens; every spec requirement and cut item is represented; screenshots are from the deployed app.
9. ✅ **Personal home, seeded identity, in-place coming-soon actions**  (requirements: R3 amended, R12)  [built before Step 8; the deck is last]
   - Change: seed the signed-in developer from `backend/.env` onto one existing consultant (no personal data in git); `GET /api/me/profile`; Home page (skills, projects, requests sent and waiting, allocation over time); Discover moves to `/discover`; replace the Roadmap panel with in-place buttons that open a "coming soon" dialog.
   - Verify: backend and frontend checks; `make seed` + extracts + pipeline + `verify-silver` still equal canonical; `make deploy` + `make smoke` including the profile check; hand-check on the deployed app.

## Session log
- 2026-12-28: planning only. Decisions: regions replaced by departmental split after checking Koantek's site (two offices); tiers and Wed deck cutoff added after spec critic review.

- 2026-12-28 (handoff): planning complete and committed. Step plans written for all 8; only Step 1 approved (📝). Workflow tweaks made in this project and in the basic-sdlc template: `/sdlc-implement-step` asks to plan or skip when no step plan exists; step marks ☐/📝/✅ kept in sync with each step file's `Status:`.
  - Start tomorrow with `/sdlc-implement-step 1` (fresh session is fine; `AGENTS.md` Status has the context). First real test of the mark flow: after approval/commit check that `/sdlc-status` reports no mark mismatch.
  - Before starting: have an email for Free Edition signup (Google/Microsoft sign-in works); Homebrew is present. CLI not installed; no workspace yet.
  - After the spike, re-check Steps 2-8 against its findings (local Lakebase access, bearer-token smoke test, warehouse and Volume grants) and amend them in this log.
  - Open item: tell the developer the Wednesday-midday deck cutoff when Tier 1 is not yet deployed by Tuesday night.
- 2026-12-29 (amendment, approved by the developer the same day): added Step 9 above, to be built before the deck. Changes spec R3 (write controls become enabled buttons that open a coming-soon dialog instead of being disabled; the Roadmap side panel is removed, `/api/roadmap` stays) and adds R12 (personal home). Developer chose: seed from `.env`, remove panel but keep endpoint, Home at `/` with Discover at `/discover`, build now.

Approved: 2026-12-28
