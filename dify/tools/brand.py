from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SpicrawlError, api_key, request, split_list


class BrandTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        url = str(p.get("url") or "").strip()
        if not url:
            raise SpicrawlError("URL is required.")
        body: dict[str, Any] = {"url": url}
        include = split_list(p.get("include"))
        if include:
            body["include"] = include  # an unknown section name comes back as a readable 400
        res = request(api_key(self.runtime.credentials), "POST", "/v1/brand", json=body, timeout=180).json()
        # Text is a short summary; the full result (inline SVGs can be large) is in the JSON message only.
        ident = res.get("identity") or {}
        summary = ident.get("tagline") or ident.get("description")
        lines = [f"{ident.get('name') or url}: {summary}" if summary else str(ident.get("name") or url)]
        lines += [f"color {c.get('hex')} ({c.get('role') or 'unknown'})" for c in (res.get("colors") or [])[:8]]
        lines += [f"font {f.get('family')} ({f.get('role') or 'unknown'})" for f in (res.get("fonts") or [])[:4]]
        lines += [f"logo {l.get('url')}" for l in (res.get("logos") or [])[:3] if l.get("url")]
        lines.append(f"credits used: {res.get('credits')}")
        yield self.create_text_message("\n".join(lines))
        yield self.create_json_message(res)
