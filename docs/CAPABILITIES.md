# Local Firecrawl capabilities

Latest reader rollout: [read-only deployment](READ_ONLY_READER_2026-11-16.md). Local Web Crawler0.3.3 and Dharmesh Firecrawl1.0.4 default to `local_web_read`; interactive actions retain `firecrawl_scrape`. The earlier serialization finding is specific to the action-capable scrape path; separate calls to the existing read-only tool have demonstrated overlap. The existing ChatGPT catalogue has been refreshed and the new reader verified: four independent reads passed in a measured 13.756-second caller wave, with four overlapping gateway arrivals and two active calls. The five-second queue expiry was corrected to a bounded 60-second wait, retaining two active/four pending calls and the existing 90-second execution deadline.

Later concurrency isolation: [direct HTTPS versus connected-app diagnostic](CONCURRENCY_BOUNDARY_2026-11-16.md) verifies concurrent public arrivals and isolates the remaining serialization to the connected-app dispatch path.
Current report-driven correctness and execution results are in the [exact request replay](EXACT_REPLAY_2026-11-16.md), following the [initial repair](REPAIR_2026-11-16.md) and [unit/batch follow-up](FOLLOWUP_2026-11-16.md). The exact replay supersedes earlier broad financial-prompt and upstream-only latency claims. Historical counts below describe their original runs.

The Mac setup now supports useful local research across scraping, crawling, web search, structured extraction, summaries, browser actions, screenshots, PDF text, attributes, small batch reads, and manual change checks. It remains a partial replacement for the hosted integration: public search coverage, difficult targets, hosted agents, commercial datasets, and premium scraping infrastructure have different limits.

Firecrawl remains pinned to **v2.11.162** (`7666c1f9ae8720a6bba271e0f60b6a217f8a5210`), with official MCP **3.36.1**. **Local Web Crawler 0.3.3** is installed from the personal `dharmesh-local` marketplace; **Dharmesh Firecrawl 1.0.4** is connected in ChatGPT through the existing OAuth gateway. Installed-launcher and connected-tool calls have been exercised. The duplicate direct MCP entry is disabled.

## What was actually verified

| Workflow | Evidence and practical scope |
|---|---|
| Core scrape, JavaScript, crawl, sitemap map, and private-network restrictions | Original deterministic acceptance passed again, **11/11**, after the enhancement rollout. |
| Extra formats and browser output | Enhancement core passed **6/6**: Markdown/HTML/raw HTML/links/images/CSS attributes; rendered click and real JPEG; unsupported JavaScript action rejection; denied private navigation with zero canary requests; PDF text; completed two-document API batch. |
| Public pages | All four tested pages returned expected useful Markdown and HTTP 200: Python asyncio, MDN Array, React useState, and Wikipedia Web scraping. This small corpus is not a general compatibility claim. |
| Structured extraction and summary | Scrape JSON returned exact `Orchid Local / 42 / false` facts with schema validation; the summary included the source facts. Installed MCP JSON and summary checks also passed. |
| Web search | Public queries returned useful official Python and Firecrawl documentation. Installed MCP search passed. Public engines can challenge or rate-limit queries. |
| Search errors and boundaries | Deterministic provider checks passed **11/11**, including empty/partial results, invalid URLs, unavailable/malformed/timed-out engines, and explicit unsupported-source errors. Stopped-provider checks passed **3/3** with explicit HTTP 503 and restoration. |
| Mapping without a sitemap | **Verified on Python documentation:** five useful URLs with sitemap/index disabled. Duplicate site operators were corrected. Public engines can still rate-limit or refuse queries, and inventories can be incomplete. |
| Inference outage | With only the dedicated port-11435 inference agent stopped, Markdown still worked and JSON failed. The agent was restored; the preexisting port-11434 Ollama service stayed available. |
| Installed MCP adapter | **9/9** checks passed: cached catalog plus readiness, JSON/summary, all seven supported actions and an MCP image block, web search, attributes, sequential batch reads, manual monitor lifecycle, and local policy guards. |
| Source tests | Focused unit tests passed **48/48**; plugin/monitor/companion tests passed **16/16**. These support the functional evidence rather than replacing it. |

The first combined enhancement run passed 13 of 15 checks; its failures were PDF extraction and search-based mapping. PDF was subsequently fixed with `PDF_RUST_EXTRACT_ENABLE=true` to enable the native Rust parser and passed the final core rerun. A subsequent query-normalization fix returned five useful Python documentation URLs without sitemap/index support. The latest full combined run passed **14/15**; sitemap-free mapping returned HTTP 503 again during consecutive live search queries. A separate uncached map request passed with five URLs. Both results are retained: discovery works, while upstream availability remains intermittent.

Private evidence on the Mac:

- `local-bench/var/runs/20261113T210141619586Z/`: final core regression.
- `local-bench/var/enhancement/20261113T210104Z/report.json`: final enhancement core.
- `local-bench/var/enhancement/20261113T210750Z/report.json`: latest full combined result (14/15); earlier development results are retained separately.
- `local-bench/var/enhancement/search-fixture-20261113T205727Z.json`, `search-outage-20261113T205820Z.json`, and `inference-outage-20261113T205645Z.json`: provider failure/restoration evidence.
- `local-bench/var/enhancement/mcp-enhanced.json`: installed cached plugin acceptance.

These runtime directories are excluded from GitHub. Bounded evidence summaries are published under [docs/verification/enhancement](verification/enhancement/README.md), without secrets, monitor databases, full page bodies or database backups.

## Architecture and compatibility

The API binds only to **`127.0.0.1:3012`**; loopback is the access boundary with authentication disabled. Port 3002 remains assigned to the existing privacy application. Native ARM64 containers in the dedicated `colima-firecrawl` context run the API, Playwright, PostgreSQL, Redis, RabbitMQ, fixtures, and internal SearXNG. SearXNG has no published host port. Persistent database/queue volumes, two workers, two concurrent crawl requests, API 5 GiB / Playwright 3 GiB limits, and rotated logs remain configured.

The [MCP adapter](../local-plugin/bin/local-mcp.py) runs the pinned official server behind HTTP/fetch destination guards and a source-controlled [capability policy](../local-plugin/capabilities.json). Scrape, crawl, and crawl status use the official MCP implementation. **Search is translated directly to the fixed local `/v2/search` API**, because official MCP 3.36.1 emits `domainTools`/`toolDetail` fields that API 2.11.162 rejects. This translation is deliberate version compatibility handling, not a Cloud fallback. Map uses the fixed local `/v2/map` API to preserve typed provider failures and partial results. Local attributes, bounded parallel batch reads, readiness, capabilities, and monitors are companion tools.

The [SearXNG client](../apps/api/src/search/searxngClient.ts) bounds requests and responses, deduplicates public HTTP(S) links, and reports configured-provider failures explicitly. Scraping independently checks DNS, redirects, and private destinations. Site-scoped search supplements sitemaps, without creating an exhaustive index or bypassing upstream restrictions. Image/news search and hosted vertical indexes are unavailable.

Production disables private fixture access in both API and browser. Guarded manual maintenance can enable only the exact test origin `http://fixtures.firecrawl.test:8765`, with the public gateway stopped until isolation is restored and verified. Denied host aliases, other ports, redirects, and browser subresources remain protected. Broad local webhooks stay disabled.

## Local inference, actions, and data limits

[Native Ollama](../local-ops/provider-lock.json) is pinned to **0.33.3** with **`qwen2.5:3b`** and a verified model digest. Its dedicated reviewed LaunchAgent listens at `127.0.0.1:11435`; the API container uses exactly `http://host.lima.internal:11435/api`. `OLLAMA_NO_CLOUD=1` is set. No LLM key or Cloud model is configured, and the existing service on port 11434 is separate.

[The local inference path](../apps/api/src/lib/local-inference.ts) makes one request with a 60-second deadline, a bounded response, an approximate 6000-token input budget including instructions/schema/headroom, an 8192-token context, and a 1024-token output ceiling. It warns on input truncation and validates JSON Schema or Zod output. All generic provider/model selectors are forced local while this configuration is enabled. Errors do not enter Cloud retry/repair or SmartScrape paths. Schema validation proves structure and types, not factual truth or completeness. Embeddings require a separately configured local embedding model.

Across 120 samples over about 10.6 minutes, Firecrawl containers peaked at **2.866 GiB** in total. The native model peaked separately at **2.152 GiB** (about 2.31 GB), outside Docker totals; those peaks occurred at different times. macOS reported 46% memory free after the workload. Build/test containers and operating-system memory are excluded from container totals. Stop/start and full container recreation preserved PostgreSQL, Redis, RabbitMQ state and completed crawl results. Long-duration and saturation behavior remain untested.

[Playwright actions](../apps/playwright-service-ts/helpers/local_actions.ts) support `wait`, `click`, `write`, `press`, `scroll`, `scrape`, and `screenshot`, with at most 12 actions and bounded waits, selector/text sizes, screenshot dimensions, and JPEG output. All seven actions were exercised through the installed adapter. Arbitrary JavaScript and PDF generation actions are unavailable. Screenshot data is returned as MCP image content. Text PDF extraction passed through the native Rust parser; OCR, scanned PDFs, and complex layouts remain untested.

[Companion tools](../local-plugin/lib/local_tools.py) expose strict CSS attribute selectors and at most five public-page reads with two concurrent requests. Batch Markdown is capped at 100,000 characters per document with explicit truncation and partial errors; this companion is not an asynchronous batch job. The API's actual asynchronous batch route was tested separately.

Manual monitors compare normalized Markdown hashes and retain short excerpts in private `.local-state/plugin/monitors.sqlite3`. They allow up to five URLs per monitor and bounded history. Creating one performs no fetch or scheduling. A hash can change beyond its stored excerpt; this is not a full historical archive or semantic diff. The operational heartbeat checks stack health and does not run content monitors or send notifications.

## Operations and verification

Run from `~/Projects/firecrawl-local`:

```sh
./local-ops/setup-providers
./local-ops/firecrawl-local review
./local-ops/firecrawl-local start
./local-ops/firecrawl-local status
python3 local-bench/heartbeat.py --config local-bench/cases/acceptance-v1.json
python3 local-bench/enhancement.py --suite core
python3 local-bench/enhancement.py --suite extract
python3 local-bench/enhancement.py --suite search
python3 local-bench/enhancement.py --suite live
python3 local-plugin/verify_mcp.py
python3 -m unittest discover -s local-plugin/tests
```

Provider setup was run successfully and checked for repeat use. It reviews absolute paths, generates private SearXNG configuration, ensures the pinned native image/model, and manages the dedicated inference agent. Versions/digests live in [provider-lock.json](../local-ops/provider-lock.json), the inference template in [local-ops/schedulers](../local-ops/schedulers/com.localcrawler.inference.plist), and MCP runtime paths in [installation.json](../local-plugin/runtime/installation.json). Stack `start` uses existing images without a build or pull.

New private fixtures include `/structured.html`, `/interactive.html`, `/sample.pdf`, and a deterministic `/search` provider stub. Unit and gated E2E tests cover local routing, schemas, browser behavior, and provider failures. `local-bench/inference-outage.py` deliberately stops/restores only the reviewed inference agent; run it manually, never as a heartbeat or alongside inference work.

See [plugin-usage.md](plugin-usage.md) for desktop use and [LOCAL_DEPLOYMENT.md](../LOCAL_DEPLOYMENT.md) for backup/update/removal. No claim is made for backup restore, a real reboot/login, a full elapsed timer interval, broad anti-bot compatibility, or discovery by an already open desktop conversation.

## Hosted gaps

The desktop package runs in a **local desktop task with a local executor**. ChatGPT web/mobile use requires the separate OAuth-protected [Dharmesh Firecrawl connection](REMOTE_ACCESS.md); its actual browser account linking was verified on 15 November 2026, while a tool call through that account remains untested. The raw API stays on loopback; the authorized remote MCP route forwards to the same Mac. The assistant can orchestrate the available local tools, while hosted `/agent`, remote browser sessions, premium proxy/anti-bot infrastructure, proprietary indexes, commercial people/company enrichment, and Cloud service capacity remain unavailable. Report blocked targets and missing capabilities explicitly; do not silently switch services or bypass access controls.

The deterministic quarterly extraction path operates before model truncation and returns row/column evidence for supported latest/previous sales and net-profit fields. Ambiguous or unsupported financial periods, reporting basis and units fail closed. Generic model JSON remains semantically unverified even when numbers occur in retained source. PDF limits are enforced before extraction; processed and total page counts are separate. See the current repair report for measured acceptance and remaining target/provider boundaries.
