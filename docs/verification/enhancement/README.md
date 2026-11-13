# Enhanced local deployment evidence

Functional checks were run on the Apple Silicon Mac with Firecrawl v2.11.162 and official MCP3.36.1. These bounded reports exclude credentials, model files, full page bodies, monitor state and database backups.

- `combined.json`: latest full run,14/15; live sitemap-free mapping returned503. Four public page reads, ordinary searches, extraction, summary and six core enhancement cases passed.
- `map-search.json`: a separate uncached sitemap-free request returned five scoped Python documentation URLs. Search engine availability remains intermittent.
- `mcp.json`: installed cached Local Web Crawler0.2.1, catalog and eight functional/policy checks passed. Fresh desktop conversation discovery is not established.
- `search-fixtures.json`, `search-outage.json`, `inference-outage.json`: deterministic provider and controlled outage checks with restoration.
- `persistence.json`: stop/start and full container recreation preserved the test state and completed crawl. No volume deletion.
- `resources.json`:120samples over approximately10.6minutes. Container and native model peaks occurred at different times. No long-duration capacity claim.
- `transports.json`: local-only MCP traffic and intentionally blocked guard tests.

Focused Vitest:48/48; plugin stdlib unit tests:16/16. Browser/LLM gated E2E:5passed,1outage-only test skipped because the separate controlled outage driver covered that case. Original core regression:11/11. Source and complete overlay archive checks passed.
