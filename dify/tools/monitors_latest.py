from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import api_key, request


class MonitorsLatestTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        res = request(api_key(self.runtime.credentials), "GET", "/v1/monitors/latest-changes", timeout=60, scope="monitors").json()
        rows = res.get("data") or []
        text = "\n".join(f"{r['monitor_id']} — event {r['event_id']} — {r['detected_at']}" for r in rows)
        yield self.create_text_message(text or "No monitor has a saved change yet.")
        yield self.create_json_message(res)
