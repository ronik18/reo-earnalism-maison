"""Bind reviewed assets and shot replacements to v3.2. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-31.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts32')
work=Path('sessions/v32')
for k,f in [('mineral32','mineral32.cpp')]+[(x,x+'.py') for x in ('layers32','field32','fracture32','harbor32','pulse32','plan32','pancheck32','tracking32')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[5,29,30,53,58,59,60,68]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 s.update(assets=r['assets'],overlay_generator='layers32' if n in (29,30) else 'tracking32' if n in (5,68) else 'harbor32' if n==60 else 'fracture32',texts=[])
S[5].update(offset=49.15,source_frames=92,retime='track5.json')
S[68].update(offset=45.12,source_frames=48,retime='track68.json')
S[30].update(offset=8)
def label(n,line,d=None):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d/24 if d else S[n]['seconds'],cap_px=38))
label(5,'Today')
label(5,'Displacement')
label(68,'Today')
for n in (29,30):
 for x in ['Model   /   Freezing' if n==30 else 'Model   /   Cooling','Fresh water','Sea water']:label(n,x)
label(29,'Below 4 °C')
label(29,'4 °C',220)
label(30,'Ice',170)
label(30,'Liquid',126)
label(30,'Liquid at 0 °C')
for n in (58,59):label(n,'Dots = ions')
label(53,'Model   /   Rock on land')
label(53,'Rainwater',86)
label(53,'Weak acid',110)
label(53,'Minerals change',110)
for n in (58,59):label(n,'Model   /   Ocean floor')
label(58,'Seawater',92)
label(58,'Heat and reaction',80)
label(59,'Ions into water',62)
label(59,'Ions into rock',93)
label(60,'Today   /   Under ice')
label(60,'Can freezing remove all the salt?')
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-32.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-32.json'],check=True)
