# Firecrawl Mac installation verification

Installed in `/Users/dharmesh/Projects/firecrawl-local` and running at **http://127.0.0.1:3012**. The existing privacy site retains port 3002 and its existing tunnel mapping. The original baseline had no public Firecrawl route. Authenticated remote MCP is now available at `https://dharmeshprataps.world/firecrawl/mcp` through narrow routes in the existing tunnel; no paid proxy, Cloud subscription, or LLM key was added. See [remote setup and account linking](docs/REMOTE_ACCESS.md).

## Versions and machine

- Firecrawl **v2.11.162**, commit `7666c1f9ae8720a6bba271e0f60b6a217f8a5210`.
- Official MCP **v3.36.1**, source commit `6bd077c69a0143f03de93687f5f8bb8477944845`. The npm lock/integrity and registry signatures were verified; the provenance links to that source commit.
- Original handoff SHA256: `b2a984f3acbac91ae61b638e0f55defd6b362e04e12dc86214af2226028571f8`.
- Mac mini M4 (`Mac16,10`), Darwin/arm64, macOS 26.3, 16 GiB RAM. Approximately 38 GiB host disk was free after builds.
- Dedicated Colima `firecrawl`: native aarch64 VZ, 4 CPUs, 10 GiB RAM. All six running images are arm64; no amd64/Rosetta build was used. Docker default context remains `default`; operations use `colima-firecrawl` explicitly.

## Working and actually tested

| Check | Result and evidence |
|---|---|
| Core services and readiness | Six services running; `/v0/health/readiness` returned ready. Actual functional checks follow. |
| Static scrape | Useful Markdown, table content, title, description and source metadata verified. Public `https://example.com` also returned useful Markdown, title and HTTP 200. |
| JavaScript | Delayed marker present and pre-render placeholder absent. |
| Crawl | Exactly five expected pages, content markers and completed terminal state. |
| Map | v1/v2 sitemap mapping returned all five expected fixture URLs. Daily wrapper map also passed. |
| Persistence | PostgreSQL sentinel, Redis AOF sentinel, RabbitMQ durable queue/persistent message, and completed five-page crawl survived both stop/start and forced container recreation. Same named volumes retained; test probes cleaned successfully. |
| Private network boundary | Only exact `http://fixtures.firecrawl.test:8765` is exempt for scraping. Denied alias, alternate port, userinfo, redirects, and browser script/fetch targets were rejected with zero canary requests. Direct positive controls proved canaries were reachable and counted requests. Broad local-webhook permission stays false. |
| Official MCP | Stdio initialization, tool discovery, scrape, five-URL map, five-document crawl and crawl status passed through the local API. With only API stopped, explicit local connection error, one local attempt and zero nonlocal attempts; API restored. HTTP/fetch guards passed negative tests. This is a transport guard, not an OS network sandbox. |
| Backups | Private PostgreSQL dump and complete modified/new source overlay created. Compression, excluded runtime/secrets and 0600 archive permissions verified. Restore remains untested. |
| launchd | Reviewed absolute paths, loaded `com.localcrawler.stack` and `com.localcrawler.heartbeat`; both initial invocations exited 0. The launchd smoke run passed 3/3. Heartbeat interval 7200 seconds. |

Full deterministic acceptance passed **11/11**. The final security subset passed **6/6**, followed by manual and launchd smoke runs **3/3**. These assertions check content, metadata, crawl completion and state, beyond container health.

Evidence, copied into [docs/verification](docs/verification/README.md) with credentials and runtime state excluded:

- [Full acceptance](docs/verification/acceptance.json)
- [Final security checks](docs/verification/security.json)
- [Persistence](docs/verification/persistence.json)
- [MCP live result](docs/verification/mcp-live.json) and [API outage](docs/verification/mcp-api-stopped.json)
- [LaunchAgent smoke](docs/verification/launchd-smoke.json)
- [Final runtime and native images](docs/verification/runtime.json)
- [Public scrape](docs/verification/public-scrape.json)

Private database/source backups remain on the Mac in `backups/` and are excluded from GitHub.

## Measured resource use

Seven active samples over approximately 24 seconds during an MCP scrape/map/crawl workload showed:

| Service | Idle memory | Active peak memory | Active peak CPU |
|---|---:|---:|---:|
| API |1.874GiB |1.940GiB |6.73% |
| Playwright |191.5MiB |242.4MiB |15.71% |
| PostgreSQL |42.21MiB |48.41MiB |6.63% |
| RabbitMQ |127.3MiB |127.7MiB |26.46% |
| Redis |6.586MiB |6.773MiB |0.54% |
| Fixtures |15.71MiB |15.89MiB |0.11% |

Total sampled container memory was 2.248 GiB idle and peaked at 2.334 GiB. Maximum simultaneous aggregate Docker CPU was 29.33% (Docker's per-core convention). No restart or OOM kill was observed. Host free-memory percentage was 33–35%; host disk had 38 GiB available. API/Playwright limits are 5 GiB / 3 GiB. These are short functional-workload measurements, not saturation or long-duration results. [Sanitized resource measurements](docs/verification/resources.json).

## Blocked targets

The existing public privacy URL returned HTTP 403 from this session. Its local URL still returned 200, its Node listener remains on 127.0.0.1:3002, and Cloudflare ingress still targets that port. This was an observation of the existing site; no tunnel or privacy-site configuration was changed. No core deterministic acceptance target remains blocked.

## Optional provider features

LLM extraction/agent features, search/index discovery, and premium proxy/browser features are unconfigured. Core scrape/crawl and sitemap maps work without them. Other tools advertised by the official MCP are excluded from the Codex allowlist.

## Untested features and practical limits

- A real reboot/login and an elapsed two-hour timer tick. Loaded LaunchAgents and their first successful executions are verified.
- Discovery of the new MCP by this already-running Codex conversation. The persistent Codex configuration is installed; a new session or app reload may be needed.
- Database backup restore, Redis/RabbitMQ disaster-recovery snapshots, and full-machine recovery. Secrets are deliberately excluded from backups.
- Long-duration resource growth, saturation/concurrency stress, broad live-site compatibility, anti-bot targets, and optional providers.
- The disabled live corpus and prompt/request matrix remain scaffolding.

Local changes remain an overlay on the pinned official checkout. Read [LOCAL_DEPLOYMENT.md](LOCAL_DEPLOYMENT.md) for daily operations, security choices, update/rollback and safe removal. Machine-readable inventory: [docs/verification/install-manifest.json](docs/verification/install-manifest.json).

## Enhancement verification — 14 November 2026, local time

This section supersedes the earlier baseline statements that search, LLM extraction, and advanced local browser actions were unconfigured. The pinned Firecrawl/MCP versions remain unchanged. The enhanced stack adds internal native ARM64 SearXNG and a separate native Ollama 0.33.3 service with pinned `qwen2.5:3b`, without a Cloud account, proxy subscription, LLM key, or public tunnel.

| Verification | Actual result |
|---|---|
| Core regression after rollout | **11/11 passed**, including static/JavaScript content, terminal crawl, sitemap map, and private-network boundaries. |
| Enhanced core | **6/6 passed**: additional formats/CSS attributes, rendered click/JPEG, unsupported-action rejection, private navigation/zero canary, native Rust PDF text, and completed two-document API batch. |
| Live corpus and local AI | Python asyncio, MDN Array, React useState, and Wikipedia Web scraping all returned useful expected Markdown; exact typed JSON facts and source-based summary passed. |
| Search | Useful public Python/Firecrawl documentation queries passed. Deterministic provider checks **11/11** and stopped-provider checks **3/3** passed, with production restored. |
| Inference outage | Dedicated port-11435 agent stopped; Markdown still worked, JSON failed, agent restored, and the preexisting port-11434 service remained available. |
| Installed plugin | **Local Web Crawler 0.2.1** installed/enabled from `dharmesh-local`; cached launcher **9/9** checks passed, covering catalog plus eight functional/policy checks. The duplicate direct MCP entry is disabled. |
| Focused tests | **48/48** focused unit tests and **16/16** plugin/monitor/companion tests passed. |

The cached-plugin checks exercised JSON/summary, all seven bounded browser actions, an actual MCP image block, public search, the CSS-attributes and sequential-batch companions, manual monitor new/unchanged/history/delete behavior, readiness, and four rejected unsupported calls. Fresh desktop-conversation tool discovery has not yet been observed.

The first combined enhancement report was **13/15**, with PDF and no-sitemap map failures. `PDF_RUST_EXTRACT_ENABLE=true` subsequently enabled native Rust PDF extraction and the final enhanced core passed. Search-based mapping still returned HTTP 503 when upstream engine queries were refused/rate-limited; sitemap mapping remains useful and verified. Do not report a complete combined-suite pass or reliable exhaustive URL discovery.

Evidence remains private under `local-bench/var/`: final regression `runs/20261113T210141619586Z/`; enhanced core `enhancement/20261113T210104Z/report.json`; live/AI/search and initial combined result `enhancement/20261113T205510Z/report.json`; provider fixture/outage reports dated `20261113T205727Z`, `20261113T205820Z`, and `20261113T205645Z`; installed adapter `enhancement/mcp-enhanced.json`. Publish sanitized copies only.

Official MCP 3.36.1 adds search `domainTools`/`toolDetail` fields incompatible with API 2.11.162. The adapter therefore translates search directly to the fixed local `/v2/search` route; scrape/map/crawl/status still use the official MCP. Companions implement attributes, bounded sequential public reads, and manual hashes/excerpt monitors. No hosted agent or automatic content-watch scheduler was added.

Local inference permits one generation, an 8192-token context, approximate 6000-token input including schema/instructions/headroom, 1024-token output, and a 60-second deadline; errors never fall back to Cloud. Loaded native model allocation measured 2.31 GB, outside Docker totals. The final combined enhanced resource summary is separate from the earlier baseline table; long-duration/saturation behavior remains untested.

The installed package requires a local desktop executor. ChatGPT browser/mobile access, premium anti-bot/proxy infrastructure, hosted browser sessions/agents, proprietary indexes, commercial people/company data, complex/scanned PDF handling, backup restore, and real reboot/login behavior are not established. See [docs/CAPABILITIES.md](docs/CAPABILITIES.md) and [desktop usage](docs/plugin-usage.md).

Final follow-up: sitemap-free Python documentation mapping returned five useful scoped URLs after query normalization. Enhanced persistence passed through stop/start and full container recreation. The short resource sample measured a 2.866 GiB container peak and a separate 2.152 GiB native model peak; see [current capabilities](docs/CAPABILITIES.md) for scope and limits.

Latest full combined enhancement run: **14/15**; sitemap-free map returned HTTP 503 amid consecutive public searches, despite a separate successful uncached five-URL map request. This remains an upstream-availability limitation. Current focused source tests are **48/48**.

## Authenticated remote access — 14 November 2026

The single-owner OAuth gateway on loopback 3013 now exposes the reviewed seventeen tools at `https://dharmeshprataps.world/firecrawl/mcp`. Public raw REST is blocked; the API stays on loopback 3012 and the privacy route on port 3002 is preserved. Local and public HTTPS OAuth/MCP verification each passed **12/12**, including owner consent, PKCE/resource binding, actual Python Markdown, private-URL rejection, refresh rotation/replay, and test-token revocation. [Sanitized remote evidence](docs/verification/remote/public-https.json). The private ChatGPT plugin was created at that milestone; the actual account connection was subsequently verified on 15 November as recorded below.

Production now disables the private fixture exception in both API and Playwright. The unchanged two-hour timer runs readiness, public Python content, and a private probe whose internal canary must remain zero; production heartbeat passed **3/3**. Historical fixture acceptance above describes isolated test mode. Manual deterministic suites must use `local-ops/remote/run-fixture-tests`, which stops the public gateway, reviews the narrow override, and restores production in `finally`. Review mode and eight mocked safety/restoration tests passed; a real maintenance cycle has not been run. [Remote operations and connection instructions](docs/REMOTE_ACCESS.md).

## ChatGPT account connected — 15 November 2026

The canonical private **Dharmesh Firecrawl** App-backed plugin is version **1.0.1** and includes the research skill. Its actual ChatGPT settings page now shows a Primary connected account and a Settings link; the Continue connecting prompt is absent. Coarse server counts confirm that ChatGPT exchanged the authorization code. No password, authorization URL, code, or token was retained in this report. [Sanitized connection evidence](docs/verification/remote/chatgpt-signin.json).

Two browser policy fixes were required: `Referrer-Policy: same-origin` retains the Origin header on native form POSTs, and the CSP form-action list allows the exact stable ChatGPT callback after consent. Strict Origin/Fetch Metadata, secure cookie, CSRF, owner password, PKCE and exact callback/resource/scope checks remain enforced. The 35 Node auth/gateway/bridge tests pass with both fixes; 16 local-plugin and eight maintenance-runner checks also passed. A tool call through the newly connected ChatGPT account remains untested. The earlier raw-MCP package is preserved as source history; it is separate from the account connection.

## Correctness repair — 16 November 2026

The [current repair report](docs/REPAIR_2026-11-16.md) supersedes earlier extraction confidence, sequential-batch, map-outage and untested-account-call statements. It records financial row/column grounding, actual PDF limits through MCP, source-faithful code, content readiness, mapping fallback, authenticated tool calls, measured connector serialization and the bounded-batch mitigation. Final core regression passed 11/11 and production restoration 3/3. The existing private ChatGPT plugin is 1.0.2; the Mac plugin is 0.3.1. Remaining anti-bot targets, generic-model accuracy and hosted-only features are explicit.

## Unit-conversion follow-up — 16 November 2026

The [follow-up report](docs/FOLLOWUP_2026-11-16.md) records the reproduced crore/rupee bug and exact arithmetic repair, explicit batch cache controls, returned-text expectation checks, improved underfilled mapping and current difficult-target findings. Native build and 161 API tests passed; live correctness 12/12 and production restoration 3/3 passed. Same-identity ChatGPT plugin 1.0.3 and desktop 0.3.2 are installed. The matched authenticated fresh-request comparison averaged 23.954s for four sequential calls versus 3.465s for one batch, with no truncation. No separate-call concurrency fix is claimed.
