.PHONY: dev-api dev-ui test lint build deploy validate seed api-types
dev-api:  ; cd backend && uv run uvicorn app.main:app --reload --port 8000
dev-ui:   ; cd frontend && npm run dev
test:     ; cd backend && uv run pytest -q && cd ../frontend && npm test
lint:     ; cd backend && uv run ruff check . && cd ../frontend && npm run lint && npm run typecheck
build:    ; cd frontend && npm run build
deploy: build ; databricks bundle deploy -t dev && databricks bundle run matchmaker -t dev
validate: ; databricks bundle validate -t dev
seed:     ; cd backend && uv run python -m app.seed
api-types: ; cd backend && uv run python -m app.export_openapi && cd ../frontend && npm run gen:api
