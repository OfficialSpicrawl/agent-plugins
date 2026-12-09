# Spicrawl

Spicrawl is a web scraping API. This extension connects Gemini CLI to the hosted Spicrawl MCP
server at `https://mcp.spicrawl.com/mcp`. The tools are named `spicrawl_*`.

Use them to:

- Scrape one page as Markdown (default), HTML, text or JSON: `spicrawl_scrape`.
- Run a batch job over a list of URLs: `spicrawl_batch_submit`, then `spicrawl_batch_status` and
  `spicrawl_batch_results`.
- Keep a logged-in session (cookies and storage) and reuse it with `session_id`:
  `spicrawl_session_create` and the other `spicrawl_session_*` tools.
- Read a site's brand kit (logos, colors, fonts, images, social links): `spicrawl_brand`.
- Search open job postings: `spicrawl_jobs_search` (`workplace: ["remote"]` for work-from-home, up to 50 per call, `next_cursor` for more; give people each posting's `apply_url`). Do not scrape job boards for a search the index covers.
- Watch a page for changes and alert Slack, Discord or a signed webhook: `spicrawl_webhook_create` (`format` `slack`, `discord` or `json`; events `monitor.changed`, `monitor.failed`), then `spicrawl_monitor_create` with `webhook_endpoint_id`. Both tool families appear only for an API key with the `webhooks` / `monitors` scope; see also `spicrawl_webhook_*` and `spicrawl_monitor_*`.
- Look up past requests and failures: `spicrawl_requests_list`, `spicrawl_request_get`.
- Read usage: `spicrawl_usage`, `spicrawl_usage_summary`, `spicrawl_usage_reconciliation`. These
  need an API key with the `read` scope.
- Search Spicrawl's docs: `spicrawl_docs_search`, `spicrawl_docs_read`, `spicrawl_docs_index`.

## Rules

- Start with `format: markdown` and no render option: Spicrawl fetches, then renders JavaScript, then
  uses a full browser, climbing only when blocked or empty (1, 1, 2 credits). Set `render: true` (1 credit) when a page
  loads part of its content with scripts or you need `wait_for`; `render: false` forces a plain fetch.
- Check the target site's status, not only the API's. Errors carry a `code` and a `retryable` flag;
  retry only when `retryable` is true, and back off.
- A failed request costs 0 credits, but a retried successful request is billed again. Set
  `max_cost` to cap spend. Results are cached by default; send `cache: false` for prices, stock or
  anything else that changes quickly. A cache hit is billed at the same price as the fetch that
  stored it, so the cache saves time, not credits.
- Use a batch job instead of a loop for more than about 20 URLs.
- Do not use `spicrawl_browser_connect_url` or any option the tool schema does not list.
- Coming soon, not available yet: AI extraction, stealth mode, Spicrawl's managed proxy pool and the remote browser. Do not plan around them.
- When unsure about a parameter or an error code, call `spicrawl_docs_search`.
- Never print or log the API key.

Docs: https://docs.spicrawl.com/agents/mcp. Contact: dev@spicrawl.com.
