# Exact attribute request replay

This offline helper emits the original Q048/Q050 connected-tool calls and verifies/sanitizes captures. It never opens a network connection.

Run `python3 local-bench/exact-report/attribute-replay.py plan` for the verified arguments. After executing those calls through the approved connector, use `sanitize --input CAPTURE.json --output EVIDENCE.json`. The capture envelope is `{"responses":[{"request_id":"Q048","tool":"mcp__codex_apps__dharmesh_firecrawl_local_web_attributes","arguments":{},"response":{}}]}` with both original calls in order; fill arguments and response with the actual unmodified call and result.

Regression checks: `python3 -m unittest discover -s local-bench/exact-report -v`. Supplied ledger and replay results are under `docs/verification/exact-replay-2026-11-16`.
