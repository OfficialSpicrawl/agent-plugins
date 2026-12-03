import json
from collections.abc import Generator
from typing import Any
from urllib.parse import quote

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SpicrawlError, api_key, request, to_int


class MonitorChangesTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        monitor_id = str(p.get("monitor_id") or "").strip()
        if not monitor_id:
            raise SpicrawlError("Monitor ID is required.")
        params: dict[str, Any] = {}
        for name in ("event_id", "cursor"):
            v = str(p.get(name) or "").strip()
            if v:
                params[name] = v
        if "event_id" in params and "cursor" in params:
            raise SpicrawlError("Use Event ID or Cursor, not both.")
        limit = to_int(p.get("limit"))
        if limit is not None:
            params["limit"] = min(max(limit, 1), 100)

        path = f"/v1/monitors/{quote(monitor_id, safe='')}/changes"
        res = request(api_key(self.runtime.credentials), "GET", path, params=params, timeout=60, scope="monitors").json()
        changes = res.get("data") or []
        parts = []
        for c in changes:
            body = c.get("diff") if c.get("diff") is not None else c.get("summary")
            parts.append(f"## {c.get('detected_at')} (event {c.get('id')})\n\n{body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)}")
        text = "\n\n".join(parts) or "No changes recorded."
        if res.get("next_cursor"):
            text += f"\n\nOlder changes: call again with cursor={res['next_cursor']}"
        yield self.create_text_message(text)
        yield self.create_json_message(res)
