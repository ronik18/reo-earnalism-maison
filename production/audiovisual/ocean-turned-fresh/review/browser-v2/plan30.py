"""Bind reviewed assets and shot replacements to v3.0. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-29.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts30')
work=Path('sessions/v30')
for k,f in [('hull30','hull30.cpp'),('hull30py','hull30.py'),('mineral30','mineral30.cpp')]+[(x,x+'.py') for x in ('draft30','field30','weather30','coda30','plan30')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[6,7,10,21,22,28,53,58,59,60]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 s.update(assets=r['assets'],overlay_generator='hull30py' if n in (6,7) else 'draft30' if n==10 else 'field30' if n in (21,22) else 'weather30')
 if n in (6,7):s['texts'].pop()
 elif n not in (21,22):s['texts']=[]
for n,o in [(21,19.35),(22,2.95)]:S[n].update(offset=o,speed=.61)
def label(n,line,d=None):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d/24 if d else S[n]['seconds'],cap_px=40))
label(10,'Model   10 m   →   10.25 m')
label(10,'+25 cm')
label(28,'Today   /   Fresh water')
label(28,'Densest near 4 °C',179)
label(53,'Today')
label(53,'Weak acid')
label(53,'Minerals change',114)
for n,f in [(53,196),(58,126),(59,78)]:label(n,'Model   /   Rock fracture',f)
label(58,'Today   /   Salty ocean')
label(58,'Seawater seeps in',126)
label(58,'Heat and reaction',71)
for l in ['Today   /   Salty ocean','Ions into water','Ions into rock']:label(59,l,78)
for l in ['Thought experiment','Imagine midnight again','What if all salt vanished?']:label(59,l,77)
label(60,'Today   /   Under ice')
label(60,'Can freezing remove all the salt?')
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-30.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-30.json'],check=True)
