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
- Your own profile on Home: put `SEED_ME_NAME` and `SEED_ME_EMAIL` in `backend/.env` (gitignored; placeholders are in `.env.example`) before `make seed`. They rename generated consultant 60 and nothing else, so every count is unchanged. `make extracts` and `verify-silver` read the same values, so re-run seed, extracts, upload and `make pipeline-full` together. The email must equal your Databricks login email. Never commit real values.
- `lakebase_branch` and `lakebase_database` in `databricks.yml` now have defaults matching a project named `matchmaker`; override with `--var` only if yours differs.
- Free Edition stops apps after about 24 hours. Before a demo, restart with `databricks bundle run matchmaker -t dev`, then run `make smoke`.
- The first request after idle can be slow while the warehouse and Lakebase wake up.

## Tier 2: messy extracts and the Lakeflow pipeline
Four deliberately messy departmental files (HR roster, project/PSA, skills survey, request log) are rendered from the same canonical data that seeds Lakebase; a Lakeflow SQL pipeline in `pipelines/matchmaker/` turns them into bronze, silver and gold tables.
```bash
make extracts          # write build/extracts/ (deterministic; prints the expected reject/duplicate counts)
make deploy            # creates the schema, Volume and pipeline
make upload-extracts   # manual: copies the files into the Volume (path from the bundle; or VOLUME_PATH=/Volumes/<catalog>/<schema>/<volume>)
make pipeline          # = databricks bundle run matchmaker_pipeline -t dev --profile koantek
make verify-silver     # silver equals the canonical dataset? (= cd backend && uv run python ../scripts/verify_silver.py)
```
The make targets read the profile from `backend/.env`. Standalone, pass it yourself: `databricks bundle run matchmaker_pipeline -t dev --profile koantek`; `scripts/bundle_info.py` and `verify_silver.py` use `DATABRICKS_CONFIG_PROFILE`, else `backend/.env`, else `koantek`.
If you re-upload changed files, run `make pipeline-full` (= `databricks bundle run matchmaker_pipeline -t dev --full-refresh-all`); Auto Loader does not re-read overwritten files.

## Presentation deck
`make deck` rebuilds `docs/presentation/matchmaker.pptx` from the text in `scripts/deck_content.py` (layout in `scripts/build_deck.py`, python-pptx as a dev dependency). Screenshots go in `docs/presentation/screenshots/` (see the README there); a missing one shows a grey placeholder.
`make deck-pdf` rebuilds the deck and then exports `docs/presentation/matchmaker.pdf` with LibreOffice (`soffice --headless`; install with `brew install --cask libreoffice`; it prints a clear message if `soffice` is missing). The PDF is tracked in git next to the .pptx.

See `AGENTS.md` for layout and rules, `docs/brief.md` for the assignment.
