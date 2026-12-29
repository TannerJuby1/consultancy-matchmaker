from app.generate import generate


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
