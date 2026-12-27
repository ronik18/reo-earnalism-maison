"""Bind reviewed assets and shot replacements to v3.3. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-32.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts33')
work=Path('sessions/v33')
for k,f in [(x,x+'.py') for x in ('field33','examples33','fracture33','mux33','plan33')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[5,17,58]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 s.update(assets=r['assets'],overlay_generator='examples33' if n!=58 else 'fracture33',texts=[])
S[5].pop('speed',None)
def label(n,line,d=None):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d/24 if d else S[n]['seconds'],cap_px=38))
label(5,'Today')
label(5,'Displacement')
label(5,'Hull')
label(17,'Today   /   Another fish')
label(17,'Batfish')
label(58,'Dots = ions')
label(58,'Model   /   Ocean floor')
label(58,'Seawater',92)
label(58,'Heat and reaction',80)
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-33.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-33.json'],check=True)
