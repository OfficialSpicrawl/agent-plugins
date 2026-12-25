# Changelog

## 0.6.0 / Skills match the current API (2026-12-25)

- The `spicrawl` skill, the ChatGPT skill and `GEMINI.md` say when a page is rendered (blocked, nearly empty or an empty app shell) and to set `js_render` / `render` to `true` when expected content is missing.
- They cover the `PAGE_INCOMPLETE`, `PAGE_FALLBACK` and `PAGE_MOSTLY_HIDDEN` warnings, and the new audit findings `POLICY_REFUND_IN_TERMS` and `PAGE_ERROR`. The `spicrawl` skill and `GEMINI.md` add `exclude_hidden`, crawl estimates and monitor `ignore_patterns`.
- Corrected: a brand lookup costs 8 credits, batch items climb like a scrape, batch `result.content` is plain text, the API's default `response_format` is `html`, and the free plan is a one-time trial.
- ChatGPT: the skill adds `exclude_hidden`, monitor `ignore_patterns`, open batch jobs, batch retry and item content, request history, usage reconciliation, webhook reads, feedback and the docs index. These need MCP server 0.10.0. Webhook changes, sessions and the remote browser are not offered in ChatGPT.
- Shared collection version: `0.5.0` to `0.6.0`. Dify plugin: `0.3.0` to `0.3.1` (price and free-plan text). OpenCode and OpenBot keep their versions.

## 0.5.0 / Monitors and usage in ChatGPT (2026-12-16)

- ChatGPT (`spicrawl-openai`): the skill, descriptions, capabilities, test cases and release notes add the ten monitor tools, `spicrawl_usage` and `spicrawl_usage_summary`. They need MCP server 0.9.0 and two new permissions, `monitors` and `read`; ChatGPT asks for them the first time it uses one of these tools.
- The skill creates a monitor only when the user asks, and first says what it costs, that it runs until it is paused or deleted, and that it stops if ChatGPT is disconnected.
- Shared collection version: `0.4.0` to `0.5.0`. The other plugins have no changes. Dify, OpenCode and OpenBot keep their versions.

## 0.4.0 / Site audits, map and crawl (2026-12-15)

### Skills and listings cover audits, map and crawl

- The `spicrawl` skill and `GEMINI.md` cover website audits (`spicrawl_audit_start`, `spicrawl_audit_get`, `spicrawl_audits_list`, `spicrawl_audit_cancel`, `spicrawl audit`, `POST /v1/audit`) with a recipe: start, poll, read the findings, and report what could not be checked. The report has no verdict and no score, and the skill says so. The skill's description now triggers on audit requests (audit a website, vet a merchant, check policy pages, brand review).
- The skill now also covers map and crawl: `spicrawl_map`, `spicrawl_crawl_start`, `_status`, `_pages`, `_cancel`, `spicrawl_crawls_list`, and the CLI commands `spicrawl map` and `spicrawl crawl`.
- The webhook list has the `crawl.*` and `audit.*` events. The scope table now says which scope each route needs (`scrape` for map and audits, `batch` to start and cancel crawls, `read` to read crawls and audits).
- ChatGPT (`spicrawl-openai`): the skill, `plugin.json` description, capabilities, default prompts, test cases and release notes add map, audits, crawls, `spicrawl_batch_list` and `spicrawl_batch_cancel`. A crawl or audit needs a site the user named. Responsible-use and never-ask-for-credentials rules are unchanged.
- The remote browser is no longer marked coming soon. The skill and `GEMINI.md` now describe `spicrawl_browser_connect_url`, `spicrawl_browser_live_view` and `spicrawl_browser_control`: the `browser` scope, 8 credits per started minute, sessions of 60 to 900 seconds, 2 at a time, and handing a login or captcha to a person with a live view link. The skill also says the MCP tools call `response_format` and `js_render` `format` and `render`. AI extraction, stealth and the managed proxy pool stay marked coming soon. The ChatGPT plugin and Dify do not get the browser.
- Dify 0.3.0: two new tools, Start Website Audit and Get Audit Report.
- Descriptions and keywords in every marketplace listing, plugin manifest, `GEMINI.md`, the OpenCode package, the OpenBot manifest and the READMEs mention crawl and audit.

### Version bumps

- Shared collection version: `0.3.0` to `0.4.0` in `plugins/spicrawl-openai/plugin.json`, `plugins/spicrawl/.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `.factory-plugin/plugin.json`, `.github/plugin/plugin.json` and `gemini-extension.json`.
- Dify plugin: `0.2.0` to `0.3.0`
- OpenCode plugin: `0.1.2` to `0.1.3`
- OpenBot plugin: `1.0.1` to `1.0.2`

## 0.3.0 / Job search, brand and monitors (2026-12-03)

### Skills and listings cover more of the hosted server

- The `spicrawl` skill and the OpenAI `fetch-web-pages` skill now cover brand kits (`spicrawl_brand`) and job search (`spicrawl_jobs_search`), with recipes for finding remote jobs and paging through results.
- The `spicrawl` skill also covers page monitoring and webhooks (`spicrawl_monitor_*`, `spicrawl_webhook_*`): a recipe to watch a page and alert Slack or Discord, and the `webhooks` and `monitors` key scopes these tools need. The ChatGPT skill leaves them out because the ChatGPT connection does not offer them.
- The skill's CLI section lists `spicrawl brand`, `spicrawl webhooks`, `spicrawl monitors` and `spicrawl jobs search`.
- Descriptions and keywords in every marketplace listing, plugin manifest, `GEMINI.md`, the OpenCode package and the READMEs mention brand kits, job search and page monitoring with webhooks.

## 0.2.3 / Coordinated release (2026-11-05)

### New release automation

- Added `.github/workflows/release-all-on-merge.yml`: merging a version-bumping PR to `main` now automatically releases every plugin format.
- Added per-format release workflows for OpenAI, Cursor, Claude, Factory, Devin, Copilot, Gemini, and OpenBot.
- Added a unified `v*` release workflow that attaches every artifact to a single GitHub release page.

### OpenAI plugin mobile/web fix

- Added `plugins/spicrawl-openai/.app.json` with a registered ChatGPT app mapping.
- Updated `plugins/spicrawl-openai/plugin.json` to declare `"apps": "./.app.json"`.
- This removes the ChatGPT Desktop-only restriction and makes the plugin available on mobile and web.

### Version bumps

- Shared collection version: `0.2.2` → `0.2.3` in:
  - `plugins/spicrawl-openai/plugin.json`
  - `plugins/spicrawl/.claude-plugin/plugin.json`
  - `plugins/spicrawl/.cursor-plugin/plugin.json`
  - `plugins/spicrawl/.factory-plugin/plugin.json`
  - `plugins/spicrawl/.github/plugin/plugin.json`
  - `gemini-extension.json`
- Dify plugin: `0.1.5` → `0.1.6`
- OpenCode plugin: `0.1.1` → `0.1.2`
- OpenBot plugin: `1.0.0` → `1.0.1`

### Documentation

- Added release and changelog sections to every plugin README.
- Updated the repository README with the new auto-release behavior and version references.
