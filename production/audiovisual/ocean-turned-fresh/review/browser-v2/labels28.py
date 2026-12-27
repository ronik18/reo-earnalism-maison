"""Test bright letters across both moving liquid labels in all 502 frames."""
import numpy as np,json,subprocess as sp,hashlib
from pathlib import Path
out={}
for n in (29,30):
 p=Path(f'cuts28/{n}.mp4')
 with sp.Popen(['ffmpeg','-v','error','-threads','2','-i',str(p),'-vf','format=gray','-pix_fmt','gray','-f','rawvideo','-'],stdout=sp.PIPE) as proc:
  data=[]
  while buf:=proc.stdout.read(1920*1080):
   x=np.frombuffer(buf,np.uint8).reshape(1080,1920)
   data.append(np.concatenate((x[665:718,462:590 if n==29 else 692].ravel(),x[558:612,1220:1568].ravel())))
 assert not proc.returncode
 a=np.stack(data)
 bright=np.median(a,axis=0)>=248
 counts=(a[:,bright]>206).mean(1)
 out[n]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),frames=len(data),core_pixels=int(bright.sum()),minimum_fraction=float(counts.min()),minimum_value=int(a[:,bright].min()))
 assert counts.min()>.998
print(out)
Path('evidence/28/labels.json').write_text(json.dumps(out,indent=2)+'\n')
