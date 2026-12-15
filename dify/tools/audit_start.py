from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SpicrawlError, api_key, request, split_list, to_int


class AuditStartTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        url = str(p.get("url") or "").strip()
        if not url:
            raise SpicrawlError("URL is required.")
        body: dict[str, Any] = {"url": url}
        for name in ("preset", "region"):
            v = str(p.get(name) or "").strip()
            if v:
                body[name] = v  # an unknown value comes back as a readable 400
        declared = {k: v for k in ("legal_name", "category", "country") if (v := str(p.get(k) or "").strip())}
        products = split_list(p.get("products"))
        if products:
            declared["products"] = products
        if declared:
            body["declared"] = declared
        socials = split_list(p.get("socials"))
        if socials:
            body["socials"] = socials
        for name in ("max_pages", "posts_limit"):
            v = to_int(p.get(name))
            if v is not None:
                body[name] = v
        if p.get("include_content"):
            body["include_content"] = True

        a = request(api_key(self.runtime.credentials), "POST", "/v1/audit", json=body, timeout=60, scope="scrape").json()
        yield self.create_text_message(
            f"Audit {a.get('id')} started for {url}. It runs in the background and takes a few minutes (it stops after 5). "
            f"Call Get Audit Report with this ID every 5 to 10 seconds until the status is completed. "
            f"Upper bound on credits: {a.get('estimate_credits')}; each page fetched is billed as a scrape."
        )
        yield self.create_json_message(a)
