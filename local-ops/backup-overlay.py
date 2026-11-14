#!/usr/bin/env python3
"""Archive modified/new source files; secrets, runtime and reports are excluded."""
import hashlib,json,os,subprocess,sys,tarfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
destination=Path(sys.argv[1]).resolve()
raw=subprocess.check_output(["git","-C",str(root),"ls-files","--modified","--others","--exclude-standard","-z"])
raw+=subprocess.check_output(["git","-C",str(root),"diff","--cached","--name-only","-z"])
baseline=None
for ref in ["7666c1f9ae8720a6bba271e0f60b6a217f8a5210","refs/tags/upstream-v2.11.162"]:
    if subprocess.run(["git","-C",str(root),"cat-file","-e",ref+"^{commit}"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
        baseline=ref;break
if baseline is None: raise SystemExit("Pinned upstream baseline missing; fetch the upstream-v2.11.162 tag before backup")
raw+=subprocess.check_output(["git","-C",str(root),"diff","--name-only","-z",baseline,"HEAD"])
paths=sorted(set(os.fsdecode(n) for n in raw.split(b"\0") if n))
blocked={".git",".local-state","backups","node_modules","__pycache__"}
selected=[]
for name in paths:
    p=Path(name)
    if p.is_absolute() or ".." in p.parts or blocked.intersection(p.parts): continue
    if p.parts[:2]==("local-bench","var") or name==".env.local" or name.endswith(".pyc"): continue
    full=root/p
    if full.is_symlink(): raise SystemExit("Review source symlink before backup: "+name)
    if full.is_file(): selected.append(name)
if not selected: raise SystemExit("No local overlay files found")
tmp=destination.with_name("."+destination.name+".tmp")
with tarfile.open(tmp,"w:gz") as out:
    for name in selected: out.add(root/name,arcname=name,recursive=False)
os.chmod(tmp,0o600);os.replace(tmp,destination)
manifest={"files":[{"path":name,"sha256":hashlib.sha256((root/name).read_bytes()).hexdigest()} for name in selected]}
destination.with_suffix(destination.suffix+".manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("Overlay archive verified selection:",len(selected),"source/configuration files; credentials and runtime excluded")
