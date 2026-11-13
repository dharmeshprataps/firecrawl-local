#!/usr/bin/env python3
"""Check portable source syntax and backup export after committing the overlay."""
import ast,hashlib,json,plistlib,subprocess,tarfile,tempfile,tomllib
from pathlib import Path
r=Path(__file__).resolve().parents[1]
for folder in ["local-ops","local-bench","local-plugin"]:
 for p in (r/folder).rglob("*.py"):
  if not {"node_modules","var","__pycache__"}.intersection(p.parts):ast.parse(p.read_text(),filename=str(p))
 for p in (r/folder).rglob("*.json"):
  if not {"node_modules","var"}.intersection(p.parts):json.loads(p.read_text())
ast.parse((r/"local-ops/setup-providers").read_text())
json.loads((r/".agents/plugins/marketplace.json").read_text())
for p in [r/"local-ops/schedulers/com.localcrawler.stack.plist",r/"local-ops/schedulers/com.localcrawler.inference.plist",r/"local-bench/schedulers/com.localcrawler.heartbeat.plist"]:
 with p.open("rb") as f:plistlib.load(f)
tomllib.loads((r/"local-plugin/codex-mcp.example.toml").read_text())
for name in ["local-ops/firecrawl-local","local-ops/start-at-login","local-ops/run-heartbeat","local-ops/preflight-macos","local-plugin/bin/firecrawl-mcp"]:subprocess.run(["bash","-n",str(r/name)],check=True)
subprocess.run(["node","--check",str(r/"local-plugin/bin/local-api-guard.mjs")],check=True)
subprocess.run(["git","diff","--check"],cwd=r,check=True)
archive=r/"docs/handoff/firecrawl-local-mac-v2.11.162.tar.gz"
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="b2a984f3acbac91ae61b638e0f55defd6b362e04e12dc86214af2226028571f8"
with tempfile.TemporaryDirectory() as folder:
 export=Path(folder)/"overlay.tar.gz"
 subprocess.run(["python3",str(r/"local-ops/backup-overlay.py"),str(export)],check=True)
 with tarfile.open(export) as f:
  names=set(f.getnames())
  assert {"compose.override.yaml","local-ops/firecrawl-local","local-ops/backup-overlay.py","local-plugin/bin/firecrawl-mcp","apps/api/src/scraper/scrapeURL/engines/utils/localFixture.ts","INSTALLATION_REPORT.md"}<=names
  assert all(not ({".git",".local-state","backups","node_modules"}.intersection(Path(p).parts)) and p!=".env.local" and Path(p).parts[:2]!=("local-bench","var") for p in names)
subprocess.run(["python3","-m","unittest","discover","-s",str(r/"local-plugin/tests"),"-v"],check=True)
print("Source syntax, handoff integrity and complete overlay backup checks passed")
