"""Conservative shot masks. Exclude unreviewed layouts. Detect frames unlike neighbours for manual checks."""
import json, hashlib,subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
m=Path('final31/ocean-master-v3.1.mp4')
with m.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
assert h==json.load(open(m.parent/'master-report.json'))['sha256']
# Explicit percentage margins from visual inspection. Top-left-width-height in normalized units.
masks={}
def mask(ids,*boxes):
    for i in ids:masks[i]=boxes
mask([1,3,4,12,20,24,31,41,71],(0,24,100,70))
mask([2,78],(0,69,100,31),(0,33,26,19))
mask([8],(0,38,29,62),(70,38,30,62))
mask([11],(0,65,100,35))
mask([13,14,16,69],(0,20,100,76))
mask([29],(0,28,11,48),(40,28,31,48),(81,28,19,48),(0,76,100,23))
mask([26,27],(0,27,10,48),(40,27,20,48),(90,27,10,48),(0,76,100,21))
mask([79,32,35,36,44,45,46,49,61,70],(0,31,100,58))
mask([28],(0,24,16,49),(84,24,16,49),(0,74,100,24))
mask([33,34],(11,51,78,30),(11,27,78,23))
mask([47],(0,61,100,39))
mask([60],(0,15,100,19),(0,56,100,39))
mask([64],(0,20,100,77))
mask([68],(0,49,100,48))
# Exclude close hulls, hazy harbour views and near-solid ice fields after checking the contact sheet.
for n in [2,78,11,68,32,61,70]: masks.pop(n)
p=json.load(open('conform-31.json'))
info=[]
out=Path('sessions/v31/water')
out.mkdir(exist_ok=True)
with sp.Popen(['ffmpeg','-v','error','-threads','2','-i',str(m),'-vf','scale=160:90:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as proc:
    for s in p['shots']:
        n=s['id'];N=s['frames']
        images=np.frombuffer(proc.stdout.read(N*160*90*3),np.uint8).reshape(N,90,160,3)
        if n not in masks:continue
        area=np.zeros((90,160),bool)
        for x,y,w,z in masks[n]:
            area[round(y*.9):round((y+z)*.9),round(x*1.6):round((x+w)*1.6)]=True
        a=images[:,area].astype('f')
        # Flag potential intra-shot transitions or complete obliteration by a fade.
        diff=np.abs(np.diff(a,axis=0)).mean((1,2))
        delta=np.abs(a-np.median(a[::24],axis=0)).mean((1,2))
        ok=(delta<60)&(a.std((1,2))>2)&(a.mean((1,2))>5)
        if area.mean()<1/3:ok[:]=False
        take=[0,np.argmax(delta),np.argmax(diff)+1,N-1]
        sheet=Image.new('RGB',(640,90))
        for j,i in enumerate(take):sheet.paste(Image.fromarray(images[i]),(160*j,0))
        ImageDraw.Draw(sheet).text((4,6),str(n),'white')
        sheet.save(out/f'{n:02}.jpg',quality=94)
        info.append(dict(id=n,count=N,roi=round(area.mean(),4),boxes=masks[n],qualified=int(ok.sum()),excluded=np.where(~ok)[0].tolist(),max_delta=round(float(delta.max()),2)))
assert not proc.returncode
z=Image.new('RGB',(1280,90*((len(info)+1)//2)))
for i,x in enumerate(sorted(out.glob('*.jpg'))):z.paste(Image.open(x),(640*(i%2),90*(i//2)))
z.save(out/'all.jpeg',quality=92)
f=sum(x['qualified'] for x in info)
w=sum(x['count'] for x in info if x['qualified']==x['count'])
print(f,w,[(x['id'],x['count']-x['qualified']) for x in info if x['qualified']!=x['count']])
Path('evidence/31/water.json').write_text(json.dumps(dict(master=h,method='Visual shot classification including underwater views and sea ice. Static ROI estimates, each frame tested for obstruction or change. Not semantic segmentation.',frames=f,whole_shots_frames=w,total=12762,shots=info),indent=2)+'\n')
