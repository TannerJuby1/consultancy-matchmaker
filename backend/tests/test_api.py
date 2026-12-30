"""Read API against the real app and a seeded SQLite database.

Most tests use a tiny hand-written dataset, so expected bodies are literal and every rule
(`available`, `q`, combined filters) has a row that proves it. One test uses the full generated
dataset to check paging and the limit cap at realistic size.
"""

from datetime import UTC, date, datetime

import asyncpg
import httpx
import pytest
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db import make_engine
from app.deep_health import get_probes
from app.deps import get_session, get_today
from app.main import app
from app.seed import seed

TODAY = date(2026, 12, 1)


def _dt(day: int, hour: int = 10) -> datetime:
    return datetime(2026, 11, day, hour, 0, tzinfo=UTC)


def tiny_dataset() -> dict[str, list[dict]]:
    def consultant(id_, name, office):
        india = office == "India"
        return {
            "id": id_,
            "name": name,
            "email": f"c{id_}@example.com",
            "office": office,
            "timezone": "Asia/Kolkata" if india else "America/New_York",
            "work_start_hour": 9,
            "work_end_hour": 17,
        }

    def assignment(id_, consultant_id, project_id, start, end, pct):
        return {
            "id": id_,
            "consultant_id": consultant_id,
            "project_id": project_id,
            "role": "Developer",
            "start_date": start,
            "end_date": end,
            "allocation_pct": pct,
        }

    def skill(id_, consultant_id, skill_id, proficiency, years):
        return {
            "id": id_,
            "consultant_id": consultant_id,
            "skill_id": skill_id,
            "proficiency": proficiency,
            "years_experience": years,
        }

    def request(id_, requester, expert, skill_id, kind, status, created, responded):
        return {
            "id": id_,
            "requester_id": requester,
            "expert_id": expert,
            "skill_id": skill_id,
            "kind": kind,
            "status": status,
            "created_at": created,
            "responded_at": responded,
        }

    return {
        "client": [{"id": 1, "name": "Acme"}, {"id": 2, "name": "Globex"}],
        "skill": [
            {"id": 1, "name": "Python"},
            {"id": 2, "name": "Delta Lake"},
            {"id": 3, "name": "SQL"},
        ],
        "consultant": [
            consultant(1, "Ada Lovelace", "US"),
            consultant(2, "Bhaskar Rao", "India"),
            consultant(3, "Cara Quinn", "US"),
            consultant(4, "Pat 100%", "India"),
        ],
        "project": [
            {"id": 1, "client_id": 1, "name": "Lakehouse Migration"},
            {"id": 2, "client_id": 2, "name": "Churn Model"},
            {"id": 3, "client_id": 2, "name": "Empty Bench"},
        ],
        "consultant_skill": [
            skill(1, 1, 1, 5, 9),
            skill(2, 1, 2, 4, 3),
            skill(3, 2, 1, 3, 2),
            skill(4, 2, 3, 5, 7),
            skill(5, 3, 2, 2, 1),
        ],
        "assignment": [
            # Ada: 100% today -> not available
            assignment(1, 1, 1, date(2026, 6, 1), date(2027, 1, 31), 100),
            # Bhaskar: 50% today -> still available
            assignment(2, 2, 1, date(2026, 6, 1), date(2027, 1, 31), 50),
            # Cara: 100% but ended yesterday, plus 100% starting tomorrow -> available today
            assignment(3, 3, 2, date(2026, 1, 1), date(2026, 11, 30), 100),
            assignment(4, 3, 2, date(2026, 12, 2), date(2027, 3, 1), 100),
            # Pat: 100% ending exactly today (inclusive) -> not available
            assignment(5, 4, 2, date(2026, 9, 1), date(2026, 12, 1), 100),
        ],
        "request": [
            request(1, 1, 2, 1, "session", "open", _dt(1), None),
            request(2, 2, 1, 2, "review", "completed", _dt(2), _dt(3)),
            request(3, 3, 1, 2, "session", "declined", _dt(4), _dt(5)),
            request(4, 4, 2, 3, "session", "accepted", _dt(6), _dt(7)),
        ],
    }


@pytest.fixture
async def make_client(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path / 'api.db'}")
    clients: list[httpx.AsyncClient] = []

    async def build(dataset=None) -> httpx.AsyncClient:
        if dataset is not None:
            monkeypatch.setattr("app.seed.generate", lambda me=None: dataset)
        await seed(engine)
        maker = async_sessionmaker(engine, expire_on_commit=False)

        async def session_override():
            async with maker() as session:
                yield session

        app.dependency_overrides[get_session] = session_override
        app.dependency_overrides[get_today] = lambda: TODAY
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")
        clients.append(client)
        return client

    yield build
    app.dependency_overrides.clear()
    for client in clients:
        await client.aclose()
    await engine.dispose()


@pytest.fixture
async def client(make_client):
    return await make_client(tiny_dataset())


def ids(body: dict) -> list[int]:
    return [item["id"] for item in body["items"]]


# --- consultants: list -------------------------------------------------------------------


async def test_list_consultants_returns_full_bodies_with_skills_and_availability(client):
    r = await client.get("/api/consultants", params={"limit": 2})
    assert r.status_code == 200
    assert r.json() == {
        "total": 4,
        "limit": 2,
        "offset": 0,
        "items": [
            {
                "id": 1,
                "name": "Ada Lovelace",
                "email": "c1@example.com",
                "office": "US",
                "timezone": "America/New_York",
                "work_start_hour": 9,
                "work_end_hour": 17,
                "available": False,
                "skills": [
                    {"skill_id": 2, "name": "Delta Lake", "proficiency": 4, "years_experience": 3},
                    {"skill_id": 1, "name": "Python", "proficiency": 5, "years_experience": 9},
                ],
            },
            {
                "id": 2,
                "name": "Bhaskar Rao",
                "email": "c2@example.com",
                "office": "India",
                "timezone": "Asia/Kolkata",
                "work_start_hour": 9,
                "work_end_hour": 17,
                "available": True,
                "skills": [
                    {"skill_id": 1, "name": "Python", "proficiency": 3, "years_experience": 2},
                    {"skill_id": 3, "name": "SQL", "proficiency": 5, "years_experience": 7},
                ],
            },
        ],
    }


async def test_consultant_without_skills_has_an_empty_skill_list(client):
    body = (await client.get("/api/consultants", params={"q": "pat"})).json()
    assert [(c["id"], c["skills"]) for c in body["items"]] == [(4, [])]


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"skill": "Python"}, [1, 2]),
        ({"skill": "python"}, [1, 2]),  # case-insensitive
        ({"skill": "Delta Lake"}, [1, 3]),
        ({"skill": "Kafka"}, []),  # unknown skill name
        ({"min_proficiency": 5}, [1, 2]),  # any skill at 5
        ({"min_proficiency": 4}, [1, 2]),
        ({"min_proficiency": 3}, [1, 2]),
        ({"min_proficiency": 2}, [1, 2, 3]),
        ({"location": "US"}, [1, 3]),
        ({"location": "India"}, [2, 4]),
        ({"available": True}, [2, 3]),  # no assignment covering today at >= 100%
        ({"available": False}, [1, 4]),
        ({"q": "ada"}, [1]),
        ({"q": "LOVELACE"}, [1]),  # case-insensitive name match
        ({"q": "sql"}, [2]),  # matches a skill name, not a name
        ({"q": "delta"}, [1, 3]),
        ({"q": "nobody"}, []),
    ],
)
async def test_each_filter_alone(client, params, expected):
    r = await client.get("/api/consultants", params=params)
    assert r.status_code == 200
    body = r.json()
    assert ids(body) == expected
    assert body["total"] == len(expected)


async def test_skill_and_min_proficiency_apply_to_the_same_skill(client):
    # Ada has Python 5 and Delta Lake 4; Cara has Delta Lake 2. Bhaskar's Python is only 3.
    r = await client.get("/api/consultants", params={"skill": "Python", "min_proficiency": 4})
    assert ids(r.json()) == [1]
    r = await client.get("/api/consultants", params={"skill": "Delta Lake", "min_proficiency": 3})
    assert ids(r.json()) == [1]
    # Bhaskar has a 5 in SQL, but his Python is 3, so he must not match Python >= 4.
    r = await client.get("/api/consultants", params={"skill": "Python", "min_proficiency": 5})
    assert ids(r.json()) == [1]


async def test_combined_filters_all_apply(client):
    r = await client.get(
        "/api/consultants",
        params={"skill": "Python", "location": "India", "available": True, "q": "bhask"},
    )
    assert r.status_code == 200
    assert ids(r.json()) == [2]
    # same filters but one that excludes the only candidate
    r = await client.get(
        "/api/consultants", params={"skill": "Python", "location": "India", "available": False}
    )
    assert r.json() == {"items": [], "total": 0, "limit": 25, "offset": 0}


async def test_no_match_returns_empty_items_and_zero_total(client):
    r = await client.get("/api/consultants", params={"skill": "Python", "location": "US", "q": "z"})
    assert r.status_code == 200
    assert r.json() == {"items": [], "total": 0, "limit": 25, "offset": 0}


async def test_available_ignores_partial_future_and_past_assignments(client):
    body = (await client.get("/api/consultants")).json()
    assert {c["id"]: c["available"] for c in body["items"]} == {
        1: False,  # 100% covering today
        2: True,  # only 50%
        3: True,  # 100% ended yesterday, next starts tomorrow
        4: False,  # 100% ending today (inclusive)
    }


async def test_q_treats_percent_and_underscore_literally(client):
    # Unescaped, "%" would match every name and "_" every single-character position.
    assert ids((await client.get("/api/consultants", params={"q": "%"})).json()) == [4]
    assert ids((await client.get("/api/consultants", params={"q": "a_a"})).json()) == []
    assert ids((await client.get("/api/consultants", params={"q": "' OR 1=1 --"})).json()) == []


async def test_pagination_pages_are_disjoint_and_total_is_constant(client):
    first = (await client.get("/api/consultants", params={"limit": 3, "offset": 0})).json()
    second = (await client.get("/api/consultants", params={"limit": 3, "offset": 3})).json()
    beyond = (await client.get("/api/consultants", params={"limit": 3, "offset": 10})).json()
    assert (ids(first), first["total"], first["limit"], first["offset"]) == ([1, 2, 3], 4, 3, 0)
    assert (ids(second), second["total"], second["limit"], second["offset"]) == ([4], 4, 3, 3)
    assert (beyond["items"], beyond["total"]) == ([], 4)


async def test_total_counts_matches_not_just_the_page(client):
    body = (await client.get("/api/consultants", params={"skill": "Python", "limit": 1})).json()
    assert (ids(body), body["total"]) == ([1], 2)


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"limit": -1},
        {"limit": "many"},
        {"offset": -1},
        {"min_proficiency": 0},
        {"min_proficiency": 6},
        {"location": "Mars"},
        {"available": "maybe"},
    ],
)
async def test_invalid_consultant_params_are_422(client, params):
    r = await client.get("/api/consultants", params=params)
    assert r.status_code == 422


async def test_limit_100_is_accepted_and_the_full_dataset_pages_correctly(make_client):
    client = await make_client()  # real generated dataset, 60 consultants
    page = (await client.get("/api/consultants", params={"limit": 100})).json()
    assert (page["total"], len(page["items"]), page["limit"]) == (60, 60, 100)
    default = (await client.get("/api/consultants")).json()
    assert (default["total"], len(default["items"]), default["limit"]) == (60, 25, 25)
    last = (await client.get("/api/consultants", params={"limit": 25, "offset": 50})).json()
    assert len(last["items"]) == 10
    names = [c["name"] for c in page["items"]]
    assert names == sorted(names)  # stable, name-ordered
    us = (await client.get("/api/consultants", params={"location": "US", "limit": 100})).json()
    assert us["total"] == 36
    assert {c["office"] for c in us["items"]} == {"US"}


# --- consultants: detail -----------------------------------------------------------------


async def test_consultant_detail_has_skills_assignments_and_both_request_directions(client):
    r = await client.get("/api/consultants/1")
    assert r.status_code == 200
    assert r.json() == {
        "id": 1,
        "name": "Ada Lovelace",
        "email": "c1@example.com",
        "office": "US",
        "timezone": "America/New_York",
        "work_start_hour": 9,
        "work_end_hour": 17,
        "available": False,
        "skills": [
            {"skill_id": 2, "name": "Delta Lake", "proficiency": 4, "years_experience": 3},
            {"skill_id": 1, "name": "Python", "proficiency": 5, "years_experience": 9},
        ],
        "assignments": [
            {
                "id": 1,
                "role": "Developer",
                "start_date": "2026-06-01",
                "end_date": "2027-01-31",
                "allocation_pct": 100,
                "project": {"id": 1, "name": "Lakehouse Migration"},
                "client": {"id": 1, "name": "Acme"},
            }
        ],
        "requests_made": [
            {
                "id": 1,
                "kind": "session",
                "status": "open",
                "created_at": "2026-11-01T10:00:00Z",
                "responded_at": None,
                "skill": {"id": 1, "name": "Python"},
                "requester": {"id": 1, "name": "Ada Lovelace"},
                "expert": {"id": 2, "name": "Bhaskar Rao"},
            }
        ],
        "requests_received": [
            {
                "id": 3,
                "kind": "session",
                "status": "declined",
                "created_at": "2026-11-04T10:00:00Z",
                "responded_at": "2026-11-05T10:00:00Z",
                "skill": {"id": 2, "name": "Delta Lake"},
                "requester": {"id": 3, "name": "Cara Quinn"},
                "expert": {"id": 1, "name": "Ada Lovelace"},
            },
            {
                "id": 2,
                "kind": "review",
                "status": "completed",
                "created_at": "2026-11-02T10:00:00Z",
                "responded_at": "2026-11-03T10:00:00Z",
                "skill": {"id": 2, "name": "Delta Lake"},
                "requester": {"id": 2, "name": "Bhaskar Rao"},
                "expert": {"id": 1, "name": "Ada Lovelace"},
            },
        ],
    }


async def test_consultant_detail_orders_assignments_newest_first(client):
    body = (await client.get("/api/consultants/3")).json()
    assert [a["id"] for a in body["assignments"]] == [4, 3]
    assert body["available"] is True


async def test_consultant_with_no_history_returns_empty_lists(client):
    body = (await client.get("/api/consultants/4")).json()
    assert body["skills"] == []
    assert [a["id"] for a in body["assignments"]] == [5]
    assert [r["id"] for r in body["requests_made"]] == [4]
    assert body["requests_received"] == []


async def test_unknown_consultant_is_404_with_a_message(client):
    r = await client.get("/api/consultants/999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Consultant not found"}


async def test_non_integer_consultant_id_is_422(client):
    assert (await client.get("/api/consultants/abc")).status_code == 422


# --- skills ------------------------------------------------------------------------------


async def test_skills_list_has_consultant_counts(client):
    r = await client.get("/api/skills")
    assert r.status_code == 200
    assert r.json() == {
        "items": [
            {"id": 2, "name": "Delta Lake", "consultant_count": 2},
            {"id": 1, "name": "Python", "consultant_count": 2},
            {"id": 3, "name": "SQL", "consultant_count": 1},
        ],
        "total": 3,
        "limit": 100,
        "offset": 0,
    }


async def test_skills_paginate_and_validate_limit(client):
    body = (await client.get("/api/skills", params={"limit": 1, "offset": 1})).json()
    assert ([s["name"] for s in body["items"]], body["total"]) == (["Python"], 3)
    assert (await client.get("/api/skills", params={"limit": 101})).status_code == 422


async def test_skill_with_no_consultants_counts_zero(make_client):
    data = tiny_dataset()
    data["skill"].append({"id": 4, "name": "Zig"})
    client = await make_client(data)
    items = (await client.get("/api/skills")).json()["items"]
    assert {"id": 4, "name": "Zig", "consultant_count": 0} in items


# --- projects ----------------------------------------------------------------------------


async def test_projects_list_has_client_and_team_size(client):
    r = await client.get("/api/projects")
    assert r.status_code == 200
    assert r.json() == {
        "items": [
            {"id": 2, "name": "Churn Model", "client": {"id": 2, "name": "Globex"}, "team_size": 2},
            {"id": 3, "name": "Empty Bench", "client": {"id": 2, "name": "Globex"}, "team_size": 0},
            {
                "id": 1,
                "name": "Lakehouse Migration",
                "client": {"id": 1, "name": "Acme"},
                "team_size": 2,
            },
        ],
        "total": 3,
        "limit": 25,
        "offset": 0,
    }


async def test_projects_paginate(client):
    body = (await client.get("/api/projects", params={"limit": 2, "offset": 2})).json()
    assert (ids(body), body["total"]) == ([1], 3)
    assert (await client.get("/api/projects", params={"limit": 0})).status_code == 422


async def test_project_detail_lists_the_team(client):
    r = await client.get("/api/projects/1")
    assert r.status_code == 200
    assert r.json() == {
        "id": 1,
        "name": "Lakehouse Migration",
        "client": {"id": 1, "name": "Acme"},
        "team_size": 2,
        "assignments": [
            {
                "id": 1,
                "role": "Developer",
                "start_date": "2026-06-01",
                "end_date": "2027-01-31",
                "allocation_pct": 100,
                "consultant": {"id": 1, "name": "Ada Lovelace"},
            },
            {
                "id": 2,
                "role": "Developer",
                "start_date": "2026-06-01",
                "end_date": "2027-01-31",
                "allocation_pct": 50,
                "consultant": {"id": 2, "name": "Bhaskar Rao"},
            },
        ],
    }


async def test_project_without_assignments_has_an_empty_team(client):
    body = (await client.get("/api/projects/3")).json()
    assert (body["team_size"], body["assignments"]) == (0, [])


async def test_unknown_project_is_404(client):
    r = await client.get("/api/projects/999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Project not found"}


# --- requests ----------------------------------------------------------------------------


async def test_requests_list_newest_first_with_full_bodies(client):
    r = await client.get("/api/requests", params={"limit": 1})
    assert r.status_code == 200
    assert r.json() == {
        "items": [
            {
                "id": 4,
                "kind": "session",
                "status": "accepted",
                "created_at": "2026-11-06T10:00:00Z",
                "responded_at": "2026-11-07T10:00:00Z",
                "skill": {"id": 3, "name": "SQL"},
                "requester": {"id": 4, "name": "Pat 100%"},
                "expert": {"id": 2, "name": "Bhaskar Rao"},
            }
        ],
        "total": 4,
        "limit": 1,
        "offset": 0,
    }


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, [4, 3, 2, 1]),
        ({"status": "open"}, [1]),
        ({"status": "completed"}, [2]),
        ({"status": "declined"}, [3]),
        ({"kind": "session"}, [4, 3, 1]),
        ({"kind": "review"}, [2]),
        ({"status": "completed", "kind": "review"}, [2]),
        ({"status": "completed", "kind": "session"}, []),
    ],
)
async def test_request_filters_alone_and_combined(client, params, expected):
    body = (await client.get("/api/requests", params=params)).json()
    assert ids(body) == expected
    assert body["total"] == len(expected)


async def test_requests_paginate(client):
    body = (await client.get("/api/requests", params={"limit": 2, "offset": 2})).json()
    assert (ids(body), body["total"]) == ([2, 1], 4)


@pytest.mark.parametrize(
    "params",
    [
        {"status": "pending"},
        {"kind": "workshop"},
        {"status": ""},
        {"limit": 101},
        {"limit": 0},
        {"offset": -5},
    ],
)
async def test_invalid_request_params_are_422(client, params):
    assert (await client.get("/api/requests", params=params)).status_code == 422


# --- /me ---------------------------------------------------------------------------------


async def test_me_returns_the_forwarded_databricks_user(client):
    r = await client.get(
        "/api/me",
        headers={
            "X-Forwarded-Email": "ada@koantek.example",
            "X-Forwarded-Preferred-Username": "Ada L",
        },
    )
    assert r.status_code == 200
    assert r.json() == {"email": "ada@koantek.example", "name": "Ada L", "is_dev": False}


async def test_me_without_headers_is_a_clearly_labelled_dev_user(client):
    r = await client.get("/api/me")
    assert r.status_code == 200
    assert r.json() == {"email": "dev@localhost", "name": "Local dev user", "is_dev": True}


async def test_me_with_only_an_email_uses_it_as_the_name(client):
    r = await client.get("/api/me", headers={"X-Forwarded-Email": "solo@koantek.example"})
    assert r.json() == {
        "email": "solo@koantek.example",
        "name": "solo@koantek.example",
        "is_dev": False,
    }


async def test_me_ignores_blank_headers(client):
    r = await client.get(
        "/api/me", headers={"X-Forwarded-Email": "  ", "X-Forwarded-Preferred-Username": ""}
    )
    assert r.json()["is_dev"] is True


async def test_access_token_header_is_never_echoed(client):
    token = "dapi-SECRET-TOKEN-VALUE"
    headers = {
        "X-Forwarded-Email": "ada@koantek.example",
        "X-Forwarded-Preferred-Username": "Ada L",
        "X-Forwarded-Access-Token": token,
    }
    for path in ("/api/me", "/api/consultants", "/api/consultants/1", "/api/roadmap"):
        r = await client.get(path, headers=headers)
        assert token not in r.text
        assert token not in str(r.headers)
    # token alone must not authenticate anyone either
    r = await client.get("/api/me", headers={"X-Forwarded-Access-Token": token})
    assert r.json()["is_dev"] is True


# --- roadmap -----------------------------------------------------------------------------


async def test_roadmap_lists_the_planned_write_features(client):
    r = await client.get("/api/roadmap")
    assert r.status_code == 200
    items = r.json()["items"]
    assert [i["id"] for i in items] == [
        "request-expert-session",
        "respond-to-request",
        "update-skills",
    ]
    assert all(i["status"] == "planned" and i["title"] and i["description"] for i in items)


# --- read-only: writes are 405 ----------------------------------------------------------

READ_ROUTES = [
    "/api/health",
    "/api/me",
    "/api/me/profile",
    "/api/consultants",
    "/api/consultants/1",
    "/api/skills",
    "/api/projects",
    "/api/projects/1",
    "/api/requests",
    "/api/roadmap",
    "/api/analytics/skill-coverage",
    "/api/analytics/demand-supply",
    "/api/analytics/collab-flow",
]


SNAPSHOT_PATHS = [
    "/api/consultants?limit=100",
    *[f"/api/consultants/{i}" for i in (1, 2, 3, 4)],
    "/api/projects?limit=100",
    *[f"/api/projects/{i}" for i in (1, 2, 3)],
    "/api/requests?limit=100",
    "/api/skills",
]


async def _snapshot(client) -> dict[str, object]:
    return {path: (await client.get(path)).json() for path in SNAPSHOT_PATHS}


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", [*READ_ROUTES, "/api/nope"])
async def test_write_methods_are_405_and_leave_all_data_unchanged(client, method, path):
    before = await _snapshot(client)
    assert before["/api/consultants?limit=100"]["total"] == 4  # the snapshot is not vacuous
    r = await client.request(method, path, json={"name": "hacker", "id": 1})
    assert r.status_code == 405
    assert "GET" in r.headers["allow"]
    assert await _snapshot(client) == before


async def test_every_api_route_is_get_only_and_covered_by_the_405_test():
    spec = app.openapi()["paths"]
    covered = {
        p.replace("/1", "/{consultant_id}" if "consultants" in p else "/{project_id}")
        for p in READ_ROUTES
    }
    paths = set(spec) - {"/api/health/deep"}  # deep health probes real services; no data to alter
    assert paths == covered
    assert all(set(methods) == {"get"} for methods in spec.values())


# --- review round 1 ----------------------------------------------------------------------


async def test_team_size_counts_distinct_consultants_not_assignments(client):
    # Project 2 has three assignments but only two people (Cara has two of them).
    body = (await client.get("/api/projects")).json()
    assert {p["id"]: p["team_size"] for p in body["items"]} == {1: 2, 2: 2, 3: 0}
    detail = (await client.get("/api/projects/2")).json()
    assert detail["team_size"] == 2
    assert len(detail["assignments"]) == 3


async def test_health_has_a_typed_contract(client):
    r = await client.get("/api/health")
    assert (r.status_code, r.json()) == (200, {"status": "ok"})
    op = app.openapi()["paths"]["/api/health"]["get"]
    assert op["tags"] == ["health"] and op["summary"]
    ref = op["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    assert (
        app.openapi()["components"]["schemas"][ref.rsplit("/", 1)[1]]["properties"]["status"][
            "const"
        ]
        == "ok"
    )


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api/nope", "/api/consultants/1/anything", "/api/health/deep"])
async def test_writes_to_any_api_path_are_405_without_running_probes(client, method, path):
    def boom():
        raise AssertionError("deep health probes must not run for a write")

    app.dependency_overrides[get_probes] = boom
    r = await client.request(method, path, json={})
    assert r.status_code == 405
    assert r.json() == {"detail": "Method Not Allowed"}
    assert r.headers["allow"] == "GET"


async def test_get_on_an_unknown_api_path_is_still_404(client):
    assert (await client.get("/api/nope")).status_code == 404


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("/api/consultants", {"offset": 1_000_001}),
        ("/api/requests", {"offset": 1_000_001}),
        ("/api/projects", {"offset": 1_000_001}),
        ("/api/skills", {"offset": 1_000_001}),
        ("/api/consultants", {"min_proficiency": 6}),
        ("/api/consultants", {"skill": "x" * 101}),
        ("/api/consultants", {"q": "x" * 101}),
        ("/api/consultants/0", {}),
        ("/api/consultants/-1", {}),
        ("/api/consultants/2147483648", {}),
        ("/api/projects/0", {}),
        ("/api/projects/2147483648", {}),
    ],
)
async def test_values_outside_the_bounds_are_422(client, path, params):
    assert (await client.get(path, params=params)).status_code == 422


async def test_the_largest_allowed_offset_and_id_are_accepted(client):
    r = await client.get("/api/consultants", params={"offset": 1_000_000})
    assert (r.status_code, r.json()["items"]) == (200, [])
    assert (await client.get("/api/consultants/2147483647")).status_code == 404
    assert (await client.get("/api/projects/2147483647")).status_code == 404


async def test_404_responses_are_documented_with_a_typed_error_model():
    paths = app.openapi()["paths"]
    for path in ("/api/consultants/{consultant_id}", "/api/projects/{project_id}"):
        schema = paths[path]["get"]["responses"]["404"]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/ErrorRead"}
    err = app.openapi()["components"]["schemas"]["ErrorRead"]
    assert err["properties"]["detail"]["type"] == "string"


async def test_every_authenticated_user_sees_the_same_shared_data(client):
    a = await client.get("/api/requests", headers={"X-Forwarded-Email": "a@koantek.example"})
    b = await client.get("/api/requests", headers={"X-Forwarded-Email": "b@koantek.example"})
    assert a.status_code == b.status_code == 200
    assert a.json() == b.json() and a.json()["total"] == 4


# --- review round 2 ----------------------------------------------------------------------


async def test_me_without_identity_is_401_when_deployed(client, monkeypatch):
    monkeypatch.setattr("app.deps.settings.databricks_app_name", "matchmaker")
    for headers in ({}, {"X-Forwarded-Email": "  ", "X-Forwarded-Preferred-Username": ""}):
        r = await client.get("/api/me", headers=headers)
        assert r.status_code == 401
        assert r.json() == {"detail": "Authentication required"}
    # a token alone is not an identity
    r = await client.get("/api/me", headers={"X-Forwarded-Access-Token": "dapi-x"})
    assert r.status_code == 401


async def test_me_with_identity_still_works_when_deployed(client, monkeypatch):
    monkeypatch.setattr("app.deps.settings.databricks_app_name", "matchmaker")
    r = await client.get("/api/me", headers={"X-Forwarded-Email": "ada@koantek.example"})
    assert r.status_code == 200
    assert r.json() == {
        "email": "ada@koantek.example",
        "name": "ada@koantek.example",
        "is_dev": False,
    }


async def test_other_routes_do_not_need_an_identity_even_when_deployed(client, monkeypatch):
    monkeypatch.setattr("app.deps.settings.databricks_app_name", "matchmaker")
    for path in ("/api/health", "/api/consultants", "/api/roadmap", "/api/skills"):
        assert (await client.get(path)).status_code == 200


async def test_me_401_is_documented_with_the_error_model():
    schema = app.openapi()["paths"]["/api/me"]["get"]["responses"]["401"]["content"]
    assert schema["application/json"]["schema"] == {"$ref": "#/components/schemas/ErrorRead"}


@pytest.mark.parametrize("param", ["q", "skill"])
@pytest.mark.parametrize("value", ["a\x00b", "\x00", "ada\x00"])
async def test_nul_characters_in_text_filters_are_422(client, param, value):
    r = await client.get("/api/consultants", params={param: value})
    assert r.status_code == 422
    assert (await client.get(f"/api/consultants?{param}=a%00b")).status_code == 422


async def test_405_is_documented_in_code_but_hidden_from_the_schema(client):
    assert not any("{path}" in p for p in app.openapi()["paths"])
    r = await client.post("/api/nope")
    assert (r.status_code, r.headers["allow"], r.json()) == (
        405,
        "GET",
        {"detail": "Method Not Allowed"},
    )


# --- review round 3 ----------------------------------------------------------------------

DB_FAILURES = [
    asyncpg.CannotConnectNowError("host db-secret.example:5432 password=hunter2"),
    asyncpg.PostgresConnectionError("password=hunter2"),
    OSError("connect to db-secret.example failed"),
    TimeoutError("password=hunter2"),
    OperationalError("SELECT secret", {}, Exception("password=hunter2")),
    InterfaceError("SELECT secret", {}, Exception("password=hunter2")),
]


@pytest.mark.parametrize("failure", DB_FAILURES, ids=lambda f: type(f).__name__)
@pytest.mark.parametrize(
    "path",
    [
        "/api/consultants",
        "/api/consultants/1",
        "/api/projects/1",
        "/api/requests",
        "/api/skills",
        "/api/me/profile",
    ],
)
async def test_database_failure_is_a_sanitized_503(client, failure, path, caplog):
    async def broken_session():
        class Broken:
            async def execute(self, *a, **k):
                raise failure

        yield Broken()

    app.dependency_overrides[get_session] = broken_session
    # a well-formed email, so /me/profile really reaches the database (dev@localhost would not)
    r = await client.get(path, headers={"X-Forwarded-Email": "someone@example.com"})
    assert r.status_code == 503
    assert r.json() == {"detail": "Database unavailable"}
    assert "hunter2" not in r.text and "db-secret" not in r.text
    assert "hunter2" not in caplog.text and "db-secret" not in caplog.text


async def test_the_same_app_recovers_after_a_database_failure(client):
    healthy = app.dependency_overrides[get_session]
    state = {"fail": True}

    async def flaky_session():
        if state["fail"]:

            class Broken:
                async def execute(self, *a, **k):
                    raise OSError("db-secret.example unreachable")

            yield Broken()
        else:
            async for session in healthy():
                yield session

    app.dependency_overrides[get_session] = flaky_session
    down = await client.get("/api/skills")
    assert (down.status_code, down.json()) == (503, {"detail": "Database unavailable"})
    state["fail"] = False
    up = await client.get("/api/skills")
    assert up.status_code == 200 and up.json()["total"] == 3


async def test_503_is_documented_with_the_error_model():
    responses = app.openapi()["paths"]["/api/consultants"]["get"]["responses"]
    assert responses["503"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorRead"
    }


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (
            "/api/consultants",
            {"skill", "min_proficiency", "location", "available", "q", "limit", "offset"},
        ),
        ("/api/requests", {"status", "kind", "limit", "offset"}),
    ],
)
async def test_filters_are_individual_query_parameters_in_the_contract(path, expected):
    params = app.openapi()["paths"][path]["get"]["parameters"]
    assert {p["name"] for p in params} == expected
    assert all(p["in"] == "query" for p in params)


# --- final pass --------------------------------------------------------------------------

from databricks.sdk import errors as sdk_errors  # noqa: E402

from app import db  # noqa: E402
from app import deep_health as deep_health_module  # noqa: E402

SDK_FAILURES = [
    sdk_errors.TemporarilyUnavailable("token endpoint down; secret=hunter2"),
    sdk_errors.DeadlineExceeded("hunter2 timed out"),
    sdk_errors.DatabricksError("hunter2 rejected"),
]


@pytest.fixture
def lakebase_engine(monkeypatch):
    """The real Lakebase connect path (token mint -> asyncpg) with the mint faked to fail."""
    monkeypatch.setattr(db, "CONNECT_RETRY_SECONDS", 0)
    monkeypatch.setattr(db.settings, "pgpassword", "")
    return db.make_engine("")


@pytest.mark.parametrize("failure", SDK_FAILURES, ids=lambda f: type(f).__name__)
async def test_token_mint_failure_becomes_a_plain_connection_error(
    lakebase_engine, monkeypatch, failure
):
    def mint():
        raise failure

    monkeypatch.setattr(deep_health_module, "_lakebase_token", mint)
    with pytest.raises(ConnectionError) as info:
        await db._connect_lakebase()
    assert type(info.value) is ConnectionError
    assert "hunter2" not in str(info.value) and info.value.__cause__ is None
    assert info.value.__suppress_context__


@pytest.mark.parametrize("failure", SDK_FAILURES, ids=lambda f: type(f).__name__)
async def test_token_mint_failure_yields_a_sanitized_503(
    lakebase_engine, monkeypatch, client, failure, caplog
):
    def mint():
        raise failure

    monkeypatch.setattr(deep_health_module, "_lakebase_token", mint)
    maker = async_sessionmaker(lakebase_engine, expire_on_commit=False)

    async def real_path_session():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_session] = real_path_session
    r = await client.get("/api/consultants")
    assert (r.status_code, r.json()) == (503, {"detail": "Database unavailable"})
    assert "hunter2" not in r.text and "hunter2" not in caplog.text
    await lakebase_engine.dispose()


async def test_projects_and_skills_use_the_shared_page_params_with_flat_query_params():
    paths = app.openapi()["paths"]
    for path in ("/api/projects", "/api/skills"):
        params = paths[path]["get"]["parameters"]
        assert {p["name"]: p["in"] for p in params} == {"limit": "query", "offset": "query"}
    default = {
        path: {p["name"]: p["schema"]["default"] for p in paths[path]["get"]["parameters"]}
        for path in ("/api/projects", "/api/skills")
    }
    assert default["/api/projects"] == {"limit": 25, "offset": 0}
    assert default["/api/skills"] == {"limit": 100, "offset": 0}
