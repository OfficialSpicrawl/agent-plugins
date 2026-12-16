"""Offline checks: job search, brand, the three monitor tools and the two audit tools against a local fake of the Spicrawl API.

Same approach as test_spicrawl.py. Run from the plugin root:  python -m pytest tests
"""

import importlib
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tools.client  # noqa: E402
from dify_plugin import Tool  # noqa: E402
from tools.audit_get import AuditGetTool  # noqa: E402
from tools.audit_start import AuditStartTool  # noqa: E402
from tools.brand import BrandTool  # noqa: E402
from tools.client import SpicrawlError  # noqa: E402
from tools.jobs_search import JobsSearchTool  # noqa: E402
from tools.monitor_changes import MonitorChangesTool  # noqa: E402
from tools.monitor_create import MonitorCreateTool  # noqa: E402
from tools.monitors_latest import MonitorsLatestTool  # noqa: E402

KEY = "spicrawl_test_" + "fake" * 11  # built in two parts so the repo-wide key scan does not flag a fake
SEEN: list[dict] = []  # every request the fake received: method, path, query, body, auth

JOBS_PAGE = {
    "jobs": [
        {"id": "P1", "title": "Product Designer", "company": "Acme", "location": "Berlin, DE",
         "apply_url": "https://jobs.test/p1/apply", "url": "https://jobs.test/p1", "skills": ["figma"],
         "people": [{"name": "A Person", "email": "a@acme.test"}], "contact_lookup_source": "team_page"},
        {"id": "P2", "title": "UX Designer", "company": "Beta", "location": None,
         "url": "https://jobs.test/p2", "people": [], "contact_lookup_source": None},
    ],
    "next_cursor": "c2",
    "credits_used": 2,
    "company_matches": [{"company": "Acme", "matched": True}],
}

BRAND = {
    "url": "https://brand.test", "final_url": "https://brand.test/", "credits": 8, "warnings": [], "hints": [],
    "identity": {"name": "Brandco", "tagline": "Make it pop", "description": "A brand company"},
    "colors": [{"hex": f"#00000{n}", "role": "primary" if n == 0 else None} for n in range(10)],
    "fonts": [{"family": f"Font{n}", "role": "heading" if n == 0 else None} for n in range(5)],
    "logos": [{"url": None, "svg": "<svg>inline-only</svg>"}] + [{"url": f"https://brand.test/l{n}.svg", "svg": "<svg>big</svg>"} for n in range(3)],
    "socials": [{"platform": "x", "url": "https://x.test/brandco"}],
}

CHANGES = {
    "data": [
        {"id": "E2", "detected_at": "2026-12-02T10:00:00Z", "diff": "-old\n+new", "summary": None},
        {"id": "E1", "detected_at": "2026-12-01T10:00:00Z", "diff": None, "summary": {"added": 2, "removed": 0}},
    ],
    "next_cursor": "older1",
}

LATEST = {"data": [
    {"monitor_id": "M1", "event_id": "E2", "detected_at": "2026-12-02T10:00:00Z"},
    {"monitor_id": "M2", "event_id": "E9", "detected_at": "2026-12-01T09:00:00Z"},
]}

AUDIT_DONE = {
    "id": "A1", "status": "completed", "url": "https://shop.test", "error": None,
    "report": {
        "id": "A1", "status": "completed", "url": "https://shop.test", "preset": "compliance", "credits": 21,
        "summary": {"high": 1, "medium": 0, "low": 0, "info": 0},
        "findings": [{"code": "POLICY_REFUND_MISSING", "category": "compliance", "severity": "high",
                      "title": "No refund or cancellation policy page",
                      "evidence": [{"url": "https://shop.test/", "fetched_at": "2026-12-14T09:30:04Z", "quote": "No returns."}]}],
        "pages": [{"type": "refund", "status": "missing"},
                  {"type": "contact", "status": "found", "url": "https://shop.test/contact", "content": "Write to us. " * 100}],
        "socials": [{"platform": "linkedin", "url": "https://linkedin.test/acme", "status": "ok", "last_post_at": "2026-12-09T08:00:00Z",
                     "posts": [{"id": "7", "url": "https://linkedin.test/p/7", "created_at": "2026-12-09T08:00:00Z", "text": "New season is live."}]}],
        "coverage": [{"source": "https://reddit.test/r/acme", "status": "blocked", "reason": "login wall"}],
        "screenshots": [{"url": "https://shop.test/", "format": "png", "data": "QUJD" * 5000}],
        "changes": {"previous_id": "A0", "new": ["RESTRICTED_CRYPTO"], "resolved": []},
    },
}


class Fake(BaseHTTPRequestHandler):
    reply = None  # (status, payload, content type): answers every request instead of the routes below

    def log_message(self, *a):
        pass

    def _send(self, status, payload, ctype="application/json"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle(self):
        path, _, query = self.path.partition("?")
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n)) if n else None
        SEEN.append({"method": self.command, "path": path, "query": query, "body": body, "auth": self.headers["Authorization"]})
        if self.headers["Authorization"] != f"Bearer {KEY}":
            return self._send(401, {"code": "ERR::AUTH::INVALID_KEY", "detail": "Key not recognised."}, "application/problem+json")
        if Fake.reply:
            return self._send(*Fake.reply)
        if (self.command, path) == ("POST", "/v1/jobs/search"):
            return self._send(200, JOBS_PAGE)
        if (self.command, path) == ("POST", "/v1/brand"):
            return self._send(200, BRAND)
        if (self.command, path) == ("POST", "/v1/monitors"):
            iv = body.get("interval_seconds", 300)
            if not 60 <= iv <= 2592000:
                problem = {"code": "ERR::REQUEST::INVALID_FIELD", "detail": "interval_seconds is out of range."}
                return self._send(400, problem, "application/problem+json")
            return self._send(201, {"id": "MON1", "url": body["url"], "interval_seconds": iv,
                                    "next_check_at": "2026-12-03T10:00:00Z", "status": "active"})
        if (self.command, path) == ("POST", "/v1/audit"):
            return self._send(202, {"id": "A1", "status": "queued", "status_url": "/v1/audit/A1", "estimate_credits": 60})
        if self.command == "GET" and path.startswith("/v1/audit/"):
            return self._send(200, AUDIT_DONE)
        if (self.command, path) == ("GET", "/v1/monitors/latest-changes"):
            return self._send(200, LATEST)
        if self.command == "GET" and path.startswith("/v1/monitors/") and path.endswith("/changes"):
            return self._send(200, CHANGES)
        self._send(404, {"code": "ERR::REQUEST::NOT_FOUND", "detail": "no route"}, "application/problem+json")

    do_GET = do_POST = _handle


@pytest.fixture(autouse=True)
def fake_api(monkeypatch):
    server = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(tools.client, "API_BASE", f"http://127.0.0.1:{server.server_port}")
    Fake.reply = None
    SEEN.clear()
    yield
    server.shutdown()


def run(tool_cls, params, key=KEY):
    msgs = list(tool_cls.from_credentials({"spicrawl_api_key": key}).invoke(params))
    text = [m.message.text for m in msgs if m.type.value == "text"]
    js = [m.message.json_object for m in msgs if m.type.value == "json"]
    return text[0], js[0]


# ---------------------------------------------------------------- provider manifest


def test_every_listed_tool_yaml_exists_parses_and_its_python_class_matches():
    provider = yaml.safe_load((ROOT / "provider/spicrawl.yaml").read_text())
    listed = provider["tools"]
    for new in ("jobs_search", "brand", "monitor_create", "monitor_changes", "monitors_latest", "audit_start", "audit_get"):
        assert f"tools/{new}.yaml" in listed
    assert len(listed) == len(set(listed))
    for rel in listed:
        spec = yaml.safe_load((ROOT / rel).read_text())
        stem = Path(rel).stem
        assert spec["identity"]["name"] == stem
        assert spec["description"]["llm"].strip()
        src = spec["extra"]["python"]["source"]
        assert src == f"tools/{stem}.py" and (ROOT / src).is_file()
        mod = importlib.import_module(f"tools.{stem}")
        classes = [c for c in vars(mod).values()
                   if isinstance(c, type) and issubclass(c, Tool) and c.__module__ == mod.__name__]
        assert [c.__name__ for c in classes] == ["".join(w.title() for w in stem.split("_")) + "Tool"]
        names = [p["name"] for p in spec.get("parameters") or []]
        assert len(names) == len(set(names)), rel


# ---------------------------------------------------------------- jobs_search


def test_jobs_full_body_sends_only_set_fields_splits_lists_and_never_find_contacts():
    run(JobsSearchTool, {
        "title": "  UI/UX designer ", "region": "Germany", "country": "de", "posted_within": "7d",
        "workplace": "remote", "skills": "figma, sketch ,", "seniority": "senior,lead", "employment_type": "full_time",
        "platforms": "greenhouse, lever", "visa_sponsorship": True, "salary_min": 80000, "salary_currency": "EUR",
        "limit": 50, "cursor": "", "find_contacts": True, "include_description": True,
    })
    s = SEEN[-1]
    assert (s["method"], s["path"], s["auth"]) == ("POST", "/v1/jobs/search", f"Bearer {KEY}")
    assert s["body"] == {
        "title": "UI/UX designer", "region": "Germany", "country": "DE", "posted_within": "7d",
        "workplace": ["remote"], "skills": ["figma", "sketch"], "seniority": ["senior", "lead"],
        "employment_type": ["full_time"], "platforms": ["greenhouse", "lever"], "visa_sponsorship": True,
        "salary_min": 80000, "salary_currency": "EUR", "limit": 50,
    }


def test_jobs_minimal_body_any_workplace_and_empty_values_send_nothing():
    run(JobsSearchTool, {"title": "designer", "workplace": "any", "visa_sponsorship": False, "skills": " , ",
                         "region": "", "country": None, "salary_min": None, "limit": None, "cursor": "  "})
    assert SEEN[-1]["body"] == {"title": "designer", "limit": 25}


@pytest.mark.parametrize("salary_min", [None, ""])
def test_jobs_salary_currency_dropped_without_salary_min(salary_min):
    run(JobsSearchTool, {"title": "designer", "salary_min": salary_min, "salary_currency": "USD"})
    assert "salary_currency" not in SEEN[-1]["body"] and "salary_min" not in SEEN[-1]["body"]


def test_jobs_salary_min_zero_is_still_sent_with_its_currency():
    run(JobsSearchTool, {"title": "designer", "salary_min": 0, "salary_currency": "USD"})
    assert SEEN[-1]["body"]["salary_min"] == 0 and SEEN[-1]["body"]["salary_currency"] == "USD"


@pytest.mark.parametrize("limit, sent", [(0, 1), (-5, 1), (1, 1), ("10", 10), (50, 50), (500, 50), ("abc", 25)])
def test_jobs_limit_is_clamped_to_1_to_50(limit, sent):
    run(JobsSearchTool, {"title": "designer", "limit": limit})
    assert SEEN[-1]["body"]["limit"] == sent


@pytest.mark.parametrize("params", [
    {"workplace": "hybrid"}, {"region": "Berlin"}, {"skills": "go"}, {"visa_sponsorship": True},
    {"salary_min": 50000}, {"posted_within": "24h"}, {"cursor": "c2"},
])
def test_jobs_a_filter_without_title_is_enough(params):
    run(JobsSearchTool, params)
    assert SEEN[-1]["path"] == "/v1/jobs/search"


@pytest.mark.parametrize("params", [
    {}, {"title": "   "}, {"workplace": "any"}, {"salary_currency": "USD"}, {"visa_sponsorship": False},
    {"skills": " , "}, {"limit": 10}, {"find_contacts": True},
])
def test_jobs_no_title_and_no_filter_is_rejected_before_any_request(params):
    with pytest.raises(SpicrawlError, match="job title or at least one filter"):
        run(JobsSearchTool, params)
    assert SEEN == []


def test_jobs_output_strips_contacts_lists_postings_and_gives_the_cursor():
    text, out = run(JobsSearchTool, {"title": "designer"})
    assert out == {
        "next_cursor": "c2", "credits_used": 2, "company_matches": [{"company": "Acme", "matched": True}],
        "jobs": [
            {"id": "P1", "title": "Product Designer", "company": "Acme", "location": "Berlin, DE",
             "apply_url": "https://jobs.test/p1/apply", "url": "https://jobs.test/p1", "skills": ["figma"]},
            {"id": "P2", "title": "UX Designer", "company": "Beta", "location": None, "url": "https://jobs.test/p2"},
        ],
    }
    assert text == (
        "1. Product Designer — Acme — Berlin, DE — https://jobs.test/p1/apply\n"
        "2. UX Designer — Beta — location not listed — https://jobs.test/p2\n"
        "More results: call again with cursor=c2"
    )
    assert "a@acme.test" not in text + json.dumps(out) and "team_page" not in text + json.dumps(out)


def test_jobs_empty_page_with_date_hint():
    Fake.reply = (200, {"jobs": [], "credits_used": 2, "matches_without_date_filters": True})
    text, out = run(JobsSearchTool, {"title": "designer", "posted_within": "1d"})
    assert text == "No job postings matched.\nMatches exist without the posted-within filter; try a wider window."
    assert out == {"jobs": [], "credits_used": 2, "matches_without_date_filters": True}


@pytest.mark.parametrize("res", [{"jobs": [], "credits_used": 2}, {"jobs": None, "credits_used": 2}, {"credits_used": 2}])
def test_jobs_empty_page_without_hint_or_cursor(res):
    Fake.reply = (200, res)
    text, out = run(JobsSearchTool, {"title": "designer"})
    assert text == "No job postings matched."
    assert out["jobs"] == []


# ---------------------------------------------------------------- brand


def test_brand_body_url_and_split_include():
    run(BrandTool, {"url": " https://brand.test ", "include": "identity, colors,"})
    s = SEEN[-1]
    assert (s["method"], s["path"]) == ("POST", "/v1/brand")
    assert s["body"] == {"url": "https://brand.test", "include": ["identity", "colors"]}


def test_brand_without_include_sends_only_the_url():
    run(BrandTool, {"url": "https://brand.test", "include": " "})
    assert SEEN[-1]["body"] == {"url": "https://brand.test"}


@pytest.mark.parametrize("url", [None, "", "   "])
def test_brand_requires_a_url_before_any_request(url):
    with pytest.raises(SpicrawlError, match="URL is required"):
        run(BrandTool, {"url": url})
    assert SEEN == []


def test_brand_text_is_a_short_summary_and_json_is_the_full_result():
    text, out = run(BrandTool, {"url": "https://brand.test"})
    assert out == BRAND
    lines = text.split("\n")
    assert lines[0] == "Brandco: Make it pop"
    assert lines[1:9] == ["color #000000 (primary)"] + [f"color #00000{n} (unknown)" for n in range(1, 8)]
    assert lines[9:13] == ["font Font0 (heading)"] + [f"font Font{n} (unknown)" for n in range(1, 4)]
    # the first three logos are considered; the one without a URL (inline SVG only) is skipped
    assert lines[13:15] == ["logo https://brand.test/l0.svg", "logo https://brand.test/l1.svg"]
    assert lines[15:] == ["credits used: 8"]
    assert "<svg" not in text and "#000008" not in text and "Font4" not in text and "x.test" not in text


def test_brand_summary_falls_back_to_description_then_url():
    Fake.reply = (200, {"url": "https://brand.test", "credits": 8, "identity": {"name": "Brandco", "description": "A shop"}})
    text, _ = run(BrandTool, {"url": "https://brand.test"})
    assert text == "Brandco: A shop\ncredits used: 8"
    Fake.reply = (200, {"url": "https://brand.test", "credits": 8, "colors": [{"hex": "#fff", "role": "background"}]})
    text, out = run(BrandTool, {"url": "https://brand.test", "include": "colors"})
    assert text.split("\n")[0].startswith("https://brand.test")
    assert text.split("\n")[1:] == ["color #fff (background)", "credits used: 8"]
    assert "identity" not in out


# ---------------------------------------------------------------- monitor_create


def test_monitor_create_full_body_and_messages():
    text, out = run(MonitorCreateTool, {
        "url": " https://site.test/pricing ", "name": "Pricing", "selector": "#plans", "webhook_endpoint_id": "WH1",
        "interval_seconds": 3600.0, "confirm_checks": 2, "js_render": True,
    })
    s = SEEN[-1]
    assert (s["method"], s["path"]) == ("POST", "/v1/monitors")
    assert s["body"] == {"url": "https://site.test/pricing", "name": "Pricing", "selector": "#plans",
                         "webhook_endpoint_id": "WH1", "interval_seconds": 3600, "confirm_checks": 2, "js_render": True}
    assert type(s["body"]["interval_seconds"]) is int
    assert out["id"] == "MON1" and out["interval_seconds"] == 3600
    assert "MON1" in text and "https://site.test/pricing" in text and "every 3600 s" in text
    assert "2026-12-03T10:00:00Z" in text and "baseline" in text


def test_monitor_create_minimal_body_sends_only_the_url():
    run(MonitorCreateTool, {"url": "https://site.test", "name": " ", "selector": "", "webhook_endpoint_id": None,
                            "interval_seconds": None, "confirm_checks": "", "js_render": False})
    assert SEEN[-1]["body"] == {"url": "https://site.test"}


@pytest.mark.parametrize("url", [None, "", "  "])
def test_monitor_create_requires_a_url_before_any_request(url):
    with pytest.raises(SpicrawlError, match="URL is required"):
        run(MonitorCreateTool, {"url": url})
    assert SEEN == []


@pytest.mark.parametrize("interval", [60, 2592000])
def test_monitor_create_interval_bounds_are_accepted(interval):
    _, out = run(MonitorCreateTool, {"url": "https://site.test", "interval_seconds": interval})
    assert SEEN[-1]["body"]["interval_seconds"] == interval and out["interval_seconds"] == interval


@pytest.mark.parametrize("interval", [59, 0, 2592001])
def test_monitor_create_out_of_range_interval_is_left_to_the_api_and_its_400_surfaces(interval):
    with pytest.raises(SpicrawlError, match="ERR::REQUEST::INVALID_FIELD: interval_seconds is out of range") as e:
        run(MonitorCreateTool, {"url": "https://site.test", "interval_seconds": interval})
    assert SEEN[-1]["body"]["interval_seconds"] == interval
    assert "`monitors` scope" not in str(e.value)  # the scope hint is for 403 only


# ---------------------------------------------------------------- monitor_changes


@pytest.mark.parametrize("params, query", [
    ({"monitor_id": "M1"}, ""),
    ({"monitor_id": "M1", "event_id": " E1 ", "cursor": ""}, "event_id=E1"),
    ({"monitor_id": "M1", "cursor": "older1", "event_id": None}, "cursor=older1"),
    ({"monitor_id": "M1", "limit": 5}, "limit=5"),
    ({"monitor_id": "M1", "limit": 0}, "limit=1"),
    ({"monitor_id": "M1", "limit": 1000}, "limit=100"),
    ({"monitor_id": "M1", "limit": "abc"}, ""),
    ({"monitor_id": "M1", "event_id": "E1", "limit": 20}, "event_id=E1&limit=20"),
])
def test_monitor_changes_request(params, query):
    run(MonitorChangesTool, params)
    s = SEEN[-1]
    assert (s["method"], s["path"], s["query"], s["body"]) == ("GET", "/v1/monitors/M1/changes", query, None)


def test_monitor_changes_escapes_the_monitor_id():
    run(MonitorChangesTool, {"monitor_id": "../a b"})
    assert SEEN[-1]["path"] == "/v1/monitors/..%2Fa%20b/changes"


def test_monitor_changes_event_id_and_cursor_together_is_rejected_before_any_request():
    with pytest.raises(SpicrawlError, match="not both"):
        run(MonitorChangesTool, {"monitor_id": "M1", "event_id": "E1", "cursor": "older1"})
    assert SEEN == []


@pytest.mark.parametrize("monitor_id", [None, "", "  "])
def test_monitor_changes_requires_a_monitor_id(monitor_id):
    with pytest.raises(SpicrawlError, match="Monitor ID is required"):
        run(MonitorChangesTool, {"monitor_id": monitor_id})
    assert SEEN == []


def test_monitor_changes_output_shows_diffs_site_summaries_and_cursor():
    text, out = run(MonitorChangesTool, {"monitor_id": "M1"})
    assert out == CHANGES
    assert text == (
        "## 2026-12-02T10:00:00Z (event E2)\n\n-old\n+new\n\n"
        '## 2026-12-01T10:00:00Z (event E1)\n\n{"added": 2, "removed": 0}\n\n'
        "Older changes: call again with cursor=older1"
    )


def test_monitor_changes_empty():
    Fake.reply = (200, {"data": []})
    text, out = run(MonitorChangesTool, {"monitor_id": "M1", "event_id": "unknown"})
    assert text == "No changes recorded." and out == {"data": []}


# ---------------------------------------------------------------- monitors_latest


def test_monitors_latest_get_and_output():
    text, out = run(MonitorsLatestTool, {})
    s = SEEN[-1]
    assert (s["method"], s["path"], s["query"], s["body"], s["auth"]) == \
        ("GET", "/v1/monitors/latest-changes", "", None, f"Bearer {KEY}")
    assert out == LATEST
    assert text == "M1 — event E2 — 2026-12-02T10:00:00Z\nM2 — event E9 — 2026-12-01T09:00:00Z"


def test_monitors_latest_empty():
    Fake.reply = (200, {"data": []})
    text, out = run(MonitorsLatestTool, {})
    assert text == "No monitor has a saved change yet." and out == {"data": []}


# ---------------------------------------------------------------- audit_start


def test_audit_start_full_body_and_messages():
    text, out = run(AuditStartTool, {
        "url": " https://shop.test ", "preset": "compliance", "region": "IN", "legal_name": "Acme Pvt Ltd", "category": "apparel",
        "country": " ", "products": "shirts, shoes ,", "socials": "https://a.test/x, https://b.test/y", "max_pages": 20.0,
        "posts_limit": 0, "include_content": True, "screenshots": True,
    })
    s = SEEN[-1]
    assert (s["method"], s["path"], s["auth"]) == ("POST", "/v1/audit", f"Bearer {KEY}")
    assert s["body"] == {
        "url": "https://shop.test", "preset": "compliance", "region": "IN",
        "declared": {"legal_name": "Acme Pvt Ltd", "category": "apparel", "products": ["shirts", "shoes"]},
        "socials": ["https://a.test/x", "https://b.test/y"], "max_pages": 20, "posts_limit": 0, "include_content": True,
    }
    assert out["id"] == "A1"
    assert "A1" in text and "few minutes" in text and "60" in text


def test_audit_start_minimal_body_sends_only_the_url():
    run(AuditStartTool, {"url": "https://shop.test", "preset": "", "region": None, "legal_name": " ", "socials": "",
                         "max_pages": None, "posts_limit": "", "include_content": False})
    assert SEEN[-1]["body"] == {"url": "https://shop.test"}


@pytest.mark.parametrize("url", [None, "", "  "])
def test_audit_start_requires_a_url_before_any_request(url):
    with pytest.raises(SpicrawlError, match="URL is required"):
        run(AuditStartTool, {"url": url})
    assert SEEN == []


# ---------------------------------------------------------------- audit_get


def test_audit_get_request_and_readable_report():
    text, out = run(AuditGetTool, {"audit_id": " A 1/x "})
    s = SEEN[-1]
    assert (s["method"], s["path"], s["body"]) == ("GET", "/v1/audit/A%201%2Fx", None)
    assert "[high] POLICY_REFUND_MISSING: No refund or cancellation policy page" in text
    assert 'https://shop.test/ "No returns."' in text
    assert "page refund: missing" in text and "page contact: found https://shop.test/contact" in text
    assert "profile linkedin" in text and "New season is live." in text
    assert "NOT CHECKED" in text and "reddit.test/r/acme: blocked (login wall)" in text
    assert "new RESTRICTED_CRYPTO" in text
    assert "not a verdict or a score" in text
    assert "Write to us. " * 100 not in text and "..." in text  # long page text is cut in the text message


def test_audit_get_json_drops_screenshot_data_and_keeps_the_rest():
    _, out = run(AuditGetTool, {"audit_id": "A1"})
    assert out["report"]["screenshots"] == [{"url": "https://shop.test/", "format": "png"}]
    assert out["report"]["pages"][1]["content"] == "Write to us. " * 100
    assert out["report"]["findings"][0]["code"] == "POLICY_REFUND_MISSING"


def test_audit_get_says_when_nothing_was_left_unchecked():
    Fake.reply = (200, {**AUDIT_DONE, "report": {**AUDIT_DONE["report"], "coverage": [], "changes": None}})
    text, _ = run(AuditGetTool, {"audit_id": "A1"})
    assert "Coverage: nothing was left unchecked." in text and "NOT CHECKED" not in text


@pytest.mark.parametrize("status", ["queued", "running"])
def test_audit_get_unfinished_tells_the_caller_to_poll_again(status):
    Fake.reply = (200, {"id": "A1", "status": status, "url": "https://shop.test", "report": None})
    text, _ = run(AuditGetTool, {"audit_id": "A1"})
    assert text.endswith("Call again in 5 to 10 seconds.")


def test_audit_get_failed_shows_the_error_and_no_findings():
    Fake.reply = (200, {"id": "A1", "status": "failed", "url": "https://shop.test", "report": None,
                        "error": {"code": "OUT_OF_CREDITS", "message": "Credits ran out."}})
    text, _ = run(AuditGetTool, {"audit_id": "A1"})
    assert text == "Audit A1 of https://shop.test: failed. OUT_OF_CREDITS: Credits ran out."


@pytest.mark.parametrize("audit_id", [None, "", "  "])
def test_audit_get_requires_an_id_before_any_request(audit_id):
    with pytest.raises(SpicrawlError, match="Audit ID is required"):
        run(AuditGetTool, {"audit_id": audit_id})
    assert SEEN == []


# ---------------------------------------------------------------- errors, every tool


TOOLS = {
    "jobs_search": (JobsSearchTool, {"title": "designer"}, False),
    "brand": (BrandTool, {"url": "https://brand.test"}, False),
    "monitor_create": (MonitorCreateTool, {"url": "https://site.test"}, True),
    "monitor_changes": (MonitorChangesTool, {"monitor_id": "M1"}, True),
    "monitors_latest": (MonitorsLatestTool, {}, True),
    "audit_start": (AuditStartTool, {"url": "https://shop.test"}, False),
    "audit_get": (AuditGetTool, {"audit_id": "A1"}, False),
}


def _problem(code, detail, **extra):
    return json.dumps({"code": code, "detail": detail, **extra}).encode()


ERRORS = {
    400: (_problem("ERR::REQUEST::INVALID_FIELD", "Bad field.", diagnostics={"hint": "Check the field."}),
          "ERR::REQUEST::INVALID_FIELD: Bad field. Hint: Check the field.", False),
    401: (_problem("ERR::AUTH::INVALID_KEY", "Key not recognised."), "ERR::AUTH::INVALID_KEY: Key not recognised.", False),
    402: (_problem("ERR::BILLING::INSUFFICIENT_CREDITS", "Out of credits."),
          "ERR::BILLING::INSUFFICIENT_CREDITS: Out of credits.", False),
    403: (_problem("ERR::AUTH::SCOPE", "Key lacks the scope."), "ERR::AUTH::SCOPE: Key lacks the scope.", False),
    429: (_problem("ERR::RATE_LIMIT::EXCEEDED", "Slow down.", retryable=True), "ERR::RATE_LIMIT::EXCEEDED: Slow down.", True),
    500: (_problem("ERR::INTERNAL", "Something broke.", retryable=True), "ERR::INTERNAL: Something broke.", True),
    502: (b"<html>bad gateway</html>", "HTTP 502: Bad Gateway", False),
}


@pytest.mark.parametrize("status", ERRORS)
@pytest.mark.parametrize("tool", TOOLS)
def test_api_errors_surface_as_spicrawl_error(tool, status):
    cls, params, needs_monitors = TOOLS[tool]
    payload, prefix, retryable = ERRORS[status]
    Fake.reply = (status, payload, "application/problem+json" if status != 502 else "text/html")
    with pytest.raises(SpicrawlError) as e:
        run(cls, params)
    msg = str(e.value)
    assert msg.startswith(prefix)
    assert ("`monitors` scope" in msg) == (status == 403 and needs_monitors)
    assert msg.endswith(" (retryable)") == retryable
    assert KEY not in msg
    assert len(SEEN) == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_a_wrong_key_is_a_401_from_every_tool(tool):
    cls, params, _ = TOOLS[tool]
    with pytest.raises(SpicrawlError, match="ERR::AUTH::INVALID_KEY") as e:
        run(cls, params, key="spicrawl_live_wrong")
    assert "wrong" not in str(e.value) and SEEN[-1]["auth"] == "Bearer spicrawl_live_wrong"


@pytest.mark.parametrize("tool", TOOLS)
def test_a_missing_key_is_rejected_before_any_request(tool):
    cls, params, _ = TOOLS[tool]
    with pytest.raises(SpicrawlError, match="API key is not set"):
        run(cls, params, key="  ")
    assert SEEN == []
