"""Analytics API: gold tables read through the SQL warehouse.

Two boundaries are faked, never both at once:
- router tests replace the `get_warehouse` dependency with a fake that returns gold rows;
- warehouse-layer tests replace only the Databricks driver (`dbsql.connect`), so the real SQL
  text, the bound schema and the error sanitising are exercised.
"""

import asyncio

import httpx
import pytest
from databricks.sdk import errors as sdk_errors

from app import warehouse as warehouse_module
from app.main import app
from app.warehouse import (
    GOLD_TABLES,
    Warehouse,
    WarehouseUnavailable,
    get_warehouse,
    schema_from_volume,
)

COVERAGE = "gold_skill_coverage"
DEMAND = "gold_skill_demand_supply"
FLOW = "gold_collab_flow"


class FakeWarehouse:
    def __init__(self, tables=None, error=None):
        self.tables = tables or {}
        self.error = error
        self.asked: list[str] = []

    async def gold(self, table):
        self.asked.append(table)
        if self.error:
            raise self.error
        return self.tables.get(table, [])


@pytest.fixture
async def client():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        yield c
    app.dependency_overrides.clear()


def use(fake):
    app.dependency_overrides[get_warehouse] = lambda: fake
    return fake


# --- response shapes, ordering, empty ----------------------------------------------------


async def test_skill_coverage_returns_rows_in_a_stable_order(client):
    fake = use(
        FakeWarehouse(
            {
                COVERAGE: [
                    {
                        "skill": "Spark",
                        "office": "US",
                        "consultant_count": 4,
                        "avg_proficiency": 3.5,
                    },
                    {
                        "skill": "Delta Lake",
                        "office": "US",
                        "consultant_count": 2,
                        "avg_proficiency": 4,
                    },
                    {
                        "skill": "Spark",
                        "office": "India",
                        "consultant_count": 3,
                        "avg_proficiency": 2.75,
                    },
                    {
                        "skill": "Delta Lake",
                        "office": "India",
                        "consultant_count": 1,
                        "avg_proficiency": 5.0,
                    },
                ]
            }
        )
    )
    r = await client.get("/api/analytics/skill-coverage")
    assert r.status_code == 200
    assert r.json() == {
        "items": [
            {
                "skill": "Delta Lake",
                "office": "India",
                "consultant_count": 1,
                "avg_proficiency": 5.0,
            },
            {"skill": "Delta Lake", "office": "US", "consultant_count": 2, "avg_proficiency": 4.0},
            {"skill": "Spark", "office": "India", "consultant_count": 3, "avg_proficiency": 2.75},
            {"skill": "Spark", "office": "US", "consultant_count": 4, "avg_proficiency": 3.5},
        ]
    }
    assert fake.asked == [COVERAGE]


async def test_demand_supply_orders_by_demand_then_skill(client):
    use(
        FakeWarehouse(
            {
                DEMAND: [
                    {"skill": "SQL", "request_count": 5, "supply_count": 9},
                    {"skill": "Spark", "request_count": 20, "supply_count": 3},
                    {"skill": "Delta Lake", "request_count": 5, "supply_count": 0},
                ]
            }
        )
    )
    r = await client.get("/api/analytics/demand-supply")
    assert r.status_code == 200
    assert r.json() == {
        "items": [
            {"skill": "Spark", "request_count": 20, "supply_count": 3},
            {"skill": "Delta Lake", "request_count": 5, "supply_count": 0},
            {"skill": "SQL", "request_count": 5, "supply_count": 9},
        ]
    }


async def test_collab_flow_orders_by_offices_then_status(client):
    use(
        FakeWarehouse(
            {
                FLOW: [
                    {
                        "requester_office": "US",
                        "expert_office": "India",
                        "status": "open",
                        "request_count": 7,
                    },
                    {
                        "requester_office": "India",
                        "expert_office": "US",
                        "status": "completed",
                        "request_count": 2,
                    },
                    {
                        "requester_office": "US",
                        "expert_office": "India",
                        "status": "accepted",
                        "request_count": 4,
                    },
                ]
            }
        )
    )
    r = await client.get("/api/analytics/collab-flow")
    assert r.status_code == 200
    assert r.json() == {
        "items": [
            {
                "requester_office": "India",
                "expert_office": "US",
                "status": "completed",
                "request_count": 2,
            },
            {
                "requester_office": "US",
                "expert_office": "India",
                "status": "accepted",
                "request_count": 4,
            },
            {
                "requester_office": "US",
                "expert_office": "India",
                "status": "open",
                "request_count": 7,
            },
        ]
    }


@pytest.mark.parametrize("path", ["skill-coverage", "demand-supply", "collab-flow"])
async def test_empty_gold_gives_empty_items(client, path):
    use(FakeWarehouse())
    r = await client.get(f"/api/analytics/{path}")
    assert (r.status_code, r.json()) == (200, {"items": []})


@pytest.mark.parametrize("path", ["skill-coverage", "demand-supply", "collab-flow"])
@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
async def test_analytics_writes_are_405(client, path, method):
    use(FakeWarehouse())
    r = await getattr(client, method)(f"/api/analytics/{path}")
    assert (r.status_code, r.headers["allow"], r.json()) == (
        405,
        "GET",
        {"detail": "Method Not Allowed"},
    )


async def test_analytics_routes_are_documented_with_503():
    paths = app.openapi()["paths"]
    for path in ("skill-coverage", "demand-supply", "collab-flow"):
        op = paths[f"/api/analytics/{path}"]["get"]
        assert op["tags"] == ["analytics"] and op["summary"]
        assert op["responses"]["503"]["content"]["application/json"]["schema"] == {
            "$ref": "#/components/schemas/ErrorRead"
        }


# --- failures become one sanitized 503 ---------------------------------------------------


async def test_warehouse_unavailable_is_the_exact_503_body(client):
    use(FakeWarehouse(error=WarehouseUnavailable()))
    r = await client.get("/api/analytics/collab-flow")
    assert (r.status_code, r.json()) == (503, {"detail": "Warehouse unavailable"})


# --- the real warehouse layer, with only the driver faked ---------------------------------

SECRET = "hunter2-dapi123 host adb-123.cloud.databricks.com"


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))
        if self.conn.fail_on == "execute":
            raise self.conn.error

    def fetchall(self):
        return self.conn.rows


class FakeConnection:
    def __init__(self, rows=(), fail_on=None, error=None):
        self.rows, self.fail_on, self.error = list(rows), fail_on, error
        self.executed: list[tuple] = []
        self.kwargs: dict = {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def cursor(self):
        return FakeCursor(self)


class FakeConfig:
    host = "https://adb-123.cloud.databricks.com"

    def authenticate(self):
        return {"Authorization": "Bearer SECRET-TOKEN"}


class FakeClient:
    config = FakeConfig()


@pytest.fixture
def driver(monkeypatch):
    """Replace the Databricks driver; returns the fake connection the layer will receive."""
    monkeypatch.setattr(warehouse_module, "_client", lambda: FakeClient())
    monkeypatch.setattr(warehouse_module.settings, "warehouse_id", "wh123")
    monkeypatch.setattr(
        warehouse_module.settings, "volume_full_name", "workspace.dev_me_matchmaker.raw_extracts"
    )
    state = {"conn": FakeConnection()}

    def connect(**kwargs):
        conn = state["conn"]
        conn.kwargs = kwargs
        if conn.fail_on == "connect":
            raise conn.error
        return conn

    monkeypatch.setattr(warehouse_module.dbsql, "connect", connect)
    return state


async def test_query_binds_the_schema_and_never_puts_it_in_the_sql(driver):
    driver["conn"] = FakeConnection(rows=[("Spark", "US", 4, 3.5)])
    rows = await Warehouse().gold(COVERAGE)
    assert rows == [
        {"skill": "Spark", "office": "US", "consultant_count": 4, "avg_proficiency": 3.5}
    ]
    [(sql, params)] = driver["conn"].executed
    assert sql == (
        "SELECT skill, office, consultant_count, avg_proficiency "
        "FROM IDENTIFIER(:schema || '.gold_skill_coverage')"
    )
    assert params == {"schema": "workspace.dev_me_matchmaker"}
    assert "dev_me_matchmaker" not in sql
    assert driver["conn"].kwargs["http_path"] == "/sql/1.0/warehouses/wh123"
    assert driver["conn"].kwargs["server_hostname"] == "adb-123.cloud.databricks.com"
    # Real timeouts reach the connector, so a stalled call frees its worker thread eventually.
    assert driver["conn"].kwargs["_socket_timeout"] == warehouse_module.QUERY_TIMEOUT_SECONDS
    assert (
        driver["conn"].kwargs["_retry_stop_after_attempts_duration"]
        == warehouse_module.QUERY_TIMEOUT_SECONDS
    )


@pytest.mark.parametrize("table", sorted(GOLD_TABLES))
async def test_each_allowed_table_is_queried_by_its_own_name(driver, table):
    await Warehouse().gold(table)
    [(sql, _)] = driver["conn"].executed
    assert f"IDENTIFIER(:schema || '.{table}')" in sql


@pytest.mark.parametrize(
    "name",
    ["users", "gold_skill_coverage; DROP TABLE x", "gold_skill_coverage ", "", "silver_request"],
)
async def test_only_the_three_gold_tables_are_allowed(driver, name):
    with pytest.raises(ValueError, match="not an allowed gold table"):
        await Warehouse().gold(name)
    assert driver["conn"].executed == []


def test_the_allow_list_is_exactly_the_three_gold_tables():
    assert GOLD_TABLES == {COVERAGE, DEMAND, FLOW}


@pytest.mark.parametrize(
    ("volume", "schema"),
    [
        ("workspace.dev_me_matchmaker.raw_extracts", "workspace.dev_me_matchmaker"),
        ("/Volumes/workspace/dev_me_matchmaker/raw_extracts", "workspace.dev_me_matchmaker"),
        ("/Volumes/workspace/dev_me_matchmaker/raw_extracts/hr", "workspace.dev_me_matchmaker"),
    ],
)
def test_schema_is_derived_from_the_volume_name(volume, schema):
    assert schema_from_volume(volume) == schema


@pytest.mark.parametrize(
    "volume", ["", "onlyone", "a.b", "a.b.c.d", "/Volumes/a", "a.b'; DROP.c", "/Volumes/a/b c/d"]
)
def test_malformed_volume_names_are_rejected(volume):
    with pytest.raises(ValueError):
        schema_from_volume(volume)


FAILURES = [
    ("connect", OSError(SECRET)),
    ("connect", TimeoutError(SECRET)),
    ("connect", sdk_errors.TemporarilyUnavailable(SECRET)),
    ("connect", sdk_errors.DatabricksError(SECRET)),
    ("execute", RuntimeError(SECRET)),
    ("execute", ConnectionResetError(SECRET)),
]


@pytest.mark.parametrize(
    ("stage", "error"), FAILURES, ids=lambda v: v if isinstance(v, str) else type(v).__name__
)
async def test_any_driver_failure_is_a_sanitized_503(client, driver, caplog, stage, error):
    driver["conn"] = FakeConnection(fail_on=stage, error=error)
    for path in ("skill-coverage", "demand-supply", "collab-flow"):
        r = await client.get(f"/api/analytics/{path}")
        assert (r.status_code, r.json()) == (503, {"detail": "Warehouse unavailable"})
        assert "hunter2" not in r.text and "adb-123" not in r.text and "dapi123" not in r.text
    assert "hunter2" not in caplog.text and "adb-123" not in caplog.text
    assert "SECRET-TOKEN" not in caplog.text


async def test_a_hung_warehouse_times_out_into_a_503(client, driver, monkeypatch):
    monkeypatch.setattr(warehouse_module, "QUERY_TIMEOUT_SECONDS", 0.05)

    def hang(**kwargs):
        import time

        time.sleep(0.3)
        return FakeConnection()

    monkeypatch.setattr(warehouse_module.dbsql, "connect", hang)
    started = asyncio.get_running_loop().time()
    r = await client.get("/api/analytics/skill-coverage")
    assert (r.status_code, r.json()) == (503, {"detail": "Warehouse unavailable"})
    assert asyncio.get_running_loop().time() - started < 0.25  # answered before the call ended


@pytest.mark.parametrize("volume", ["", "garbage"])
async def test_missing_or_bad_configuration_is_a_503_not_a_crash(
    client, driver, monkeypatch, volume
):
    monkeypatch.setattr(warehouse_module.settings, "volume_full_name", volume)
    r = await client.get("/api/analytics/skill-coverage")
    assert (r.status_code, r.json()) == (503, {"detail": "Warehouse unavailable"})
    assert driver["conn"].executed == []


async def test_the_real_layer_serves_through_the_api_and_recovers(client, driver):
    driver["conn"] = FakeConnection(fail_on="connect", error=OSError(SECRET))
    down = await client.get("/api/analytics/demand-supply")
    assert down.status_code == 503
    driver["conn"] = FakeConnection(rows=[("Spark", 20, 3)])
    up = await client.get("/api/analytics/demand-supply")
    assert (up.status_code, up.json()) == (
        200,
        {"items": [{"skill": "Spark", "request_count": 20, "supply_count": 3}]},
    )


# --- bad rows from the warehouse become the same sanitized 503, never a 500 -----------------

LEAK = "hunter2-skill"
BAD_ROWS = {
    "coverage short row": ("skill-coverage", [(LEAK, "US", 4)]),
    "coverage long row": ("skill-coverage", [(LEAK, "US", 4, 3.5, "extra")]),
    "coverage negative count": ("skill-coverage", [(LEAK, "US", -1, 3.5)]),
    "coverage NaN proficiency": ("skill-coverage", [(LEAK, "US", 4, float("nan"))]),
    "coverage infinite proficiency": ("skill-coverage", [(LEAK, "US", 4, float("inf"))]),
    "coverage proficiency above 5": ("skill-coverage", [(LEAK, "US", 4, 5.5)]),
    "coverage proficiency below 0": ("skill-coverage", [(LEAK, "US", 4, -0.5)]),
    "coverage empty skill": ("skill-coverage", [("", "US", 4, 3.0)]),
    "coverage unknown office": ("skill-coverage", [(LEAK, "Mars", 4, 3.0)]),
    "demand short row": ("demand-supply", [(LEAK, 5)]),
    "demand negative request_count": ("demand-supply", [(LEAK, -5, 2)]),
    "demand negative supply_count": ("demand-supply", [(LEAK, 5, -2)]),
    "demand long row": ("demand-supply", [(LEAK, 5, 2, 1)]),
    "flow short row": ("collab-flow", [("US", "India", "open")]),
    "flow long row": ("collab-flow", [("US", "India", "open", 1, 2)]),
    "flow negative count": ("collab-flow", [("US", "India", "open", -1)]),
    "flow unknown status": ("collab-flow", [("US", "India", LEAK, 1)]),
}


@pytest.mark.parametrize(("path", "rows"), BAD_ROWS.values(), ids=BAD_ROWS)
async def test_invalid_warehouse_rows_are_a_sanitized_503(client, driver, caplog, path, rows):
    driver["conn"] = FakeConnection(rows=rows)
    r = await client.get(f"/api/analytics/{path}")
    assert (r.status_code, r.json()) == (503, {"detail": "Warehouse unavailable"})
    assert LEAK not in r.text and LEAK not in caplog.text


async def test_a_row_failing_validation_is_also_503_through_a_fake_warehouse(client):
    use(
        FakeWarehouse(
            {
                COVERAGE: [
                    {"skill": LEAK, "office": "US", "consultant_count": -3, "avg_proficiency": 9}
                ]
            }
        )
    )
    r = await client.get("/api/analytics/skill-coverage")
    assert (r.status_code, r.json()) == (503, {"detail": "Warehouse unavailable"})


async def test_valid_boundary_values_are_accepted(client, driver):
    driver["conn"] = FakeConnection(rows=[("Spark", "US", 0, 0.0), ("SQL", "India", 3, 5)])
    r = await client.get("/api/analytics/skill-coverage")
    assert r.status_code == 200 and len(r.json()["items"]) == 2


def test_gold_models_constrain_counts_and_proficiency_in_the_contract():
    schemas = app.openapi()["components"]["schemas"]
    cov = schemas["SkillCoverageRead"]["properties"]
    assert cov["consultant_count"]["minimum"] == 0
    assert (cov["avg_proficiency"]["minimum"], cov["avg_proficiency"]["maximum"]) == (0, 5)
    assert cov["skill"]["minLength"] == 1 and cov["skill"]["maxLength"] <= 200
    assert schemas["DemandSupplyRead"]["properties"]["supply_count"]["minimum"] == 0
    assert schemas["CollabFlowRead"]["properties"]["request_count"]["minimum"] == 0


# --- a stalled warehouse must not starve the rest of the app --------------------------------


async def test_stalled_warehouse_calls_use_their_own_small_pool(driver, monkeypatch):
    import threading

    release = threading.Event()
    monkeypatch.setattr(warehouse_module, "QUERY_TIMEOUT_SECONDS", 0.05)

    def stall(**kwargs):
        release.wait(10)
        return FakeConnection()

    monkeypatch.setattr(warehouse_module.dbsql, "connect", stall)
    try:
        results = await asyncio.gather(
            *(Warehouse().gold(COVERAGE) for _ in range(40)), return_exceptions=True
        )
        assert all(isinstance(r, WarehouseUnavailable) for r in results)
        # The default executor (token mint, other to_thread users) is still free ...
        assert await asyncio.wait_for(asyncio.to_thread(lambda: "free"), timeout=1) == "free"
        # ... because warehouse work is confined to a few dedicated threads.
        workers = [t for t in threading.enumerate() if t.name.startswith("warehouse")]
        assert 1 <= len(workers) <= 4
    finally:
        release.set()
