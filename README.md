# Koantek: Skill & Knowledge Matchmaker

Internal platform for consultants on isolated client engagements to register project context, share skills, find peers and request async knowledge-sharing sessions. Databricks App (FastAPI + React) on Lakebase, deployed with a Declarative Automation Bundle.

## Run locally
```bash
make dev-api   # http://localhost:8000/docs  (OpenAPI)
make dev-ui    # http://localhost:5173
make test && make lint
```

## Deploy (needs Databricks CLI authenticated to the Free Edition workspace)
```bash
databricks bundle validate -t dev
make deploy
```
Set `lakebase_branch` / `lakebase_database` in `databricks.yml` (or `--var`) after creating the Lakebase project.

See `AGENTS.md` for layout and rules, `docs/brief.md` for the assignment.
