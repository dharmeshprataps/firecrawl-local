# Using Local Web Crawler on this Mac

Latest reader rollout: [read-only deployment](READ_ONLY_READER_2026-11-16.md). Local Web Crawler0.3.3 and Dharmesh Firecrawl1.0.4 default to `local_web_read`; interactive actions retain `firecrawl_scrape`. The earlier serialization finding is specific to the action-capable scrape path; separate calls to the existing read-only tool have demonstrated overlap. The existing ChatGPT catalogue has been refreshed and the new reader verified: four independent reads passed in a measured 13.756-second caller wave, with four overlapping gateway arrivals and two active calls. The five-second queue expiry was corrected to a bounded 60-second wait, retaining two active/four pending calls and the existing 90-second execution deadline.

**Local Web Crawler 0.3.2** (`local-web-crawler@dharmesh-local`) is installed and enabled in the personal marketplace. The installed cached launcher passed catalog and functional checks. The previous direct `firecrawl-local` MCP entry is disabled to avoid duplicate tools. An actual prompt using the plugin in a fresh desktop conversation remains to be checked.

## Start and use it

```sh
cd ~/Projects/firecrawl-local
./local-ops/firecrawl-local review
./local-ops/firecrawl-local start
./local-ops/firecrawl-local status
```

Open a **local desktop task with a local executor**, select/enable **Local Web Crawler**, and refresh its MCP connection or start a new local conversation if the tools are absent. Ask:

> Use Local Web Crawler. Call `local_web_capabilities` and `local_web_status`, then read `https://docs.python.org/3/library/asyncio.html` and summarize it with a source link.

The MCP server identifies itself as `local-web-crawler`. Capability reporting reflects [the reviewed policy](../local-plugin/capabilities.json); readiness checks the fixed API at `127.0.0.1:3012` without starting stopped services. The existing privacy site keeps port 3002.

Useful requests include:

- “Search for this library's official documentation, then scrape the relevant pages.”
- “Map this site using its sitemap and identify the getting-started pages.”
- “Crawl at most five pages, wait for completion, and compare their main points.”
- “Extract the stated name, price, and availability into this JSON schema. Report missing facts.”
- “Click the details button, read the revealed text, and show a screenshot.”
- “Use `local_web_attributes` to collect the `href` values from these CSS selectors.”
- “Use `local_web_batch_scrape` to read these three public URLs and report any partial failures or truncation.”

Search, JSON, summaries, seven bounded browser actions, screenshots, attributes, and the small bounded parallel batch companion have passed installed-adapter acceptance. Sitemap mapping and search-based discovery without a sitemap both passed. Public search engines can refuse or rate-limit requests, so mapping should not be promised as a complete inventory. The assistant should report blocked targets or unavailable features rather than switch to Cloud.

## Manual change checks

> Create a manual Local Web Crawler monitor named “Documentation changes” for these two public URLs. Run it once, show the saved check and monitor ID, and do not schedule it.

Later:

> Run that local monitor again. Report changed hashes and whether the retained excerpt shows the change.

The tools support create/list/get/update/run/delete and bounded check history. Creation alone performs no fetch, schedule, or notification. Each run checks up to five public URLs sequentially and saves hashes plus short excerpts in private local SQLite state. A changed hash can refer to content beyond the excerpt. The operational two-hour heartbeat checks stack health; it does not run saved content monitors.

## Connection and provider checks

```sh
codex plugin marketplace list --json
codex plugin list --json
python3 local-plugin/verify_mcp.py --list
python3 local-plugin/verify_mcp.py
```

The source package is [local-plugin](../local-plugin/), with marketplace registration in [.agents/plugins/marketplace.json](../.agents/plugins/marketplace.json). The active cache is `~/.codex/plugins/cache/dharmesh-local/local-web-crawler/0.3.2/`. Cached launchers use the stable reviewed checkout/runtime paths; copying the package to another Mac requires reviewing those paths and preparing its runtime.

The adapter uses official MCP 3.36.1 for scrape/crawl/status. Search is translated directly to the fixed local API because that MCP version sends fields unsupported by API 2.11.162. Map also uses the fixed local API to preserve typed provider failures and partial discovery. PDF options enable the explicit PDF parser before official SDK conversion, so page limits are retained. Local attributes, two-request batches, monitors, and status/capability checks are companion tools. No Cloud fallback is used.

Initial provider preparation is separate:

```sh
./local-ops/setup-providers
```

It was run successfully and supports repeat use with the reviewed paths. It can download the pinned search image/model and install the dedicated inference agent. Stack `start` uses existing images and does not pull/build. Provider versions/digests are in [provider-lock.json](../local-ops/provider-lock.json); inference uses native Ollama 0.33.3 and `qwen2.5:3b` on port 11435. The preexisting Ollama service on port 11434 is separate.

If scraping works but search fails, check SearXNG/upstream engine availability. If Markdown works but JSON fails, check the dedicated inference agent/model, schema size, and truncation warnings. The provider outage tests confirmed explicit errors and restoration. Schema validation does not guarantee factual accuracy. Service logs are available through the redacting `local-ops/firecrawl-local logs` wrapper.

See [CAPABILITIES.md](CAPABILITIES.md) for actual tests and limits. Premium proxies, hosted agents/browser sessions, proprietary indexes, and commercial enrichment are unavailable. Ordinary ChatGPT web/mobile sessions use the separate [Dharmesh Firecrawl OAuth connection](REMOTE_ACCESS.md), whose account linking was verified on 15 November 2026. The desktop package still uses loopback; the public gateway exposes only authenticated MCP. Authenticated tool calls through the connected ChatGPT account were verified on 16 November 2026. See the [correctness repair report](REPAIR_2026-11-16.md) for exact financial-cell checks, PDF limits, content readiness, mapping and execution measurements.

For required page content, pass `expectedContent` to scrape or batch. Inspect `localContentCheck`, batch failure/incomplete counts, and partial-map warnings. For numerical JSON, request Markdown as well and check `metadata.extractionGrounding`; schema validity alone is insufficient. See [retrieval checks and execution bounds](../local-plugin/RELIABILITY.md).

Fresh batch controls, exact INR unit conversion, readiness recipes and remaining blocked targets are documented in the [follow-up repair](FOLLOWUP_2026-11-16.md).
