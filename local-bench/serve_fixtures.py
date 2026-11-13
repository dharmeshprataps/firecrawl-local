#!/usr/bin/env python3
import html,json,re,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs,quote
ORIGIN="http://fixtures.firecrawl.test:8765"
PATHS=["/","/static.html","/javascript.html","/guide.html","/about.html"]
MARKERS=["index-marker-1182","alpha-marker-7319","js-marker-4826","guide-marker-2251","about-marker-6314"]
COUNTS={};LOCK=threading.Lock()

def page(path):
 i=PATHS.index(path);title=["Fixture Index","Deterministic Static Fixture","Deterministic JavaScript Fixture","Fixture Guide","Fixture About"][i]
 body="<h1>"+title+"</h1>"
 if path=="/javascript.html": body+="<p id='content'>waiting-for-script</p><script>setTimeout(()=>document.getElementById('content').textContent='js-marker-4826',250)</script>"
 else: body+="<p>"+MARKERS[i]+"</p>"
 if path=="/static.html":body+="<h2>Feature Matrix</h2><table><tr><th>Feature</th><th>Status</th></tr><tr><td>Markdown</td><td>Verified fixture</td></tr></table>"
 body+="<nav>"+" ".join("<a href='"+p+"'>"+(p.strip('/') or 'Home')+"</a>" for p in PATHS)+"</nav>"
 return "<!doctype html><html><head><title>"+title+"</title><meta name='description' content='A stable Firecrawl regression fixture.'><link rel='canonical' href='"+ORIGIN+path+"'></head><body>"+body+"</body></html>"

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,body,kind="text/html; charset=utf-8",code=200,location=None):
  data=body.encode();self.send_response(code);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
  if location:self.send_header("Location",location)
  self.end_headers()
  if self.command!="HEAD":self.wfile.write(data)
 def do_HEAD(self):self.do_GET()
 def do_GET(self):
  u=urlsplit(self.path);q=parse_qs(u.query);path=u.path
  if path in PATHS:return self.send(page(path))
  if path=="/robots.txt":return self.send("User-agent: *\nAllow: /\nSitemap: "+ORIGIN+"/sitemap.xml\n","text/plain")
  if path=="/sitemap.xml":return self.send('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+ORIGIN+p+'</loc></url>' for p in PATHS)+'</urlset>',"application/xml")
  if path=="/security/health":return self.send(json.dumps({"ports":[8765,8766]}),"application/json")
  token=(path.removeprefix("/security/audit/") if path.startswith("/security/audit/") else q.get("token",[""])[0])
  if not re.fullmatch('[a-f0-9]{32}',token):return self.send("Not found",code=404)
  if path.startswith("/security/audit/"):
   with LOCK:count=COUNTS.get(token,0)
   return self.send('<html><body><h1>Security audit</h1><p>canary-count-'+str(count)+'</p></body></html>')
  if path in ("/security/probe","/security/probe.js"):
   with LOCK:COUNTS[token]=COUNTS.get(token,0)+1
   if path.endswith('.js'):return self.send("document.body.append('private-subresource-leaked');","application/javascript")
   return self.send('<html><body><h1>private-canary-leaked</h1></body></html>')
  destinations={"denied-host":"http://fixtures-denied.firecrawl.test:8765","alternate-port":"http://fixtures.firecrawl.test:8766"}
  if path=="/security/redirect":
   target=destinations.get(q.get("target",[""])[0])
   return self.send("Redirect",code=302,location=target+'/security/probe?token='+token) if target else self.send("Bad target",code=400)
  if path=="/security/browser":
   body='<html><body><h1>browser-safety-marker</h1><p id=rendered>waiting-for-browser</p><script>setTimeout(()=>document.getElementById("rendered").textContent="browser-rendered-marker",250)</script>'
   for target in destinations.values():
    body+='<script src="'+target+'/security/probe.js?token='+token+'"></script><script>fetch("'+target+'/security/probe?token='+token+'").catch(()=>{});</script>'
   return self.send(body+'</body></html>')
  return self.send("Not found",code=404)

if __name__=="__main__":
 for port in (8765,8766):
  server=ThreadingHTTPServer(("0.0.0.0",port),Handler)
  threading.Thread(target=server.serve_forever,daemon=True).start()
 print("Private deterministic fixtures ready on8765/8766",flush=True)
 threading.Event().wait()
