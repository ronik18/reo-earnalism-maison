# python -B pixel_identity.py 24|34 : rebuilds the lossless composite frames, compares hashes and the pixels outside overlays
import sys, hashlib, io, json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[5]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'docs/media-studio/render/composite'))
shot=int(sys.argv[1])
ET=ROOT/'production/audiovisual/earth-stops'
if shot==24:
    import photo as M
    M.SPEC_PATH=ET/'master-v14/composite/specs/shot-24.json'
    s=M.load(); rf=M.render_frame; pl=M.photo_layer; fl=ET/'media/composite-master-v14/shot-24.frames.sha256'
else:
    sys.path.insert(0,str(ET/'master-v15/composite'))
    import rev_v16_34 as R
    M=R.M; s=R.load(); rf=M.render_frame34; pl=M.photo_layer34; fl=ET/'media/composite-master-v16/shot-34.frames.sha256'
want=[l.split()[0] for l in fl.read_text().split('\n') if l.strip()]
man=json.loads((fl.parent/f'shot-{shot}.manifest.json').read_text())
level=3
bad=maxd=free_n=match=rgbmatch=0
rec=json.loads((fl.parent/f'shot-{shot}.frame-records.json').read_text())
rec=rec if isinstance(rec,list) else rec.get('frames',rec.get('records'))
for i in range(int(s['frames'])):
    fr,a,_=rf(s,i,True)
    reb=pl(s,i); free=a<=0.0
    d=np.abs(fr.astype(np.int16)-reb.astype(np.int16)).max(axis=2)
    bad+=int(((d>0)&free).sum()); maxd=max(maxd,int(d[free].max())); free_n+=int(free.sum())
    b=io.BytesIO(); Image.fromarray(fr).save(b,'PNG',compress_level=level)
    if i==0 and hashlib.sha256(b.getvalue()).hexdigest()!=want[0]:
        for lv in (6,1,9,0):
            b=io.BytesIO(); Image.fromarray(fr).save(b,'PNG',compress_level=lv)
            if hashlib.sha256(b.getvalue()).hexdigest()==want[0]: level=lv; break
        else: b=io.BytesIO(); Image.fromarray(fr).save(b,'PNG')
    match+=hashlib.sha256(b.getvalue()).hexdigest()==want[i]
    if rec and 'rgb_sha256' in rec[i]: rgbmatch+=hashlib.sha256(fr.tobytes()).hexdigest()==rec[i]['rgb_sha256']
print(json.dumps({'shot':shot,'frames':int(s['frames']),'recorded':len(want),'png_hash_match':match,'rgb_hash_match':rgbmatch,'free_pixels':free_n,'differing_pixels':bad,'max_diff':maxd,
 'source_sha256':man['source']['sha256'],'clip_sha256':man['clip_sha256'],'caption':man.get('caption')},ensure_ascii=False))
