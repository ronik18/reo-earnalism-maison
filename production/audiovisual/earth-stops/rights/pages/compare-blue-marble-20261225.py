import sys, json, hashlib
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
commons, nasa, clear = sys.argv[1:4]
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def load(p): return np.asarray(Image.open(p).convert('RGB'),dtype=np.float64)
n=Image.open(nasa); c=Image.open(commons)
out={'commons':{'sha256':sha(commons),'size':c.size},'nasa_composite':{'sha256':sha(nasa),'size':n.size,'mode':n.mode},'nasa_clear':{'sha256':sha(clear)}}
N=load(nasa); C0=load(clear)
def stats(A,B):
    d=np.abs(A-B)
    g1=A.mean(2).ravel(); g2=B.mean(2).ravel()
    return {'mean_abs':round(float(d.mean()),3),'p50':float(np.percentile(d,50)),'p99':float(np.percentile(d,99)),'corr':round(float(np.corrcoef(g1,g2)[0,1]),6)}
for name,f in (('box',Image.BOX),('lanczos',Image.LANCZOS),('bicubic',Image.BICUBIC)):
    R=np.asarray(c.convert('RGB').resize(n.size,f),dtype=np.float64)
    out['commons_reduced_%s_vs_nasa_composite'%name]=stats(R,N)
    if name=='box':
        out['control_commons_reduced_box_vs_nasa_clear']=stats(R,C0)
        # tile check: largest local difference, 64x64 tiles
        d=np.abs(R-N).mean(2); H,W=d.shape
        t=d[:H//64*64,:W//64*64].reshape(H//64,64,W//64,64).mean((1,3))
        out['worst_tile_mean_abs']=round(float(t.max()),3); out['tiles']=int(t.size); out['tiles_over_6']=int((t>6).sum())
print(json.dumps(out,indent=1))
