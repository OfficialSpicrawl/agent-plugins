from collections.abc import Generator
from typing import Any
from urllib.parse import quote

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SpicrawlError, api_key, request

TEXT_CHARS = 300  # posts and page content are cut to this in the text message; the JSON message has them whole


def _cut(value: Any) -> str:
    s = " ".join(str(value or "").split())
    return s if len(s) <= TEXT_CHARS else s[:TEXT_CHARS] + "..."


def summarize(a: dict[str, Any]) -> str:
    """Readable text for an audit. It states findings and what was not checked; it never gives a verdict."""
    status = a.get("status")
    head = f"Audit {a.get('id')} of {a.get('url')}: {status}."
    if status in ("queued", "running"):
        return head + " Not finished yet. Call again in 5 to 10 seconds."
    if status != "completed":
        err = a.get("error") or {}
        return head + (f" {err.get('code')}: {err.get('message')}" if err else "")
    r = a.get("report") or {}
    s = r.get("summary") or {}
    lines = [
        head,
        f"Findings: {s.get('high', 0)} high, {s.get('medium', 0)} medium, {s.get('low', 0)} low, {s.get('info', 0)} info. "
        f"This is a count, not a verdict or a score. Credits used: {r.get('credits')}.",
    ]
    for f in r.get("findings") or []:
        lines.append(f"- [{f.get('severity')}] {f.get('code')}: {f.get('title')}")
        for e in f.get("evidence") or []:
            lines.append(f"    {e.get('url')}" + (f' "{_cut(e.get("quote"))}"' if e.get("quote") else ""))
    for pg in r.get("pages") or []:
        lines.append(f"page {pg.get('type')}: {pg.get('status')}" + (f" {pg['url']}" if pg.get("url") else ""))
        if pg.get("content"):
            lines.append(f"    {_cut(pg['content'])}")
    for so in r.get("socials") or []:
        lines.append(f"profile {so.get('platform')} {so.get('url')}: {so.get('status')}, last post {so.get('last_post_at') or 'unknown'}")
        for post in so.get("posts") or []:
            lines.append(f"    {post.get('created_at')} {post.get('url')} {_cut(post.get('text'))}")
    cov = r.get("coverage") or []
    if cov:
        lines.append("NOT CHECKED (no findings about these means nothing):")
        lines += [f"- {c.get('source')}: {c.get('status')} ({c.get('reason')})" for c in cov]
    else:
        lines.append("Coverage: nothing was left unchecked.")
    ch = r.get("changes")
    if ch:
        lines.append(f"Since the last audit: new {', '.join(ch.get('new') or []) or 'none'}; resolved {', '.join(ch.get('resolved') or []) or 'none'}.")
    return "\n".join(lines)


class AuditGetTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        audit_id = str(tool_parameters.get("audit_id") or "").strip()
        if not audit_id:
            raise SpicrawlError("Audit ID is required.")
        a = request(api_key(self.runtime.credentials), "GET", f"/v1/audit/{quote(audit_id, safe='')}", timeout=60, scope="scrape").json()
        report = a.get("report")
        if isinstance(report, dict) and report.get("screenshots"):
            # Screenshots are base64 images: useless to an LLM and very large. Leave them out.
            report["screenshots"] = [{k: v for k, v in s.items() if k != "data"} for s in report["screenshots"]]
        yield self.create_text_message(summarize(a))
        yield self.create_json_message(a)
