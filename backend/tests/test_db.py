import asyncpg
import pytest

from app import db


@pytest.fixture
def fake_lakebase(monkeypatch):
    """Fake the token mint and asyncpg.connect (the network boundary)."""
    state = {"tokens": 0, "calls": [], "errors": []}

    def mint() -> str:
        state["tokens"] += 1
        return f"token-{state['tokens']}"

    async def connect(**kwargs):
        state["calls"].append(kwargs)
        if state["errors"]:
            raise state["errors"].pop(0)
        return object()

    async def no_sleep(_seconds):
        return None

    monkeypatch.setattr(db.deep_health, "_lakebase_token", mint)
    monkeypatch.setattr(db.asyncpg, "connect", connect)
    monkeypatch.setattr(db.asyncio, "sleep", no_sleep)
    monkeypatch.setattr(db.settings, "pgpassword", "")
    return state


async def test_each_new_connection_gets_a_fresh_token(fake_lakebase):
    await db._connect_lakebase()
    await db._connect_lakebase()
    assert [c["password"] for c in fake_lakebase["calls"]] == ["token-1", "token-2"]


async def test_connect_retries_on_oserror_then_succeeds(fake_lakebase):
    fake_lakebase["errors"] = [OSError("down"), TimeoutError()]
    await db._connect_lakebase()
    assert len(fake_lakebase["calls"]) == 3


async def test_connect_gives_up_after_the_attempt_limit(fake_lakebase):
    fake_lakebase["errors"] = [OSError("down")] * db.CONNECT_ATTEMPTS
    with pytest.raises(OSError):
        await db._connect_lakebase()
    assert len(fake_lakebase["calls"]) == db.CONNECT_ATTEMPTS


async def test_auth_failure_is_not_retried(fake_lakebase):
    fake_lakebase["errors"] = [asyncpg.InvalidPasswordError("bad")]
    with pytest.raises(asyncpg.InvalidPasswordError):
        await db._connect_lakebase()
    assert len(fake_lakebase["calls"]) == 1


async def test_connect_uses_a_verifying_ssl_context(fake_lakebase):
    import ssl

    await db._connect_lakebase()
    ctx = fake_lakebase["calls"][0]["ssl"]
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname is True
