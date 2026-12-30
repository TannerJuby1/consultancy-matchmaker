"""Unit tests for scripts/smoke.py using a fake HTTP function (no network, no Databricks)."""

import importlib.util
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "smoke", Path(__file__).resolve().parents[2] / "scripts" / "smoke.py"
)
smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke)

BASE = "https://app.example.test"
TOKEN = "SECRET-TOKEN-123"
JSON_CT = "application/json"


def _consultant(cid, skills):
    return {"id": cid, "name": f"C{cid}", "skills": skills}


def _skill(name, proficiency):
    return {"skill_id": 1, "name": name, "proficiency": proficiency, "years_experience": 3}


def green_routes():
    ok = {"status": "ok", "detail": None}
    delta = _consultant(1, [_skill("Delta Lake", 5)])
    return {
        ("GET", "/api/health"): (200, JSON_CT, {"status": "ok"}),
        ("GET", "/api/health/deep"): (
            200,
            JSON_CT,
            {"status": "ok", "lakebase": ok, "warehouse": ok, "volume": ok},
        ),
        ("GET", "/api/consultants?limit=5"): (200, JSON_CT, {"items": [delta], "total": 40}),
        ("GET", "/api/consultants?limit=1"): (200, JSON_CT, {"items": [delta], "total": 40}),
        ("GET", "/api/consultants?skill=Delta%20Lake&min_proficiency=4&limit=100"): (
            200,
            JSON_CT,
            {"items": [delta], "total": 7},
        ),
        ("GET", "/api/consultants/1"): (200, JSON_CT, delta),
        ("GET", "/api/projects"): (200, JSON_CT, {"items": [{"id": 1}], "total": 12}),
        ("GET", "/api/requests?status=open"): (
            200,
            JSON_CT,
            {"items": [{"id": 1, "status": "open"}], "total": 1},
        ),
        ("GET", "/api/roadmap"): (200, JSON_CT, {"items": [{"id": "a"}]}),
        ("GET", "/api/analytics/skill-coverage"): (
            200,
            JSON_CT,
            {"items": [{"skill": "Spark", "office": "US", "consultant_count": 4}]},
        ),
        ("GET", "/api/analytics/demand-supply"): (
            200,
            JSON_CT,
            {
                "items": [
                    {"skill": "Spark", "request_count": 70, "supply_count": 3},
                    {"skill": "SQL", "request_count": 50, "supply_count": 9},
                ]
            },
        ),
        ("GET", "/api/analytics/collab-flow"): (
            200,
            JSON_CT,
            {
                "items": [
                    {"requester_office": "US", "expert_office": "India", "request_count": 100},
                    {"requester_office": "India", "expert_office": "US", "request_count": 20},
                ]
            },
        ),
        ("POST", "/api/consultants"): (405, JSON_CT, {"detail": "Method Not Allowed"}),
        ("GET", "/api/me"): (
            200,
            JSON_CT,
            {"email": "a@b.com", "name": "A", "is_dev": False},
        ),
        ("GET", "/api/me/profile"): (
            200,
            JSON_CT,
            {"consultant": {"id": 60, "email": "a@b.com", "skills": [_skill("Python", 4)]}},
        ),
        ("GET", "/projects"): (200, "text/html; charset=utf-8", '<html><div id="root"></div>'),
    }


def run_with(routes):
    def http(method, url):
        status, content_type, body = routes[(method, url.removeprefix(BASE))]
        text = body if isinstance(body, str) else json.dumps(body)
        return status, content_type, text

    lines = []
    ok = smoke.run(BASE, http, report=lines.append, token=TOKEN)
    return ok, "\n".join(lines)


def test_all_green():
    ok, output = run_with(green_routes())
    assert ok
    assert "FAIL" not in output
    assert output.count("PASS") == len(smoke.CHECKS)


def _with(key, response):
    routes = green_routes()
    routes[key] = response
    return routes


FAILURES = {
    "wrong status": (("GET", "/api/projects"), (503, JSON_CT, {}), "/api/projects", "503"),
    "empty list": (
        ("GET", "/api/projects"),
        (200, JSON_CT, {"items": [], "total": 0}),
        "/api/projects",
        "200",
    ),
    "deep health component error": (
        ("GET", "/api/health/deep"),
        (
            200,
            JSON_CT,
            {
                "status": "degraded",
                "lakebase": {"status": "ok", "detail": None},
                "warehouse": {"status": "error", "detail": "timeout"},
                "volume": {"status": "ok", "detail": None},
            },
        ),
        "/api/health/deep",
        "warehouse=timeout",
    ),
    "filter returns non-matching consultant": (
        ("GET", "/api/consultants?skill=Delta%20Lake&min_proficiency=4&limit=100"),
        (200, JSON_CT, {"items": [_consultant(2, [_skill("Delta Lake", 2)])], "total": 1}),
        "min_proficiency=4",
        "200",
    ),
    "filter not narrower": (
        ("GET", "/api/consultants?skill=Delta%20Lake&min_proficiency=4&limit=100"),
        (200, JSON_CT, {"items": [_consultant(1, [_skill("Delta Lake", 5)])], "total": 40}),
        "min_proficiency=4",
        "200",
    ),
    "coverage empty": (
        ("GET", "/api/analytics/skill-coverage"),
        (200, JSON_CT, {"items": []}),
        "/api/analytics/skill-coverage",
        "200",
    ),
    "coverage rows lack consultant_count": (
        ("GET", "/api/analytics/skill-coverage"),
        (200, JSON_CT, {"items": [{"skill": "Spark", "office": "US"}]}),
        "/api/analytics/skill-coverage",
        "consultant_count",
    ),
    "coverage warehouse down": (
        ("GET", "/api/analytics/skill-coverage"),
        (503, JSON_CT, {"detail": "Warehouse unavailable"}),
        "/api/analytics/skill-coverage",
        "503",
    ),
    "demand empty": (
        ("GET", "/api/analytics/demand-supply"),
        (200, JSON_CT, {"items": []}),
        "/api/analytics/demand-supply",
        "200",
    ),
    "demand does not sum to 120": (
        ("GET", "/api/analytics/demand-supply"),
        (200, JSON_CT, {"items": [{"skill": "Spark", "request_count": 119, "supply_count": 3}]}),
        "/api/analytics/demand-supply",
        "119",
    ),
    "flow empty": (
        ("GET", "/api/analytics/collab-flow"),
        (200, JSON_CT, {"items": []}),
        "/api/analytics/collab-flow",
        "200",
    ),
    "flow does not sum to 120": (
        ("GET", "/api/analytics/collab-flow"),
        (200, JSON_CT, {"items": [{"request_count": 121}]}),
        "/api/analytics/collab-flow",
        "121",
    ),
    "post not 405": (("POST", "/api/consultants"), (201, JSON_CT, {}), "POST", "201"),
    "is_dev true": (
        ("GET", "/api/me"),
        (200, JSON_CT, {"email": "dev@localhost", "name": "d", "is_dev": True}),
        "/api/me",
        "200",
    ),
    "profile missing for the signed-in user": (
        ("GET", "/api/me/profile"),
        (404, JSON_CT, {"detail": "No consultant profile for you yet"}),
        "/api/me/profile",
        "404",
    ),
    "profile has no skills": (
        ("GET", "/api/me/profile"),
        (200, JSON_CT, {"consultant": {"id": 60, "email": "a@b.com", "skills": []}}),
        "/api/me/profile",
        "no skills",
    ),
    "profile belongs to someone else": (
        ("GET", "/api/me/profile"),
        (
            200,
            JSON_CT,
            {"consultant": {"id": 7, "email": "other@b.com", "skills": [_skill("SQL", 3)]}},
        ),
        "/api/me/profile",
        "does not match",
    ),
    "deep link not html": (
        ("GET", "/projects"),
        (200, JSON_CT, {"detail": "Not Found"}),
        "/projects",
        "200",
    ),
    "open requests include closed": (
        ("GET", "/api/requests?status=open"),
        (200, JSON_CT, {"items": [{"id": 1, "status": "accepted"}], "total": 1}),
        "/api/requests?status=open",
        "200",
    ),
}


@pytest.mark.parametrize("key,response,url_part,status_part", FAILURES.values(), ids=FAILURES)
def test_failure_fails_run_and_names_url_and_status(key, response, url_part, status_part):
    ok, output = run_with(_with(key, response))
    assert not ok
    fail_line = next(line for line in output.splitlines() if line.startswith("FAIL"))
    method, path = key
    assert f"{method} {BASE}{path}" in fail_line  # full requested URL, path and query included
    assert f"HTTP {response[0]}" in fail_line  # the actual status
    assert status_part in fail_line
    assert TOKEN not in output


def test_stops_at_first_failure():
    ok, output = run_with(_with(("GET", "/api/health"), (500, JSON_CT, {})))
    assert not ok
    assert len(output.splitlines()) == 1


def test_token_is_redacted_when_the_message_displays_response_content():
    # the deep-health detail is shown in the failure message, so an echoed token must be masked
    bad = {"status": "error", "detail": f"boom {TOKEN}"}
    ok_part = {"status": "ok", "detail": None}
    routes = _with(
        ("GET", "/api/health/deep"),
        (200, JSON_CT, {"lakebase": ok_part, "warehouse": bad, "volume": ok_part}),
    )
    ok, output = run_with(routes)
    assert not ok
    assert "boom <token>" in output
    assert TOKEN not in output


def test_transport_error_says_no_http_response_with_full_url():
    def http(method, url):
        raise TimeoutError(f"timed out calling {url} with {TOKEN}")

    lines = []
    assert not smoke.run(BASE, http, report=lines.append, token=TOKEN)
    assert f"GET {BASE}/api/health" in lines[0]
    assert "no HTTP response" in lines[0]
    assert TOKEN not in lines[0]


def test_non_json_body_names_full_url_and_status():
    ok, output = run_with(_with(("GET", "/api/projects"), (200, JSON_CT, "<html>login</html>")))
    assert not ok
    assert f"{BASE}/api/projects" in output
    assert "HTTP 200" in output


@pytest.mark.parametrize(
    "url",
    [
        "http://abc.databricksapps.com",
        "https://example.com",
        "https://abc.databricksapps.com.evil.test",
        "https://evil.test/.databricksapps.com",
        "https://user@evil.test",
        "ftp://abc.databricksapps.com",
        "abc.databricksapps.com",
    ],
)
def test_validate_url_rejects(url):
    with pytest.raises(ValueError):
        smoke.validate_url(url)


def test_validate_url_accepts_apps_domain():
    assert smoke.validate_url("https://x-123.aws.databricksapps.com/") == (
        "https://x-123.aws.databricksapps.com"
    )


def test_bad_url_is_rejected_before_any_token_is_fetched(monkeypatch):
    calls = []
    monkeypatch.setattr(smoke, "_cli_json", lambda args: calls.append(args) or {})
    monkeypatch.setattr("sys.argv", ["smoke", "--url", "https://example.com"])
    with pytest.raises(SystemExit) as exc:
        smoke.main()
    assert "databricksapps.com" in str(exc.value)
    assert calls == []


def test_redirects_are_not_followed():
    class Handler(BaseHTTPRequestHandler):
        seen = []

        def do_GET(self):
            Handler.seen.append(self.path)
            if self.path == "/start":
                self.send_response(302)
                self.send_header("Location", "/login")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        http = smoke.make_http("t")
        status, _, _ = http("GET", f"http://127.0.0.1:{server.server_port}/start")
    finally:
        server.shutdown()
    assert status == 302
    assert Handler.seen == ["/start"]


def test_redirect_status_is_a_failure_naming_url_and_status():
    ok, output = run_with(_with(("GET", "/api/health"), (302, "text/html", "")))
    assert not ok
    assert f"GET {BASE}/api/health -> HTTP 302" in output


def test_cli_failure_message_is_sanitized():
    def runner(cmd, **kwargs):
        return subprocess.CompletedProcess(
            cmd, 3, stdout="", stderr=f"error: bad token {TOKEN} at https://host"
        )

    with pytest.raises(SystemExit) as exc:
        smoke._cli_json(["auth", "token", "--profile", "p"], runner=runner)
    message = str(exc.value)
    assert "databricks auth token" in message
    assert "exit 3" in message
    assert TOKEN not in message
    assert "https://host" not in message


def test_cli_bad_json_message_is_sanitized():
    def runner(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout=f"not json {TOKEN}", stderr="")

    with pytest.raises(SystemExit) as exc:
        smoke._cli_json(["auth", "token"], runner=runner)
    assert TOKEN not in str(exc.value)
