"""Makes the two globe textures of lane v20a from the NASA-derived files (recorded rows), for rev_v20a_diagrams.py. Run with python -B."""
import os
import hashlib, numpy as np
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
R=Path('/home/user/reo-earnalism-maison/production/audiovisual/earth-stops/media')
out=R/'diagram-master-v20a/inputs'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
day=R/'plates-4k-v10/day_8192_june_ice-mended.png'
cl=Path(os.environ['EAV_SCRATCH'] + '/moving/data/cloud_combined_2048.tif')
assert sha(day).startswith('d3438d2775ed'), sha(day)
assert sha(cl).startswith('cf8624a20779'), sha(cl)
a=np.asarray(Image.open(day).convert('RGB'))
pad=64
w=np.concatenate([a[:,-pad:],a,a[:,:pad]],1)
s=3840/a.shape[1]; pw=int(round(w.shape[1]*s))
im=Image.fromarray(w).resize((pw,1920),Image.LANCZOS)
k=int(round(pad*s)); im.crop((k,0,k+3840,1920)).save(out/'day-3840-from-derived-day-8192-jun-ice-v2.png')
g=np.asarray(Image.open(cl).convert('L'),np.float32)/255.0
c=np.clip((g-0.03)/(0.85-0.03),0,1)
Image.fromarray((c*255+0.5).astype(np.uint8),'L').save(out/'cover-2048-from-nasa-cloud-2048.png')
for f in sorted(out.iterdir()): print(f.name, sha(f), f.stat().st_size)
