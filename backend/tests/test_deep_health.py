import asyncio
import ssl

import pytest
from databricks.sdk.core import Config
from fastapi.testclient import TestClient

from app import deep_health
from app.deep_health import Probes, get_probes, run_deep_health
from app.main import app

SECRET = "dapi-super-secret-token"


async def _ok() -> None:
    return None


def _failing(message: str = SECRET):
    async def probe() -> None:
        raise RuntimeError(message)

    return probe


async def _hangs() -> None:
    await asyncio.sleep(10)


def _probes(**overrides) -> Probes:
    base = {"lakebase": _ok, "warehouse": _ok, "volume": _ok}
    return Probes(**{**base, **overrides})


async def test_all_ok():
    result = await run_deep_health(_probes())
    assert result.model_dump() == {
        "status": "ok",
        "lakebase": {"status": "ok", "detail": None},
        "warehouse": {"status": "ok", "detail": None},
        "volume": {"status": "ok", "detail": None},
    }


@pytest.mark.parametrize("broken", ["lakebase", "warehouse", "volume"])
async def test_one_boundary_failing_does_not_affect_the_others(broken):
    result = await run_deep_health(_probes(**{broken: _failing()}))
    dumped = result.model_dump()
    assert dumped["status"] == "degraded"
    for name in ("lakebase", "warehouse", "volume"):
        expected = "error" if name == broken else "ok"
        assert dumped[name]["status"] == expected
    assert dumped[broken]["detail"] == "RuntimeError"


async def test_error_detail_never_contains_the_exception_message():
    result = await run_deep_health(_probes(warehouse=_failing()))
    assert SECRET not in result.model_dump_json()


async def test_slow_boundary_times_out_without_blocking_the_others():
    result = await run_deep_health(_probes(warehouse=_hangs), timeout_seconds=0.05)
    assert result.warehouse.status == "error"
    assert result.warehouse.detail == "timeout"
    assert result.lakebase.status == "ok"
    assert result.volume.status == "ok"


def test_route_returns_typed_body_with_fake_probes():
    app.dependency_overrides[get_probes] = lambda: _probes(volume=_failing())
    try:
        response = TestClient(app).get("/api/health/deep")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "lakebase": {"status": "ok", "detail": None},
        "warehouse": {"status": "ok", "detail": None},
        "volume": {"status": "error", "detail": "RuntimeError"},
    }
    assert SECRET not in response.text


async def test_lakebase_probe_connects_with_a_verifying_ssl_context(monkeypatch):
    captured = {}

    class FakeConn:
        async def fetchval(self, query):
            captured["query"] = query

        async def close(self):
            captured["closed"] = True

    async def fake_connect(**kwargs):
        captured.update(kwargs)
        return FakeConn()

    monkeypatch.setattr(deep_health.settings, "pgendpoint", "projects/p/branches/b/endpoints/e")
    monkeypatch.setattr(deep_health, "_lakebase_token", lambda: "fake-token")
    monkeypatch.setattr(deep_health.asyncpg, "connect", fake_connect)

    await deep_health.probe_lakebase()

    ctx = captured["ssl"]
    assert isinstance(ctx, ssl.SSLContext)
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.check_hostname is True
    assert captured["query"] == "SELECT 1"
    assert captured["closed"] is True


async def test_lakebase_probe_without_endpoint_reports_not_configured(monkeypatch):
    monkeypatch.setattr(deep_health.settings, "pgendpoint", "")
    result = await run_deep_health(_probes(lakebase=deep_health.probe_lakebase))
    assert result.lakebase.model_dump() == {"status": "error", "detail": "not_configured"}
    assert result.warehouse.status == "ok"


def test_real_client_builds_offline_with_timeouts(monkeypatch):
    # Catches wrong SDK kwargs without a network: fake host + token, host-metadata lookup stubbed.
    monkeypatch.setenv("DATABRICKS_HOST", "https://example.cloud.databricks.com")
    monkeypatch.setenv("DATABRICKS_TOKEN", "fake")
    monkeypatch.setattr(Config, "_resolve_host_metadata", lambda self: None)

    client = deep_health._client()

    assert client.config.http_timeout_seconds == 30
    assert client.config.retry_timeout_seconds == 30


def test_settings_read_the_local_env_file(tmp_path, monkeypatch):
    from app.config import Settings

    env_file = tmp_path / ".env"
    env_file.write_text(
        "PGENDPOINT=projects/p/branches/b/endpoints/e\nDATABRICKS_CONFIG_PROFILE=dev\n"
    )
    monkeypatch.delenv("PGENDPOINT", raising=False)
    monkeypatch.delenv("DATABRICKS_CONFIG_PROFILE", raising=False)
    loaded = Settings(_env_file=env_file)
    assert loaded.pgendpoint == "projects/p/branches/b/endpoints/e"
    assert loaded.databricks_config_profile == "dev"


def test_real_environment_wins_over_the_env_file(tmp_path, monkeypatch):
    from app.config import Settings

    env_file = tmp_path / ".env"
    env_file.write_text("PGUSER=from-file\n")
    monkeypatch.setenv("PGUSER", "from-env")
    assert Settings(_env_file=env_file).pguser == "from-env"
