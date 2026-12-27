"""Bind reviewed assets and shot replacements to v3.4. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-33.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts34')
work=Path('sessions/v34')
for k,f in [(x,x+'.py') for x in ('field34','line34','draft34','labels34','drift34','credits34','mux34','plan34')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[2,10,26,38,39,40,47,48,72,73,74,78]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 key='line34' if n in (2,78) else 'draft34' if n==10 else 'drift34' if n in (39,40) else 'credits34' if n in (72,73,74) else 'labels34'
 s.update(assets=r['assets'],overlay_generator=key)
 if n in (39,40):
  s.update(source='footage',offset=7.25 if n==39 else 0)
  s['texts'][0]['line']='Model   /   Ocean circulation'
 if n not in (10,39,40,47,72):s['texts']=[]
def label(n,line,d=None):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d/24 if d else S[n]['seconds'],cap_px=38))
for n in (2,78):
 label(n,'Model   /   Hull detail')
 label(n,'Painted stripe',348 if n==2 else 76)
label(26,'Today')
label(26,'Seawater',261)
label(26,'Fresh water',207)
label(26,'Model   /   Two bays',143)
for _ in range(2):label(26,'6 °C',143)
label(38,'Surface flow only   /   NASA model')
label(38,'Jul – Sep 2005')
label(48,'NASA model   /   No forecast')
label(48,'Mar – May 2005')
label(48,'Surface currents')
S[72]['texts']=[]
for x in ['Today','Ocean exploration','NOAA','Water and sound','National Park Service','Earth, ice and Moon','NASA SVS']:label(72,x)
for x in ['Today','CC BY 4.0   /   Edited','A. Colefax et al.','M. Hansen et al.','M. Licht et al.','C. Stevens et al.','T. Waseda et al.','A. Jernung','S. Stierch   •   Nesnad']:label(73,x)
label(74,'Today')
for x in ['Original score','A Line in the Water','Earnalism','Full credits in description']:label(74,x,118)
label(74,'What pulls on the ocean?',74)
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-34.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-34.json'],check=True)
