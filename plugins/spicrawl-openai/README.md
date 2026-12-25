# Spicrawl OpenAI Plugin

Fetch public web pages you name and return them as Markdown, HTML, text, or JSON. Render JavaScript pages, extract fields with CSS selectors, and run batch jobs over lists of URLs. List and crawl a site you name, and audit a website and its social profiles. You can also search Spicrawl's documentation.

This plugin works with your existing Spicrawl account.

## What it does

Some tools below need MCP server 0.10.0 or later. Creating or changing webhooks, sessions and the remote browser are not offered in ChatGPT.

- `spicrawl_scrape` — fetch one public page in Markdown, HTML, text, or JSON.
- `spicrawl_brand` — read a site's logos, colors, fonts, images and social links.
- `spicrawl_jobs_search` — search open job postings and get their apply links.
- `spicrawl_batch_submit`, `spicrawl_batch_status`, `spicrawl_batch_results`, `spicrawl_batch_list`, `spicrawl_batch_cancel` — run batch jobs over up to 25 URLs, list them, and cancel one.
- `spicrawl_map` — list a site's URLs without fetching them.
- `spicrawl_crawl_start`, `spicrawl_crawl_status`, `spicrawl_crawl_pages`, `spicrawl_crawl_cancel`, `spicrawl_crawls_list` — crawl a site you name in the background (up to 100 pages, 50 credits unless you set another cap) and read its pages.
- `spicrawl_audit_start`, `spicrawl_audit_get`, `spicrawl_audits_list`, `spicrawl_audit_cancel` — audit a website and its social profiles. It takes a few minutes. The report has findings with evidence, no verdict and no score, and lists what could not be checked.
- `spicrawl_batch_add_items`, `spicrawl_batch_close`, `spicrawl_batch_retry`, `spicrawl_batch_task_content` — extend, finish, retry and read batch jobs.
- `spicrawl_requests_list`, `spicrawl_request_get`, `spicrawl_usage_reconciliation` — read request history and check billing.
- `spicrawl_webhooks_list`, `spicrawl_webhook_get`, `spicrawl_webhook_deliveries` — read webhook endpoints.
- `spicrawl_feedback` — report a wrong or missing result.
- `spicrawl_docs_search`, `spicrawl_docs_read`, `spicrawl_docs_index` — search and read Spicrawl docs.

The plugin only fetches public pages with GET requests. It cannot sign in to sites, solve CAPTCHAs, submit forms, or bypass access controls.

## Registered ChatGPT app ID (required for mobile and web)

To make the plugin available on ChatGPT mobile and web, you must provide a registered ChatGPT app ID. The file `.app.json` contains a placeholder:

```json
{
  "apps": {
    "spicrawl": {
      "id": "OPENAI_APP_ID"
    }
  }
}
```

Replace `OPENAI_APP_ID` with the real app ID from your OpenAI registered app before distribution. CI can inject this value during packaging.

## `.app.json` and `mcp.json` relationship

- `plugin.json` declares `"apps": "./.app.json"` under `extensions.com.openai`. OpenAI uses this mapping to link the plugin to a registered app, which unlocks mobile and web support.
- `mcp.json` defines the Model Context Protocol server configuration (transport, tools, and OAuth endpoints). The two files work together: `.app.json` registers the app identity, and `mcp.json` tells the host how to reach the MCP server.

## Install from a release ZIP

1. Download `spicrawl-openai-<version>.zip` from the [GitHub releases page](https://github.com/OfficialSpicrawl/agent-plugins/releases).
2. Make sure `.app.json` inside the ZIP contains the real `OPENAI_APP_ID` for your registered app (CI injects this automatically when building the release ZIP).
3. Upload the ZIP through the ChatGPT plugin or GPT installation flow.
4. Complete OAuth with your Spicrawl account when prompted.

## Releases

| Version | What changed |
|---|---|
| 0.6.0 | Skill brought up to the current API: when a page is rendered, page warnings, map and audit results, and the tools added in MCP server 0.10.0. |
| 0.5.0 | Added monitor and usage tools. They need two new permissions, which ChatGPT asks for the first time it uses one. |
| 0.4.0 | Added map, crawl, audit, batch list and batch cancel tools. A crawl or audit needs a site you name. |
| 0.3.0 | Added brand kit and job search tools. |
| 0.2.3 | Added registered ChatGPT app mapping (`.app.json`) so the plugin is available on ChatGPT mobile and web, not only desktop. |
| 0.2.2 | Initial public release for ChatGPT/Codex: fetch, render, extract, batch, and docs search tools. |

For development details, see the [Spicrawl agent docs](https://docs.spicrawl.com/agents/mcp).
