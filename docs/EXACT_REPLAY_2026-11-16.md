# Exact report replay and repairs — 16 November 2026

Later concurrency isolation: [direct HTTPS versus connected-app diagnostic](CONCURRENCY_BOUNDARY_2026-11-16.md) verifies concurrent public arrivals and isolates the remaining serialization to the connected-app dispatch path.
This follow-up uses the user's supplied 72-page report and complete request ledger. It supersedes broad financial-prompt acceptance claims and the upstream-only latency attribution in earlier reports. Historical results remain preserved as historical evidence.

## Inputs and method

The supplied JSON contains 99 distinct complete request payloads, 217 primary attempts and 15 auxiliary records. All 99 canonical argument hashes were recomputed successfully. Ten auxiliary inputs remain unavailable; no replacement inputs were invented. The supplied PDF contains 72 pages. Both original files are retained in the private repository, together with their SHA-256 and credential-pattern checks.

JSON SHA-256: `536f96390f80d99bcc3a6c67a90a5977f8b3b11d04033589dde8cfbd95e170c9`.

PDF SHA-256: `53fe04ead74297443c2fa1d6107af5e2c73b72f8b4a80bbcf0ffa9a5382c8edf`.

Public replays use the connected Dharmesh Firecrawl tools, the original argument objects and their original hashes. No hosted Firecrawl calls, quota probes or paid services were used. Historical session/job identifiers were not replayed. Offline and guarded fixture tests are labeled separately: they preserve the report's prompt/schema, but substitute a captured table or private fixture URL.

## Financial correctness

Before this change, the exact original nullable auditor-fee schema failed even though a simpler six-field schema worked. The renamed `rows/label/turnover` request also failed. Both original rupee-conversion prompts were rejected safely rather than answered. The unavailable energy-cost request failed for a misleading calculation error caused by reading “do not estimate” as an instruction to estimate.

The deterministic extractor now:

- Binds fields using explicit quarter/metric semantics in keys and schema descriptions; an unrelated company label cannot become a quarter label.
- Returns a missing nullable auditor fee only with row-absence evidence scoped to the complete, aligned selected quarterly table. A present fee comes from its actual cell. Annual rows and expenses cannot substitute for it.
- Supports the original explicit multiplication and example-based crore-to-rupee prompts, validating the factor, source unit and each transformed amount. Incorrect examples, extra arithmetic, ambiguous units, foreign currencies and unsafe precision fail explicitly.
- Preserves the words after prohibited verbs when parsing negative instructions, so later requested arithmetic cannot disappear.
- Rejects percentage/ratio source rows as monetary sales or profit.

The unchanged public replay produced nine correct answers, including the original Dixon and TCS requests, plus an explicit refusal for the required, unavailable energy-cost field. Both original conversion prompts now return ₹217,940,000,000 for the captured ₹21,794-crore sales cell, with separate source-cell and arithmetic evidence. Source figures refer to the captured/live page used in the tests, not independently audited company filings. General financial calculations and arbitrary schemas remain outside this bounded extractor.

## Head attributes

Attribute lookup now restores original source head metadata in a temporary selector DOM. Cleaned body filters and absolute body links remain in effect, and returned HTML/Markdown are unchanged. Empty source HTML cannot erase an existing head. Original Q048/Q050 requests check Open Graph title/canonical metadata alongside existing language and next-link controls.

## Individual-call concurrency

The exact 24-call replay preserved the original four URLs, Markdown/main-content options, `maxAge: 0`, 45-second timeout, omission of `storeInCache`, phase order 1/2/4 then 4/2/1, synchronized two-request pair barriers and the 38.370-second inter-round pause. All 24 returned their expected content.

| Caller concurrency | Mean four-page phase | Median individual request |
| --- | ---: | ---: |
| 1 | 25.095 s | 6.025 s |
| 2 | 23.128 s | 8.405 s |
| 4 | 22.591 s | 14.314 s |

All 24 gateway arrivals were nonoverlapping: observed maximum active calls was one, with zero measured gateway queue wait. Median Mac bridge service time was 825 ms and maximum 1,766 ms. This replay therefore did not exercise the configured two-active-call gateway capacity. It confirms that individual connected calls still gain little throughput; it does not establish a Mac hardware bottleneck or a fix for external serialization.

The previously recorded 36.820-second outlier is separate: 6.387 seconds preceded gateway entry, 30.300 seconds occurred inside the gateway (30.296 seconds proxy service), and 0.133 seconds followed gateway exit. One API dispatch was retained. Earlier container/job logs were unavailable after recreation, so API worker queueing versus engine/network/retry/browser waiting cannot be distinguished. A blanket upstream-only explanation is incorrect.

The two-read batch helper remains the practical way to collect several pages in one connected call. Earlier same-options testing is preserved in the preceding follow-up report: it is a separate corpus and is not an equivalent fresh-cache claim for this original load corpus. The old default batch interface omitted cache controls but its implementation forced `maxAge: 0`; omission alone does not prove a warm-cache result. Cache-hit metadata was not reported.

## Other exact controls and remaining boundaries

- Two-page Bitcoin PDF extraction excluded later sections and reported two processed pages out of nine. The original PDF request passed before this change; no new PDF fix is claimed here.
- The Python browser-action/code control preserved all six inspected code blocks.
- Default Python mapping returned useful partial results; explicit sitemap-only behavior remains distinct.
- The exact BSE and PIB requests still failed. NSE loading-only detection from the preceding repair is not equivalent to obtaining live market rows. No new bypass, paid proxy or hosted fallback was enabled.
- This is a targeted local replay and repair, not a rerun of all 217 attempts or a new hosted parity comparison. OCR/scanned PDFs, hosted research agents, commercial enrichment and broader anti-bot access are not established by these results.

## Validation and deployment

- Native ARM64 application build and TypeScript compilation passed; the deployed API image is `sha256:401e5208b522a1cf1afbe6d001078d8f9b6ee835da5f59e33249d2b3e4a5b015` and matches the built image.
- Financial/inference source tests: **100/100** (77 financial, 14 inference, 5 error serialization, 4 provider routing). Independent financial review: **32/32**. Native head-attribute regressions: **7/7**.
- Required source checks passed: 40 adapter, 22 operations, 38 gateway, and 7 offline exact-attribute replay/sanitization regressions, plus source/export/archive integrity and the exact financial contract.
- Guarded private fixture acceptance: **17/17**, including the original nullable schema, renamed fields, missing energy-cost refusal, both conversion prompts, mixed/ambiguous units, PDF boundaries, literal code and dynamic-content readiness.
- Production restoration: **3/3** readiness, real public content, and private-target denial with **zero canary requests**. The approved gateway was restarted after isolation was verified.
- Unchanged connected financial extraction requests: **9 verified answers + 1 expected refusal**, zero unexpected failures; all original argument hashes matched. Raw control Q009 and each available response table were checked independently against the answers.
- Unchanged connected attribute requests Q048/Q050: **2/2**, original hashes preserved; head metadata, HTML language and absolute body links all correct.

The Q082 backend error is explicitly `LOCAL_EXTRACTION_GROUNDING_FAILED`, naming the unsupported energy-cost field. The pinned official MCP wrapper still labels its outer error `INVALID_ARGUMENT`; this wrapper-level categorization remains a known limitation. It does not return fabricated JSON.

The raw API remains on `127.0.0.1:3012`; port 3002 remains assigned to the unrelated application. OAuth protects the existing approved `/firecrawl/mcp` gateway. Resource/concurrency limits and persistent volumes are retained. The pre-change native image is tagged `firecrawl-api:before-exact-ledger-20261116` for rollback.

Complete inputs and sanitized evidence: [exact replay evidence](verification/exact-replay-2026-11-16). Raw response bodies, credentials, runtime state and generated private configuration are excluded from the source export.
