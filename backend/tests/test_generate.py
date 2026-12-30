import hashlib

import pytest

from app.config import settings
from app.generate import ME_ID, generate, me_from_settings


def test_generator_is_deterministic():
    assert generate() == generate()


def test_row_counts_are_in_the_planned_ranges():
    data = generate()
    assert len(data["consultant"]) == 60
    assert len(data["client"]) == 15
    assert len(data["project"]) == 40
    assert len(data["request"]) == 120
    assert len(data["skill"]) >= 15


def test_every_foreign_key_resolves():
    data = generate()
    ids = {name: {row["id"] for row in data[name]} for name in data if "id" in data[name][0]}
    for row in data["project"]:
        assert row["client_id"] in ids["client"]
    for row in data["consultant_skill"]:
        assert row["consultant_id"] in ids["consultant"]
        assert row["skill_id"] in ids["skill"]
    for row in data["assignment"]:
        assert row["consultant_id"] in ids["consultant"]
        assert row["project_id"] in ids["project"]
    for row in data["request"]:
        assert row["requester_id"] in ids["consultant"]
        assert row["expert_id"] in ids["consultant"]
        assert row["skill_id"] in ids["skill"]
        assert row["requester_id"] != row["expert_id"]


def test_consultant_skills_have_valid_ranges_and_no_duplicates():
    data = generate()
    pairs = [(r["consultant_id"], r["skill_id"]) for r in data["consultant_skill"]]
    assert len(pairs) == len(set(pairs))
    assert all(1 <= r["proficiency"] <= 5 for r in data["consultant_skill"])
    assert all(0 <= r["years_experience"] <= 15 for r in data["consultant_skill"])
    years = [r["years_experience"] for r in data["consultant_skill"]]
    assert min(years) == 0
    assert max(years) > 10
    per_consultant: dict[int, int] = {}
    for consultant_id, _ in pairs:
        per_consultant[consultant_id] = per_consultant.get(consultant_id, 0) + 1
    assert len(per_consultant) == 60
    assert all(3 <= n <= 8 for n in per_consultant.values())


def test_both_offices_with_plausible_time_zones_and_hours():
    consultants = generate()["consultant"]
    zones = {c["office"]: set() for c in consultants}
    for c in consultants:
        zones[c["office"]].add(c["timezone"])
        assert 0 <= c["work_start_hour"] < c["work_end_hour"] <= 24
    assert set(zones) == {"US", "India"}
    assert zones["India"] == {"Asia/Kolkata"}
    assert zones["US"] <= {
        "America/New_York",
        "America/Chicago",
        "America/Denver",
        "America/Los_Angeles",
    }


def test_requests_cover_all_statuses_and_responded_at_is_consistent():
    requests = generate()["request"]
    assert {r["status"] for r in requests} == {"open", "accepted", "completed", "declined"}
    assert {r["kind"] for r in requests} == {"session", "review"}
    for r in requests:
        if r["status"] == "open":
            assert r["responded_at"] is None
        else:
            assert r["responded_at"] is not None
            assert r["responded_at"] >= r["created_at"]


def test_assignments_have_allocation_and_ordered_dates():
    assignments = generate()["assignment"]
    assert assignments
    for a in assignments:
        assert 0 <= a["allocation_pct"] <= 100
        assert a["start_date"] <= a["end_date"]


def test_data_is_fictional():
    consultants = generate()["consultant"]
    assert all(c["email"].endswith("@example.com") for c in consultants)
    assert len({c["email"] for c in consultants}) == 60


# --- seeding "me" onto consultant 60 -------------------------------------------------------

ME = ("Test Person", "Test.Person@Example.com")
# sha256 of repr(generate()) before `me` existed: the default output must never change.
DEFAULT_FINGERPRINT = "8adc2017c0488034a8c0c1e22d479f28d5f94abaf1edfa20835331207b7c1ee0"


def test_default_output_is_unchanged_by_the_me_feature():
    first, second = generate(), generate(None)
    assert first == second
    assert hashlib.sha256(repr(first).encode()).hexdigest() == DEFAULT_FINGERPRINT


def test_me_overrides_only_name_and_email_of_consultant_60():
    plain, mine = generate(), generate(me=ME)
    assert mine["consultant"][59] == {
        **plain["consultant"][59],
        "id": ME_ID,
        "name": "Test Person",
        "email": "test.person@example.com",  # lower-cased: the email is the natural key
    }
    assert ME_ID == 60
    assert mine["consultant"][:59] == plain["consultant"][:59]
    for table in plain:
        if table != "consultant":
            assert mine[table] == plain[table], table  # every other row is identical


def test_me_leaves_every_count_unchanged():
    assert {k: len(v) for k, v in generate(me=ME).items()} == {
        k: len(v) for k, v in generate().items()
    }


def test_me_is_deterministic_and_does_not_mutate_a_later_default_run():
    assert generate(me=ME) == generate(me=ME)
    assert generate() == generate(None)


def test_consultant_60_has_the_shape_the_personal_home_relies_on():
    data = generate()
    assert data["consultant"][59]["office"] == "US"
    assert sum(r["consultant_id"] == 60 for r in data["consultant_skill"]) == 7
    assert sum(a["consultant_id"] == 60 for a in data["assignment"]) == 2
    sent = [r["status"] for r in data["request"] if r["requester_id"] == 60]
    got = [r["status"] for r in data["request"] if r["expert_id"] == 60]
    assert sent.count("open") == 2 and len(sent) == 3
    assert got == ["open"] * 3


@pytest.mark.parametrize(
    ("name", "email", "expected"),
    [
        ("Test Person", "Test.Person@Example.com", ("Test Person", "test.person@example.com")),
        ("  Test Person ", " a@b.co ", ("Test Person", "a@b.co")),
        ("", "a@b.co", None),
        ("Test Person", "", None),
        ("  ", "  ", None),
    ],
)
def test_me_from_settings_needs_both_values(monkeypatch, name, email, expected):
    monkeypatch.setattr(settings, "seed_me_name", name)
    monkeypatch.setattr(settings, "seed_me_email", email)
    assert me_from_settings() == expected


SECRET_EMAIL = "not an email at all"


BAD_EMAILS = [SECRET_EMAIL, "a@b", "a@@b.co", "a b@c.co", "@b.co", "a@b.", "x\n@y.co"]


@pytest.mark.parametrize("bad", BAD_EMAILS)
def test_me_from_settings_rejects_an_invalid_email_without_echoing_it(monkeypatch, bad):
    monkeypatch.setattr(settings, "seed_me_name", "Test Person")
    monkeypatch.setattr(settings, "seed_me_email", bad)
    with pytest.raises(ValueError, match="SEED_ME_EMAIL") as error:
        me_from_settings()
    assert bad.strip() not in str(error.value) or bad.strip() == ""


def test_me_from_settings_rejects_a_name_over_100_characters_without_echoing_it(monkeypatch):
    long_name = "N" * 101
    monkeypatch.setattr(settings, "seed_me_name", long_name)
    monkeypatch.setattr(settings, "seed_me_email", "a@b.co")
    with pytest.raises(ValueError, match="SEED_ME_NAME") as error:
        me_from_settings()
    assert long_name not in str(error.value)
    monkeypatch.setattr(settings, "seed_me_name", "N" * 100)
    assert me_from_settings() == ("N" * 100, "a@b.co")


def test_generate_validates_me_itself_too():
    with pytest.raises(ValueError, match="SEED_ME_EMAIL"):
        generate(me=("Test Person", SECRET_EMAIL))
    with pytest.raises(ValueError, match="SEED_ME_NAME"):
        generate(me=("", "a@b.co"))
    with pytest.raises(ValueError, match="SEED_ME_NAME"):
        generate(me=("N" * 101, "a@b.co"))
