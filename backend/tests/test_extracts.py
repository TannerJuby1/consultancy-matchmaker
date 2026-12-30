"""The four messy departmental extracts, and the executable spec of the pipeline's silver layer.

`reference_silver` below is a pure-Python twin of the SQL in `pipelines/matchmaker/`: same
normalization rules, applied to the rendered files. If it reproduces the canonical dataset, the
files are lossless and the rules are right; the SQL then only has to do the same thing.
"""

import csv
import json
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import extracts
from app.extracts import REJECT_ROWS, ExtractStats, expected_stats, natural_keys, render
from app.generate import SKILLS, generate

PIPELINE_DIR = Path(__file__).resolve().parents[2] / "pipelines" / "matchmaker"


@pytest.fixture(scope="module")
def out(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("extracts")
    render(path)
    return path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# --- the reference normalizer (same rules as the SQL silver) ---


def norm_id(raw: str) -> str:
    return raw.strip().upper()


def norm_skill(raw: str) -> str:
    return " ".join(re.sub(r"[-_]", " ", raw.lower()).split())


def parse_ts(raw: str | None) -> datetime | None:
    """None for blank or unparseable text (callers decide whether that is a reject)."""
    if raw is None or not raw.strip():
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%m/%d/%Y %H:%M"):
        try:
            return datetime.strptime(raw.strip(), fmt)  # naive, meaning UTC
        except ValueError:
            continue
    return None


def valid_iso_date(raw: str) -> bool:
    try:
        return bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw)) and bool(
            datetime.strptime(raw, "%Y-%m-%d")
        )
    except ValueError:
        return False


def latest_survey(rows: list[dict[str, str]], alias: dict[str, str]):
    """Validate each raw survey row FIRST, then keep the latest valid one per (person, skill).

    Validation before ranking means a newer invalid row cannot suppress an older valid one.
    Returns {(emp_id, skill name): row}.
    """
    latest: dict[tuple[str, str], dict[str, str]] = {}
    for r in rows:
        rating, years = r["rating"].strip(), r["years_experience"].strip()
        valid = (
            re.fullmatch(r"[0-9]+", rating)
            and 1 <= int(rating) <= 10
            and re.fullmatch(r"[0-9]+", years)
            and norm_id(r["emp_id"])
            and norm_skill(r["skill"]) in alias
            and valid_iso_date(r["survey_date"].strip())
        )
        if not valid:
            continue
        key = (norm_id(r["emp_id"]), alias[norm_skill(r["skill"])])
        if key not in latest or r["survey_date"] > latest[key]["survey_date"]:
            latest[key] = r
    return latest


def classify_request(r: dict[str, str], known_ids: set[str], alias: dict[str, str]) -> str | None:
    """The reject reason for one request-log row, or None if it belongs in silver_request."""
    if norm_id(r["requester_id"]) not in known_ids:
        return "unknown_requester"
    if norm_id(r["expert_id"]) not in known_ids:
        return "unknown_expert"
    if norm_skill(r["skill"]) not in alias:
        return "unknown_skill"
    responded_given = bool(r["responded_at"].strip())
    if parse_ts(r["created_at"]) is None or (
        responded_given and parse_ts(r["responded_at"]) is None
    ):
        return "bad_timestamp"
    return None


def reference_silver(out_dir: Path) -> tuple[dict[str, Counter], Counter]:
    """Return (silver as natural-key tuples per table, Counter of (request_id, reason))."""
    hr = read_csv(out_dir / "hr" / "hr_roster.csv")
    psa = read_jsonl(out_dir / "psa" / "psa_projects.jsonl")
    survey = read_csv(out_dir / "survey" / "skills_survey.csv")
    log = read_csv(out_dir / "requests" / "request_log.csv")
    alias = {name.lower(): name for name in SKILLS}

    consultants = {
        norm_id(r["emp_id"]): (
            r["work_email"].strip().lower(),
            r["full_name"].strip(),
            r["office"].strip(),
            r["timezone"].strip(),
            int(r["work_start_hour"]),
            int(r["work_end_hour"]),
        )
        for r in hr
    }
    email = {emp: row[0] for emp, row in consultants.items()}

    latest = latest_survey(survey, alias)

    projects = {
        norm_id(r["project_id"]): (r["project_name"].strip(), r["client_name"].strip())
        for r in psa
        if r["record"] == "project"
    }

    silver: dict[str, Counter] = {
        "consultant": Counter(consultants.values()),
        "skill": Counter((name,) for name in SKILLS),
        "consultant_skill": Counter(
            (email[emp], skill, -(-int(r["rating"]) // 2), int(r["years_experience"]))
            for (emp, skill), r in latest.items()
        ),
        "client": Counter((c,) for c in {client for _, client in projects.values()}),
        "project": Counter(projects.values()),
        "assignment": Counter(
            (
                email[norm_id(r["emp_id"])],
                projects[norm_id(r["project_id"])][0],
                r["role"],
                datetime.strptime(r["start_date"], "%Y-%m-%d").date(),
                datetime.strptime(r["end_date"], "%Y-%m-%d").date(),
                int(r["allocation_pct"]),
            )
            for r in psa
            if r["record"] == "assignment"
        ),
        "request": Counter(),
    }
    reasons: Counter = Counter()
    for r in log:
        reason = classify_request(r, set(consultants), alias)
        if reason:
            reasons[(r["request_id"].strip(), reason)] += 1
            continue
        silver["request"][
            (
                email[norm_id(r["requester_id"])],
                email[norm_id(r["expert_id"])],
                alias[norm_skill(r["skill"])],
                r["kind"],
                parse_ts(r["created_at"]),
                r["status"],
                parse_ts(r["responded_at"]),
            )
        ] += 1
    return silver, reasons


# --- tests ---


def test_render_is_byte_for_byte_deterministic(out, tmp_path):
    render(tmp_path)
    for rel in (
        "hr/hr_roster.csv",
        "psa/psa_projects.jsonl",
        "survey/skills_survey.csv",
        "requests/request_log.csv",
    ):
        assert (out / rel).read_bytes() == (tmp_path / rel).read_bytes(), rel


def test_render_returns_the_pure_expected_stats(tmp_path):
    stats = render(tmp_path)
    assert stats == expected_stats(generate())
    assert isinstance(stats, ExtractStats)


def test_hr_ids_and_emails_are_messy_but_one_row_per_consultant(out):
    rows = read_csv(out / "hr" / "hr_roster.csv")
    assert len(rows) == 60
    ids = [r["emp_id"] for r in rows]
    assert any(i != i.strip() for i in ids), "no padded ids"
    assert any(i != i.upper() for i in ids), "no lower-case ids"
    assert len({norm_id(i) for i in ids}) == 60
    assert all(re.fullmatch(r"C\d{3}", norm_id(i)) for i in ids)
    emails = [r["work_email"] for r in rows]
    assert any(e != e.lower() for e in emails), "no mixed-case emails"
    assert any(e != e.strip() for e in emails), "no padded emails"


def test_psa_has_every_project_and_every_assignment(out):
    records = read_jsonl(out / "psa" / "psa_projects.jsonl")
    data = generate()
    projects = [r for r in records if r["record"] == "project"]
    assignments = [r for r in records if r["record"] == "assignment"]
    assert len(projects) == 40
    assert len(assignments) == len(data["assignment"])
    assert {r["record"] for r in records} == {"project", "assignment"}
    assert any(a["emp_id"] != a["emp_id"].strip().upper() for a in assignments)


def test_survey_uses_skill_name_variants_and_a_1_to_10_scale(out):
    rows = read_csv(out / "survey" / "skills_survey.csv")
    names = {r["skill"] for r in rows}
    assert names - set(SKILLS), "no variants at all"
    assert any("-" in n for n in names), "no hyphen variant"
    assert any("_" in n for n in names), "no underscore variant"
    assert any(n != n.strip() or "  " in n for n in names), "no spacing variant"
    assert any(n.islower() for n in names), "no lower-case variant"
    # every variant must still normalize to exactly one canonical skill
    assert {norm_skill(n) for n in names} <= {s.lower() for s in SKILLS}
    ratings = {int(r["rating"]) for r in rows}
    assert max(ratings) > 5, "rating scale was not widened to 1-10"
    assert min(ratings) >= 1 and max(ratings) <= 10


def test_survey_has_stale_duplicates_with_older_dates(out):
    rows = read_csv(out / "survey" / "skills_survey.csv")
    canonical_pairs = len(generate()["consultant_skill"])
    groups: dict[tuple[str, str], list[dict[str, str]]] = {}
    for r in rows:
        groups.setdefault((norm_id(r["emp_id"]), norm_skill(r["skill"])), []).append(r)
    assert len(groups) == canonical_pairs
    assert len(rows) - canonical_pairs == expected_stats(generate()).stale_survey_rows > 0
    for group in groups.values():
        assert 2 <= len(group) <= 3  # 1-2 stale rows plus the latest
        dates = sorted(r["survey_date"] for r in group)
        assert len(set(dates)) == len(dates), "tie on survey_date"
        stale = [r for r in group if r["survey_date"] != dates[-1]]
        winner = next(r for r in group if r["survey_date"] == dates[-1])
        # a stale row must say something different, or "latest wins" proves nothing
        assert all(-(-int(r["rating"]) // 2) != -(-int(winner["rating"]) // 2) for r in stale)
    # the latest row must not simply be the last line in the file
    assert any(g[-1]["survey_date"] != max(r["survey_date"] for r in g) for g in groups.values())


def test_request_log_has_both_date_formats_and_blank_responded_at_for_open(out):
    rows = read_csv(out / "requests" / "request_log.csv")
    iso = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
    us = re.compile(r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}")
    created = [r["created_at"] for r in rows]
    assert any(iso.fullmatch(c) for c in created)
    assert any(us.fullmatch(c) for c in created)
    assert all(iso.fullmatch(c) or us.fullmatch(c) for c in created)
    responded = [r["responded_at"] for r in rows if r["status"] != "open"]
    assert any(iso.fullmatch(c) for c in responded)
    assert any(us.fullmatch(c) for c in responded)
    assert all(r["responded_at"] == "" for r in rows if r["status"] == "open")


def test_request_log_has_unmatched_ids_beyond_the_canonical_range(out):
    rows = read_csv(out / "requests" / "request_log.csv")
    known = {norm_id(r["emp_id"]) for r in read_csv(out / "hr" / "hr_roster.csv")}
    unmatched = [
        r
        for r in rows
        if norm_id(r["requester_id"]) not in known or norm_id(r["expert_id"]) not in known
    ]
    assert len(unmatched) == REJECT_ROWS == expected_stats(generate()).reject_count
    assert len(rows) == 120 + REJECT_ROWS
    assert all(int(r["request_id"].lstrip("R")) > 120 for r in unmatched)
    # both rejection reasons are exercised
    assert any(norm_id(r["requester_id"]) not in known for r in unmatched)
    assert any(
        norm_id(r["expert_id"]) not in known and norm_id(r["requester_id"]) in known
        for r in unmatched
    )


def test_normalizing_the_files_reproduces_the_canonical_dataset_exactly(out):
    silver, reasons = reference_silver(out)
    canonical = natural_keys(generate())
    for table, expected in canonical.items():
        assert silver[table] == expected, f"{table} differs from canonical"
    stats = expected_stats(generate())
    assert reasons == Counter(stats.rejects)
    assert sum(reasons.values()) == stats.reject_count
    assert Counter(reason for _, reason in reasons.elements()) == Counter(stats.reject_reasons)


def test_extracts_with_me_still_normalize_to_the_canonical_dataset_with_me(tmp_path):
    me = ("Test Person", "test.person@example.com")
    data = generate(me=me)
    render(tmp_path, data)
    silver, reasons = reference_silver(tmp_path)
    canonical = natural_keys(data)
    for table, expected in canonical.items():
        assert silver[table] == expected, f"{table} differs from canonical with me"
    assert any(row[0] == me[1] and row[1] == "Test Person" for row in silver["consultant"])
    old_email = generate()["consultant"][59]["email"]
    assert not any(row[0] == old_email for row in silver["consultant"])  # replaced, not added
    stats = expected_stats(data)
    assert reasons == Counter(stats.rejects)
    assert stats == expected_stats(generate())  # same mess, same rejects, same stale rows
    assert {k: len(v) for k, v in data.items()} == {k: len(v) for k, v in generate().items()}


def test_natural_keys_use_naive_utc_timestamps_and_emails():
    keys = natural_keys(generate())
    assert len(keys["consultant"]) == 60
    assert all(e[0].endswith("@example.com") for e in keys["consultant"])
    request = next(iter(keys["request"]))
    assert isinstance(request[4], datetime) and request[4].tzinfo is None
    assert datetime(2026, 12, 1, tzinfo=UTC).replace(tzinfo=None) >= request[4]


def test_sql_skill_list_matches_the_generator():
    sql = (PIPELINE_DIR / "silver_skill.sql").read_text(encoding="utf-8")
    listed = re.findall(r"\('([^']+)'\)", sql)
    assert listed == SKILLS


# --- rules that the generated extracts do not exercise (synthetic rows) ---

ALIAS = {name.lower(): name for name in SKILLS}


def survey_row(emp="C001", skill="Python", rating="6", years="3", date="2026-11-10"):
    return {
        "emp_id": emp, "skill": skill, "rating": rating, "years_experience": years,
        "survey_date": date,
    }  # fmt: skip


@pytest.mark.parametrize(
    ("bad", "why"),
    [
        (survey_row(rating="11", date="2026-12-01"), "rating above 10"),
        (survey_row(rating="0", date="2026-12-01"), "rating below 1"),
        (survey_row(rating="abc", date="2026-12-01"), "rating not a number"),
        (survey_row(rating="5.5", date="2026-12-01"), "rating not an integer"),
        (survey_row(years="-2", date="2026-12-01"), "negative years"),
        (survey_row(years="", date="2026-12-01"), "missing years"),
        (survey_row(date="not-a-date"), "unparseable date"),
        (survey_row(date="2026-13-45"), "impossible date"),
    ],
)
def test_a_newer_invalid_survey_row_cannot_suppress_an_older_valid_one(bad, why):
    older = survey_row(rating="8", years="4", date="2026-06-01")
    winner = latest_survey([older, bad], ALIAS)
    assert winner == {("C001", "Python"): older}, why
    assert latest_survey([bad, older], ALIAS) == winner  # file order does not matter


def request_row(**overrides):
    row = {
        "request_id": "R0001", "requester_id": "C001", "expert_id": "C002", "skill": "Python",
        "kind": "session", "status": "completed", "created_at": "2026-11-10T10:49:00Z",
        "responded_at": "11/12/2026 08:15",
    }  # fmt: skip
    return row | overrides


KNOWN = {"C001", "C002"}


def test_a_clean_request_is_not_rejected():
    assert classify_request(request_row(), KNOWN, ALIAS) is None
    assert classify_request(request_row(status="open", responded_at=""), KNOWN, ALIAS) is None


@pytest.mark.parametrize(
    "overrides",
    [
        {"responded_at": "yesterday"},
        {"responded_at": "2026-13-45T00:00:00Z"},
        {"created_at": "soon"},
        {"created_at": ""},
    ],
)
def test_unparseable_or_missing_timestamps_go_to_rejects_not_null(overrides):
    assert classify_request(request_row(**overrides), KNOWN, ALIAS) == "bad_timestamp"


def test_reject_reasons_are_checked_in_a_fixed_order():
    row = request_row(requester_id="C900", expert_id="C901", skill="COBOL", created_at="x")
    assert classify_request(row, KNOWN, ALIAS) == "unknown_requester"
    assert classify_request(row | {"requester_id": "C001"}, KNOWN, ALIAS) == "unknown_expert"
    assert classify_request(row | {"requester_id": "c001", "expert_id": " C002"}, KNOWN, ALIAS) == (
        "unknown_skill"
    )


def test_unknown_skill_is_quarantined_not_dropped():
    assert classify_request(request_row(skill="COBOL"), KNOWN, ALIAS) == "unknown_skill"


def test_tabs_and_other_whitespace_normalize_like_spaces():
    assert norm_id("\tc007 \n") == "C007"
    assert norm_skill("\tDelta\t-  Lake ") == "delta lake"
    assert (
        classify_request(
            request_row(requester_id="\tc001\t", expert_id=" c002\n", skill="\tpython "),
            KNOWN,
            ALIAS,
        )
        is None
    )


def test_generated_extracts_never_contain_a_bad_timestamp_reject(out):
    rejects = reference_silver(out)[1]
    assert not any(reason == "bad_timestamp" for _, reason in rejects)


def test_personalized_extracts_are_refused_outside_a_git_ignored_directory(tmp_path):
    with pytest.raises(SystemExit) as error:
        extracts.require_ignored_dir(tmp_path)  # a temp dir is not ignored by this repo
    assert "git-ignored" in str(error.value)


def test_the_default_build_directory_is_git_ignored():
    extracts.require_ignored_dir(Path(__file__).resolve().parents[2] / "build" / "extracts")
