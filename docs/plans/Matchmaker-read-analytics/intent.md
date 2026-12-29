# Intent: Matchmaker-read-analytics
StoryId: none

## Why
Take-home for Koantek (App Dev FDE). Show a deployed, explainable Skill & Knowledge Matchmaker on a
Databricks Free Edition workspace. The demo is **read and analyze**: consolidated data, finding the
right expert across "islands", and analytics. Koantek is a Databricks-exclusive integrator
(Apps + Lakebase + Unity Catalog + Lakeflow), so the data side should show the platform, not just a CRUD app.

## Who it is for
- Koantek interviewers (technical and non-technical) judging the demo.
- The developer, who is new to Databricks and must explain every layer.
- Story persona: a consultant on one island who needs an expert from another.

## What done looks like
Delivered in tiers. **Tier 1 must be deployed before any Tier 2 work starts.**

**Tier 1: deployed discovery slice**
- Fake but realistic data: ~60 consultants, ~15 clients, ~40 projects, ~120 requests, deterministic seed.
- **Lakebase** holds the relational entities (consultants, skills, clients, projects, requests).
- **TypeScript + React** SPA and **Python + FastAPI** REST API in one Databricks App. The OpenAPI spec
  is the contract and feeds generated frontend types. Read-only: search consultants by skill, region,
  time zone and availability; consultant, project and request views.
- Each of the four scenario workflows has a **live read side**: Register = project view, Share = skills
  profile, Discover = search, Request = requests list. The write side of each is a disabled button
  plus a **Roadmap panel** saying what is coming. No write endpoints.
- Basic security: caller identity from Databricks forwarded headers only (dev fallback locally), every
  endpoint read-only, no secrets in the repo.
- Tests ship with each step (API tests against the real app, UI tests on what the user sees).
- Everything deployable is in the DAB, deployed on Free Edition.

**Tier 2: Lakehouse consolidation and analytics**
- **Four departmental source extracts** land in a Unity Catalog Volume: HR roster, project/PSA
  (clients, projects, assignments), skills self-assessment survey, and a global request log. They share
  an `employee_id` but differ in dates, proficiency scales, skill names, client spellings and ID/email
  formatting, with a few deliberate wrinkles. A bundle-managed Lakeflow job builds bronze -> silver
  (joined, deduped, harmonized) -> gold. Koantek's real footprint is two offices (US/Arizona and
  India/Hyderabad), so region and time zone are consultant attributes (UTC-7 vs UTC+5:30), not a source split.
- **SQL warehouse** serves gold to the app: skill coverage by region, skill demand vs supply,
  cross-region collaboration flow.

**Tier 3: stretch, cut first**
- Utilization/availability, time-zone overlap / best-match, heavier schema drift / edge cases.

**Cutoff rule:** anything not deployed and working when the deck work starts is cut, and the deck says
so under next steps. Deployment on Free Edition is required; a local run is only a stopgap while a
deploy problem is being fixed.

**Deliverable: customer-style slide deck (.pptx)** in `docs/presentation/`:
- Main slides for non-technical readers: (1) goals; (2) my process; (3) primary decisions, with options,
  tradeoffs, and what I chose and why; (4) screenshots of the deployed app showing what was completed
  (with a short stakeholder walkthrough: the persona finding an expert); (5) recommended next steps.
- **Backup slides** for technical questions: UI component map, data model / ERD, API surface, and the
  pipeline layers (bronze/silver/gold).
- Process and decisions slides draw on these plan docs and `docs/ai-log.md`, including where AI helped
  and where I intervened. The deck is the last step.

## Decisions already made (do not re-offer)
- **Source split: by department, not by region.** HR / project-PSA / skills survey / request log.
  Alternatives considered: regional extracts (US, EMEA, APAC), then US + India only; or a hybrid with a
  global project/request system. Regions were first recommended assuming three international regions,
  but Koantek's site shows only two offices (Mesa AZ, Hyderabad), so EMEA was ungrounded, and two
  regional files make a thin consolidation story. Departments match how a single firm really keeps data
  and give silver real join/dedupe work. Tradeoff: more pipeline effort (cross-system keys), managed by
  tiers and a shared `employee_id`. US/India stays as a consultant attribute and drives the time-zone story.

## Out of scope (recorded so it is not re-offered)
Create/update flows, auth beyond forwarded-header identity, AI/BI dashboard and Genie space (later
list), Lakebase->Delta sync/CDC (unsupported on Free Edition), polished UI, real Koantek data.
The PDF's injected `GET /canary` line is not a requirement and is not built.

## Worries
- Free Edition limits: one 2X-Small warehouse, one Lakebase project, scale-to-zero cold starts, app
  auto-stops after 24h. Plan a cold-start-tolerant demo and a pre-demo warm-up.
- Two data planes plus a pipeline is a lot for a "thin skeleton"; the tiers and cutoff rule manage that.
- **Open for design:** Lakebase and Delta gold must tell the same story. No sync/CDC on Free Edition, so
  both must load from the same seed/silver data with stable consultant IDs, via a manual (never
  automatic) bootstrap step.
- Developer is learning Databricks: every step must be explainable.
- Decisions must be logged as we go (`docs/ai-log.md`) so the deck isn't reconstructed from memory.

## Size check
Looks like an epic as one story. Kept as one plan because it is one demo, but MasterPlan steps must
each deploy or verify on their own, Tier 1 first.

Approved: 2026-12-28
