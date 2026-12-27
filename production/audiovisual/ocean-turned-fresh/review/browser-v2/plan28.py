"""Bind reviewed assets and shot replacements to v2.8. Input terms retained at project scope."""
from pathlib import Path
import json,hashlib,subprocess as sp
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-27.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
extra=[]
out=Path('cuts28')
work=Path('sessions/v28')
terms='https://eol.jsc.nasa.gov/FAQ/default.htm#terms'
assert digest(work/'terms.html')=='a490f89a0736f1bb27f061885b368a4bb641585ec721bf8a982fc73c2f1a430f'
for k,f,mission,frame in [('rise28','sunrise.jpg','ISS067',264803),('set28','twilight.jpg','ISS071',67117)]:
 url=f'https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?mission={mission}&roll=E&frame={frame}'
 rec=dict(file=str(work/f),sha256=digest(work/f),licence='public-domain',commercial_use='yes',source_url=url)
 A[k]=rec
 r=dict(rec,id=k,date='2026-12-27',credit=f'Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. {mission}-E-{frame}',terms=terms,terms_sha256=digest(work/'terms.html'),use='Original 3D simulation incorporating photographic texture. Educational illustration. No third-party marks, persons or agency endorsement.')
 r['licence']='NASA astronaut photography conditions of use. Source acknowledgment required. See terms and dated shot review.'
 extra.append(r)
for k,f in [('biology28','biology28.cpp'),('direct28','direct28.py'),('sun28','sun28.cpp'),('ray28','limb28.cpp'),('proof28','proof28.py'),('sunproof28','sun28.py'),('tide28','tide28.py'),('ship28','ship28.py'),('mesh28','ship28.cpp'),('hull28','ship28b.py'),('angle28','ship28b.cpp'),('accents28','accents28.py'),('salts28','salts28.py'),('resolve28','resolve28.py')]:
 if k=='mesh28' and not Path(f).exists():continue
 A[k]=dict(file=f,sha256=digest(f),licence='own',commercial_use='yes')
 extra.append(dict(A[k],id=k,credit='Earnalism • '+f,date='2026-12-27'))
changed=sorted(int(p.stem) for p in out.glob('[0-9]*.json'))
assert {2,6,7,10,18,19,21,22,25,29,30,59,65,78}<=set(changed)
for n in changed:
 s=S[n];row=json.load(open(out/f'{n}.json'))
 assert digest(out/f'{n}.mp4')==row['sha256']
 s['assets']=row['assets']
 if 'added_text' in row:s['texts'].append(row['added_text'])
 s['overlay_generator']={4:'salts28',6:'hull28',7:'hull28',25:'sunproof28',65:'proof28'}.get(n,'ship28' if n in (2,5,6,7,10,78) else 'direct28')
def label(n,line,d):
 S[n]['texts'].append(dict(line=line,words=len(line.split()),seconds=d,cap_px=40))
S[4]['texts'][0]['seconds']=7.417
S[4]['texts']=S[4]['texts'][:1]
for line in ['Model   /   Dissolved salts','1 kg seawater','~35 g salts']:label(4,line,S[4]['seconds']-7.417)
label(19,'Water in cyan   •   Salt in amber',6)
for line in ['Model   /   Ion exchange','Into water','Into rock']:label(59,line,3.25)
save(out/'sources.json',extra)
save(out/'list.json',changed)
save('conform-28.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-28.json'],check=True)
