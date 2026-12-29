# Koantek: Skill & Knowledge Matchmaker

Internal platform for consultants on isolated client engagements to register project context, share skills, find peers and request async knowledge-sharing sessions. Databricks App (FastAPI + React) on Lakebase, deployed with a Declarative Automation Bundle.

## Run locally
```bash
make dev-api   # http://localhost:8000/docs  (OpenAPI)
make dev-ui    # http://localhost:5173
make test && make lint
```

## Deploy
Prerequisites: a Databricks Free Edition workspace with one Lakebase project (named `matchmaker`), the Databricks CLI (`brew install databricks/tap/databricks`), Node and `uv`.

```bash
databricks auth login --host "https://<your-workspace>.cloud.databricks.com" --profile koantek
# One-time: copy backend/.env.example to backend/.env and fill it in. The Makefile loads it, so
# make targets use its DATABRICKS_CONFIG_PROFILE and no `export` is needed.
# One-time: load the seed data into Lakebase.
make seed
make deploy    # build the UI -> bundle validate -> bundle deploy -> start the app
make smoke     # calls the deployed app and fails loudly (URL and HTTP status) on any problem
```
- `lakebase_branch` and `lakebase_database` in `databricks.yml` now have defaults matching a project named `matchmaker`; override with `--var` only if yours differs.
- Free Edition stops apps after about 24 hours. Before a demo, restart with `databricks bundle run matchmaker -t dev`, then run `make smoke`.
- The first request after idle can be slow while the warehouse and Lakebase wake up.

See `AGENTS.md` for layout and rules, `docs/brief.md` for the assignment.
