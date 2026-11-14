#!/usr/bin/env python3
"""Review/apply a narrow Firecrawl ingress prefix without changing other routes."""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STATE=ROOT/'.local-state/remote-gateway';CONFIG=Path.home()/'.cloudflared/config.yml'
BLOCK='''  # Authenticated Firecrawl gateway; specific routes precede the existing apex.
  - hostname: dharmeshprataps.world
    path: ^/firecrawl(/.*)?$
    service: http://127.0.0.1:3013
  - hostname: dharmeshprataps.world
    path: ^/\\.well-known/oauth-(protected-resource/firecrawl/mcp|authorization-server/firecrawl/oauth)$
    service: http://127.0.0.1:3013
'''
def atomic(path,data):
 handle,tmp=tempfile.mkstemp(prefix='.'+path.name,dir=path.parent)
 try:
  with os.fdopen(handle,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(tmp,0o600);os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def validate(path):
 p=subprocess.run(['/opt/homebrew/bin/cloudflared','tunnel','--config',str(path),'ingress','validate'],capture_output=True,text=True)
 if p.returncode:raise RuntimeError('Cloudflare ingress validation failed; no route applied')
def restart():
 subprocess.run(['/bin/launchctl','kickstart','-k',f'gui/{os.getuid()}/world.dharmeshprataps.cloudflared'],check=True,capture_output=True)
def main():
 os.umask(0o077);ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','apply','rollback']);args=ap.parse_args()
 STATE.mkdir(parents=True,exist_ok=True,mode=0o700);backup=STATE/'cloudflared-before.yml';candidate=STATE/'cloudflared-candidate.yml'
 if args.action=='prepare':
  original=CONFIG.read_bytes();text=original.decode()
  assert '127.0.0.1:3013'not in text,'Gateway ingress already exists; inspect before changing'
  assert text.count('\ningress:\n')==1,'Unexpected tunnel layout'
  assert 'hostname: privacy.dharmeshprataps.world\n    service: http://127.0.0.1:3002'in text,'Privacy route differs from reviewed baseline'
  if backup.exists():assert backup.read_bytes()==original,'Existing rollback snapshot differs; review before replacing it'
  else:atomic(backup,original)
  merged=text.replace('\ningress:\n','\ningress:\n'+BLOCK,1).encode();atomic(candidate,merged);validate(candidate)
  assert merged.decode().replace(BLOCK,'',1)==text
  print(json.dumps({'review':'passed','new_gateway':'127.0.0.1:3013','new_paths':['/firecrawl/*','path-specific OAuth metadata'],'other_routes':'byte-for-byte preserved','applied':False}))
 elif args.action=='apply':
  assert CONFIG.read_bytes()==backup.read_bytes(),'Tunnel configuration changed after review'
  validate(candidate);atomic(CONFIG,candidate.read_bytes())
  try:validate(CONFIG);restart()
  except Exception:atomic(CONFIG,backup.read_bytes());restart();raise
  print(json.dumps({'route':'applied','other_routes':'preserved','rollback_snapshot':str(backup)}))
 else:
  assert CONFIG.read_bytes()==candidate.read_bytes(),'Tunnel configuration changed after this deployment; review before rollback'
  atomic(CONFIG,backup.read_bytes());validate(CONFIG);restart();print('Firecrawl public routes removed; original routes restored')
if __name__=='__main__':main()
