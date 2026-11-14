# Firecrawl on this Mac

Official source: v2.11.162 at `7666c1f9ae8720a6bba271e0f60b6a217f8a5210`.
Official MCP: 3.36.1, source `6bd077c69a0143f03de93687f5f8bb8477944845`.
The original archive checksum was verified. Local source changes remain an overlay on that pinned checkout.

The API remains `http://127.0.0.1:3012` (container 3002), with authentication disabled behind loopback. The OAuth-protected gateway on loopback 3013 now provides remote MCP at `https://dharmeshprataps.world/firecrawl/mcp` through narrow paths in the existing Cloudflare tunnel; public raw REST is blocked. The privacy site retains port 3002 and its own ingress. No Firecrawl Cloud account, paid proxy, or LLM key is configured. See [remote access and ChatGPT account linking](docs/REMOTE_ACCESS.md).

## Runtime

Dedicated native ARM64 Colima profile `firecrawl`, Docker context `colima-firecrawl`: 4 CPUs, 10 GiB RAM, VZ/virtiofs, no Rosetta/emulation, 10 GiB root and 30 GiB data disks. The default Docker context is preserved. Pause builds/crawls below 15 GiB host free space.

Core services: API, Playwright, PostgreSQL, Redis, RabbitMQ, and private deterministic fixtures. FoundationDB is optional and disabled. PostgreSQL queue backend, 2 workers, 2 crawl requests, API 5 GiB / Playwright 3 GiB limits, rotated 10 MB × 3 container logs. PostgreSQL cron database and WAL settings are overridden before initialization. Redis uses AOF. RabbitMQ has stable identity and generated credentials. Store volumes persist.

## Daily commands

```sh
cd ~/Projects/firecrawl-local
./local-ops/preflight-macos
./local-ops/firecrawl-local review
./local-ops/firecrawl-local status
./local-ops/firecrawl-local start
./local-ops/firecrawl-local stop
./local-ops/firecrawl-local restart
./local-ops/firecrawl-local scrape https://example.com
./local-ops/firecrawl-local map https://example.com
./local-ops/firecrawl-local crawl https://example.com
./local-ops/firecrawl-local backup
```

Start uses existing local images and never rebuilds or pulls. `build` is a separate sequential native build command. All operations pin the context/project and clear inherited Compose interpolation environment. `.env.local` is private 0600; never print it or an interpolated Compose configuration. `review` prints only an allowlisted summary. Logs are redacted by the wrapper.

## Verification

```sh
python3 local-bench/production-heartbeat.py
python3 local-ops/remote/run-fixture-tests --review
python3 local-ops/remote/run-fixture-tests --suite acceptance
python3 local-plugin/verify_mcp.py
```

The acceptance suite checks static Markdown/metadata, delayed JavaScript, 5-page crawl completion/content, sitemap maps, exact-origin private fixture restrictions, redirect canaries and browser subresources. The fixture image publishes no host ports. Production has no private fixture exception. Manual deterministic acceptance temporarily enables only `http://fixtures.firecrawl.test:8765` through `compose.fixture-tests.yaml`; the guarded runner stops the public gateway first and restores production in `finally`. Other private destinations and webhook protections stay blocked. `ALLOW_LOCAL_WEBHOOKS` remains false.

`verify_state.py --crawl-id ID` deliberately stops/restarts and recreates project containers to test PostgreSQL/Redis/RabbitMQ probes and completed crawl retrieval. It preserves all volumes and cleans only its probes. Run it manually, not as a heartbeat. Reports, SQLite state and resource evidence live under `local-bench/var/`; bodies and credentials are excluded from reports.

## MCP and startup

Codex connects directly to `local-plugin/bin/firecrawl-mcp`; do not install a second duplicate MCP instance. Its locally installed official package is pinned with a lockfile and verified registry signatures. The wrapper fixes the local endpoint, forces stdio, clears keys/proxies, disables feedback, and applies HTTP/fetch destination guards. Only scrape/crawl/status/map are enabled in Codex. It never downloads dependencies at launch. Source under `local-plugin` is tested from this checkout; copying it to another machine/cache requires installing/reviewing its runtime paths.

Reviewed user LaunchAgents start the stack at login and run a production heartbeat every 7200 seconds while the Mac is awake. It checks readiness, a public Python page, and private-target rejection with a zero-request internal canary; it uses no search or LLM. Jobs are registered only after manual acceptance. Heartbeat does not start an intentionally stopped stack. Full reboot/login behavior must be reported separately from a successful launchd invocation.

## Backup, update, rollback and removal

Backups are private PostgreSQL SQL dumps, a source overlay archive including new files, a binary tracked-file patch, and deployment metadata. Redis/RabbitMQ data and `.env.local` are not included; retain those separately for disaster recovery. Restore into an isolated compatible empty database first; never restore over live data without a fresh backup and explicit operator intent. A successful dump is not a verified restore.

Automatic source-switching update/rollback is disabled. Use a separate checkout at a reviewed release commit, back up first, reapply/review the complete local overlay, inspect schema migrations and merged Compose privately, rebuild natively, then rerun acceptance. Rollback must consider database compatibility; source rollback does not reverse migrations.

`uninstall` disables these two LaunchAgents and removes project containers/network while preserving source, volumes, secrets, and backups. No global Docker pruning or automatic volume deletion is used.

Search/index discovery needs a provider; LLM extraction and premium browser/proxy features are unconfigured. Disabled live corpus and prompt matrix are scaffolding. See `INSTALLATION_REPORT.md` for actual working, blocked, optional-provider, and untested results.

## Enhanced local providers and desktop plugin

This section supersedes the baseline provider/tool availability and six-service description above. The stack now includes **seven native ARM64 services**, adding internal SearXNG without a published host port. The separate native `com.localcrawler.inference` LaunchAgent serves Ollama 0.33.3 / pinned `qwen2.5:3b` at `127.0.0.1:11435`; API containers use exactly `http://host.lima.internal:11435/api`. `OLLAMA_NO_CLOUD=1` is set. The existing Ollama service at 11434 and privacy site at 3002 remain separate.

```sh
cd ~/Projects/firecrawl-local
./local-ops/setup-providers
./local-ops/firecrawl-local review
./local-ops/firecrawl-local start
./local-ops/firecrawl-local status
python3 local-ops/remote/run-fixture-tests --suite core
python3 local-ops/remote/run-fixture-tests --suite extract
python3 local-bench/enhancement.py --suite search
python3 local-bench/enhancement.py --suite live
```

`setup-providers` was run successfully and checked for repeat use. It validates reviewed absolute paths, ensures private SearXNG settings and the pinned native image/model, and loads the dedicated inference agent. Image/model/version locks are in `local-ops/provider-lock.json`; the reviewed agent template is `local-ops/schedulers/com.localcrawler.inference.plist`. Generated search secrets stay in private `.local-state/searxng/settings.yml`. Stack `start` still uses existing local images without a pull/build. Login startup also kickstarts the dedicated inference agent; uninstall disables that agent in addition to the stack and heartbeat agents, preserving project data and the separate preexisting Ollama service.

**Local Web Crawler 0.2.1** (`local-web-crawler@dharmesh-local`) is installed/enabled from the local personal marketplace and its cached launcher passed catalog plus eight functional checks. The old direct `firecrawl-local` MCP entry is disabled. Runtime paths are reviewed in `local-plugin/runtime/installation.json`; the official npm runtime remains in `.local-state/mcp/`. No dependency download occurs at MCP launch. A fresh desktop task may need to reload its tool catalog; actual fresh-conversation discovery remains untested. See [docs/plugin-usage.md](docs/plugin-usage.md).

The adapter exposes verified local search, JSON/summary, bounded browser actions/JPEG images, extra formats, CSS attributes, small sequential batch reads, and manual change checks. Official MCP handles scrape/map/crawl/status; search alone is translated to the fixed local API because MCP 3.36.1 emits fields API 2.11.162 rejects. Companion monitors store bounded hashes/excerpts privately and create no schedule or notification. The two-hour operational heartbeat remains a stack health check.

Post-rollout core acceptance passed **11/11**, enhanced core **6/6**, live pages **4/4**, search-provider fixtures **11/11**, stopped-search checks **3/3**, local inference outage/restoration, and installed cached MCP **9/9**. Focused unit tests passed **48/48**, plugin tests **16/16**. Exact JSON facts, summaries, native Rust text PDF extraction (`PDF_RUST_EXTRACT_ENABLE=true`), and all seven supported browser actions were exercised. These are functional checks, not just container health.

Search without a sitemap remains subject to public engine rate limits/refusals: the current no-sitemap map check returned HTTP 503. Sitemap maps work. Schema validation does not establish factual accuracy; truncation and model limits still apply. The native model adds approximately 2.31 GB allocation outside Docker. Combined enhanced resource and long-running reliability claims require their own evidence.

`local-bench/inference-outage.py` is a manual controlled interruption test with exact-agent review and restoration; never run it as a heartbeat or alongside inference work. Keep secrets and private reports out of GitHub. The API remains on loopback 3012. The authenticated remote MCP endpoint is now available separately; ChatGPT account linking is required and remains a user step. Hosted agents/browser sessions, premium proxies, proprietary indexes, and commercial enrichment are unavailable. Current results and report paths are in [docs/CAPABILITIES.md](docs/CAPABILITIES.md).

Final follow-up: sitemap-free Python documentation mapping returned five useful scoped URLs after query normalization. Enhanced persistence passed through stop/start and full container recreation. The short resource sample measured a 2.866 GiB container peak and a separate 2.152 GiB native model peak; see [current capabilities](docs/CAPABILITIES.md) for scope and limits.

## Remote access and production fixture isolation

See [REMOTE_ACCESS.md](docs/REMOTE_ACCESS.md) for the private ChatGPT plugin link, OAuth connection, gateway operations, sanitized verification evidence, and guarded manual acceptance. Both API and Playwright production `LOCAL_FIXTURE_ORIGIN` values are empty. Run the new production heartbeat during ordinary operation; earlier direct fixture commands apply only to isolated manual test mode while the public gateway is stopped. The maintenance runner review and eight mocked restoration/lock cases passed; a real maintenance cycle remains untested. The two-hour timer is unchanged.
