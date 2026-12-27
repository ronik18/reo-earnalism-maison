"""Private, post-viewing comparison material only. All film frames come from delivery bytes."""
import hashlib,json,sys,subprocess as sp,io
from PIL import Image,ImageOps,ImageDraw
from pathlib import Path
U,E=map(Path,sys.argv[1:])
m=Path('final30/ocean-master-v3.0.mp4')
folder=Path('sessions/v30/comparisons')
folder.mkdir(exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def frame(src,t):
    return Image.open(io.BytesIO(sp.check_output(['ffmpeg','-v','error','-threads','2','-ss',str(t),'-i',str(src),'-frames:v','1','-f','image2pipe','-c:v','png','-']))).convert('RGB')
e=sha(E)
assert e=='862b06e0cc60e1bb45c0723c829b92d1fd618f1ab70469b47b79dd07287fcd8e'
h=sha(m)
assert h==json.load(open('final30/master-report.json'))['sha256']
rec=json.load(open(U/'REFERENCE_PACK_INTEGRITY_RECEIPT.json'))
result=dict(master=h,benchmark=e,pack=rec['pack_sha256'],review_only=True,comparisons=[])
for entry,times in zip(rec['references'][:6],[[282.5],[181.5,183.5,185.35],[456.95,459,461.4],[283.25,285,287.4],[288,291,294],[287.7,291,294.5]],strict=True):
    key=entry['id']
    src=U/'cinematic-reference-pack'/entry['file']
    assert sha(src)==entry['sha256']
    ref=Image.open(src).convert('RGB')
    sheet=Image.new('RGB',(1920,540*len(times)))
    for j,t in enumerate(times):
        shot=frame(m,t)
        shot.save(folder/f'{key}-{t}.png')
        a=ImageOps.pad(ref,(960,540))
        b=shot.resize((960,540),Image.Resampling.LANCZOS)
        if key=='R01':
            def disc(img):
                import numpy as np
                arr=np.asarray(img).max(2)
                x=arr.shape[1]//2
                ind=np.where(arr[:,x]>22)[0]
                return int(ind[-1]-ind[0]+1)
            d1,d2=disc(a),disc(b)
            scale=d2/d1
            a=ImageOps.pad(ref,(round(960*scale),round(540*scale)),Image.Resampling.LANCZOS)
            x,y=(a.width-960)//2,(a.height-540)//2
            a=a.crop((x,y,x+960,y+540))
            result['r01_matched_disc_px']=[disc(a),disc(b)]
        sheet.paste(a,(0,540*j));sheet.paste(b,(960,540*j))
    p=folder/(key+'.jpg')
    sheet.save(p,quality=97,subsampling=0)
    result['comparisons'].append(dict(ref=key,sha256=entry['sha256'],original_size=ref.size,seconds=times,pair_sha256=sha(p)))
sheet=Image.new('RGB',(1280,180*6))
for j,t in enumerate([2,7,12,17,22,27,32,37,42,47,52,57]):
    for k,src in enumerate([E,m]):
        sheet.paste(frame(src,t).resize((320,180),Image.Resampling.LANCZOS),(k*640+j%2*320,j//2*180))
sheet.save(folder/'benchmark.jpg',quality=96)
(folder/'readme.txt').write_text('Left is benchmark, right Ocean. R01 centered globe matched to measured disc. R02–06 retain full frame and aspect. Native Ocean PNGs by time. Benchmark shows both first minutes at 2, 7, … 57 seconds. Use original video files for movement and sound.')
Path('reference30.json').write_text(json.dumps(result,indent=2)+'\n')

# Equal-sized regional crops supplement the full-frame pairs. No recolouring.
frame(m,288.3).save(folder/'R06-288.3.png')
for key,t,rect1,rect2,side in [
    ('R05',294,(451,155,596,300),(815,5,1594,784),145),
    ('R06',288.3,(0,0,1024,1024),(796,30,1501,735),705)]:
    left=Image.open(next((U/'cinematic-reference-pack/01_Earth_Flagship/references').glob(key+'*jpg')))
    right=Image.open(folder/f'{key}-{t}.png')
    im=Image.new('RGB',(2*side,side))
    for i,(source,box) in enumerate([(left,rect1),(right,rect2)]):
        im.paste(source.crop(box).resize((side,side),Image.Resampling.LANCZOS),(side*i,0))
    p=folder/f'{key}-region.png'
    im.save(p)
    result['comparisons'][int(key[-1])-1]['region']=dict(time=t,reference=rect1,ocean=rect2,sha256=sha(p))
with (folder/'readme.txt').open('a') as f:
    f.write('\nR05 and R06 regional pairs use equal pixel dimensions, left reference, right film. Matched on the European Atlantic coast at similar scale. Projections and solar phase differ. R01 matches disc scale, with the film facing the Pacific. The evidence folder contains model and ray parameters. Inspect blind/ before consulting evidence/blind30.json.')
Path('reference30.json').write_text(json.dumps(result,indent=2)+'\n')
