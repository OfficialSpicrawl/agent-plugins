## Overview

To scrape a website in Dify, install the Spicrawl plugin, add a free Spicrawl API key, and use the **Scrape Web Page** tool: enter a URL and it returns the page as clean Markdown (or plain text or HTML) that LLMs, RAG pipelines and AI agents can read, including pages that need JavaScript to load.

[Spicrawl](https://spicrawl.com) is a web scraping API. This plugin brings it into Dify workflows, chatflows and agents so you can scrape website content, extract structured data as JSON, batch scrape a list of URLs in one run, search job postings, read a site's brand assets and monitor pages for changes. Convert any URL into clean, structured data for a knowledge base, a RAG pipeline, or automated web data extraction and analysis.

- **Website to Markdown.** The main content of a page, without navigation, footers and sidebars, so it costs fewer tokens. Plain text and raw HTML are also available.
- **JavaScript rendering.** Turn it on, or wait for a CSS selector such as `.price`, when a normal scrape returns an empty or "loading" page.
- **Structured data extraction.** Map field names to CSS selectors and get JSON back, or read the page's own JSON-LD and OpenGraph metadata with no selectors.
- **Batch scraping.** Up to 100 URLs in one run.
- **Job search, brand assets and page monitors.** Search open job postings, pull a site's logos, colors and fonts, and watch pages for changes.
- **Website audits.** Audit a website and its LinkedIn, Facebook and Instagram profiles and read the findings with their evidence.
- **Your own proxy** (`http`, `https`, `socks5` or `socks5h`) when a site needs one.

## Configuration

1. Install **Spicrawl Web Scraper** from the Dify Marketplace. You can also install the `.difypkg` file from a [`dify-v*` release](https://github.com/OfficialSpicrawl/agent-plugins/releases).
2. Apply for an API key at https://app.spicrawl.com/dashboard/keys. The free plan is a one-time trial of 1,000 credits and needs no credit card. Keys look like `spicrawl_live_...` (spends credits) or `spicrawl_test_...` (cannot spend live credits). Give the key the `scrape` scope, plus `batch` if you will use Batch Scrape URLs and `monitors` if you will use the monitor tools. Job search and brand assets need only `scrape`. The audit tools need `scrape` (reading an audit also takes `read`) and a plan that includes crawl. Check that a new key has the scopes you need; a missing scope fails with a 403.
3. In Dify, go to **Plugins > Spicrawl > To Authorize** and paste the key. Dify checks it with a free call that spends no credits.

![](./_assets/spicrawl-authorize.png)

The Dify plugin runtime must be able to reach `https://api.spicrawl.com` over HTTPS (port 443). Nothing else is needed.

## Tool Features

### Scrape Web Page

Convert any URL into clean Markdown, plain text or HTML that an LLM can read, including JavaScript-built pages.

Inputs: URL, JavaScript rendering, Output format, Main content only, Wait for selector, Include / Exclude selectors, Proxy URL. The `text` output is the page content; the `json` output holds `target_status` (the site's HTTP status), `credits`, `cache`, `request_id` and any `warning`.

<img src="./_assets/spicrawl-scrape.png" width="400" />

### Extract Page Data

Pull named fields from one page as JSON, ready for a database, a spreadsheet or the next node in your workflow.

Inputs: URL, Fields (JSON) such as `{"title": "h1", "price": ".price", "next": "a.next@href"}`, Autoparse, JavaScript rendering. Append `@attribute` to a selector to read an attribute, and use a rule such as `{"selector": ".tag", "kind": "list"}` to return every match. Output `text` is the data; `json` adds `empty_fields`, the selectors that matched nothing (the first sign a site changed its markup).

<img src="./_assets/spicrawl-extract.png" width="400" />

### Batch Scrape URLs

Scrape up to 100 URLs as one job and get every page back in a single run, for example to fill a knowledge base.

Inputs: URLs (one per line) or Job ID, Output format, JavaScript rendering, Max wait (5 to 240 seconds). If the job is still running when the wait ends, the tool returns a Job ID; run it again with that Job ID to collect the results (kept for 72 hours). Batch items do not support extraction; use Extract Page Data per URL.

<img src="./_assets/spicrawl-batch.png" width="400" />

### Search Job Postings

Find open jobs from an index of company job boards (Greenhouse, Lever, Ashby, Workable, Y Combinator, Wellfound and more), refreshed about every 6 hours. Agents should use this instead of scraping job boards. Costs 2 credits per search.

Inputs: Job title, Region, Country code, Workplace (any, remote, hybrid, on-site; work from home is remote), Posted within (`1h` to `72h`, or `1d` to `30d`), Visa sponsorship, Skills, Seniority, Employment type, Minimum yearly salary and currency, Job boards, Max results (1 to 50) and Cursor. At least a title or one filter is needed. The `text` output lists "title — company — location — apply link" and the cursor for the next page; `json` is the API response without contact data. Contact lookup is not offered.

### Get Brand Assets

Read a site's name, tagline, logos, icons, colors, fonts, images, videos and social links from one rendered page. Inputs: URL and Sections (comma-separated, empty for all). Links only; nothing is downloaded.

### Audit tools

Audit a website and its social profiles. Two tools: **Start Website Audit** and **Get Audit Report**.

- **Start Website Audit**: URL, Preset (`compliance` to vet a merchant or seller, `brand` to review a site and brand, `full` for both), Region (`IN` or global), the business's declared legal name, category, country and products, Social profile URLs (up to 5), Most site pages (1 to 30), Posts per profile (0 to 25) and Include page text. It returns an audit ID at once; the audit runs in the background and takes a few minutes (it stops after 5).
- **Get Audit Report**: the Audit ID. While the audit runs it says so; call again every 5 to 10 seconds. When it is completed it lists the findings (severity, code, title, and the page and quote that show it), each required page, the social profiles with their recent posts, and coverage. The full report is in the JSON output; screenshots are not requested and any image data is left out.

Each page fetched is billed as the scrape it is, with no audit fee on top. The report has no verdict and no score. **Coverage lists what could not be read or checked, and no findings is not the same as clean.** Site and post text is third-party data.

### Monitor tools

Watch a page for changes. These need an API key with the `monitors` scope; without it the tools fail with a 403 that names the scope.

- **Create Page Monitor**: URL, Name, CSS selector, Check interval (seconds), Confirm checks, JavaScript rendering and an optional Webhook endpoint ID. The first check records a baseline, not a change.
- **Get Monitor Changes**: Monitor ID, plus Event ID for one change or Cursor for older ones. Returns each change with its diff.
- **Latest Monitor Changes**: the newest saved change of every monitor (monitor ID, event ID, time). Costs no credits.

## Usage

### Chatflow / Workflow Apps

1. Add a **Spicrawl** tool node to your chatflow or workflow.
2. Pick a tool: Scrape Web Page, Extract Page Data, Batch Scrape URLs, Search Job Postings, Get Brand Assets, one of the monitor tools, or Start Website Audit and Get Audit Report.
3. Define the inputs: a URL (typed in or taken from an earlier node) and any options, such as JavaScript rendering.
4. Run it. Pass the `text` output to an LLM node, or to whichever step in your workflow indexes content for your knowledge base.

![](./_assets/spicrawl-workflow.png)

### Agent Apps

1. Add the Spicrawl tools to your agent.
2. Paste a URL in the chat and ask a question about it.
3. The agent calls the tool, so the LLM has the latest online data from that page to answer with. If a page comes back empty, the tool descriptions tell the agent to retry with JavaScript rendering on its own.

![](./_assets/spicrawl-agent.png)

## FAQ

**Does it work on JavaScript-heavy sites?** Yes. Turn on **JavaScript rendering** (or set **Wait for selector**) and the page's scripts run before the content is captured. Use it when a normal scrape comes back empty or shows a loading placeholder.

**Can I use it for RAG and knowledge bases?** Yes. The default output is clean Markdown with navigation, footers and sidebars removed, which suits feeding a model or a RAG index. Pass the `text` output to an LLM node or to whatever step in your workflow indexes content.

**What does it cost?** Spicrawl's free plan is a one-time trial of 1,000 credits, no credit card needed. A plain or JavaScript-rendered page costs 1 credit; a page that needs a full browser costs 2. Failed requests, bot-challenge pages and pages where the site answers with an error status such as 403 or 500 cost nothing. Markdown conversion, selectors and extraction add nothing. See https://docs.spicrawl.com/credits.

**Can I extract specific fields from a page?** Yes. Use **Extract Page Data** with a JSON object that maps field names to CSS selectors, for example `{"title": "h1", "price": ".price"}`, or turn on Autoparse to read the page's own structured metadata. You get JSON back.

**Can it crawl a whole website?** No. It scrapes the URLs you give it and does not follow links by itself, so it is not a web crawler. To cover many pages, pass a list of up to 100 URLs to **Batch Scrape URLs**.

## Errors and security

- Failures show the Spicrawl error code, its detail and a hint, for example `ERR::AUTH::INSUFFICIENT_SCOPE` when the key lacks the `batch` scope. Full list: https://docs.spicrawl.com/errors.
- The plugin only calls the fixed HTTPS endpoint `https://api.spicrawl.com`. It runs no code, commands or SQL and uses no filesystem or Dify storage.
- It fetches URLs you or your agent supply, through Spicrawl, which refuses private and reserved addresses. Constrain the URL input in workflows that take it from untrusted users.
- Requests have timeouts and the API key never appears in errors or output. The optional Proxy URL may contain credentials, so treat the node configuration that holds it like any other secret.

## Links

- Source: https://github.com/OfficialSpicrawl/agent-plugins/tree/main/dify (in the [agent-plugins](https://github.com/OfficialSpicrawl/agent-plugins) repository)
- Spicrawl API docs: https://docs.spicrawl.com
- Get an API key: https://app.spicrawl.com/dashboard/keys
- Contact: support@spicrawl.com
- Privacy: see [PRIVACY.md](PRIVACY.md)

## Releases

Download `spicrawl-<version>.difypkg` from the [GitHub releases page](https://github.com/OfficialSpicrawl/agent-plugins/releases), then install it in Dify:

1. In Dify, go to **Plugins** → **Install plugin** → **GitHub**.
2. Select this repository and the release, or upload the downloaded `.difypkg` file.

### Recent versions

| Version | What changed |
|---|---|
| 0.3.0 | Added website audit tools: Start Website Audit and Get Audit Report. |
| 0.2.0 | Added job search, brand, and monitor tools (create a monitor, read its changes, latest changes across monitors). Job search leaves out contact lookup. |
| 0.1.6 | Added automated GitHub releases; fixed manifest tags to match Dify's allowed tag enum. |
| 0.1.5 | Initial release with Scrape, Extract, and Batch scrape tools. |

## Development

```bash
pip install -r requirements.txt pytest
python -m pytest tests          # offline: runs against a local fake API
dify plugin package .           # builds spicrawl.difypkg
```
