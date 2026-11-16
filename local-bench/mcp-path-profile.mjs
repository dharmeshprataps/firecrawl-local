#!/usr/bin/env node
// Local-only, bounded 1/2/4-request diagnostic; does not authenticate or call Cloud.
import {LocalBridge}from'../local-remote/bridge.mjs';
import {readFile,stat,writeFile,mkdir}from'node:fs/promises';
import {dirname,resolve,join}from'node:path';
import {fileURLToPath}from'node:url';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const argv=process.argv.slice(2),rounds=argv.includes('--one-round')?1:2;
if(argv.some(v=>v!=='--one-round'))throw Error('Supported option: --one-round');
const pages=[
 {url:'https://docs.python.org/3/library/pathlib.html',expected:'pathlib'},
 {url:'https://docs.python.org/3/library/functools.html',expected:'functools'},
 {url:'https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Array',expected:'Array'},
 {url:'https://react.dev/learn',expected:'component'},
];
const bridge=new LocalBridge({checkout:root});
const report={kind:'local-stdio-api-path-profile',startedAt:new Date().toISOString(),notes:['This profiles the reviewed stdio/local API path, not ChatGPT connector overhead.','Public endpoint timing records are private .local-state/remote-gateway/timings.jsonl.','Run with unrelated API activity stopped; this is a small corpus, not a capacity guarantee.'],rounds:[]};
function body(result){if(result.structuredContent)return result.structuredContent;for(const block of result.content??[])if(block.type==='text'){try{return JSON.parse(block.text);}catch{}}return{};}
try{
 await bridge.listTools();
 for(let round=0;round<rounds;round++)for(const concurrency of[1,2,4]){
  const corpus=round%2?[...pages].reverse():pages,offset=(await stat(join(root,'.local-state/mcp/requests.jsonl'))).size,start=Date.now();let next=0;const responses=[];
  await Promise.all(Array.from({length:concurrency},async()=>{while(next<corpus.length){const page=corpus[next++],started=Date.now();try{
   const result=await bridge.callTool('firecrawl_scrape',{url:page.url,formats:['markdown'],onlyMainContent:true,maxAge:0,timeout:25000});const document=body(result),markdown=document.markdown??document.data?.markdown??'';
   responses.push({url:page.url,elapsedMs:Date.now()-started,success:result.isError!==true&&markdown.toLowerCase().includes(page.expected.toLowerCase()),characters:markdown.length,localExecution:result._meta?.localExecution});
  }catch{responses.push({url:page.url,elapsedMs:Date.now()-started,success:false,error:'LOCAL_REQUEST_FAILED'});}}}));
  const events=(await readFile(join(root,'.local-state/mcp/requests.jsonl'),'utf8')).slice(offset).trim().split('\n').filter(Boolean).map(line=>JSON.parse(line)).filter(event=>event.url?.endsWith('/v2/scrape'));
  report.rounds.push({round:round+1,concurrency,elapsedMs:Date.now()-start,responses,apiDispatch:events.map(event=>({transport:event.transport,afterStartMs:Date.parse(event.time)-start}))});
 }
}finally{await bridge.close();}
report.finishedAt=new Date().toISOString();report.success=report.rounds.every(run=>run.responses.length===pages.length&&run.responses.every(response=>response.success));
const dest=join(root,'local-bench/var/path-profiles',new Date().toISOString().replace(/[:.]/g,'-')+'.json');await mkdir(dirname(dest),{recursive:true,mode:0o700});await writeFile(dest,JSON.stringify(report,null,2)+'\n',{mode:0o600});console.log(JSON.stringify({success:report.success,requests:report.rounds.reduce((n,r)=>n+r.responses.length,0),runs:report.rounds.map(r=>({round:r.round,concurrency:r.concurrency,elapsedMs:r.elapsedMs})),report:dest},null,2));if(!report.success)process.exitCode=1;
