from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SpicrawlError, api_key, request, split_list, to_int

# Contact lookup is personal data and is not offered here, so these never reach the output.
DROPPED = ("people", "contact_lookup_source")


class JobsSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        body: dict[str, Any] = {}
        for name in ("title", "region", "country", "posted_within", "salary_currency", "cursor"):
            v = str(p.get(name) or "").strip()
            if v:
                body[name] = v
        if body.get("country"):
            body["country"] = body["country"].upper()
        workplace = str(p.get("workplace") or "").strip()
        if workplace and workplace != "any":
            body["workplace"] = [workplace]
        for name in ("skills", "seniority", "employment_type", "platforms"):
            v = split_list(p.get(name))
            if v:
                body[name] = v
        if p.get("visa_sponsorship"):
            body["visa_sponsorship"] = True
        if p.get("salary_min") not in (None, ""):
            body["salary_min"] = p["salary_min"]
        else:
            body.pop("salary_currency", None)  # the API accepts a currency only with salary_min
        limit = to_int(p.get("limit"))
        body["limit"] = min(max(limit if limit is not None else 25, 1), 50)
        if not (set(body) - {"limit"}):
            raise SpicrawlError("Provide a job title or at least one filter (region, workplace, skills, ...).")

        res = request(api_key(self.runtime.credentials), "POST", "/v1/jobs/search", json=body).json()
        jobs = [{k: v for k, v in j.items() if k not in DROPPED} for j in res.get("jobs") or []]
        out = {**{k: v for k, v in res.items() if k != "jobs"}, "jobs": jobs}

        lines = [
            f"{i}. {j.get('title')} — {j.get('company')} — {j.get('location') or 'location not listed'} — {j.get('apply_url') or j.get('url')}"
            for i, j in enumerate(jobs, 1)
        ]
        text = "\n".join(lines) if lines else "No job postings matched."
        if not jobs and res.get("matches_without_date_filters"):
            text += "\nMatches exist without the posted-within filter; try a wider window."
        if res.get("next_cursor"):
            text += f"\nMore results: call again with cursor={res['next_cursor']}"
        yield self.create_text_message(text)
        yield self.create_json_message(out)
