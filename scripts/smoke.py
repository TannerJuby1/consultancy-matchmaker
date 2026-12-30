"""Smoke test for the deployed Matchmaker app (standard library only).

Usage: python3 scripts/smoke.py [--url https://...] [--profile koantek]

The URL comes from `databricks apps get` unless --url is given. The bearer token comes from
`databricks auth token` at run time; it is kept in memory only and never printed or written.
Stops at the first failing check, names the exact URL and HTTP status, and exits 1.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from urllib.parse import quote, urlsplit

APP_NAME = "koantek-matchmaker"
APPS_DOMAIN = ".databricksapps.com"  # the bearer token is only ever sent to hosts under this
DEEP_HEALTH_TIMEOUT = 120  # a stopped warehouse can take a while to wake
DEFAULT_TIMEOUT = 30

# (method, url) -> (status, content_type, body_text). Injectable so tests can use fakes.
HttpFn = Callable[[str, str], tuple[int, str, str]]
Result = tuple[str, bool, str]  # (check name, ok, detail)


class CheckFailed(Exception):
    pass


def validate_url(url: str) -> str:
    """Return the base URL without a trailing slash, or raise ValueError.

    Guards the bearer token: it is only sent over https to a Databricks Apps host.
    """
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme != "https" or not host.endswith(APPS_DOMAIN) or parts.username:
        raise ValueError(f"URL must be https and under {APPS_DOMAIN}")
    return url.rstrip("/")


def _fetch(http: HttpFn, method: str, url: str, expect: int = 200) -> tuple[str, str]:
    """Call the URL; raise CheckFailed naming URL and status unless the status is `expect`."""
    status, content_type, body = http(method, url)
    if status != expect:
        raise CheckFailed(f"{method} {url} -> HTTP {status}, expected {expect}")
    return content_type, body


def _json(http: HttpFn, url: str, expect: int = 200) -> dict:
    _, body = _fetch(http, "GET", url, expect)
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise CheckFailed(f"GET {url} -> HTTP {expect} but body is not JSON") from exc
    if not isinstance(data, dict):
        raise CheckFailed(f"GET {url} -> HTTP {expect} but body is not a JSON object")
    return data


def _require(condition: bool, url: str, message: str) -> None:
    if not condition:
        raise CheckFailed(f"GET {url} -> HTTP 200 but {message}")


def check_health(base: str, http: HttpFn) -> str:
    url = f"{base}/api/health"
    data = _json(http, url)
    _require(data.get("status") == "ok", url, f"status is {data.get('status')!r}")
    return "ok"


def check_deep_health(base: str, http: HttpFn) -> str:
    url = f"{base}/api/health/deep"
    data = _json(http, url)
    bad = []
    for part in ("lakebase", "warehouse", "volume"):
        info = data.get(part) or {}
        if info.get("status") != "ok":
            bad.append(f"{part}={info.get('detail') or info.get('status')}")
    _require(not bad, url, "unhealthy: " + ", ".join(bad))
    return "lakebase, warehouse, volume ok"


def check_consultants_nonempty(base: str, http: HttpFn) -> str:
    url = f"{base}/api/consultants?limit=5"
    data = _json(http, url)
    _require(data.get("total", 0) > 0 and bool(data.get("items")), url, "no consultants")
    return f"total={data['total']}"


def check_consultant_filter(base: str, http: HttpFn) -> str:
    total = _json(http, f"{base}/api/consultants?limit=1").get("total", 0)
    url = f"{base}/api/consultants?skill={quote('Delta Lake')}&min_proficiency=4&limit=100"
    data = _json(http, url)
    items = data.get("items", [])
    _require(bool(items), url, "filter returned no consultants")
    for item in items:
        match = [
            s
            for s in item.get("skills", [])
            if s.get("name") == "Delta Lake" and s.get("proficiency", 0) >= 4
        ]
        _require(
            bool(match), url, f"consultant {item.get('id')} lacks Delta Lake at proficiency >= 4"
        )
    _require(data.get("total", 0) < total, url, f"total {data.get('total')} not below {total}")
    return f"{data['total']} of {total}"


def check_consultant_detail(base: str, http: HttpFn) -> str:
    listing = _json(http, f"{base}/api/consultants?limit=1")
    items = listing.get("items", [])
    _require(bool(items), f"{base}/api/consultants?limit=1", "no consultants")
    url = f"{base}/api/consultants/{items[0]['id']}"
    data = _json(http, url)
    _require(bool(data.get("skills")), url, "consultant has no skills")
    return f"id={items[0]['id']}"


def check_projects(base: str, http: HttpFn) -> str:
    url = f"{base}/api/projects"
    data = _json(http, url)
    _require(data.get("total", 0) > 0, url, "no projects")
    return f"total={data['total']}"


def check_open_requests(base: str, http: HttpFn) -> str:
    url = f"{base}/api/requests?status=open"
    data = _json(http, url)
    items = data.get("items", [])
    _require(all(i.get("status") == "open" for i in items), url, "non-open request returned")
    return f"{len(items)} open"


def check_roadmap(base: str, http: HttpFn) -> str:
    url = f"{base}/api/roadmap"
    data = _json(http, url)
    _require(bool(data.get("items")), url, "roadmap is empty")
    return f"{len(data['items'])} items"


EXPECTED_REQUESTS = 120  # the canonical dataset: every request appears once in demand and in flow


def _analytics_items(base: str, http: HttpFn, name: str) -> tuple[str, list]:
    url = f"{base}/api/analytics/{name}"
    items = _json(http, url).get("items")
    _require(isinstance(items, list) and bool(items), url, "no rows (gold table empty?)")
    return url, items


def _request_total(url: str, items: list) -> int:
    counts = [i.get("request_count") for i in items if isinstance(i, dict)]
    _require(
        len(counts) == len(items) and all(isinstance(c, int) for c in counts),
        url,
        "a row lacks an integer request_count",
    )
    return sum(counts)


def check_analytics_skill_coverage(base: str, http: HttpFn) -> str:
    url, items = _analytics_items(base, http, "skill-coverage")
    ok = all(isinstance(i, dict) and isinstance(i.get("consultant_count"), int) for i in items)
    _require(ok, url, "a row lacks an integer consultant_count")
    return f"{len(items)} rows"


def check_analytics_demand_supply(base: str, http: HttpFn) -> str:
    url, items = _analytics_items(base, http, "demand-supply")
    total = _request_total(url, items)
    _require(total == EXPECTED_REQUESTS, url, f"request_count sums to {total}, expected 120")
    return f"{len(items)} skills, {total} requests"


def check_analytics_collab_flow(base: str, http: HttpFn) -> str:
    url, items = _analytics_items(base, http, "collab-flow")
    total = _request_total(url, items)
    _require(total == EXPECTED_REQUESTS, url, f"request_count sums to {total}, expected 120")
    return f"{len(items)} flows, {total} requests"


def check_post_rejected(base: str, http: HttpFn) -> str:
    _fetch(http, "POST", f"{base}/api/consultants", expect=405)
    return "405"


def check_identity(base: str, http: HttpFn) -> str:
    # The app's own 401 branch (no forwarded identity) cannot be reached through the Apps
    # proxy, which always adds identity or blocks the call first. That branch is covered by the
    # unit tests in backend/tests/test_api.py; here we prove the deployed side: identity present.
    url = f"{base}/api/me"
    data = _json(http, url)
    email = data.get("email") or ""
    _require("@" in email and "@localhost" not in email, url, "email is not a real address")
    _require(data.get("is_dev") is False, url, "is_dev is not false")
    return "forwarded identity present"


def check_my_profile(base: str, http: HttpFn) -> str:
    # Proves the seeded identity matches the signed-in user: /api/me/profile finds a consultant
    # whose email is the one /api/me reports, and that consultant has skills.
    me_email = (_json(http, f"{base}/api/me").get("email") or "").strip().lower()
    url = f"{base}/api/me/profile"
    consultant = _json(http, url).get("consultant")
    consultant = consultant if isinstance(consultant, dict) else {}
    _require(bool(consultant.get("skills")), url, "your profile has no skills")
    email = (consultant.get("email") or "").strip().lower()
    _require(bool(me_email) and email == me_email, url, "profile email does not match /api/me")
    return f"{len(consultant['skills'])} skills"


def check_deep_link(base: str, http: HttpFn) -> str:
    url = f"{base}/projects"
    content_type, body = _fetch(http, "GET", url)
    if "text/html" not in content_type or '<div id="root"' not in body:
        raise CheckFailed(f"GET {url} -> HTTP 200 but not the app HTML ({content_type})")
    return "app HTML"


CHECKS: list[Callable[[str, HttpFn], str]] = [
    check_health,
    check_deep_health,
    check_consultants_nonempty,
    check_consultant_filter,
    check_consultant_detail,
    check_projects,
    check_open_requests,
    check_roadmap,
    check_analytics_skill_coverage,
    check_analytics_demand_supply,
    check_analytics_collab_flow,
    check_post_rejected,
    check_identity,
    check_my_profile,
    check_deep_link,
]


def run(
    base_url: str, http: HttpFn, report: Callable[[str], None] = print, token: str = ""
) -> bool:
    """Run checks in order, stopping at the first failure. Returns True when all pass."""
    base = base_url.rstrip("/")
    last: list[str] = []  # "METHOD url" of the request in flight, for transport errors

    def tracked(method: str, url: str) -> tuple[int, str, str]:
        last[:] = [f"{method} {url}"]
        return http(method, url)

    for check in CHECKS:
        name = check.__name__.removeprefix("check_")
        try:
            detail = check(base, tracked)
            ok = True
        except CheckFailed as exc:
            ok, detail = False, str(exc)
        except Exception as exc:  # noqa: BLE001 - any error is a failed check, never a crash
            # Only the exception class is shown: its text could echo headers or the token.
            ok = False
            detail = f"{last[0] if last else base} -> no HTTP response ({type(exc).__name__})"
        if token:
            detail = detail.replace(token, "<token>")
        report(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
        if not ok:
            return False
    return True


# --- Real I/O (exercised only against a deployment) ---


def _cli_json(
    args: list[str], runner: Callable[..., subprocess.CompletedProcess] = subprocess.run
) -> dict:
    """Run the Databricks CLI and parse its JSON. Failures name the command and exit code only:
    raw stderr/stdout is never printed because it could contain a token or workspace details."""
    command = f"databricks {' '.join(args[:2])}"
    out = runner(["databricks", *args], capture_output=True, text=True, check=False)
    if out.returncode != 0:
        sys.exit(f"`{command}` failed (exit {out.returncode}); check `databricks auth login`")
    try:
        return json.loads(out.stdout)
    except ValueError:
        sys.exit(f"`{command}` did not return JSON")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect from the Apps proxy means 'log in'; never follow it (or re-send the token)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def make_http(token: str) -> HttpFn:
    opener = urllib.request.build_opener(_NoRedirect)

    def http(method: str, url: str) -> tuple[int, str, str]:
        req = urllib.request.Request(  # noqa: S310 - base URL validated by validate_url
            url,
            method=method,
            data=b"{}" if method == "POST" else None,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json, text/html"},
        )
        slow = url.endswith("/health/deep") or "/api/analytics/" in url  # may wake the warehouse
        timeout = DEEP_HEALTH_TIMEOUT if slow else DEFAULT_TIMEOUT
        try:
            with opener.open(req, timeout=timeout) as resp:
                body = resp.read().decode(errors="replace")
                return resp.status, resp.headers.get("Content-Type", ""), body
        except urllib.error.HTTPError as err:  # includes 3xx, since redirects are not followed
            return (
                err.code,
                err.headers.get("Content-Type", ""),
                err.read().decode(errors="replace"),
            )

    return http


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="app base URL (default: looked up with the CLI)")
    parser.add_argument(
        "--profile", default=os.environ.get("DATABRICKS_CONFIG_PROFILE") or "koantek"
    )
    args = parser.parse_args()

    try:
        if args.url:
            url = validate_url(args.url)  # before any token is fetched
        else:
            found = _cli_json(["apps", "get", APP_NAME, "-o", "json", "--profile", args.profile])
            url = validate_url(found.get("url", ""))
    except ValueError as exc:
        sys.exit(f"Refusing to send a token: {exc}")
    token = _cli_json(["auth", "token", "--profile", args.profile, "-o", "json"]).get(
        "access_token", ""
    )
    if not token:
        sys.exit("`databricks auth token` returned no access_token")
    print(f"Smoke testing {url}")
    return 0 if run(url, make_http(token), token=token) else 1


if __name__ == "__main__":
    sys.exit(main())
