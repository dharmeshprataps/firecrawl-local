# Original load protocol audit

No requests were sent by this audit. The replay plan is local-only and awaits root isolation.

The original corpus is Python `tutorial/appetite.html`, React Learn, MDN **Promise**, and the Firecrawl self-host guide. Every load request uses `formats:["markdown"]`, `onlyMainContent:true`, `maxAge:0`, and `timeout:45000`; `storeInCache` is omitted.

Round one runs concurrency **1,2,4**; round two runs **4,2,1**. URL order stays Python → React → MDN → Firecrawl in both rounds. Concurrency two uses synchronized pairs: the second pair waits for both first requests, unlike a rolling worker pool. Logical request indices are preserved; simultaneous wire order is unavailable.

| Historical local run | C1 four-page mean | C2 four-page mean | C4 four-page mean |
|---|---:|---:|---:|
| Baseline | 34.626s | 32.7185s | 32.406s |
| Rerun | 46.189s | 28.127s | 30.8415s |

The rerun C1 result includes the recorded **36.820s** Firecrawl-docs request. It is retained. These end-to-end service measurements do not isolate hardware or establish capacity. The parent audit separately investigates retained Mac gateway/API timing for that outlier.

Both historical local runs have24 attempts; all exact arguments and repeated attempts are retained in `load-audit.json`. Baseline hosted also completed24. Hosted rerun only completed C1/C2 of round one; four C4 attempts were quota-refused, and there is no round two. Refusal latency is not successful-page performance. No hosted calls or quota probes are planned.

The recommended replay is **one24-call local-only run**, using the rerun's exact arguments, omissions, six phases, synchronized waves and observed38.370s round gap. That covers the repeated protocol once; it is not a claim to replay all48 historical local attempts. Existing gateway limits stay two active/four waiting, five-second queue wait and90-second execution deadline. The plan adds no retries or API payload changes.

The supplementary workflow has four serial scrapes followed by one four-URL batch: **five tool calls/eight logical page reads**. Its serial calls omit age/timeout/store options; its batch supplies only URLs. The preserved helper source nevertheless hardcodes **batch maxAge0**,15s timeout, main-content Markdown. Therefore incoming omission does not prove a warm-cache batch. Actual historical cache hits are unrecorded. The3.106s batch versus30.192s serial result is a genuine workflow result with unequal effective controls and a different number of connector calls, not a matched fresh-cache engine comparison. All four outputs were untruncated; three matched byte-for-byte and React varied40characters.

Ten missing inputs are auxiliary readiness/feedback records outside load/default-workflow scope. None is invented. Arguments are exact decoded JSON values, not historical wire bytes. Earlier substitute-corpus diagnostics are not speed deltas against this original protocol.

Files: `load-audit.json`, `local-load-replay-plan.json`, `default-workflow-plan.json`. Reproduce this audit with `python3 firecrawl-exact-replay/protocol/audit_load.py`; it performs no network operations.
