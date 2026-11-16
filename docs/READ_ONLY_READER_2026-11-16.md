# Read-only reader deployment — 16 November 2026

`local_web_read` is deployed as the default page reader. It uses the pinned official scrape implementation and the same Mac API, while exposing a strictly read-only input contract. The existing `firecrawl_scrape` tool remains available for browser interactions. Desktop Local Web Crawler is **0.3.3**; the private App-backed Dharmesh Firecrawl plugin is **1.0.4**, release `pluginrel_6afb47fbab9c819193062aeb6f15a5ba`.

## What changed

- Added the full-format reader: Markdown, HTML, raw HTML, links, images, JSON extraction, summaries, PDF page limits and screenshots. Automatic headless rendering remains available.
- Enforced an explicit read-option allowlist in both adapter and gateway. Actions, saved profiles, sessions, headers, provider workflows and unknown options are rejected before upstream dispatch. JSON schema property names remain data.
- Advertised truthful `readOnlyHint: true`, `destructiveHint: false`, `openWorldHint: true` annotations. The interactive tool retains its existing read/write classification and action support.
- Preserved PDF normalization, explicit cache controls, content-readiness checks, financial grounding, screenshot image blocks and independent request IDs. Requests still use the local pinned official MCP implementation with Cloud mode disabled.
- Expanded the exact gateway catalogue from 17 to 18 tools, retaining OAuth, private-address guards, two active calls/four queued calls, log bounds and all existing tools.
- Updated desktop and ChatGPT skill defaults: one page or differing per-page options use the reader; common Markdown collections use the batch helper; actions and selector waits use the interactive scraper.

No native container rebuild, resource-limit change, new public route, paid provider, credential exposure or App-binding change was needed. Source/API versions and persistent volumes are retained.

## Verification

| Check | Result |
| --- | --- |
| Adapter regressions | 51/51, including the previous 40 and 11 reader boundary/protocol cases |
| Node auth/bridge/gateway/metrics regressions | 44/44 |
| Required source checks | Passed |
| Installed desktop acceptance | 9/9 |
| Authenticated public OAuth acceptance | 12/12; 18-tool catalogue and new-reader content verified; test credentials revoked |
| Private screenshot | Real JPEG rendered correctly; title/body/navigation visually inspected |
| ChatGPT source publication | 1.0.4 saved; all four source files read back; App identity and metadata preserved |

Desktop acceptance launched the four original documentation requests independently through `local_web_read`; all passed in **2.430 seconds** on this run. It also verified five non-image-block output formats, the Bitcoin PDF's two-of-nine-page limit, the exact Q084 rupee-conversion request against returned table cells and four arithmetic proofs, a real screenshot image block, rejected action/profile/header/private-URL inputs with zero API dispatch, and an existing Python Next-link browser action.

These desktop timings do not establish ChatGPT dispatch performance. The earlier experiment with four separate one-URL calls through the existing read-only batch tool completed in 3.877 seconds, with four overlapping gateway arrivals and two active calls. That motivated the dedicated full-format reader, but does not prove annotations alone caused the difference.

## Remaining host activation

The backend and package deployments are complete. **Refreshing ChatGPT's tool catalogue and testing independent calls to the new reader inside the connected App are pending.** Browser control is blocked while the Mac is locked; an unlock request is pending. The existing connected tool catalogue still lacks the new reader in this conversation. Do not claim full ChatGPT concurrency verification from desktop or raw public-HTTPS tests.

After the Mac is unlocked, refresh the existing Dharmesh Firecrawl connection without changing its identity, permissions or account. Confirm the new reader appears, then test four independent calls and correlate them with overlapping ingress and two active gateway calls. Record full-format checks through the connected reader. Existing interactive calls may still be dispatched sequentially.

Evidence: [read-only deployment verification](verification/readonly-reader-2026-11-16).
