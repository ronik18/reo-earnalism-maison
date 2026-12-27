"""Bind reviewed assets and shot replacements to v3.5. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-34.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts35')
work=Path('sessions/v35')
for k,f in [(x,x+'.py') for x in ('field35','labels35','waterline35','drift35','resolve35','credits35','plan35')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[21,22,26,39,72,73,74,75]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 s.update(assets=r['assets'],overlay_generator='waterline35' if n in (21,22,26) else 'drift35' if n==39 else 'credits35')
S[21].update(offset=6.18,speed=24*1001/30000,lead_in='First 92 frames from nps26-1 at 5 seconds, then trout from camera frame 92 after offset')
S[21]['texts'][0]['seconds']=89/24
S[21]['texts'].append(dict(line='Today   /   Fresh water',words=4,cap_px=38,seconds=92/24))
S[22].update(offset=19.91,speed=24*1001/30000)
S[22].pop('conform',None)
S[26]['texts']=[t for t in S[26]['texts'] if t['line']!='Today']
S[26]['secondary_offset']=8
for t in S[26]['texts']:
 if t['line'].startswith('Model'):t['seconds']=273/24
S[74]['texts']=[]
for x in ['Today','What pulls on the ocean?','Original score   /   Earnalism','A Line in the Water']:
 S[74]['texts'].append(dict(line=x,words=len(x.split()),cap_px=38,seconds=4))
for n,d,off in [(72,5,6),(73,7,11),(74,4,10),(75,4,70)]:
 S[n].update(frames=d*24,seconds=d,offset=off)
 for t in S[n]['texts']:t['seconds']=d
cursor=0
for s in plan['shots']:
 s['start']=cursor;cursor+=s['frames']
assert cursor==12522
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-35.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-35.json'],check=True)
