#!/usr/bin/env python3
"""Manage only the reviewed remote gateway launch agent; retain private state."""
import argparse,fcntl,json,os,plistlib,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LABEL='com.localcrawler.remote'
SOURCE=ROOT/'local-ops/schedulers'/f'{LABEL}.plist'
DEST=Path.home()/'Library/LaunchAgents'/SOURCE.name
TARGET=f'gui/{os.getuid()}/{LABEL}'
def call(*args,check=True):
 return subprocess.run(['/bin/launchctl',*args],capture_output=True,text=True,check=check)
def main():
 os.umask(0o077)
 ap=argparse.ArgumentParser();ap.add_argument('action',choices=['install','start','stop','status','uninstall']);args=ap.parse_args()
 guard=None
 if args.action in ['install','start']:
  state=ROOT/'.local-state/remote-gateway';state.mkdir(parents=True,exist_ok=True,mode=0o700)
  guard=(state/'fixture-tests.lock').open('a')
  try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise SystemExit('Fixture tests are running; remote gateway remains stopped')
  boundary=subprocess.run(['/opt/homebrew/bin/node','--input-type=module','-e',"import {assertRuntimeBoundary} from './local-remote/gateway.mjs'; await assertRuntimeBoundary();"],cwd=ROOT,capture_output=True)
  if boundary.returncode:raise SystemExit('Running API and browser must both disable fixture access before gateway startup')
 loaded=call('print',TARGET,check=False).returncode==0
 if args.action=='install':
  config=plistlib.loads(SOURCE.read_bytes())
  assert config['Label']==LABEL and config['WorkingDirectory']==str(ROOT)
  assert config['ProgramArguments']==['/opt/homebrew/bin/node','--max-old-space-size=384',str(ROOT/'local-remote/gateway.mjs')]
  assert all(Path(config[k]).parent==ROOT/'.local-state/remote-gateway' for k in ['StandardOutPath','StandardErrorPath'])
  assert (ROOT/'.local-state/remote-gateway/node_modules/@modelcontextprotocol/server/package.json').is_file(),'Install pinned gateway dependencies first'
  (ROOT/'.local-state/remote-gateway').mkdir(parents=True,exist_ok=True,mode=0o700)
  DEST.parent.mkdir(parents=True,exist_ok=True)
  if loaded:call('bootout',TARGET)
  shutil.copyfile(SOURCE,DEST);DEST.chmod(0o600)
  call('enable',TARGET);call('bootstrap',f'gui/{os.getuid()}',str(DEST))
 elif args.action=='start':
  assert DEST.is_file(),'Install the reviewed launch agent first'
  call('enable',TARGET)
  if not loaded:call('bootstrap',f'gui/{os.getuid()}',str(DEST))
  else:call('kickstart',TARGET)
 elif args.action in ['stop','uninstall']:
  call('disable',TARGET)
  if loaded:call('bootout',TARGET)
  if args.action=='uninstall':DEST.unlink(missing_ok=True)
  print(json.dumps({'gateway':'stopped','private_state':'retained','domain_routes':'retained; use tunnel-route.py rollback to remove'}));return
 current=call('print',TARGET,check=False)
 print(json.dumps({'loaded':current.returncode==0,'running':'state = running' in current.stdout,'label':LABEL,'loopback_port':3013,'owner_password_file':str(ROOT/'.local-state/remote-gateway/auth/owner-password.txt')}))
if __name__=='__main__':main()
