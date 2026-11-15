# Authenticated Firecrawl in ChatGPT

The remote MCP endpoint is **https://dharmeshprataps.world/firecrawl/mcp**. Authenticated calls reach the reviewed Firecrawl installation on this Mac. Retrieval, rendering, search, and extraction still run here, without Firecrawl Cloud or paid providers. The Mac must be awake, online, and running the stack and gateway.

## Connect your ChatGPT account

Open the private [Dharmesh Firecrawl](https://chatgpt.com/plugins/plugin_asdk_app_6af9b813977881919922baecb2bdee22) custom MCP app and choose **Connect**. This is the canonical ChatGPT account connection: App ID `asdk_app_6af9b813977881919922baecb2bdee22`, plugin ID `plugin_asdk_app_6af9b813977881919922baecb2bdee22`, version **1.0.1**. It uses dynamic client registration, OAuth, and the `firecrawl:use` permission, and includes the local research skill. Account linking was verified in the actual ChatGPT browser settings on **15 November 2026 (Asia/Kolkata)**: the account appears under **Connected accounts** as Primary, the Settings link is present, and the Continue connecting prompt is gone. ChatGPT exchanged the authorization code. A tool call made through this connected ChatGPT account remains untested. See the [sanitized sign-in report](verification/remote/chatgpt-signin.json).

The earlier [Local Web Crawler package](https://chatgpt.com/plugins/plugins_6af7b80fce20819192cc0148d752f62f) contains a raw remote MCP declaration. Keep it as implementation history; installing that package alone does not create the ChatGPT web account connection. Its source remains under `local-remote/plugin/`. The canonical App-backed package and sanitized release receipt are backed up under [`local-remote/chatgpt-plugin/`](../local-remote/chatgpt-plugin/).

On the consent page, confirm the address is `https://dharmeshprataps.world/firecrawl/oauth/authorize` and the callback is exactly `https://chatgpt.com/connector_platform_oauth_redirect`. Enter the **gateway owner password**, separate from macOS and ChatGPT passwords. Copy it locally without printing it:

```sh
pbcopy < ~/Projects/firecrawl-local/.local-state/remote-gateway/auth/owner-password.txt
```

Paste only into the gateway's password field. Do not paste it into a conversation, URL, GitHub, or troubleshooting report. Approve only a connection you just initiated in your own account. Enable the plugin in a conversation and ask:

> Use Dharmesh Firecrawl. Check capabilities and readiness, read `https://docs.python.org/3/library/asyncio.html`, and summarize with a source link.

For manual configuration in ChatGPT's **Plugins → Add custom MCP server**, use the server URL above, select OAuth and dynamic client registration, and leave optional static client credentials empty. Availability depends on account/workspace permissions. The server implements issuer identification for the documented stable callback; review any different callback before changing its exact allowlist. [Official connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt), [official OAuth requirements](https://developers.openai.com/plugins/build/auth).

## Routing and security

| Address | Purpose |
|---|---|
| `/firecrawl/mcp` | OAuth-protected Streamable HTTP MCP with stateless JSON responses |
| `/firecrawl/health` | Public gateway-process health only; use authenticated `local_web_status` for API readiness |
| `/.well-known/oauth-protected-resource/firecrawl/mcp` | Protected-resource discovery |
| `/.well-known/oauth-authorization-server/firecrawl/oauth` | Authorization-server discovery |
| `http://127.0.0.1:3013` | Gateway origin behind the existing Cloudflare tunnel |
| `http://127.0.0.1:3012` | Local Firecrawl API; no public raw REST route |

The public paths use `https://dharmeshprataps.world`. The privacy site and its origin on port 3002 retain their separate routes. Only the Firecrawl prefix and two exact metadata paths are added ahead of the existing apex route. Other ingress entries are preserved.

The single-owner OAuth server requires PKCE S256 and exact client/callback/resource/scope binding. Consent uses a Secure HttpOnly cookie, CSRF nonce, and same-origin POST. The consent response sets `Referrer-Policy: same-origin` so native browser form POSTs retain their same-origin `Origin` header; null, absent, and foreign origins remain rejected. The previous `no-referrer` policy produced `Origin: null` and blocked real browser sign-in despite manually constructed protocol tests. The CSP `form-action` list permits only this origin and the exact stable ChatGPT callback URL, allowing the successful authorization redirect; Chrome otherwise blocked the redirect under `form-action 'self'`. The server still enforces the exact registered callback because CSP path checks are skipped after redirects. [Fetch origin rules](https://fetch.spec.whatwg.org/#append-a-request-origin-header), [CSP form navigation](https://w3c.github.io/webappsec-csp/#form-action-pre-navigate). Authorization codes are short-lived and single-use. Opaque tokens are hashed in private state; access lasts up to one hour, refresh families seven days. Rotation detects refresh replay and revokes the family. Expired/revoked connections must reauthorize. Private state, owner password, and tunnel snapshots are excluded from GitHub.

All MCP methods authenticate before dispatch. The gateway exposes seventeen reviewed tools, limits remote crawls to five pages, checks public URL arguments, bounds input/output sizes, rate-limits requests/tools, and allows two active tool operations plus four waiting per owner. Host/Origin checks and API/browser private-network protections remain in force. Production has **no private fixture exception**. These checks do not establish large-scale or long-duration capacity.

## Operations

```sh
cd ~/Projects/firecrawl-local
./local-ops/firecrawl-local review
./local-ops/firecrawl-local status
python3 local-ops/remote/control.py status
python3 local-ops/remote/control.py stop
python3 local-ops/remote/control.py start
python3 local-bench/production-heartbeat.py
```

The reviewed agent is `com.localcrawler.remote`; [its template](../local-ops/schedulers/com.localcrawler.remote.plist) uses fixed local paths. `control.py install` installs/loads the agent after review. Startup checks the actual API/Playwright fixture settings and refuses to overlap private fixture maintenance. Installation does not connect a ChatGPT account.

`control.py uninstall` removes the gateway agent while preserving OAuth state and shared tunnel configuration. Explicit route removal is separate: `python3 local-ops/remote/tunnel-route.py rollback`. It refuses to replace shared tunnel configuration changed since deployment. Keep before/candidate snapshots private.

Logs are under `.local-state/remote-gateway/`. Do not print authorization headers, OAuth bodies/codes, owner passwords, or full tunnel/Compose configurations. The operator verifier `local-remote/verify.mjs` tests OAuth plus MCP without following the ChatGPT callback and revokes its test tokens. Sanitized [public HTTPS](verification/remote/public-https.json), [loopback](verification/remote/loopback-http.json), [deployment](verification/remote/deployment.json), and [production heartbeat](verification/remote/production-heartbeat.json) evidence are saved. The actual ChatGPT account connection is separately verified in the [15 November sign-in report](verification/remote/chatgpt-signin.json); tool execution through that account remains untested.

## Heartbeat and private acceptance

The unchanged two-hour timer now runs [production-heartbeat.py](../local-bench/production-heartbeat.py): readiness, useful public Python documentation, and a denied private scrape with a zero-request internal canary. It uses no search or LLM, runs no saved content monitors, and sends no notifications. Reports stay under `local-bench/var/`; latest is `local-bench/var/latest.json`.

Both production `LOCAL_FIXTURE_ORIGIN` values are empty. Fixtures remain unpublished. Deterministic suites require the narrow [fixture override](../compose.fixture-tests.yaml), so use:

```sh
python3 local-ops/remote/run-fixture-tests --review
python3 local-ops/remote/run-fixture-tests --suite acceptance
python3 local-ops/remote/run-fixture-tests --suite core
python3 local-ops/remote/run-fixture-tests --suite extract
```

The runner locks maintenance, stops the public gateway and confirms port 3013 is closed, reviews that the override changes only two environment settings, and recreates API/Playwright for the manual suite. Its `finally` block restores production, checks actual settings, reruns review and production heartbeat, and restarts only a previously loaded gateway. Unverified restoration leaves the gateway stopped. It pulls/builds no images and removes no volumes or shared tunnel routes.

Runner review mode and eight mocked lock/success/failure/restoration cases passed. A real maintenance cycle remains a separate untested operation. Live public checks need no fixture override. Any other script that temporarily changes provider/fixture settings is manual maintenance: keep the public gateway stopped and verify production before restarting it.

Hosted agents, premium anti-bot/proxy services, commercial enrichment, proprietary indexes, and unlimited hosted capacity remain unavailable. Public search engines can rate-limit/refuse queries. Report limitations or local failures rather than silently switching providers.
