from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SpicrawlError, api_key, request, to_int


class MonitorCreateTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        url = str(p.get("url") or "").strip()
        if not url:
            raise SpicrawlError("URL is required.")
        body: dict[str, Any] = {"url": url}
        for name in ("name", "selector", "webhook_endpoint_id"):
            v = str(p.get(name) or "").strip()
            if v:
                body[name] = v
        for name in ("interval_seconds", "confirm_checks"):
            v = to_int(p.get(name))
            if v is not None:
                body[name] = v
        if p.get("js_render"):
            body["js_render"] = True

        m = request(api_key(self.runtime.credentials), "POST", "/v1/monitors", json=body, timeout=60, scope="monitors").json()
        yield self.create_text_message(
            f"Monitor {m.get('id')} created for {m.get('url')} (checks every {m.get('interval_seconds')} s, "
            f"first check at {m.get('next_check_at')}). The first check records a baseline, not a change."
        )
        yield self.create_json_message(m)
