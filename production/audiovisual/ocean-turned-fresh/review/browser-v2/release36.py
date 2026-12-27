"""Assemble v3.6 without re-encoding retained shots or audio."""
from pathlib import Path
import subprocess as sp, hashlib, json, shutil, re
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def ff(*args):return sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror',*args])
before=Path('final35');out=Path('final36')
old=before/'ocean-master-v3.5.mp4';dst=out/'ocean-master-v3.6.mp4'
report=read(before/'master-report.json')
assert sha(old)==report['sha256']
changed=[10,53,58,59]
plan=read('conform-35.json')
reg=read(before/'final-assets.json')
rows={x['id']:x for x in reg['assets']}
for f in ['field36.py','draft36.py','fracture36.py','mineral36.cpp','release36.py']:
 k=Path(f).stem
 r=dict(file=f,sha256=sha(f),licence='own',commercial_use='yes')
 plan['assets'][k]=r
 reg['assets'].append(dict(r,id=k,credit='Earnalism • '+f))
entries=Path('sessions/assembly35.txt').read_text().splitlines()
for j,s in enumerate(plan['shots']):
 n=s['id']
 if n not in changed:continue
 p=Path(f'cuts36/{n}.mp4')
 r=read(p.with_suffix('.json'))
 assert sha(p)==r['sha256']
 rows[f'shot-{n}'].update(r)
 s.update(assets=r['assets'],overlay_generator='draft36' if n==10 else 'fracture36')
 assert entries[2*j].endswith(f"/{n}.mp4'")
 entries[2*j]=f"file '{p.resolve()}'"
save('conform-36.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-36.json'],check=True)
Path('sessions/assembly36.txt').write_text('\n'.join(entries)+'\n')
for p in before.iterdir():
 if p.suffix in ['.jpg','.srt','.md'] or p.name in ['title.txt','chapters.txt','mid-roll-times.txt']:shutil.copyfile(p,out/p.name)
desc=out/'description.md'
desc.write_text(desc.read_text().rstrip()+'\n\n#earnalism #learnalism #theearnalism\n')
assert len(desc.read_text())<=5000
ff('-n','-f','concat','-safe','0','-i','sessions/assembly36.txt','-i',old,'-map','0:v','-map','1:a','-map','1:s','-c','copy','-bsf:v','setts=pts=round(PTS/1000)*1000:dts=N*1000-2000:duration=1000','-metadata','title=What If the Ocean Turned Fresh Overnight?','-metadata','artist=Earnalism','-video_track_timescale','24000','-movflags','+faststart',dst)
def probe(*args):return json.loads(sp.check_output(['ffprobe','-v','error',*args,'-of','json',dst]))
streams=probe('-show_streams','-show_format')
v,a,s=streams['streams']
assert v['duration']==a['duration']=='521.750000' and v['nb_frames']=='12522'
assert sorted((p['pts'],p['duration']) for p in probe('-select_streams','v','-show_entries','packet=pts,duration')['packets'])==[(1000*i,1000) for i in range(12522)]
assert ff('-i',dst,'-map','0:s','-f','srt','-').decode().strip()==(out/'Ocean.en.srt').read_text().strip()
def digest(k):return ff('-i',dst,'-map','0:'+k,'-c','copy','-f','hash','-hash','sha256','-').decode().strip().split('=')[1]
assert digest('a')==report['aac_sha256']
h=sha(dst)
reg['master_sha256']=h
rows['ocean-master'].update(file=dst.name,derived_from=sha(old),sha256=h)
rows['encoded-audio'].update(file=dst.name+'#audio-packets')
reg['assets'].append(dict(id='conform-36',file='conform-36.json',licence='Original production plan',credit='Earnalism',commercial_use='yes',sha256=sha('conform-36.json')))
assert all(x['licence'] and x['credit'] and re.fullmatch('[0-9a-f]{64}',x['sha256']) for x in reg['assets'])
save(out/'final-assets.json',reg)
report.update(master=dst.name,previous_master=report['sha256'],sha256=h,bytes=dst.stat().st_size,video_sha256=digest('v'),streams=streams,conform_sha256=sha('conform-36.json'),changed_shots_only=changed,reused_accepted_shots=len(plan['shots'])-4)
ff('-i',dst,'-map','0:v','-map','0:a','-f','null','-')
save(out/'master-report.json',report)
(out/(dst.name+'.sha256')).write_text(h+'  '+dst.name+'\n')
status=f"""# Ocean v3.6 · PUBLISH

Owner decision for manual YouTube upload. No external publication performed.

{dst.name} · 08:41.750 · 1920 × 1080 at 24 fps · stereo AAC · English captions
SHA-256 {h}

The 95+ target guided this pass. No new independent score is claimed. The six criteria cover factual accuracy, visual craft, motion, storytelling, voice and captions, and platform readability.

Shot 10 strengthens the ship scale. Shots 53, 58 and 59 use irregular rock relief, distinct land and seabed lighting and continuous ion trajectories across the underwater cut. The other {len(plan['shots'])-4} shots, audio and caption timing are retained. The master decoded fully, its audio packet hash matched v3.5, and the embedded subtitles matched the English SRT. All {len(reg['assets'])} inventory entries include licence, credit and SHA-256.
"""
(out/'final-status.md').write_text(status)
(out/'Upload.md').write_text('Use '+dst.name+' and thumbnail-01-ship.jpg. Paste title.txt and description.md including the credits. Upload Ocean.en.srt with timing. English, general audience, disclose synthetic content. One optional mid-roll at 04:42.292. Owner uploads.\n')
(out/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(out.iterdir()) if p.name!='SHA256SUMS.txt'))
print(status)
