# Private GitHub backup

Repository: https://github.com/dharmeshprataps/firecrawl-local

The repository includes the complete official Firecrawl source tree pinned to v2.11.162 (`7666c1f9ae8720a6bba271e0f60b6a217f8a5210`), the installed local source overlay, operations/backup/update/removal procedures, native Compose configuration, official MCP wrapper and npm lockfile, fixtures, benchmark framework, sanitized verification evidence, and the original checksum-verified handoff archive.

Git history starts with a source snapshot tagged `upstream-v2.11.162`, followed by the Mac implementation. This avoids copying the entire upstream history from the original shallow clone. The tag identifies the same source tree; its snapshot commit ID differs from the official upstream commit recorded above. The running Mac checkout remains based on the original official commit.

Excluded: generated secrets, `.env.local`, full Codex configuration, local databases/volumes/dumps, raw logs/SQLite, caches, dependencies, runtime artifacts and unrelated tunnel configuration. Database backups remain private on the Mac. This source repository is not a complete disaster-recovery backup.

## Restore source to a new checkout

```sh
git clone https://github.com/dharmeshprataps/firecrawl-local.git
cd firecrawl-local
git fetch --tags
```

Review all paths before using this on another Mac. Scripts and LaunchAgent templates contain reviewed absolute paths for the original installation. Check port conflicts and hardware; generate fresh secrets in a0600 `.env.local` from `.env.local.example`; review the merged Compose configuration privately. Use a dedicated native ARM64 runtime and build images locally. GitHub does not hold container images or volume contents.

Install the exact official MCP runtime from the committed lockfile after reviewing npm package provenance:

```sh
mkdir -p .local-state/mcp
cp local-plugin/runtime/package.json local-plugin/runtime/package-lock.json .local-state/mcp/
npm ci --prefix .local-state/mcp --cache .local-state/npm-cache --ignore-scripts --no-audit --no-fund
```

Review `local-plugin/codex-mcp.example.toml` rather than copying a full user configuration. Follow [LOCAL_DEPLOYMENT.md](LOCAL_DEPLOYMENT.md), rerun acceptance, and only then install reviewed LaunchAgents. Never restore a SQL dump over live data without reviewing compatibility and taking a fresh backup.

Upstream deployment/publishing/evaluation workflows are retained as source but disabled in this private repository. A small local-overlay workflow checks syntax and the safe source backup on a clean committed checkout. Mac functional acceptance is recorded separately and is not rerun on GitHub runners.
