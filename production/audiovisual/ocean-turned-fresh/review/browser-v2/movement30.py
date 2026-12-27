import subprocess as sp,json,numpy as np,hashlib
from pathlib import Path
data={}
for n in [21,22]:
 p=Path(f'cuts30/{n}.mp4')
 raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',p,'-vf','crop=1920:780:0:270,scale=480:196:flags=area','-pix_fmt','gray','-f','rawvideo','-'])
 a=np.frombuffer(raw,np.uint8).reshape(-1,196,480).astype('f')
 d=np.abs(np.diff(a,axis=0)).mean((1,2))
 data[n]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),frames=len(a),minimum=float(d.min()),median=float(np.median(d)),first_last=float(abs(a[0]-a[-1]).mean()),all_deltas=d.tolist())
 print(n,len(a),d.min(),np.median(d),data[n]['first_last'])
 assert len(a)==(181 if n==21 else 114) and d.min()>.1 and data[n]['first_last']>10
Path('evidence/30/trout.json').write_text(json.dumps(data,indent=2)+'\n')
