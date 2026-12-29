# Local settings (gitignored; template in backend/.env.example). Loads the Databricks CLI profile
# so `make deploy` and `make smoke` need no `export` first.
-include backend/.env
export DATABRICKS_CONFIG_PROFILE

.PHONY: dev-api dev-ui test lint build deploy validate seed api-types smoke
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
api-types: ; cd backend && uv run python -m app.export_openapi && cd ../frontend && npm run gen:api
