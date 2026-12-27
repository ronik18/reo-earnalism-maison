"""Decode the complete programme and report temporal differences, with cut pairs for inspection."""
from pathlib import Path
import json,subprocess,hashlib,sys
import numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
v='34' if '--v34' in sys.argv else '33' if '--v33' in sys.argv else '32' if '--v32' in sys.argv else '31' if '--v31' in sys.argv else '30' if '--v30' in sys.argv else '29' if '--final29' in sys.argv else '28' if '--revised' in sys.argv else '27' if '--direct' in sys.argv else '26' if '--finish' in sys.argv else '25' if '--polish' in sys.argv else '24' if '--continuity' in sys.argv else '23'
master=root/f'final{v}/ocean-master-v{v[0]}.{v[-1]}.mp4'
report=json.loads((master.parent/'master-report.json').read_text())
with master.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==report['sha256']
shots=json.loads((root/f'conform-{v}.json').read_text())['shots']
cuts={s['start']:s['id'] for s in shots[1:]}
out=root/(f'sessions/pairs{v}' if v!='23' else 'sessions/pairs')
out.mkdir(exist_ok=True)
previous=None
diff=[]
black=[]
with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',str(master),'-vf','scale=320:180:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE) as proc:
    for i in range(12762):
        frame=np.frombuffer(proc.stdout.read(320*180*3),np.uint8).reshape((180,320,3))
        if frame.mean()<3:black.append(i)
        delta=0 if i==0 else float(np.abs(frame.astype(np.int16)-previous).mean())
        diff.append(round(delta,4))
        if i in cuts:
            strip=Image.new('RGB',(640,200))
            strip.paste(Image.fromarray(previous),(0,20))
            strip.paste(Image.fromarray(frame),(320,20))
            ImageDraw.Draw(strip).text((8,2),f'Into shot {cuts[i]} at frame {i} / {i/24:.3f}s',fill='white')
            strip.save(out/f'{i:05}.jpg',quality=91)
        previous=frame
    assert not proc.stdout.read()
assert proc.returncode==0
pairs=sorted(out.glob('*.jpg'))
assert len(pairs)==79
for start in range(0,len(pairs),10):
    grid=Image.new('RGB',(1280,1000))
    for n,p in enumerate(pairs[start:start+10]):
        grid.paste(Image.open(p),(640*(n%2),200*(n//2)))
    grid.save(out/f'cuts-{start//10}.jpeg',quality=90)
evidence={'sha256':report['sha256'],'frames':len(diff),'cuts':len(cuts),'very_dark':black,
    'units':'mean absolute difference in RGB at 320x180 using area averaging. Zero means duplicate at inspection resolution only.',
    'equal_previous':[i for i,x in enumerate(diff) if i and not x],'shots':[]}
for s in shots:
    a=s['start']
    n=s['frames']
    seq=diff[a+1:a+n]
    evidence['shots'].append(dict(shot=s['id'],start=a,frames=n,cut_delta=diff[a],max_inside=max(seq),max_frame=a+1+seq.index(max(seq)),median_inside=float(np.median(seq))))
(root/f'evidence/motion{v}.json').write_text(json.dumps(evidence,indent=2)+'\n')
