// Diagnostic only. No installed source, tunnel, limits or existing account changes.
// Credentials and response bodies remain in memory; only bounded evidence is saved.
import {request as httpRequest, Agent as HttpAgent} from 'node:http';
import {request as httpsRequest, Agent as HttpsAgent} from 'node:https';
import {createHash, randomBytes} from 'node:crypto';
import {readFileSync, writeFileSync, lstatSync, mkdirSync, chmodSync, existsSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const CHECKOUT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const WORK=join(CHECKOUT,'local-bench/var/transport-boundary');
const PUBLIC='https://dharmeshprataps.world', LOOPBACK='http://127.0.0.1:3013';
const BASE=`${PUBLIC}/firecrawl`, RESOURCE=`${BASE}/mcp`, ISSUER=`${BASE}/oauth`;
const CALLBACK='https://chatgpt.com/connector_platform_oauth_redirect', SCOPE='firecrawl:use';
const PLAN=join(CHECKOUT,'docs/verification/exact-replay-2026-11-16/local-load-replay-plan.json');
const ORIGINAL_LEDGER_SHA='536f96390f80d99bcc3a6c67a90a5977f8b3b11d04033589dde8cfbd95e170c9';
const fail=code=>{throw Object.assign(new Error(code),{safeCode:code});};
const must=(condition,code)=>{if(!condition)fail(code);};
const sha=text=>createHash('sha256').update(text).digest('hex');
const b64hash=text=>createHash('sha256').update(text).digest('base64url');
const canonical=value=>Array.isArray(value)?value.map(canonical):value&&typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(k=>[k,canonical(value[k])])):value;
const safeCode=error=>/^[A-Z0-9_]{1,100}$/.test(error?.safeCode||'')?error.safeCode:'DIAGNOSTIC_CHECK_FAILED';
const toolTiming=value=>Object.fromEntries(['queueMs','bridgeMs','totalMs','activeCalls','serviceMs'].filter(k=>Number.isFinite(value?.[k])&&value[k]>=0).map(k=>[k,Math.round(value[k])]));

function corpus(){
  const plan=JSON.parse(readFileSync(PLAN,'utf8'));
  must(plan.ledgerSha256===ORIGINAL_LEDGER_SHA,'ORIGINAL_LEDGER_HASH_MISMATCH');
  const wave=plan.phases.find(p=>p.round===1&&p.concurrency===4)?.waves?.[0];
  must(Array.isArray(wave)&&wave.length===4,'ORIGINAL_FOUR_URL_WAVE_MISSING');
  const expected=['https://docs.python.org/3/tutorial/appetite.html','https://react.dev/learn','https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise','https://docs.firecrawl.dev/contributing/self-host'];
  return wave.map((call,i)=>{
    must(call.arguments.url===expected[i]&&call.arguments.formats?.join(',')==='markdown'&&call.arguments.onlyMainContent===true&&call.arguments.maxAge===0&&call.arguments.timeout===45000&&!Object.hasOwn(call.arguments,'storeInCache'),'ORIGINAL_OPTIONS_MISMATCH');
    must(sha(JSON.stringify(canonical(call.arguments)))===call.argumentsSha256Canonical,'ORIGINAL_ARGUMENT_HASH_MISMATCH');
    return {requestId:call.historicalRequestId,args:call.arguments,sha256:call.argumentsSha256Canonical,anchors:call.expectedContentAnchors};
  });
}

function ingressRecords(startMs,endMs){
  const dir=join(CHECKOUT,'.local-state/remote-gateway');
  const rows=[];
  for(const suffix of['.2','.1','']){
    const file=join(dir,`timings.jsonl${suffix}`);
    if(!existsSync(file))continue;
    const stat=lstatSync(file);must(stat.isFile()&&!stat.isSymbolicLink()&&stat.size<=11000000,'TIMING_LOG_BOUNDARY');
    for(const line of readFileSync(file,'utf8').split('\n')){
      if(!line)continue;
      let raw;try{raw=JSON.parse(line);}catch{continue;}
      const received=Date.parse(raw.receivedAt);
      if(raw.tool!=='firecrawl_scrape'||received<startMs||received>endMs||!Number.isFinite(received))continue;
      rows.push({receivedAt:new Date(received).toISOString(),tool:'firecrawl_scrape',isError:raw.isError===true,...toolTiming(raw),...Object.fromEntries(['proxyQueueMs','proxyServiceMs'].filter(k=>Number.isFinite(raw[k])&&raw[k]>=0).map(k=>[k,Math.round(raw[k])]))});
    }
  }
  return rows.sort((a,b)=>Date.parse(a.receivedAt)-Date.parse(b.receivedAt));
}
function ingressSummary(rows){
  const events=rows.flatMap(row=>Number.isFinite(row.totalMs)?[[Date.parse(row.receivedAt),1],[Date.parse(row.receivedAt)+row.totalMs,-1]]:[]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  let active=0,peak=0;for(const[,delta]of events){active+=delta;peak=Math.max(peak,active);}
  return {records:rows.length,maxIngressIntervalsInFlight:peak,maxActiveCalls:Math.max(0,...rows.map(r=>r.activeCalls||0)),maxGatewayQueueMs:Math.max(0,...rows.map(r=>r.queueMs||0)),recordsSanitized:rows};
}

export async function run(){
  process.umask(0o077);
  const calls=corpus();
  const passwordFile=join(CHECKOUT,'.local-state/remote-gateway/auth/owner-password.txt');
  const stat=lstatSync(passwordFile);must(stat.isFile()&&!stat.isSymbolicLink()&&(stat.mode&0o077)===0,'OWNER_PASSWORD_PERMISSIONS');
  const password=readFileSync(passwordFile,'utf8').trim();must(/^[A-Za-z0-9_-]{43}$/.test(password),'OWNER_PASSWORD_FORMAT');
  // Explicit pools remove a one-socket test-client bottleneck. These affect only this process.
  const agents={http:new HttpAgent({keepAlive:true,maxSockets:8}),https:new HttpsAgent({keepAlive:true,maxSockets:8})};
  const grants=[];let clientId,access,rpcId=1000;
  const report={kind:'direct-authenticated-public-versus-loopback-overlap',startedAt:new Date().toISOString(),sourceLedgerSha256:ORIGINAL_LEDGER_SHA,originalArgumentsVerified:true,plannedScrapes:16,clientConcurrency:4,localGatewayConcurrencyUnchanged:2,roundOrder:[['public-https','loopback-http'],['loopback-http','public-https']],phases:[],notes:['Direct Node HTTP clients bypass the connected-tool dispatcher. Public traffic still uses the existing approved Cloudflare route.','HTTP client maxSockets8; no source/tunnel/limits/provider changes.','Original four arguments including maxAge0/timeout45000/storeInCache omission are preserved; no retries.','Each phase launches all four individual calls concurrently and awaits the whole wave.','Timing-log correlation is phase-window aggregate, not a URL/job-ID correlation. Another scraper can contaminate a phase; count mismatch is explicit.','Content anchors and HTTP status are checks of useful content, not numerical or general factual accuracy.','Credentials, cookies, headers, authorization codes and raw response bodies are never persisted or printed.']};
  const send=(origin,path,{method='GET',data,format='application/json',headers={},timeoutMs=15000}={})=>new Promise((done,reject)=>{
    if(![PUBLIC,LOOPBACK].includes(origin)){reject(Object.assign(new Error('UNREVIEWED_ORIGIN'),{safeCode:'UNREVIEWED_ORIGIN'}));return;}
    const url=new URL(path,origin);if(url.origin!==origin){reject(Object.assign(new Error('CROSS_ORIGIN_TEST_REQUEST'),{safeCode:'CROSS_ORIGIN_TEST_REQUEST'}));return;}
    const bytes=data===undefined?undefined:format==='application/x-www-form-urlencoded'?new URLSearchParams(data).toString():JSON.stringify(data);
    let settled=false,timer;
    const finish=(fn,value)=>{if(settled)return;settled=true;clearTimeout(timer);fn(value);};
    const req=(url.protocol==='https:'?httpsRequest:httpRequest)(url,{method,agent:url.protocol==='https:'?agents.https:agents.http,headers:{Host:'dharmeshprataps.world',Accept:'application/json, text/event-stream',...(bytes===undefined?{}:{'Content-Type':format,'Content-Length':Buffer.byteLength(bytes)}),...headers}},res=>{
      let chunks=[],size=0;
      res.on('data',chunk=>{size+=chunk.length;if(size>8*1024*1024){chunks=[];req.destroy();finish(reject,Object.assign(new Error('RESPONSE_BOUND'),{safeCode:'RESPONSE_BOUND'}));}else chunks.push(chunk);});
      res.on('end',()=>{
        const text=Buffer.concat(chunks).toString('utf8');let body;
        try{body=JSON.parse(text);}catch{const dataLine=text.split('\n').filter(line=>line.startsWith('data:')).map(line=>line.slice(5).trim()).find(line=>line.startsWith('{'));if(dataLine){try{body=JSON.parse(dataLine);}catch{}}}
        finish(done,{status:res.statusCode,headers:res.headers,text,body});
      });
      res.on('error',()=>finish(reject,Object.assign(new Error('RESPONSE_CONNECTION_FAILED'),{safeCode:'RESPONSE_CONNECTION_FAILED'})));
    });
    timer=setTimeout(()=>req.destroy(Object.assign(new Error('REQUEST_TIMEOUT'),{safeCode:'REQUEST_TIMEOUT'})),timeoutMs);timer.unref();
    req.on('error',error=>finish(reject,Object.assign(new Error('REQUEST_CONNECTION_FAILED'),{safeCode:error.safeCode||'REQUEST_CONNECTION_FAILED'})));
    req.end(bytes);
  });
  const form=(origin,path,data,headers)=>send(origin,path,{method:'POST',format:'application/x-www-form-urlencoded',data,headers});
  const rpc=async(origin,method,params={})=>{
    const response=await send(origin,'/firecrawl/mcp',{method:'POST',data:{jsonrpc:'2.0',id:rpcId++,method,params},headers:{Authorization:`Bearer ${access}`,'MCP-Protocol-Version':'2025-11-25'},timeoutMs:75000});
    must(response.status===200&&response.body?.jsonrpc==='2.0'&&!response.body.error&&response.body.result,'MCP_REQUEST_FAILED');return response.body.result;
  };
  const unpack=result=>{
    must(!result.isError,'LOCAL_TOOL_FAILED');
    if(result.structuredContent&&typeof result.structuredContent==='object')return result.structuredContent;
    for(const block of result.content||[])if(block.type==='text'){try{return JSON.parse(block.text);}catch{}}
    fail('LOCAL_TOOL_JSON_MISSING');
  };
  try{
    const registered=await send(PUBLIC,'/firecrawl/oauth/register',{method:'POST',data:{client_name:'Private concurrency boundary diagnostic',redirect_uris:[CALLBACK],grant_types:['authorization_code','refresh_token'],response_types:['code'],token_endpoint_auth_method:'none',scope:SCOPE}});
    must(registered.status===201&&/^[A-Za-z0-9_-]{43}$/.test(registered.body?.client_id||'')&&registered.body.token_endpoint_auth_method==='none'&&!registered.body.client_secret,'PUBLIC_CLIENT_REGISTRATION_FAILED');
    clientId=registered.body.client_id;
    const verifier=randomBytes(32).toString('base64url'),state=randomBytes(24).toString('base64url');
    const query=new URLSearchParams({client_id:clientId,redirect_uri:CALLBACK,response_type:'code',resource:RESOURCE,scope:SCOPE,code_challenge_method:'S256',code_challenge:b64hash(verifier),state});
    const page=await send(PUBLIC,`/firecrawl/oauth/authorize?${query}`);must(page.status===200,'AUTHORIZE_PAGE_UNAVAILABLE');
    const cookie=page.headers['set-cookie']?.[0]?.split(';')[0],csrf=page.text.match(/name="csrf" value="([A-Za-z0-9_-]+)"/)?.[1];
    must(cookie&&csrf&&/Secure; HttpOnly; SameSite=Lax/.test(page.headers['set-cookie'][0]),'CONSENT_COOKIE_OR_CSRF_MISSING');
    const approved=await form(PUBLIC,'/firecrawl/oauth/authorize',{csrf,password,decision:'approve'},{Cookie:cookie,Origin:PUBLIC});
    must(approved.status===302&&typeof approved.headers.location==='string','OWNER_CONSENT_FAILED');
    const target=new URL(approved.headers.location);must(`${target.origin}${target.pathname}`===CALLBACK&&target.searchParams.get('state')===state&&target.searchParams.get('iss')===ISSUER&&!target.searchParams.has('access_token'),'CALLBACK_BINDING_FAILED');
    const code=target.searchParams.get('code');must(typeof code==='string'&&/^[A-Za-z0-9_-]{43}$/.test(code),'AUTHORIZATION_CODE_MISSING');
    // Callback URL is inspected only, never requested.
    const tokens=await form(PUBLIC,'/firecrawl/oauth/token',{grant_type:'authorization_code',client_id:clientId,redirect_uri:CALLBACK,resource:RESOURCE,code,code_verifier:verifier});
    must(tokens.status===200&&tokens.body?.scope===SCOPE&&tokens.body.token_type==='Bearer'&&tokens.body.expires_in===3600&&/^[A-Za-z0-9_-]{43}$/.test(tokens.body?.access_token||'')&&/^[A-Za-z0-9_-]{43}$/.test(tokens.body?.refresh_token||''),'CODE_EXCHANGE_FAILED');
    access=tokens.body.access_token;grants.push(tokens.body.refresh_token);
    report.auth={freshTestClient:true,scope:SCOPE,pkceS256:true,ownerConsent:true,callbackFollowed:false,existingAccountConnectionChanged:false};
    for(const origin of[PUBLIC,LOOPBACK]){
      const initialized=await rpc(origin,'initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'private-concurrency-boundary',version:'1.0'}});
      must(initialized.serverInfo?.name==='local-web-crawler-remote'&&initialized.capabilities?.tools,'MCP_INITIALIZATION_INVALID');
    }
    const origins=[[PUBLIC,LOOPBACK],[LOOPBACK,PUBLIC]];
    for(let round=0;round<origins.length;round++)for(const origin of origins[round]){
      const started=Date.now(),phase={round:round+1,transport:origin===PUBLIC?'public-https':'loopback-http',startedAt:new Date(started).toISOString(),requestedConcurrency:4,calls:[]};
      phase.calls=await Promise.all(calls.map(async entry=>{
        const began=Date.now(),record={requestId:entry.requestId,url:entry.args.url,arguments:entry.args,argumentsSha256Canonical:entry.sha256,startedAt:new Date(began).toISOString()};
        try{
          const result=await rpc(origin,'tools/call',{name:'firecrawl_scrape',arguments:structuredClone(entry.args)}),value=unpack(result),doc=value.data&&typeof value.data==='object'?value.data:value;
          const markdown=doc.markdown;must(typeof markdown==='string'&&markdown.length>100,'MARKDOWN_MISSING');
          const checks=entry.anchors.map(anchor=>({anchor,present:markdown.includes(anchor)}));
          const metadata=doc.metadata||{};must(metadata.statusCode===200,'TARGET_HTTP_NOT_200');must(checks.every(check=>check.present),'CONTENT_ANCHOR_MISSING');must(metadata.localContentCheck?.status!=='incomplete','CONTENT_MARKED_INCOMPLETE');
          Object.assign(record,{status:'passed',targetHttpStatus:metadata.statusCode,markdownCharacters:markdown.length,markdownSha256:sha(markdown),anchors:checks,gateway:toolTiming(result._meta?.localGateway),proxy:toolTiming(result._meta?.localExecution)});
        }catch(error){Object.assign(record,{status:'failed',error:safeCode(error)});}
        record.elapsedMs=Date.now()-began;return record;
      }));
      const finished=Date.now();phase.finishedAt=new Date(finished).toISOString();phase.elapsedMs=finished-started;phase.passed=phase.calls.filter(call=>call.status==='passed').length;
      phase.gatewayIngress=ingressSummary(ingressRecords(started,finished));phase.gatewayCorrelationCountMatches=phase.gatewayIngress.records===phase.calls.length;
      report.phases.push(phase);process.stdout.write(JSON.stringify({phaseComplete:true,round:phase.round,transport:phase.transport,passed:phase.passed,total:4,elapsedMs:phase.elapsedMs,gatewayIngressPeak:phase.gatewayIngress.maxIngressIntervalsInFlight,gatewayActivePeak:phase.gatewayIngress.maxActiveCalls})+'\n');
    }
  }catch(error){report.error=safeCode(error);}
  finally{
    let cleaned=grants.length===1;
    for(const token of grants){try{if((await form(LOOPBACK,'/firecrawl/oauth/revoke',{client_id:clientId,token})).status!==200)cleaned=false;}catch{cleaned=false;}}
    if(cleaned&&access){try{const denied=await send(LOOPBACK,'/firecrawl/mcp',{method:'POST',data:{jsonrpc:'2.0',id:rpcId++,method:'tools/list',params:{}},headers:{Authorization:`Bearer ${access}`,'MCP-Protocol-Version':'2025-11-25'}});cleaned=denied.status===401;}catch{cleaned=false;}}
    report.testCredentialsRevoked=cleaned;agents.http.destroy();agents.https.destroy();
  }
  report.finishedAt=new Date().toISOString();report.scrapesCompleted=report.phases.flatMap(p=>p.calls).length;report.contentChecksPassed=report.phases.flatMap(p=>p.calls).filter(call=>call.status==='passed').length;
  report.status=!report.error&&report.testCredentialsRevoked&&report.scrapesCompleted===16&&report.contentChecksPassed===16?'passed':'failed';
  mkdirSync(WORK,{recursive:true,mode:0o700});
  const output=join(WORK,'direct-authenticated-overlap-result.json');writeFileSync(output,JSON.stringify(report,null,2)+'\n',{mode:0o600});chmodSync(output,0o600);
  process.stdout.write(JSON.stringify({status:report.status,scrapesCompleted:report.scrapesCompleted,contentChecksPassed:report.contentChecksPassed,testCredentialsRevoked:report.testCredentialsRevoked,report:output})+'\n');
  return report;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  run().then(report=>{if(report.status!=='passed')process.exitCode=1;}).catch(error=>{process.stderr.write(JSON.stringify({status:'failed',error:safeCode(error)})+'\n');process.exitCode=1;});
}
