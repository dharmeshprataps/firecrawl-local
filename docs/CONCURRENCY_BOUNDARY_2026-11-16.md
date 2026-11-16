# Concurrent-call boundary — 16 November 2026

Latest reader rollout: [read-only deployment](READ_ONLY_READER_2026-11-16.md). Local Web Crawler0.3.3 and Dharmesh Firecrawl1.0.4 default to `local_web_read`; interactive actions retain `firecrawl_scrape`. The earlier serialization finding is specific to the action-capable scrape path; separate calls to the existing read-only tool have demonstrated overlap. The existing ChatGPT catalogue has been refreshed and the new reader verified: four independent reads passed in a measured 13.756-second caller wave, with four overlapping gateway arrivals and two active calls. The five-second queue expiry was corrected to a bounded 60-second wait, retaining two active/four pending calls and the existing 90-second execution deadline.

The remaining serialization is specific to the connected-app dispatch path. The approved public HTTPS route, Mac gateway and local Firecrawl stack support concurrent individual calls. Increasing Firecrawl worker counts would not address the observed one-at-a-time arrival pattern.

This diagnostic completes a missing comparison from the earlier reports: direct authenticated public HTTPS versus loopback, bypassing the connected-tool dispatcher, followed by a fresh connected-tool wave on the same deployed build.

| Path | Four-page time | HTTP requests simultaneously in flight at Mac ingress | Active gateway calls |
| --- | ---: | ---: | ---: |
| Direct public HTTPS, two waves | 3.272 s / 2.209 s | 4 | 2 |
| Loopback MCP, two waves | 2.879 s / 1.858 s | 4 | 2 |
| Connected app, one fresh wave | 27.527 s | 1 | 1 |

All 20 page-content checks passed. The original four URLs, argument hashes, Markdown/main-content options, `maxAge: 0`, 45-second timeout and omission of `storeInCache` were preserved. Direct route order was reversed in the second round; four independent calls were launched together in each phase. The Node test clients permitted eight sockets, avoiding a test-client connection limit. This is a small diagnostic, not a general capacity estimate or proof of origin/cache misses.

Timing starts at the beginning of the Mac HTTP callback, before authentication, request parsing or local queuing. All direct waves produced four overlapping ingress intervals and two active gateway calls. The connected wave produced four nonoverlapping intervals, zero gateway queue time, and individual local bridge durations of 699–1,489 ms. Its requests were initiated together by the caller but reached the Mac at 10:18:39.156, 10:18:45.051, 10:18:50.308 and 10:18:57.557 UTC.

The existing gateway has a deliberate two-active-call limit. Four simultaneous arrivals therefore run two at a time and queue the remainder; that limit worked during the direct tests. It cannot explain the connected wave's single active request with no local queue. These results isolate the remaining gap to the connector/runtime call path; they do not identify its exact internal scheduler or prove a universal ChatGPT restriction. No new local setting to control that external dispatch behavior has been established.

Four container samples overlap the direct test: API memory 1.98–1.997 GiB against 5 GiB; browser memory 294–349 MiB against 3 GiB. Observed API CPU reached 20.5%, browser CPU 121.57% (about 1.22 cores) on the four-vCPU VM. These point samples can miss short peaks, but show no container exhaustion for the tested workload. The 16 GB host reported about 10.3 GiB swap occupied before the test; this is a separate memory-headroom concern and can affect latency. It does not establish active swapping as the cause of request serialization. No hardware upgrade or higher worker limit is justified as the fix for this particular delivery gap.

Batch requests avoid repeated connected-tool dispatch by submitting several URLs in one call, then using the already verified two-reader local pool. This is an effective workaround, not a change to individual app-call scheduling. The unresolved work is the connected-app runtime's dispatch behavior, not enabling local parallel execution.

No installed code, limits, OAuth scopes, tunnel settings or existing ChatGPT connection changed. A fresh private diagnostic client used the reviewed owner-consent/PKCE flow; callbacks were inspected only, credentials stayed in memory, and the test grant was revoked with subsequent access rejection verified. No raw page bodies, cookies or credentials are included in the evidence.

Evidence: [public/loopback trace](verification/concurrency-boundary-2026-11-16/direct-public-loopback.json), [fresh app wave](verification/concurrency-boundary-2026-11-16/connected-wave.json), [resource and boundary summary](verification/concurrency-boundary-2026-11-16/summary.json).
