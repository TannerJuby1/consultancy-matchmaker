# Step 6: Tier 2 extracts + Lakeflow pipeline
Requirements: R8      Mechanical: no
Status: ✅

## What changes
- `backend/app/extracts.py` + `make extracts`: render the canonical data into four messy departmental files: HR roster (CSV), project/PSA (JSON lines), skills survey (CSV, 1-10 scale, skill-name variants, duplicate rows), request log (CSV, mixed date formats, some unknown requester/expert). Generator also reports the expected reject and duplicate counts. `make upload-extracts` copies them to the UC Volume (manual).
- `pipelines/matchmaker/*.sql` (Lakeflow Declarative SQL): bronze via Auto Loader, silver (normalized ids/emails, latest survey wins, harmonized scales and dates, expectations, `silver_rejects`), gold x3 (`gold_skill_coverage`, `gold_skill_demand_supply`, `gold_collab_flow`). Bundle `pipeline` resource; app `uc_securable` SELECT on gold tables.
- `scripts/verify_silver.py`: queries silver through the warehouse and compares to the canonical dataset.

- **Decisions (from Steps 1-5 and the docs):**
  - *Where tables live:* in dev mode the bundle prefixes the schema (`workspace.dev_tannerjuby1_matchmaker`), so the pipeline's target `schema` is the bundle-managed schema resource, and nothing hardcodes `workspace.matchmaker`. The warehouse query layer (Step 7) derives catalog.schema from the existing `VOLUME_FULL_NAME`.
  - *App access to gold:* the docs say a table-level `uc_securable` needs the table to exist at deploy time, which a pipeline has not created yet. Instead, grant the app's service principal `USE_SCHEMA` and `SELECT` on the bundle schema (schema `grants`, with the app's `service_principal_client_id`); verified during the build with `bundle validate`.
  - *One pipeline only* (Free Edition: one active pipeline per type); serverless; SQL files under `pipelines/matchmaker/`; the Volume path arrives through pipeline `configuration`, not hardcoded.
  - *Lossless extracts, so silver can equal canonical:* survey proficiency is 1-10 (`2p-1` or `2p`, silver maps back with `ceil(x/2)`); skill-name variants (case, spaces, hyphens) normalize through a small alias lookup; ids vary in case and whitespace; request dates come in two formats; duplicates differ in survey date and also in rating and years, so picking the wrong row changes the result (latest wins). Rejected requests (unknown requester or expert) are added on top of the canonical 120 and never enter silver.
  - *Equality check:* `scripts/verify_silver.py` compares silver to `generate()` by natural keys (email, skill name, project name), through the existing warehouse connector (no new dependency), and prints counts for rejects and duplicates against the generator's expected numbers.
  - *Manual steps stay manual:* `make extracts` (local files), `make upload-extracts` (to the Volume via the CLI); the pipeline runs from `bundle run`.

## Policies that apply
core/tests-in-the-step, karpathy/{goal-driven-execution, think-before-coding, simplicity-first, surgical-changes}, tdd/{meaningful-assertions, tests-first}, security/validate-at-boundaries
Look first: normalization, reject reasons and counts, latest-survey selection, silver-to-canonical equality.

## Verification
- `cd backend && uv run pytest -q` -> extracts deterministic; each wrinkle present (mixed formats, duplicates, unmatched ids); expected reject count computed.
- `databricks bundle validate`, `deploy`, pipeline run succeeds from the bundle (output shown); `uv run python ../scripts/verify_silver.py` -> silver equals canonical; `silver_rejects` count equals the generator's expected count; gold tables return rows in the warehouse.

## Functional checks (for the developer to try by hand)
1. Workspace > Jobs & Pipelines > matchmaker pipeline -> graph shows bronze -> silver -> gold with lineage.
2. Open the data-quality tab -> expectation counts shown.
3. SQL editor: `select * from workspace.matchmaker.silver_rejects` -> the bad requests, each with a reason.
4. SQL editor: `select * from workspace.matchmaker.gold_skill_coverage limit 20` -> rows by office and skill.

Approved: 2026-12-29

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results: backend ruff clean, 336 passed; `bundle validate` OK. Live: `make deploy` (pipeline resource + schema grants created; first deploy rejected the single-star glob, fixed to `**`), `make upload-extracts` (4 files to the Volume; needed `fs mkdirs` first), `make pipeline` -> all flows COMPLETED (twice: first run, and after review fixes), `make verify-silver` -> silver equals canonical: consultant 60, skill 20, consultant_skill 315, client 15, project 40, assignment 69, request 120; silver_rejects 8 (4 unknown_requester, 4 unknown_expert) matching the generator's (request_id, reason) pairs; observed stale survey rows dropped 477 (expected 477); gold_skill_coverage 40 rows, demand_supply and collab_flow sum to 120.
- Review findings and rounds (reviewers gpt-6.2-sol, implementer Sonnet): round 1 fixed: verifier now fails on orphan/extra rows (LEFT JOINs), compares (request_id, reason) pairs, prints an observed stale count, binds the schema with IDENTIFIER(:schema); SQL rejects unparseable timestamps (`bad_timestamp`), validates survey rows before ranking, uses \s-based whitespace rules like the Python reference; standalone commands select the profile (backend/.env, else koantek); `make pipeline`, `make verify-silver`. No second review round (deadline); the SQL fixes are verified by the live run and verifier, not re-reviewed.
- Disputes: generator does not exercise `unknown_skill` (defensive quarantine, covered by a reference-normalizer test; adding rows would change the approved counts). Plan text corrected: survey duplicates differ in rating and years as well as date.
- Changes requested by the developer:
