from vertical29 import *
o=Path('vertical35')
import numpy as np
files=[reg[k] for k in ['shot-2','real','harbor','92787550','20444930','sections27','orbit27','direct27','Inter','Cormorant','DM Sans','levelled-narration','background','ocean-narration','score']]
ptr=D/'end/skills/earnalism-audiovisual/assets/subscribe-pointer'
for p in [Path('fluid33.py'),Path('fluid35.py'),Path('tracking32.py'),Path('field32.py'),Path('cuts32/5.mp4'),Path('ice33.cpp'),Path('vertical29.py'),Path('alignshort29.py'),Path('outro29.py'),D/'cut9/20.png',w/'portrait.mp4',w/'outro.mp4',w/'cta.wav',ptr/'local.js',ptr/'anim3.html',D/'end/skills/earnalism-audiovisual/software/scripts/end_sequence.py',Path('final29/Ocean.en.srt')]:
 files.append(dict(id=p.name,file=str(p.relative_to(D) if p.is_relative_to(D) else p),sha256=sha(p),credit='Earnalism • '+p.name,licence='Own production with registered components',date='2026-12-27'))
audit={}
for k,n in [('waterline',588),('ice',635)]:
 p=o/f'{k}.mp4'
 meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']
 v,a=meta
 assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),a['sample_rate'],a['channels'])==(1080,1920,'24/1',n,'48000',2)
 assert abs(float(v['duration'])-float(a['duration']))<.03
 log=sp.run(['ffmpeg','-hide_banner','-nostats','-i',p,'-af','ebur128=peak=true','-f','null','-'],stderr=sp.PIPE,check=True).stderr.decode()
 loud=float(re.findall(r'I:\s+(-?[0-9.]+) LUFS',log)[-1])
 peak=float(re.findall(r'Peak:\s+(-?[0-9.]+) dBFS',log)[-1])
 print(k,loud,peak)
 assert -15<=loud<=-13 and peak<=-1
 audit[k]=dict(frames=n,lufs=loud,peak=peak,sha256=sha(p))
 for ext in ('mp4','jpg','srt'):
  x=o/f'{k}.{ext}'
  files.append(dict(id=x.name,file=x.name,sha256=sha(x),credit='Earnalism',licence='Original vertical edit with underlying terms in this register',date='2026-12-27'))
assert all(r['credit'] and r['licence'] and len(r['sha256'])==64 for r in files)
(o/'assets.json').write_text(json.dumps(dict(assets=files,audit=audit),indent=2,ensure_ascii=False)+'\n')
(o/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(o.iterdir()) if p.name!='SHA256SUMS.txt'))
