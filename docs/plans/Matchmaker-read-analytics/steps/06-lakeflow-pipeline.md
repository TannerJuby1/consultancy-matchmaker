# Step 6: Tier 2 extracts + Lakeflow pipeline
Requirements: R8      Mechanical: no
Status: ☐

## What changes
- `backend/app/extracts.py` + `make extracts`: render the canonical data into four messy departmental files: HR roster (CSV), project/PSA (JSON lines), skills survey (CSV, 1-10 scale, skill-name variants, duplicate rows), request log (CSV, mixed date formats, some unknown requester/expert). Generator also reports the expected reject and duplicate counts. `make upload-extracts` copies them to the UC Volume (manual).
- `pipelines/matchmaker/*.sql` (Lakeflow Declarative SQL): bronze via Auto Loader, silver (normalized ids/emails, latest survey wins, harmonized scales and dates, expectations, `silver_rejects`), gold x3 (`gold_skill_coverage`, `gold_skill_demand_supply`, `gold_collab_flow`). Bundle `pipeline` resource; app `uc_securable` SELECT on gold tables.
- `scripts/verify_silver.py`: queries silver through the warehouse and compares to the canonical dataset.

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

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
