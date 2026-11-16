#!/usr/bin/env node
// Matched fresh-cache options, reviewed local MCP only; no hosted fallback.
import {mkdir, writeFile} from 'node:fs/promises';
import {dirname, isAbsolute, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const freshOptions = Object.freeze({maxAge: 0, storeInCache: false, timeout: 15000, onlyMainContent: true});
const pages = [
  {url: 'https://docs.python.org/3/library/asyncio.html', expected: 'asyncio'},
  {url: 'https://docs.python.org/3/library/functools.html', expected: 'functools'},
  {url: 'https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Array', expected: 'Array'},
  {url: 'https://react.dev/learn', expected: 'component'},
];
const argv = process.argv.slice(2);
let planOnly = false, rounds = 2, launcher;
for (let index = 0; index < argv.length; index++) {
  const arg = argv[index];
  if (arg === '--plan') planOnly = true;
  else if (arg === '--one-round') rounds = 1;
  else if (arg === '--launcher' && isAbsolute(argv[index + 1] ?? '')) launcher = argv[++index];
  else throw new Error('Supported options: --plan, --one-round, --launcher /absolute/path');
}
const phases = [];
for (let round = 1; round <= rounds; round++) {
  const corpus = round === 1 ? pages : [...pages].reverse();
  for (const mode of round === 1 ? ['separate', 'batch'] : ['batch', 'separate']) {
    const requests = mode === 'batch'
      ? [{name: 'local_web_batch_scrape', arguments: {urls: corpus.map(page => page.url), ...freshOptions}}]
      : corpus.map(page => ({name: 'firecrawl_scrape', arguments: {url: page.url, formats: ['markdown'], ...freshOptions}}));
    phases.push({round, mode, corpus, requests});
  }
}
if (planOnly) {
  console.log(JSON.stringify({kind: 'fresh-batch-comparison-plan',freshOptions,phases,
    notes: ['No requests were made. Reuse these exact option values for authenticated connector comparisons.']}, null, 2));
  process.exit(0);
}

function body(result) {
  if (result?.structuredContent) return result.structuredContent;
  for (const part of result?.content ?? []) if (part.type === 'text') {
    try {return JSON.parse(part.text);} catch {}
  }
  return {};
}
function inspected(page, item, markdown, status, check) {
  const metadata = item.metadata ?? {};
  return {url: page.url, httpStatus: status, characters: item.characters ?? markdown.length,
    returnedCharacters: markdown.length, truncated: item.truncated === true,
    contentStatus: check?.status ?? 'not_reported', cacheState: metadata.cacheState ?? 'not_reported',
    cachedAt: metadata.cachedAt,
    success: status === 200 && markdown.toLowerCase().includes(page.expected.toLowerCase())
      && item.truncated !== true && !['failed', 'incomplete'].includes(check?.status) && metadata.cacheState !== 'hit'};
}
const {LocalBridge} = await import('../local-remote/bridge.mjs');
const bridge = new LocalBridge({checkout: root, ...(launcher ? {launcher} : {})});
const report = {kind: 'matched-fresh-stdio-batch-comparison', startedAt: new Date().toISOString(),
  options: freshOptions, launcher: launcher ?? 'reviewed checkout launcher', phases: [], notes: [
    'Same four public URLs and identical cache/timeout/main-content settings for both modes.',
    'Separate calls are sequential; batch uses at most two local reads. No individual concurrency fix is claimed.',
    'Round two reverses mode and URL order. This is a small corpus, not a capacity guarantee.',
    'This paired corpus uses asyncio instead of the earlier Pathlib profile; it is not a speed delta against that earlier corpus.',
    'maxAge:0 bypasses Firecrawl cache reuse; target/CDN caching is outside this contract.',
    'storeInCache:false avoids storing this run; it does not by itself bypass cache reuse.',
    'Batch Markdown is capped at100000 characters per page. Every compared document must be untruncated to pass; topic checks do not prove factual accuracy.',
    'This profiles stdio/API, not ChatGPT connector overhead. Use --plan for matching authenticated requests.',
  ]};
try {
  const status = body(await bridge.callTool('local_web_status', {}));
  if (status.ready !== true || status.cloud_fallback !== false) throw new Error('Local readiness contract failed');
  for (const phase of phases) {
    const started = Date.now(), responses = [], calls = [];
    for (const [index, request] of phase.requests.entries()) {
      const callStart = Date.now(), call = {tool: request.name};
      calls.push(call);
      try {
        const result = await bridge.callTool(request.name, request.arguments), payload = body(result);
        Object.assign(call, {elapsedMs: Date.now() - callStart, isError: result.isError === true,
          localExecution: result._meta?.localExecution});
        if (phase.mode === 'batch') {
          const sent = payload.scrape_options ?? {};
          const sameOptions = Object.keys(sent).length === Object.keys(freshOptions).length
            && Object.entries(freshOptions).every(([key, value]) => sent[key] === value);
          for (const [index, item] of (payload.documents ?? []).entries()) {
            const checked = inspected(phase.corpus[index], item, item.markdown ?? '', item.http_status, item.content_check);
            responses.push({...checked, success: checked.success && sameOptions && result.isError !== true});
          }
          call.returnedOptions = sent;
          call.sameFreshOptions = sameOptions;
          call.counts = {completed: payload.completed, failed: payload.failed, incomplete: payload.incomplete};
        } else {
          const doc = payload.data ?? payload;
          const checked = inspected(phase.corpus[index], doc, doc.markdown ?? '', doc.metadata?.statusCode, doc.metadata?.localContentCheck);
          responses.push({...checked, success: checked.success && result.isError !== true});
        }
      } catch {
        Object.assign(call, {elapsedMs: Date.now() - callStart, isError: true, error: 'LOCAL_REQUEST_FAILED'});
      }
    }
    report.phases.push({round: phase.round, mode: phase.mode, elapsedMs: Date.now() - started,
      responses, calls, freshCacheStateVerified: responses.length === pages.length && responses.every(r => r.cacheState === 'miss'),
      success: responses.length === pages.length && responses.every(r => r.success)});
  }
} catch {
  report.error = 'LOCAL_READINESS_OR_PROTOCOL_FAILED';
} finally {await bridge.close();}
report.finishedAt = new Date().toISOString();
report.success = report.phases.length === phases.length && report.phases.every(phase => phase.success);
const destination = join(root, 'local-bench/var/path-profiles', new Date().toISOString().replace(/[:.]/g, '-') + '-fresh-batch.json');
await mkdir(dirname(destination), {recursive: true, mode: 0o700});
await writeFile(destination, JSON.stringify(report, null, 2) + '\n', {mode: 0o600});
console.log(JSON.stringify({success: report.success, options: freshOptions,
  phases: report.phases.map(({round, mode, elapsedMs, responses, success, freshCacheStateVerified}) =>
    ({round, mode, elapsedMs, pages: responses.length, success, freshCacheStateVerified})), report: destination}, null, 2));
if (!report.success) process.exitCode = 1;
