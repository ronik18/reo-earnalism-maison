"""Bind reviewed assets and shot replacements to v3.1. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-30.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts31')
work=Path('sessions/v31')
for k,f in [('mineral31','mineral31.cpp'),('fresh31','fresh31.cpp')]+[(x,x+'.py') for x in ('winter31','field31','fracture31','overturn31','coda31','plan31')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[27,29,30,39,40,53,58,59,60]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 s.update(assets=r['assets'],overlay_generator='winter31' if n in (27,29,30,60) else 'overturn31' if n in (39,40) else 'fracture31',texts=[],source='footage' if n in (27,29,60) else '3d')
S[29].update(offset=12,second_offset=8)
S[30].update(offset=0,second_offset=8)
S[39].update(offset=0)
S[40].update(offset=244/24)
for n in (53,58,59):S[n].update(offset=0,texture_seconds=1 if n==53 else 54)
def label(n,line,d=None):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d/24 if d else S[n]['seconds'],cap_px=38))
for n in (27,29,30):
 for x in ['Model   /   Freezing' if n==30 else 'Model   /   Cooling','Fresh water','Sea water']:label(n,x)
label(29,'Below 4 °C')
label(29,'4 °C',200)
label(30,'Ice',169)
label(30,'Liquid below',126)
label(30,'Liquid at 0 °C')
for n in (39,40):
 for x in ['Model   /   North Atlantic','South','North']:label(n,x)
label(39,'Warm surface flow')
label(39,'Cold deep return',159)
label(40,'Net heat north')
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
label(60,'Could the sea lose all its salt?')
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-31.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-31.json'],check=True)
