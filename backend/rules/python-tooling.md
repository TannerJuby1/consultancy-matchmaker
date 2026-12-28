# Python tooling

- Python 3.11+, managed with **uv**. Add deps with `uv add` / `uv add --dev`; never `pip install`. Commit `uv.lock`.
- Run everything through uv from `backend/`: `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format .`.
- Before finishing a change: `uv run ruff check .` and `uv run pytest -q` both pass; show the output.
- Type-hint all function signatures. Prefer `X | None` over `Optional[X]`.
- Config comes from `app/config.py` (pydantic-settings). No `os.environ` reads elsewhere.
