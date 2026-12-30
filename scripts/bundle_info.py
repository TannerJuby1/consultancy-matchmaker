"""Ask the bundle where things live after dev-mode renaming (standard library only).

In dev mode the bundle prefixes the schema (e.g. `dev_<you>_matchmaker`), so nothing here is
hard-coded: names come from `databricks bundle summary -o json`. The CLI profile is
DATABRICKS_CONFIG_PROFILE from the environment, else from backend/.env, else `koantek`.

CLI: `python3 scripts/bundle_info.py` prints the Volume path (used by `make upload-extracts`).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

DEFAULT_PROFILE = "koantek"
BACKEND_ENV = Path(__file__).resolve().parents[1] / "backend" / ".env"


def profile(environ: Mapping[str, str] | None = None, env_file: Path = BACKEND_ENV) -> str:
    """CLI profile: the environment wins, then backend/.env, then `koantek`."""
    environ = os.environ if environ is None else environ
    if environ.get("DATABRICKS_CONFIG_PROFILE"):
        return environ["DATABRICKS_CONFIG_PROFILE"]
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == "DATABRICKS_CONFIG_PROFILE":
                value = value.strip().strip("'\"")
                if value:
                    return value
    return DEFAULT_PROFILE


def summary(target: str = "dev") -> dict:
    result = subprocess.run(
        ["databricks", "bundle", "summary", "-t", target, "-o", "json", "--profile", profile()],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(f"`databricks bundle summary` failed:\n{result.stderr.strip()}")
    return json.loads(result.stdout)


def volume_path(info: dict) -> str:
    return info["resources"]["volumes"]["raw_extracts"]["volume_path"]


def schema_full_name(info: dict) -> str:
    """`catalog.schema` of the bundle-managed schema (holds the Volume and the pipeline tables)."""
    return info["resources"]["schemas"]["matchmaker_schema"]["id"]


def warehouse_id(info: dict) -> str:
    return info["variables"]["warehouse_id"]["value"]


if __name__ == "__main__":
    sys.stdout.write(volume_path(summary()) + "\n")
