"""Bounded manual monitoring and local API tools; no cloud or scheduler."""
import contextlib, datetime as dt, difflib, fcntl, hashlib, ipaddress, json, os
import re, sqlite3, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
API = 'http://127.0.0.1:3012'
class LocalToolError(Exception): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise LocalToolError('Unexpected local API redirect refused')
def local_request(method, path, payload=None, timeout=20):
    if not path.startswith('/') or path.startswith('//'):
        raise LocalToolError('Invalid local API path')
    installation=Path(__file__).resolve().parents[1]/'runtime/installation.json'
    if installation.is_file():
        trace=Path(json.loads(installation.read_text())['checkout'])/'.local-state/mcp/requests.jsonl'
        with trace.open('a') as log: log.write(json.dumps({'time':dt.datetime.now(dt.timezone.utc).isoformat(),'transport':'python-local','url':API+path})+'\n')
        os.chmod(trace,0o600)
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={'Content-Type': 'application/json'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(req, timeout=timeout) as response:
            body = response.read(2*1024*1024+1)
    except urllib.error.HTTPError as exc:
        raise LocalToolError('Local API returned HTTP ' + str(exc.code)) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LocalToolError('Cannot reach local Firecrawl API at ' + API) from exc
    if len(body) > 2*1024*1024: raise LocalToolError('Local response exceeds two MiB limit')
    try: return json.loads(body)
    except (ValueError, UnicodeDecodeError) as exc:
        raise LocalToolError('Local API returned non-JSON content') from exc

def definition(name, description, props=None, required=None, readonly=True, destructive=False):
    schema = {'type':'object','properties':props or {},'additionalProperties':False}
    if required: schema['required'] = required
    return {'name':name,'description':description,'inputSchema':schema,
            'annotations':{'readOnlyHint':readonly,'destructiveHint':destructive,'openWorldHint':False}}
ID={'type':'string','minLength':1,'maxLength':80}
NAME={'type':'string','minLength':1,'maxLength':120}
URLS={'type':'array','minItems':1,'maxItems':5,'items':{'type':'string','maxLength':2048}}
SELECTORS={'type':'array','minItems':1,'maxItems':10,'items':{'type':'object','properties':{'selector':{'type':'string','minLength':1,'maxLength':500},'attribute':{'type':'string','minLength':1,'maxLength':80}},'required':['selector','attribute'],'additionalProperties':False}}
PAGE={'limit':{'type':'integer','minimum':1,'maximum':50,'default':20},
      'offset':{'type':'integer','minimum':0,'maximum':100000,'default':0}}
LOCAL_TOOLS=[
 definition('local_web_capabilities','Report verified local capabilities and unavailable providers. No network request.'),
 definition('local_web_status','Check fixed local API readiness. Does not start services.'),
 definition('local_web_attributes','Extract one to ten CSS-selected attributes from one public URL through the local API. Returns attributes and metadata only.',{'url':{'type':'string','minLength':1,'maxLength':2048},'selectors':SELECTORS},['url','selectors']),
 definition('local_web_batch_scrape','Scrape one to five public URLs sequentially through the local API. Returns bounded Markdown per page with explicit truncation and partial errors; this is not an asynchronous batch job.',{'urls':URLS},['urls']),
 definition('local_web_monitor_create','Save a manual monitor for one to five public URLs. Creates no schedule or notifications.',{'name':NAME,'urls':URLS},['name','urls'],False),
 definition('local_web_monitor_list','List saved local monitors.',PAGE),
 definition('local_web_monitor_get','Read a monitor and latest check.',{'id':ID},['id']),
 definition('local_web_monitor_update','Change name, URLs or active flag; does not schedule checks.',{'id':ID,'name':NAME,'urls':URLS,'active':{'type':'boolean'}},['id'],False),
 definition('local_web_monitor_run','Manually check up to five pages sequentially. Compare hashes and short excerpts; retain no full bodies. No LLM judging or notifications.',{'id':ID},['id'],False),
 definition('local_web_monitor_delete','Permanently delete a monitor and retained history.',{'id':ID},['id'],False,True),
 definition('local_web_monitor_checks','List bounded check history.',{'id':ID,**PAGE},['id']),
 definition('local_web_monitor_check','Read one retained check.',{'id':ID,'checkId':ID},['id','checkId'])]
LOCAL_NAMES={t['name'] for t in LOCAL_TOOLS}
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def name_value(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=120:
        raise LocalToolError('Name must contain one to 120 characters')
    return value.strip()
def urls_value(value):
    if not isinstance(value,list) or not 1<=len(value)<=5: raise LocalToolError('Supply one to five public URLs')
    result=[]
    for raw in value:
        if not isinstance(raw,str) or not 1<=len(raw)<=2048 or any(ord(c)<32 for c in raw):
            raise LocalToolError('Invalid URL string')
        try:
            p=urllib.parse.urlsplit(raw); port=p.port
            if p.scheme not in {'http','https'} or not p.hostname or p.username or p.password or (port is not None and not 1<=port<=65535): raise ValueError()
            host=p.hostname.lower().rstrip('.')
            if host=='localhost' or host.endswith(('.localhost','.local','.internal','.test')): raise ValueError()
            try:
                address=ipaddress.ip_address(host)
                if not address.is_global: raise ValueError()
            except ValueError as exc:
                if re.fullmatch(r'[0-9a-fA-F:.]+',host): raise ValueError() from exc
            url=urllib.parse.urlunsplit((p.scheme,p.netloc,p.path or '/',p.query,''))
        except ValueError as exc: raise LocalToolError('Supply public HTTP(S) URLs without credentials or private hosts') from exc
        if url not in result: result.append(url)
    return result

def pagination(args):
    limit,offset=args.get('limit',20),args.get('offset',0)
    if type(limit) is not int or not 1<=limit<=50 or type(offset) is not int or not 0<=offset<=100000: raise LocalToolError('Invalid pagination bounds')
    return limit,offset
class LocalTools:
    def __init__(self,state_root,capabilities,request=local_request):
        self.root=Path(state_root);self.caps=capabilities;self.request=request
    def database(self):
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        path=self.root/'monitors.sqlite3';db=sqlite3.connect(path,timeout=5)
        os.chmod(path,0o600);db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON')
        db.executescript('''CREATE TABLE IF NOT EXISTS monitors(id TEXT PRIMARY KEY,name TEXT NOT NULL,urls TEXT NOT NULL,active INTEGER NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checks(id TEXT PRIMARY KEY,monitor_id TEXT NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,created_at TEXT NOT NULL,status TEXT NOT NULL,summary TEXT NOT NULL,pages TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS checks_by_monitor ON checks(monitor_id,created_at DESC);
CREATE TABLE IF NOT EXISTS snapshots(monitor_id TEXT NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,url TEXT NOT NULL,hash TEXT NOT NULL,excerpt TEXT NOT NULL,PRIMARY KEY(monitor_id,url));''')
        return db
    @contextlib.contextmanager
    def locked(self):
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        with (self.root/'monitor-operation.lock').open('a') as lock:
            os.chmod(lock.name,0o600)
            try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc: raise LocalToolError('Another monitor operation is running; retry later') from exc
            try: yield
            finally: fcntl.flock(lock,fcntl.LOCK_UN)
    def monitor(self,db,identifier):
        if not isinstance(identifier,str) or not 1<=len(identifier)<=80: raise LocalToolError('Invalid monitor ID')
        row=db.execute('SELECT * FROM monitors WHERE id=?',(identifier,)).fetchone()
        if row is None: raise LocalToolError('Local monitor not found')
        m=dict(row);m['urls']=json.loads(m['urls']);m['active']=bool(m['active']);m.update(schedule=None,notifications='none')
        latest=db.execute('SELECT id,created_at,status,summary FROM checks WHERE monitor_id=? ORDER BY created_at DESC LIMIT 1',(identifier,)).fetchone()
        if latest: m['latest_check']={**dict(latest),'summary':json.loads(latest['summary'])}
        return m
    def call(self,name,args):
        if name not in LOCAL_NAMES or not isinstance(args,dict): raise LocalToolError('Unknown tool or arguments')
        schema=next(t for t in LOCAL_TOOLS if t['name']==name)['inputSchema']
        if set(args)-set(schema['properties']): raise LocalToolError('Unknown parameter; schedules, email and webhooks are unsupported')
        if any(k not in args for k in schema.get('required',[])): raise LocalToolError('Required parameter missing')
        if name=='local_web_capabilities': return {'api_url':API,'official_mcp_version':'3.36.1','capabilities':self.caps,'local_tools':sorted(LOCAL_NAMES),'execution':'local desktop only','cloud_fallback':False}
        if name=='local_web_status':
            try: return {'api_url':API,'ready':True,'readiness':self.request('GET','/v0/health/readiness',timeout=5),'cloud_fallback':False}
            except LocalToolError as exc: return {'api_url':API,'ready':False,'error':str(exc),'cloud_fallback':False}
        if name=='local_web_attributes': return self.attributes(args)
        if name=='local_web_batch_scrape': return self.batch_scrape(args)
        if name=='local_web_monitor_run': return self.run(args['id'])
        mutation=name in {'local_web_monitor_create','local_web_monitor_update','local_web_monitor_delete'}
        with self.locked() if mutation else contextlib.nullcontext():
            with contextlib.closing(self.database()) as db, db:
                if name=='local_web_monitor_create':
                    if db.execute('SELECT COUNT(*) FROM monitors').fetchone()[0]>=50: raise LocalToolError('Limit of 50 monitors reached')
                    identifier,stamp=uuid.uuid4().hex,now()
                    db.execute('INSERT INTO monitors VALUES(?,?,?,?,?,?)',(identifier,name_value(args['name']),json.dumps(urls_value(args['urls'])),1,stamp,stamp))
                    return self.monitor(db,identifier)
                if name=='local_web_monitor_list':
                    limit,offset=pagination(args);ids=[r[0] for r in db.execute('SELECT id FROM monitors ORDER BY created_at DESC LIMIT ? OFFSET ?',(limit,offset))]
                    return {'monitors':[self.monitor(db,i) for i in ids],'total':db.execute('SELECT COUNT(*) FROM monitors').fetchone()[0],'limit':limit,'offset':offset}
                m=self.monitor(db,args['id'])
                if name=='local_web_monitor_get': return m
                if name=='local_web_monitor_delete':
                    db.execute('DELETE FROM monitors WHERE id=?',(m['id'],));return {'id':m['id'],'deleted':True}
                if name=='local_web_monitor_update':
                    if set(args)=={'id'}: raise LocalToolError('Supply a change')
                    if 'active' in args and type(args['active']) is not bool: raise LocalToolError('active must be boolean')
                    m['name']=name_value(args.get('name',m['name']));m['urls']=urls_value(args.get('urls',m['urls']));m['active']=args.get('active',m['active'])
                    db.execute('UPDATE monitors SET name=?,urls=?,active=?,updated_at=? WHERE id=?',(m['name'],json.dumps(m['urls']),int(m['active']),now(),m['id']))
                    for row in db.execute('SELECT url FROM snapshots WHERE monitor_id=?',(m['id'],)).fetchall():
                        if row[0] not in m['urls']: db.execute('DELETE FROM snapshots WHERE monitor_id=? AND url=?',(m['id'],row[0]))
                    return self.monitor(db,m['id'])
                if name=='local_web_monitor_checks':
                    limit,offset=pagination(args);rows=db.execute('SELECT id,created_at,status,summary FROM checks WHERE monitor_id=? ORDER BY created_at DESC LIMIT ? OFFSET ?',(m['id'],limit,offset))
                    return {'id':m['id'],'checks':[{**dict(r),'summary':json.loads(r['summary'])} for r in rows],'limit':limit,'offset':offset,'retention':50}
                if name=='local_web_monitor_check':
                    if not isinstance(args['checkId'],str) or not 1<=len(args['checkId'])<=80: raise LocalToolError('Invalid check ID')
                    row=db.execute('SELECT * FROM checks WHERE monitor_id=? AND id=?',(m['id'],args['checkId'])).fetchone()
                    if row is None: raise LocalToolError('Local check not found')
                    return {**dict(row),'summary':json.loads(row['summary']),'pages':json.loads(row['pages'])}
        raise LocalToolError('Unsupported operation')
    def attributes(self,args):
        url=urls_value([args['url']])[0]
        selectors=args['selectors']
        if not isinstance(selectors,list) or not 1<=len(selectors)<=10:
            raise LocalToolError('Supply one to ten selector/attribute pairs')
        checked=[]
        for pair in selectors:
            if not isinstance(pair,dict) or set(pair)!={'selector','attribute'}:
                raise LocalToolError('Each selector requires exactly selector and attribute')
            for key,limit in [('selector',500),('attribute',80)]:
                value=pair[key]
                if not isinstance(value,str) or not 1<=len(value)<=limit or not value.strip() or any(ord(c)<32 for c in value):
                    raise LocalToolError('Invalid '+key+' value')
            checked.append({'selector':pair['selector'],'attribute':pair['attribute']})
        result=self.request('POST','/v2/scrape',{'url':url,'formats':[{'type':'attributes','selectors':checked}],'maxAge':0,'timeout':15000},timeout=20)
        if not isinstance(result,dict) or result.get('success') is not True:
            raise LocalToolError('Local attribute scrape failed')
        doc=result.get('data')
        if not isinstance(doc,dict) or not isinstance(doc.get('attributes'),list):
            raise LocalToolError('Local API returned no attributes list')
        metadata=doc.get('metadata',{})
        if not isinstance(metadata,dict): raise LocalToolError('Local API returned invalid metadata')
        return {'attributes':doc['attributes'],'metadata':metadata}
    def batch_scrape(self,args):
        urls=urls_value(args['urls']);documents=[]
        for url in urls:
            try:
                result=self.request('POST','/v2/scrape',{'url':url,'formats':['markdown'],'onlyMainContent':True,'maxAge':0,'timeout':15000},timeout=20)
                if not isinstance(result,dict) or result.get('success') is not True:
                    raise LocalToolError('Local scrape failed')
                doc=result.get('data');markdown=doc.get('markdown') if isinstance(doc,dict) else None
                if not isinstance(markdown,str) or not markdown.strip(): raise LocalToolError('No useful Markdown returned')
                documents.append({'url':url,'status':'completed','markdown':markdown[:100000],'characters':len(markdown),'truncated':len(markdown)>100000})
            except (LocalToolError,ValueError,TypeError,KeyError,TimeoutError,OSError) as exc:
                documents.append({'url':url,'status':'error','error':str(exc)[:300]})
        completed=sum(d['status']=='completed' for d in documents)
        return {'status':'completed' if completed==len(documents) else 'partial' if completed else 'failed','execution':'sequential local scrapes','documents':documents,'completed':completed,'failed':len(documents)-completed,'cloud_fallback':False}
    def run(self,identifier):
        with self.locked(),contextlib.closing(self.database()) as db:
            m=self.monitor(db,identifier)
            if not m['active']: raise LocalToolError('Monitor paused')
            pages=[];snapshots=[]
            for url in m['urls']:
                try:
                    result=self.request('POST','/v2/scrape',{'url':url,'formats':['markdown'],'onlyMainContent':True,'maxAge':0,'timeout':15000},timeout=20)
                    if not isinstance(result,dict) or result.get('success') is False: raise LocalToolError('Local scrape failed')
                    doc=result.get('data',result);markdown=doc.get('markdown') if isinstance(doc,dict) else None
                    if not isinstance(markdown,str) or not markdown.strip(): raise LocalToolError('No useful Markdown returned')
                    if len(markdown)>500000: raise LocalToolError('Page exceeds 500000-character monitor limit')
                    normalized=re.sub(r'\s+',' ',markdown).strip();digest=hashlib.sha256(normalized.encode()).hexdigest();excerpt=normalized[:400]
                    previous=db.execute('SELECT hash,excerpt FROM snapshots WHERE monitor_id=? AND url=?',(identifier,url)).fetchone()
                    state='new' if previous is None else 'same' if previous['hash']==digest else 'changed'
                    page={'url':url,'status':state,'sha256':digest,'excerpt':excerpt,'characters':len(markdown)}
                    if previous is not None and state=='changed':
                        page['excerpt_diff']='\n'.join(difflib.unified_diff([previous['excerpt']],[excerpt],fromfile='previous excerpt',tofile='current excerpt',lineterm=''))[:1200]
                        page['diff_scope']='First 400 normalized characters; hash changes may occur beyond excerpt'
                    pages.append(page);snapshots.append((identifier,url,digest,excerpt))
                except (LocalToolError,ValueError,TypeError,KeyError) as exc: pages.append({'url':url,'status':'error','error':str(exc)[:300]})
            summary={s:sum(p['status']==s for p in pages) for s in ['new','same','changed','error']}
            status='completed' if not summary['error'] else 'failed' if summary['error']==len(pages) else 'partial'
            check_id,stamp=uuid.uuid4().hex,now()
            with db:
                db.executemany('INSERT OR REPLACE INTO snapshots VALUES(?,?,?,?)',snapshots)
                db.execute('INSERT INTO checks VALUES(?,?,?,?,?,?)',(check_id,identifier,stamp,status,json.dumps(summary),json.dumps(pages)))
                db.execute('DELETE FROM checks WHERE monitor_id=? AND id NOT IN (SELECT id FROM checks WHERE monitor_id=? ORDER BY created_at DESC LIMIT 50)',(identifier,identifier))
            return {'id':identifier,'checkId':check_id,'created_at':stamp,'status':status,'summary':summary,'pages':pages,'retention':50,'schedule':None,'notifications':'none'}
