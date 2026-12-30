# Step 8: Presentation deck
Requirements: R11      Mechanical: yes
Status: ✅

## What changes
- `docs/presentation/matchmaker.pptx` (built with the pptx skill) plus `docs/presentation/screenshots/`. Main slides: goals; my process; primary decisions (options, tradeoffs, choice and why: read-only scope, departmental vs regional sources, Lakebase + warehouse split, SQL pipeline, tiering); screenshots with a short walkthrough of the persona finding an expert; what was cut and recommended next steps (write workflows, AI/BI dashboard, Genie, cross-system joins, auth). Backup slides: UI component map, ERD, API surface, pipeline layers. Where AI helped and where I intervened comes from `docs/ai-log.md`.
- Screenshots come from the deployed app. The app sits behind workspace login, so you take or approve them; I will not sign in for you.

- **Updated since the plan was first written (Steps 1-9 are done and deployed):**
  - *Content covers what was built, not what was planned:* Tier 1 (Home, Discover, profile, Projects, Requests, in-place "coming soon" actions), Tier 2 (four messy extracts -> bronze/silver/gold, silver_rejects, three analytics), cut: Tier 3 (utilization, time-zone overlap) and the write workflows; honest known issues (forwarded-header validation TODO, query models skipped, last review fixes verified by tests and smoke rather than re-reviewed).
  - *Main deck about 13 slides, readable by a non-technical person in under 10 minutes:* 1 title and one-line pitch; 2 the problem (islands); 3 goals and what "done" meant; 4 how it works in one picture (people -> app -> data); 5 how I worked (plan, build, review loop with a different model family, AI vs me); 6-9 four decisions with options, tradeoff, choice and why (read-only scope; departmental source split instead of regional; Lakebase for people data plus SQL warehouse for analytics; SQL pipeline with a proof that cleaned data equals the original); 10-11 walkthrough with screenshots (finding an expert; Home and analytics); 12 what I cut and why; 13 next steps. Backup: UI component map, ERD (7 tables), API surface, pipeline layers, security and testing, the review loop numbers.
  - *Where AI helped and where I intervened:* a slide plus a backup table, drawn from `docs/ai-log.md`. The implementer first adds the missing rows for Steps 2-9 from each step file's Implementation log (real examples: deploy-time bugs that unit tests missed, the SPA deep-link 404 and the missing strict TypeScript flag caught by review or by you, the privacy decision to seed your identity from a gitignored file, and which reviewer findings were disputed or skipped); you review those rows before they are used.
  - *Build method:* `scripts/build_deck.py` (python-pptx, via the pptx skill) writes the .pptx from one content file, so text can be edited and the deck rebuilt. A screenshot that is not in `docs/presentation/screenshots/` yet shows a grey placeholder box naming the shot it needs, so the deck is complete and reviewable before you take the pictures.
  - *Screenshots (you take them from the deployed URL, I will not sign in):* 01-home, 02-allocation-chart, 03-coming-soon-dialog, 04-discover-search, 05-consultant-profile, 06-projects, 07-requests, 08-analytics, 09-pipeline-graph, 10-silver-rejects. They show fictional data plus your own name on Home. Developer decision (2026-12-29): committing them with the deck is fine, including the developer's name on Home.
  - *Implementer:* the regular implementer, not the light one: the deck is synthesis, not a mechanical edit.

- **Amended 2026-12-29 (developer request): a TECHNICAL DEEP DIVE section between the main deck and the backup.** The assignment asks for a non-technical presentation and for answers on every layer (UI components, data model and entity relations, API design). The deck is now three parts: Main (about 13 slides, non-technical), Technical deep dive (about 12 slides), Backup. The deep dive covers: system design (one architecture diagram: browser -> Databricks App with React and FastAPI -> Lakebase, SQL warehouse, Unity Catalog volume; the bundle deploys it all); two data flows (live request path from click to chart; pipeline path from messy files to charts); data models at each stage (the app's 7-table relational model in Lakebase; raw files; bronze raw strings; silver cleaned entities and rejects; gold aggregates; the shapes the API returns); the Databricks features used and why (Free Edition limits, Apps, Lakebase, SQL warehouse, Unity Catalog schema/volume/grants, Lakeflow Declarative Pipelines with Auto Loader and expectations, Declarative Automation Bundles, CLI and OAuth); why those choices and not the alternatives; UI components; API design. The ERD and pipeline-layer backup slides move into the deep dive. Facts come only from the repo and Databricks docs (the developer's ChatGPT study guide could not be read: its share link loads blank); the developer can paste it later and anything it covers that the deck lacks is added. Tests check each stage slide against the real code (table names vs the SQLAlchemy models, bronze/silver/gold names vs pipelines/matchmaker/*.sql, API route count vs openapi.json).

## Policies that apply
karpathy/{goal-driven-execution, think-before-coding}
Look first: deck is explainable, covers the required decisions and tradeoffs, and matches the deployed screenshots.

## Verification
- `uv run python scripts/build_deck.py` builds `docs/presentation/matchmaker.pptx` with no errors; rendered to images (LibreOffice or the pptx skill's renderer) every slide is checked for overflow and legibility; a test (or script check) asserts the main and backup sections exist, every requirement R1-R12 and each cut item is named, and each screenshot slot is either a real file or a labelled placeholder.
- File opens and has the main and backup sections; every requirement R1-R10 and each cut item appears; every screenshot is from the deployed URL; a pass checks text for overflow and legibility.

## Functional checks (for the developer to try by hand)
1. Present the main deck in under 10 minutes to yourself: does a non-technical person follow it?
2. Answer the backup-slide questions aloud: components, ERD, API, pipeline.
3. Open the deployed app next to the deck: every screenshot matches.

Approved: 2026-12-29

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results: `cd backend && uv run python ../scripts/build_deck.py` -> 33 slides (13 main, 13 technical, 7 backup); ruff clean, 517 tests pass (14+ deck tests: sections, R1-R12 and cut items named, notes on every slide, stage slides equal the real models/SQL/OpenAPI, no email-like text, text fit and margins); python-pptx 1.0.2 (dev dependency); pptx skill `validate.py` passed. Not verified: no real renderer (LibreOffice/poppler not installed, no PowerPoint check yet); the implementer drew approximate renders and looked at most slides.
- Review findings and rounds (reviewers gpt-6.2-sol, implementer Sonnet): deck round 1 fixed: missing cut (cross-system joins), privacy wording (all data fictional; the presenter's own name appears on Home; screenshot checklist says no email visible), identity claims, backup precision, honesty about process, jargon on main slides. Technical deep dive added by developer request (system design, two data flows, data models by stage, Databricks features and why, UI, API); review round fixed slides 15, 18, 19, 21, 26 and 30 against the code. No further review after the last wording fix.
- Disputes: `deck_fit.py` text-fit estimator kept as a cheap structural check (approximation, not a renderer).
- Changes requested by the developer: technical deep dive section (amended plan); open items at commit time: the 10 screenshots (placeholders in the deck until taken; take them from the deployed app with no email visible, then `make deck`), a real-renderer visual check, and the developer's read of the new docs/ai-log.md rows.
- Changes requested by the developer:
