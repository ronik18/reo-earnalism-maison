"""Bind reviewed assets and shot replacements to v2.9. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-28.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts29')
work=Path('sessions/v29')
item=json.load(open(work/'under.json'))['query']['pages']['165969096']
info=item['imageinfo'][0]
assert info['extmetadata']['LicenseShortName']['value']=='Public domain'
p=work/'165969096.webm'
assert p.stat().st_size==info['size']
save('evidence/29/lake.json',item)
A['lake29']=dict(file=str(p),sha256=digest(p),licence='public-domain',commercial_use='yes',source_url=info['descriptionurl'])
extra.append(dict(A['lake29'],id='lake29',date='2026-12-27',credit='Katie Steiger-Meister / USFWS Midwest Region • Adult Lake Trout, Iron River, Wisconsin',terms='Public domain. Video only, cut, graded, labelled. No endorsement.',terms_sha256=digest('evidence/29/lake.json')))
for k,f in [('sun29','sun29.cpp'),('sun29py','sun29.py'),('globe29','globe29.cpp'),('globe29py','globe29.py')]+[(x,x+'.py') for x in ('runoff29','field29','bridge29','stripe29','plan29')]:
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27',generator=f))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert changed==[5,19,21,22,25,37,39,40,50,51,53,59,60,68,78]
for n in changed:
 s=S[n];r=json.load(open(out/f'{n}.json'))
 assert r['sha256']==digest(out/f'{n}.mp4')
 s.update(assets=r['assets'],overlay_generator={25:'sun29py',37:'globe29py',78:'stripe29'}.get(n,'runoff29' if n in (50,51,53) else 'field29'))
def label(n,line,d):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d,cap_px=40))
S[5].update(offset=38.85,speed=.29)
label(19,'Salt leaks out through other pathways',116/24)
for n in (21,22):
 S[n].update(source='footage',offset=21.82+(181/24 if n==22 else 0),texts=[])
 label(n,'Today   /   Lake trout',S[n]['seconds'])
label(21,'Kidneys release excess water',83/24)
label(22,'Gills take in ions',114/24)
S[50]['offset']=7
S[51]['offset']=16
S[53].update(source='footage',texts=[])
label(53,'Today',196/24)
label(53,'Weathering   /   Weak acid reacts with minerals',110/24)
for n in (59,60):
 S[n]['texts'].pop(1)
 label(n,'Could all ocean salt vanish?',77/24 if n==59 else 133/24)
S[59]['texts'][0]['seconds']=77/24
S[78].update(start=11312,offset=11.916666666666666)
for n,f in [(68,48),(78,76)]:
 S[n].update(frames=f,seconds=f/24)
 for l in S[n]['texts']:l['seconds']=f/24
i=0
for s in S.values():
 assert s['start']==i
 i+=s['frames']
assert i==12762
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-29.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-29.json'],check=True)
