"""Unit tests for scripts/bundle_info.py (the CLI is faked at the subprocess boundary)."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "bundle_info", Path(__file__).resolve().parents[2] / "scripts" / "bundle_info.py"
)
bundle_info = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle_info)


def test_profile_prefers_the_environment_variable(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("DATABRICKS_CONFIG_PROFILE=from-file\n")
    assert bundle_info.profile({"DATABRICKS_CONFIG_PROFILE": "from-env"}, env_file) == "from-env"


def test_profile_falls_back_to_backend_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\nPGHOST=x\nDATABRICKS_CONFIG_PROFILE='from-file'  \n")
    assert bundle_info.profile({}, env_file) == "from-file"


@pytest.mark.parametrize("content", [None, "PGHOST=x\n", "DATABRICKS_CONFIG_PROFILE=\n"])
def test_profile_defaults_to_koantek(tmp_path, content):
    env_file = tmp_path / ".env"
    if content is not None:
        env_file.write_text(content)
    assert bundle_info.profile({}, env_file) == "koantek"
    assert bundle_info.profile({"DATABRICKS_CONFIG_PROFILE": ""}, env_file) == "koantek"


def test_summary_runs_the_cli_with_the_selected_profile(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"ok": 1}), stderr="")

    monkeypatch.setattr(bundle_info.subprocess, "run", fake_run)
    monkeypatch.setenv("DATABRICKS_CONFIG_PROFILE", "my-profile")
    assert bundle_info.summary() == {"ok": 1}
    assert seen["cmd"][seen["cmd"].index("--profile") + 1] == "my-profile"
    assert seen["cmd"][:3] == ["databricks", "bundle", "summary"]
