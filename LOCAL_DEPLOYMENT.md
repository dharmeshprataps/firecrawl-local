# Firecrawl on this Mac

Official source: v2.11.162 at `7666c1f9ae8720a6bba271e0f60b6a217f8a5210`.
Official MCP: 3.36.1, source `6bd077c69a0143f03de93687f5f8bb8477944845`.
The original archive checksum was verified. Local source changes remain an overlay on that pinned checkout.

The API is `http://127.0.0.1:3012` (container 3002). Port 3002 belongs to the existing privacy site and its Cloudflare ingress; neither is changed. Authentication is disabled, with loopback as the boundary. No Firecrawl Cloud account, paid proxy, LLM key, or new public tunnel is configured.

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
python3 local-bench/heartbeat.py --config local-bench/cases/smoke-v1.json
python3 local-bench/heartbeat.py --config local-bench/cases/acceptance-v1.json
python3 local-plugin/verify_mcp.py
```

The acceptance suite checks static Markdown/metadata, delayed JavaScript, 5-page crawl completion/content, sitemap maps, exact-origin private fixture restrictions, redirect canaries and browser subresources. The fixture image publishes no host ports. Its exact-origin exception is `http://fixtures.firecrawl.test:8765`; other private destinations and webhook protections stay blocked. `ALLOW_LOCAL_WEBHOOKS` remains false.

`verify_state.py --crawl-id ID` deliberately stops/restarts and recreates project containers to test PostgreSQL/Redis/RabbitMQ probes and completed crawl retrieval. It preserves all volumes and cleans only its probes. Run it manually, not as a heartbeat. Reports, SQLite state and resource evidence live under `local-bench/var/`; bodies and credentials are excluded from reports.

## MCP and startup

Codex connects directly to `local-plugin/bin/firecrawl-mcp`; do not install a second duplicate MCP instance. Its locally installed official package is pinned with a lockfile and verified registry signatures. The wrapper fixes the local endpoint, forces stdio, clears keys/proxies, disables feedback, and applies HTTP/fetch destination guards. Only scrape/crawl/status/map are enabled in Codex. It never downloads dependencies at launch. Source under `local-plugin` is tested from this checkout; copying it to another machine/cache requires installing/reviewing its runtime paths.

Reviewed user LaunchAgents start the stack at login and run a small smoke heartbeat every 7200 seconds while the Mac is awake. Jobs are registered only after manual acceptance. Heartbeat does not start an intentionally stopped stack. Full reboot/login behavior must be reported separately from a successful launchd invocation.

## Backup, update, rollback and removal

Backups are private PostgreSQL SQL dumps, a source overlay archive including new files, a binary tracked-file patch, and deployment metadata. Redis/RabbitMQ data and `.env.local` are not included; retain those separately for disaster recovery. Restore into an isolated compatible empty database first; never restore over live data without a fresh backup and explicit operator intent. A successful dump is not a verified restore.

Automatic source-switching update/rollback is disabled. Use a separate checkout at a reviewed release commit, back up first, reapply/review the complete local overlay, inspect schema migrations and merged Compose privately, rebuild natively, then rerun acceptance. Rollback must consider database compatibility; source rollback does not reverse migrations.

`uninstall` disables these two LaunchAgents and removes project containers/network while preserving source, volumes, secrets, and backups. No global Docker pruning or automatic volume deletion is used.

Search/index discovery needs a provider; LLM extraction and premium browser/proxy features are unconfigured. Disabled live corpus and prompt matrix are scaffolding. See `INSTALLATION_REPORT.md` for actual working, blocked, optional-provider, and untested results.
