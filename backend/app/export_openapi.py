"""Write the API contract to backend/openapi.json (`uv run python -m app.export_openapi`).

The frontend generates its TypeScript types from this file (`npm run gen:api`).
"""

import json
from pathlib import Path

from app.main import app

OUTPUT = Path(__file__).resolve().parent.parent / "openapi.json"


def main() -> None:
    OUTPUT.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
