"""GET /api/me/profile: the caller's own consultant profile, found by the signed-in email.

A small hand-written dataset with a pinned "today" (2026-12-01), so every allocation number can
be worked out by hand. Ada's dates sit exactly on month and "today" boundaries.
"""

from datetime import UTC, date, datetime

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db import make_engine
from app.deps import get_session, get_today
from app.main import app
from app.seed import seed

TODAY = date(2026, 12, 1)
ADA = {"X-Forwarded-Email": "ADA@Example.COM"}  # stored lower-case: the match is case-insensitive
BOB = {"X-Forwarded-Email": "bob@example.com"}
NOBODY = {"X-Forwarded-Email": "stranger@example.com"}
NO_PROFILE = {"detail": "No consultant profile for you yet"}


def _dt(day: int) -> datetime:
    return datetime(2026, 11, day, 10, 0, tzinfo=UTC)


def dataset() -> dict[str, list[dict]]:
    def person(id_, name):
        return {
            "id": id_,
            "name": name,
            "email": f"{name.split()[0].lower()}@example.com",
            "office": "US",
            "timezone": "America/New_York",
            "work_start_hour": 9,
            "work_end_hour": 17,
        }

    def assignment(id_, who, start, end, pct, project_id=1):
        return {
            "id": id_,
            "consultant_id": who,
            "project_id": project_id,
            "role": "Developer",
            "start_date": start,
            "end_date": end,
            "allocation_pct": pct,
        }

    def request(id_, requester, expert, status):
        return {
            "id": id_,
            "requester_id": requester,
            "expert_id": expert,
            "skill_id": 1,
            "kind": "session",
            "status": status,
            "created_at": _dt(id_),
            "responded_at": None if status == "open" else _dt(id_ + 1),
        }

    return {
        "client": [{"id": 1, "name": "Acme"}],
        "skill": [{"id": 1, "name": "Python"}, {"id": 2, "name": "SQL"}],
        "consultant": [person(1, "Ada Lovelace"), person(2, "Bob Ray"), person(3, "Cy Young")],
        "project": [{"id": 1, "client_id": 1, "name": "Lakehouse Migration"}],
        "consultant_skill": [
            {"id": 1, "consultant_id": 1, "skill_id": 1, "proficiency": 5, "years_experience": 9},
            {"id": 2, "consultant_id": 1, "skill_id": 2, "proficiency": 3, "years_experience": 2},
            {"id": 3, "consultant_id": 2, "skill_id": 1, "proficiency": 4, "years_experience": 6},
        ],
        "assignment": [
            # Ada. In the window 2026-06 .. 2027-05:
            assignment(1, 1, date(2026, 6, 15), date(2026, 12, 1), 50),  # ends today (inclusive)
            assignment(2, 1, date(2026, 12, 1), date(2027, 2, 28), 25),  # starts today
            assignment(3, 1, date(2026, 5, 1), date(2026, 5, 31), 100),  # ends before the window
            assignment(4, 1, date(2027, 6, 1), date(2027, 8, 1), 75),  # starts after the window
            # Bob: overbooked, to show the cap is not applied; one 1-day assignment on a month end
            assignment(5, 2, date(2026, 1, 1), date(2027, 12, 31), 100),
            assignment(6, 2, date(2026, 11, 15), date(2026, 12, 15), 100),
            assignment(7, 2, date(2026, 6, 30), date(2026, 6, 30), 25),
        ],
        "request": [
            request(1, 1, 2, "open"),  # Ada sent, pending
            request(2, 1, 2, "completed"),  # Ada sent, finished
            request(3, 2, 1, "open"),  # for Ada, waiting
            request(4, 2, 1, "open"),  # for Ada, waiting
            request(5, 3, 1, "declined"),  # for Ada, answered
        ],
    }


@pytest.fixture
async def make_client(tmp_path, monkeypatch):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path / 'profile.db'}")
    clients: list[httpx.AsyncClient] = []

    async def build(today: date = TODAY) -> httpx.AsyncClient:
        monkeypatch.setattr("app.seed.generate", lambda me=None: dataset())
        await seed(engine)
        maker = async_sessionmaker(engine, expire_on_commit=False)

        async def session_override():
            async with maker() as session:
                yield session

        app.dependency_overrides[get_session] = session_override
        app.dependency_overrides[get_today] = lambda: today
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
    return await make_client()


def timeline(body: dict) -> dict[str, int]:
    return {m["month"]: m["allocation_pct"] for m in body["allocation"]["timeline"]}


# --- who you are ---------------------------------------------------------------------------


async def test_profile_is_found_by_email_ignoring_case_with_the_full_consultant(client):
    r = await client.get("/api/me/profile", headers=ADA)
    assert r.status_code == 200
    body = r.json()
    consultant = body["consultant"]
    assert (consultant["id"], consultant["name"], consultant["email"]) == (
        1,
        "Ada Lovelace",
        "ada@example.com",
    )
    assert [(s["name"], s["proficiency"], s["years_experience"]) for s in consultant["skills"]] == [
        ("Python", 5, 9),
        ("SQL", 3, 2),
    ]
    first = consultant["assignments"][0]
    assert first["project"] == {"id": 1, "name": "Lakehouse Migration"}
    assert first["client"] == {"id": 1, "name": "Acme"}
    assert (first["start_date"], first["end_date"], first["allocation_pct"]) == (
        "2027-06-01",
        "2027-08-01",
        75,
    )
    assert len(consultant["assignments"]) == 4
    assert sorted(x["id"] for x in consultant["requests_made"]) == [1, 2]
    assert sorted(x["id"] for x in consultant["requests_received"]) == [3, 4, 5]


async def test_two_identities_each_see_their_own_profile(client):
    ada = (await client.get("/api/me/profile", headers=ADA)).json()
    bob = (await client.get("/api/me/profile", headers=BOB)).json()
    assert (ada["consultant"]["id"], bob["consultant"]["id"]) == (1, 2)
    assert [s["name"] for s in bob["consultant"]["skills"]] == ["Python"]


async def test_an_email_that_matches_no_consultant_is_404_with_a_friendly_message(client):
    r = await client.get("/api/me/profile", headers=NOBODY)
    assert (r.status_code, r.json()) == (404, NO_PROFILE)


async def test_a_caller_with_only_a_username_has_no_profile(client):
    r = await client.get("/api/me/profile", headers={"X-Forwarded-Preferred-Username": "ada"})
    assert (r.status_code, r.json()) == (404, NO_PROFILE)


async def test_a_client_supplied_id_is_ignored_the_profile_comes_from_the_identity(client):
    r = await client.get("/api/me/profile", params={"consultant_id": 2, "id": 2}, headers=ADA)
    assert r.status_code == 200
    assert r.json()["consultant"]["id"] == 1


async def test_a_partial_email_does_not_match(client):
    r = await client.get("/api/me/profile", headers={"X-Forwarded-Email": "ada@example.co"})
    assert r.status_code == 404
    r = await client.get("/api/me/profile", headers={"X-Forwarded-Email": "%@example.com"})
    assert r.status_code == 404  # LIKE wildcards are literal


# --- pending counts ------------------------------------------------------------------------


async def test_pending_counts_are_the_open_requests_sent_and_received(client):
    ada = (await client.get("/api/me/profile", headers=ADA)).json()
    assert (ada["sent_pending"], ada["received_pending"]) == (1, 2)  # completed/declined excluded
    bob = (await client.get("/api/me/profile", headers=BOB)).json()
    assert (bob["sent_pending"], bob["received_pending"]) == (2, 1)


async def test_a_consultant_with_no_open_requests_or_assignments_has_zero_and_full_capacity(
    client,
):
    r = await client.get("/api/me/profile", headers={"X-Forwarded-Email": "cy@example.com"})
    body = r.json()  # Cy sent one declined request and has no assignments at all
    assert (body["sent_pending"], body["received_pending"]) == (0, 0)
    assert body["allocation"]["current_allocation_pct"] == 0
    assert body["allocation"]["capacity_pct"] == 100
    assert set(timeline(body).values()) == {0}


# --- allocation ----------------------------------------------------------------------------


async def test_current_allocation_counts_assignments_covering_today_inclusively(client):
    body = (await client.get("/api/me/profile", headers=ADA)).json()
    # #1 ends today (50) and #2 starts today (25); #3 ended before, #4 starts after
    assert body["allocation"]["current_allocation_pct"] == 75
    assert body["allocation"]["capacity_pct"] == 25


async def test_the_timeline_has_twelve_months_six_back_and_five_ahead_with_overlap_sums(client):
    body = (await client.get("/api/me/profile", headers=ADA)).json()
    months = [m["month"] for m in body["allocation"]["timeline"]]
    assert months == [
        "2026-06",
        "2026-07",
        "2026-08",
        "2026-09",
        "2026-10",
        "2026-11",
        "2026-12",
        "2027-01",
        "2027-02",
        "2027-03",
        "2027-04",
        "2027-05",
    ]
    assert timeline(body) == {
        "2026-06": 50,  # #1 starts mid-month; #3 ended 05-31, so it is not in June
        "2026-07": 50,
        "2026-08": 50,
        "2026-09": 50,
        "2026-10": 50,
        "2026-11": 50,
        "2026-12": 75,  # #1 ends 12-01 (first day of the month still counts) + #2 starts 12-01
        "2027-01": 25,
        "2027-02": 25,  # #2 ends 02-28, the last day of the month
        "2027-03": 0,
        "2027-04": 0,
        "2027-05": 0,  # #4 starts 06-01, the day after the window
    }


async def test_overbooked_allocation_is_reported_uncapped_and_capacity_floors_at_zero(client):
    body = (await client.get("/api/me/profile", headers=BOB)).json()
    assert body["allocation"]["current_allocation_pct"] == 200
    assert body["allocation"]["capacity_pct"] == 0
    line = timeline(body)
    assert line["2026-06"] == 125  # a one-day assignment on 06-30 still counts for June
    assert line["2026-07"] == 100
    assert line["2026-11"] == 200 and line["2026-12"] == 200
    assert line["2027-01"] == 100


async def test_the_window_follows_today_across_a_year_boundary(make_client):
    client = await make_client(today=date(2027, 1, 31))
    body = (await client.get("/api/me/profile", headers=ADA)).json()
    months = [m["month"] for m in body["allocation"]["timeline"]]
    assert months[0] == "2026-07" and months[-1] == "2027-06" and len(months) == 12
    assert timeline(body)["2027-06"] == 75  # #4 now falls inside the window
    assert body["allocation"]["current_allocation_pct"] == 25  # only #2 covers 2027-01-31


# --- local dev fallback ---------------------------------------------------------------------


async def test_dev_fallback_uses_the_seed_email_so_local_dev_shows_your_profile(
    client, monkeypatch
):
    monkeypatch.setattr("app.deps.settings.seed_me_email", "Ada@Example.com")
    me = (await client.get("/api/me")).json()
    assert me == {"email": "Ada@Example.com", "name": "Local dev user", "is_dev": True}
    r = await client.get("/api/me/profile")
    assert r.status_code == 200
    assert r.json()["consultant"]["id"] == 1


async def test_dev_fallback_without_a_seed_email_is_unchanged_and_has_no_profile(client):
    me = (await client.get("/api/me")).json()
    assert me == {"email": "dev@localhost", "name": "Local dev user", "is_dev": True}
    r = await client.get("/api/me/profile")
    assert (r.status_code, r.json()) == (404, NO_PROFILE)


async def test_real_headers_win_over_the_seed_email(client, monkeypatch):
    monkeypatch.setattr("app.deps.settings.seed_me_email", "ada@example.com")
    r = await client.get("/api/me/profile", headers=BOB)
    assert r.json()["consultant"]["id"] == 2


async def test_deployed_without_identity_is_401_even_when_a_seed_email_is_set(client, monkeypatch):
    monkeypatch.setattr("app.deps.settings.databricks_app_name", "matchmaker")
    monkeypatch.setattr("app.deps.settings.seed_me_email", "ada@example.com")
    r = await client.get("/api/me/profile")
    assert (r.status_code, r.json()) == (401, {"detail": "Authentication required"})


# --- contract ------------------------------------------------------------------------------


async def test_profile_is_get_only_and_writes_are_405(client):
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        r = await client.request(method, "/api/me/profile", json={"x": 1}, headers=ADA)
        assert r.status_code == 405


async def test_the_openapi_contract_types_the_profile_and_its_errors():
    spec = app.openapi()
    op = spec["paths"]["/api/me/profile"]["get"]
    assert set(spec["paths"]["/api/me/profile"]) == {"get"}
    assert op["tags"] == ["me"] and op["summary"]
    ok = op["responses"]["200"]["content"]["application/json"]["schema"]
    assert ok == {"$ref": "#/components/schemas/MeProfileRead"}
    for status in ("401", "404", "503"):
        schema = op["responses"][status]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/ErrorRead"}
    schemas = spec["components"]["schemas"]
    assert set(schemas["MeProfileRead"]["properties"]) == {
        "consultant",
        "sent_pending",
        "received_pending",
        "allocation",
    }
    assert set(schemas["AllocationRead"]["properties"]) == {
        "as_of",
        "current_allocation_pct",
        "capacity_pct",
        "timeline",
    }
    assert set(schemas["AllocationMonthRead"]["properties"]) == {"month", "allocation_pct"}
    assert schemas["AllocationRead"]["properties"]["as_of"]["format"] == "date"
    assert schemas["AllocationRead"]["properties"]["capacity_pct"]["minimum"] == 0
    assert schemas["AllocationMonthRead"]["properties"]["allocation_pct"]["minimum"] == 0
    assert "pattern" in schemas["AllocationMonthRead"]["properties"]["month"]


# --- boundary: the forwarded email is validated before it is ever used in a query ------------


@pytest.mark.parametrize(
    "email",
    ["not-an-email", "ada@example", "ada@@example.com", "a da@example.com", "x" * 250 + "@a.co"],
)
async def test_a_malformed_or_overlong_email_is_no_match_and_never_queried(
    client, monkeypatch, email
):
    queried = []

    async def spy(*args, **kwargs):
        queried.append(args)

    monkeypatch.setattr("app.routers.me_profile.load_consultant_detail", spy)
    r = await client.get("/api/me/profile", headers={"X-Forwarded-Email": email})
    assert (r.status_code, r.json()) == (404, NO_PROFILE)
    assert queried == []


async def test_an_email_of_exactly_254_characters_is_still_looked_up(client, monkeypatch):
    seen = []

    async def spy(session, today, where):
        seen.append(True)
        return None

    monkeypatch.setattr("app.routers.me_profile.load_consultant_detail", spy)
    email = "a" * (254 - len("@example.com")) + "@example.com"
    assert len(email) == 254
    r = await client.get("/api/me/profile", headers={"X-Forwarded-Email": email})
    assert r.status_code == 404 and seen == [True]


async def test_the_allocation_block_says_which_day_it_was_computed_for(client):
    body = (await client.get("/api/me/profile", headers=ADA)).json()
    assert body["allocation"]["as_of"] == "2026-12-01"
