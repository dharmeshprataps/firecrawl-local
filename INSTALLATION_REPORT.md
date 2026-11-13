# Firecrawl Mac installation verification

Installed in `/Users/dharmesh/Projects/firecrawl-local` and running at **http://127.0.0.1:3012**. The existing privacy site retains port 3002 and its existing tunnel mapping. No public Firecrawl tunnel, paid proxy, Cloud subscription or LLM key was configured.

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
