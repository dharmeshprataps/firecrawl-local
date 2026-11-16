# Local retrieval checks and execution bounds

The reviewed tool catalog still contains seventeen tools and never falls back to Cloud.

`firecrawl_scrape` adds `metadata.localContentCheck` to its returned document. It checks target HTTP error status, empty Markdown, obvious loading-only tables, and short not-found pages. A failed/incomplete check sets the MCP result's `isError` and retains the source plus an explicit warning. The API transport can still be HTTP 200: this adapter check distinguishes transport success from content readiness. A `checked` heuristic result is not proof that the requested facts are correct; `accuracyVerified` remains false. JSON-only responses without Markdown are `not_assessed` unless the caller explicitly requested expected content, which cannot pass without source Markdown.

Optional `expectedContent` strings on `firecrawl_scrape` and `local_web_batch_scrape` must occur in returned Markdown. The proxy validates and removes this local extension before forwarding to the pinned official SDK. For dynamic tables, use a browser `wait` action targeting a populated row, then assert known content. Unknown live prices cannot be proved by searching only for the table title.

The batch helper validates every public URL before making requests, reads at most five URLs with two concurrent local requests, and returns results in input order. Each item retains target HTTP status and bounded metadata. HTTP404 is an error even when the API envelope is successful. `completed`, `failed`, and `incomplete` are separate counts. A loading-only result is incomplete, never a successful page. The shared helper request pool is two; monitor state mutations retain their existing file/SQLite guards. Monitor runs remain sequential and do not replace a prior successful snapshot with failed or loading-only content.

Blocking companion and search/map HTTP work uses a two-worker dispatcher with at most four waiting tasks. It no longer blocks reading new stdio messages. Official scrape calls are already forwarded asynchronously: the pre-change diagnostic showed simultaneous API dispatch and useful overlap, so the Mac itself was not universally serialized.

Map is routed to the fixed local `/v2/map` API so `SEARCH_PROVIDER_UNAVAILABLE` and HTTP503 remain typed tool errors instead of the official SDK's `INVALID_ARGUMENT` wrapper. Useful partial map results, warnings and discovery diagnostics are preserved.

Gateway response `_meta.localGateway` reports gateway queue/bridge/total time. Proxy `_meta.localExecution` reports its queue/service time. The production gateway also retains bounded private timing records in `.local-state/remote-gateway/timings.jsonl` (10MB, three files). They contain tool names, timestamps and durations only, never arguments, URLs, passwords, OAuth tokens or page text. Gateway authentication, SSRF protections, two active calls, four waiting calls and deadlines are unchanged.

Run `node local-bench/mcp-path-profile.mjs` for two local-only rounds over four fixed documentation pages at concurrency1/2/4; `--one-round` shortens it. This profiles stdio/API execution, not the upstream ChatGPT platform. Compare it with gateway arrival/queue/service timing records from actual authenticated requests to locate overhead before changing hardware or memory limits.
