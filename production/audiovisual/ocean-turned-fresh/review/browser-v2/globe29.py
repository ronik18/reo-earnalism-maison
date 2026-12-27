"""Run from browser-v2 with python3.11 globe29.py DEVELOPMENT."""
import hashlib,json,sys,subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1])
work=Path('sessions/v29/globe')/(sys.argv[2] if len(sys.argv)>2 else 'final')
work.mkdir(exist_ok=False,parents=True)
old=Path('cuts27/37.mp4')
dst=Path('cuts29/37.mp4')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,o):p.write_text(json.dumps(o,indent=2)+'\n')
def run(*args):return sp.check_output(list(map(str,args)))
plan=json.loads(Path('conform-28.json').read_text())
shot=next(s for s in plan['shots'] if s['id']==37)
assert shot['frames']==125 and shot['static_seconds']==.75
pin=D/plan['assets']['glimpse']['file']
assert sha(pin)=='fe96db37f6972bf2c0b4df8e7d2ad4c035231e00d0c420407179d97ff548fcdc'
assert sha(old)=='4451db60067b58dd1d685b5dc02abad11ff41a18fd0c82635d9f870e4a5fdc14'
maps=json.loads(Path('sessions/v27/map-check.json').read_text())
for m in ('land','sky'):assert sha(Path('sessions/v27')/m)==maps[m]
exe=work/'globe'
run('clang++','-std=c++17','-O3','-ffast-math','globe29.cpp','-o',exe)
original=Image.open(pin).convert('RGB')
rgb=original.tobytes()
sample=np.frombuffer(sp.check_output([exe],input=rgb),dtype=[('x','<f8',30),('y','u1',3)])
X=sample['x'].copy()
Y=sample['y'].astype(float)
coef=np.linalg.solve(X.T@X+.5*np.eye(30),X.T@Y)
error=np.abs(X@coef-Y)
print('calibration',np.percentile(error,[50,90,99]),np.mean(error),flush=True)
dump(work/'fit.json',dict(samples=len(X),mae=error.mean(),coefficients=coef.tolist()))
# Same title and lockup as direct27.draw without importing its plan writer.
tag=Image.open(D/'cut9/20.png').convert('RGBA')
tag.paste((0,0,0,0),(0,0,1600,1080))
draw=ImageDraw.Draw(tag)
font=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),57)
label=shot['texts'][0]['line']
a,b,c,e=draw.textbbox((74,88),label,font=font,anchor='lm')
draw.rounded_rectangle((a-17,b-14,c+17,e+14),16,fill=(3,22,34,231))
draw.text((74,88),label,font=font,anchor='lm',fill='white')
mask=tag.getchannel('A')
digest=hashlib.sha256()
def composite(im):
    im.paste(tag,mask=mask)
    buf=im.tobytes()
    digest.update(buf)
    return buf
for i in range(19):composite(original.copy())
u=1/14
# orbit27 dithering uses frame index 1 for this frame. Reproduce the original sequence.
# Use a bounded two-frame extraction, with identical original timing.
with sp.Popen(['sessions/v27/orbit','37','107'],stdout=sp.PIPE) as proc:
    proc.stdout.read(len(rgb))
    previous=Image.frombytes('RGB',original.size,proc.stdout.read(len(rgb)))
    proc.stdout.close()
composite(Image.blend(original,previous,u*u*(3-2*u)))
ff=['ffmpeg','-v','error','-nostdin','-n']
enc='-f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 14 -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
with sp.Popen([exe,'106'],stdin=sp.PIPE,stdout=sp.PIPE) as p,sp.Popen(ff+enc.split()+[work/'tail.mp4'],stdin=sp.PIPE) as q:
    p.stdin.write(rgb+coef.tobytes())
    p.stdin.close()
    for i in range(20,125):
        im=Image.frombytes('RGB',original.size,p.stdout.read(len(rgb)))
        if i in [20,25,32,44,60,92,124]:im.crop((420,0,1500,1080)).resize((512,512)).save(work/f'{i}.png')
        q.stdin.write(composite(im))
assert p.returncode==q.returncode==0
run(*ff,'-i',old,'-frames:v',20,'-c','copy',work/'head.mp4')
(work/'join.txt').write_text("file 'head.mp4'\nduration 0.833333333\nfile 'tail.mp4'\n")
run(*ff,'-f','concat','-i',work/'join.txt','-c','copy','-video_track_timescale',24000,work/'candidate.mp4')
dump(work/'candidate.json',dict(file=str(dst),sha256=sha(work/'candidate.mp4'),composited_rgb_sha256=digest.hexdigest(),overlay_sha256=None,assets=['globe29','globe29py',*shot['assets']],source_sha256=sha(Path('globe29.cpp'))))
