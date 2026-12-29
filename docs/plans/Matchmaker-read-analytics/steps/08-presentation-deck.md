# Step 8: Presentation deck
Requirements: R11      Mechanical: yes
Status: ☐

## What changes
- `docs/presentation/matchmaker.pptx` (built with the pptx skill) plus `docs/presentation/screenshots/`. Main slides: goals; my process; primary decisions (options, tradeoffs, choice and why: read-only scope, departmental vs regional sources, Lakebase + warehouse split, SQL pipeline, tiering); screenshots with a short walkthrough of the persona finding an expert; what was cut and recommended next steps (write workflows, AI/BI dashboard, Genie, cross-system joins, auth). Backup slides: UI component map, ERD, API surface, pipeline layers. Where AI helped and where I intervened comes from `docs/ai-log.md`.
- Screenshots come from the deployed app. The app sits behind workspace login, so you take or approve them; I will not sign in for you.

## Policies that apply
karpathy/{goal-driven-execution, think-before-coding}
Look first: deck is explainable, covers the required decisions and tradeoffs, and matches the deployed screenshots.

## Verification
- File opens and has the main and backup sections; every requirement R1-R10 and each cut item appears; every screenshot is from the deployed URL; a pass checks text for overflow and legibility.

## Functional checks (for the developer to try by hand)
1. Present the main deck in under 10 minutes to yourself: does a non-technical person follow it?
2. Answer the backup-slide questions aloud: components, ERD, API, pipeline.
3. Open the deployed app next to the deck: every screenshot matches.

Approved: 

## Implementation log
- Step recon: used the story `recon.md` plus a batched step recon (scaffold unchanged; new deps not yet installed).
- Not mine (changed before the step): none
- Verify results:
- Review findings and rounds:
- Disputes:
- Changes requested by the developer:
