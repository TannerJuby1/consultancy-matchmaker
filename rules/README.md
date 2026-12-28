# Project-wide rules

Cross-cutting rules only. Stack-specific rules live next to the code:
`backend/rules/` (Python / FastAPI / Lakebase) and `frontend/rules/` (React / TypeScript).

| Rule | Why it's here |
|---|---|
| karpathy.md | Think first, keep it simple, surgical changes, verifiable goals. Chosen over `ponytail` (they overlap; the assignment rewards a thin, explainable skeleton). |
| testing-standards.md | Behavior-focused TDD. |
| planning.md | Living plans with verification per step (used with basic-sdlc). |
| version-control.md | No commits without being asked; `Step X:` commit messages. |
| databricks-apps.md | Platform constraints of a Free Edition Databricks App. |
| dab-cicd.md | Everything deployable is in the bundle. |

Sources: karpathy, testing-standards, planning, version-control are copied from `~/Documents/Development/AI/library/rules`.
