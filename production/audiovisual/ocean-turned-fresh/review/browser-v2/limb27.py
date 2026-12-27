"""Compare every atmospheric render sample to the encoded plate below the caption area."""
import json,subprocess as sp,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
out=Path('sessions/v27/comparisons');out.mkdir(exist_ok=True)
reports=[]
for n,N in [(25,102),(65,114)]:
    cut=Path(f'cuts27/{n}.mp4')
    target=json.load(open(cut.with_suffix('.json')))['sha256']
    assert hashlib.sha256(cut.read_bytes()).hexdigest()==target
    rows=[]
    with sp.Popen(['sessions/v27/orbit',str(n),str(N)],stdout=sp.PIPE) as src,sp.Popen(['ffmpeg','-v','error','-threads','2','-i',str(cut),'-frames:v',str(N),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as enc:
        for j in range(N):
            a,b=[np.frombuffer(f.stdout.read(1920*1080*3),np.uint8).reshape(1080,1920,3)[300:810] for f in (src,enc)]
            err=a.astype('f')-b
            mse=np.mean(err**2)
            # Maximum of each column in a band around the limb, white disk span and error quantiles.
            def profile(x):
                high=x.max(axis=2)
                return [int((high>25).sum()/1920*100)/100,int((x.min(axis=2)>218).sum()),int(high.max())]
            rows.append([j,round(float(10*np.log10(65025/mse)),3),int(abs(err).max()),profile(a),profile(b)])
            if j in [0,N//2,N-1]:
                Image.fromarray(np.vstack((a,b))).save(out/f'plate-{n}-{j}.png')
    assert not src.returncode and not enc.returncode
    reports.append(dict(shot=n,encoded_sha256=target,region='x 0:1920 y 300:810',columns=['frame','PSNR RGB dB','max RGB error','raw [mean illuminated thickness px over 25, white pixels over 218, peak]','encoded same'],rows=rows))
    print(n,min(x[1] for x in rows),max(x[1] for x in rows),flush=True)
Path('evidence/27/limbs.json').write_text(json.dumps(reports,indent=1)+'\n')
