# Local settings (gitignored; template in backend/.env.example). Loads the Databricks CLI profile
# so `make deploy` and `make smoke` need no `export` first.
-include backend/.env
export DATABRICKS_CONFIG_PROFILE

.PHONY: dev-api dev-ui test lint build deploy validate seed api-types smoke extracts upload-extracts pipeline pipeline-full verify-silver deck deck-pdf
dev-api:  ; cd backend && uv run uvicorn app.main:app --reload --port 8000
dev-ui:   ; cd frontend && npm run dev
test:     ; cd backend && uv run pytest -q && cd ../frontend && npm test
lint:     ; cd backend && uv run ruff check . && cd ../frontend && npm run lint && npm run typecheck
build:    ; cd frontend && npm run build
deploy: build
	$(MAKE) validate
	databricks bundle deploy -t dev
	databricks bundle run matchmaker -t dev
validate: ; databricks bundle validate -t dev
smoke:    ; python3 scripts/smoke.py
seed:     ; cd backend && uv run python -m app.seed
EXTRACT_FILES = hr/hr_roster.csv psa/psa_projects.jsonl survey/skills_survey.csv requests/request_log.csv
# Render the four messy departmental files locally (deterministic) into build/extracts/.
extracts: ; cd backend && uv run python -m app.extracts ../build/extracts
# Manual: copy them into the UC Volume. The path comes from the bundle (dev-prefixed schema), or
# set VOLUME_PATH=/Volumes/<catalog>/<schema>/<volume> to override.
upload-extracts: extracts
	@vol="$${VOLUME_PATH:-$$(python3 scripts/bundle_info.py)}" && echo "Uploading to $$vol" && \
	for f in $(EXTRACT_FILES); do \
	  databricks fs mkdirs "dbfs:$$vol/$$(dirname $$f)" || exit 1; \
	  databricks fs cp build/extracts/$$f "dbfs:$$vol/$$f" --overwrite || exit 1; \
	done
# Run the Lakeflow pipeline (after upload-extracts), then compare silver with the canonical data.
pipeline: ; databricks bundle run matchmaker_pipeline -t dev
# Use after re-uploading extracts: Auto Loader does not re-read overwritten files.
pipeline-full: ; databricks bundle run matchmaker_pipeline -t dev --full-refresh-all
verify-silver: ; cd backend && uv run python ../scripts/verify_silver.py
# Rebuild docs/presentation/matchmaker.pptx from scripts/deck_content.py (missing screenshots become placeholders).
deck:     ; cd backend && uv run python ../scripts/build_deck.py
# Export the deck to PDF with LibreOffice (macOS: brew install --cask libreoffice).
deck-pdf: deck
	@command -v soffice >/dev/null 2>&1 || { echo "soffice not found: install LibreOffice (brew install --cask libreoffice) and run make deck-pdf again."; exit 1; }
	soffice --headless --convert-to pdf --outdir docs/presentation docs/presentation/matchmaker.pptx
api-types: ; cd backend && uv run python -m app.export_openapi && cd ../frontend && npm run gen:api
