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
| Node auth/bridge/gateway/metrics regressions | 47/47, including bounded queue regressions |
| Required source checks | Passed |
| Installed desktop acceptance | 9/9 |
| Authenticated public OAuth acceptance | 12/12; 18-tool catalogue and new-reader content verified; test credentials revoked |
| Private screenshot | Real JPEG rendered correctly; title/body/navigation visually inspected |
| Actual connected ChatGPT App | Four independent reader calls passed; ingress overlap peak 4 and two active calls; three additional format/PDF/financial checks passed |
| ChatGPT source publication | 1.0.4 saved; all four source files read back; App identity and metadata preserved |

Desktop acceptance launched the four original documentation requests independently through `local_web_read`; all passed in **2.430 seconds** on this run. It also verified five non-image-block output formats, the Bitcoin PDF's two-of-nine-page limit, the exact Q084 rupee-conversion request against returned table cells and four arithmetic proofs, a real screenshot image block, rejected action/profile/header/private-URL inputs with zero API dispatch, and an existing Python Next-link browser action.

These desktop timings do not establish ChatGPT dispatch performance. The earlier experiment with four separate one-URL calls through the existing read-only batch tool completed in 3.877 seconds, with four overlapping gateway arrivals and two active calls. That motivated the dedicated full-format reader, but does not prove annotations alone caused the difference.

## Connected ChatGPT verification and queue correction

The existing OAuth connection was refreshed in ChatGPT, showing plugin **1.0.4**. A fresh ChatGPT conversation used `local_web_read` directly. The first four-call wave exposed a real gateway bug: two calls ran concurrently for about eleven seconds while the other two exhausted the old **five-second queue wait**. These failures are retained in the evidence.

The queue now waits up to **60 seconds**, retaining **two active calls and four pending calls** and the existing **90-second execution deadline**. Queue plus execution is bounded to at most 150 seconds, excluding ingress overhead. Queue-full and queue-timeout failures now produce bounded timing records and metadata instead of disappearing from the timing log. No memory, worker or container limits changed.

After deployment, the four original single-URL requests were issued together through ChatGPT with unchanged requested options. **All four content checks passed**. The Mac recorded **4 overlapping arrivals and two simultaneous service calls**, with a **10.883-second gateway span**. This span excludes ChatGPT reasoning and dispatch/return outside the gateway; it is not an end-to-end user latency claim.

ChatGPT measured **13.756 seconds** around its awaited four-call wave. One successful request spent **5.571 seconds queued**, exceeding the old five-second limit and directly exercising the deployed correction. Caller timing and gateway timing have different boundaries; full response generation also includes model reasoning.

Three further connected-reader calls passed: Markdown/HTML/raw HTML/links/images and expected-content readiness; the Bitcoin PDF limited to two of nine pages with later sections absent; and exact Q084 financial JSON checked against returned Markdown with all four crore-to-rupee conversions correct. Navigation remained in the Python output. The PDF response carried an unsupported `skipTlsVerification` engine warning despite that option being omitted; requested PDF checks passed. ChatGPT did not expose the returned private timing metadata, so concurrency was independently established from the Mac gateway log.

Ordinary reads now have an actually verified parallel path. The host may still choose serial dispatch, and the interactive read/write scraper may remain serial. This does not establish that annotations alone caused the change or that all hosted Firecrawl capabilities are matched. Screenshots, negative-option rejection and old browser actions remain separately verified by installed acceptance.

Evidence: [connected App acceptance](verification/readonly-reader-2026-11-16/connected-app-acceptance.json), [read-only deployment verification](verification/readonly-reader-2026-11-16).
