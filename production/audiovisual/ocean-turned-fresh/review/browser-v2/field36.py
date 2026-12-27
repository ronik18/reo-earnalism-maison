from pathlib import Path
import json,subprocess as sp,sys,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);out=Path('cuts36');scratch=Path('sessions/v36')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-35.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
rows={r['id']:r for r in json.load(open('final35/final-assets.json'))['assets']}
W,H=1920,1080
logo=Image.open(D/'cut9/20.png').convert('RGBA')
logo.paste((0,0,0,0),(0,0,1600,H))
fonts={}
def write(im,x,y,line,size=57,center=False,color='white',bg=True):
    d=ImageDraw.Draw(im)
    if size not in fonts:fonts[size]=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),size)
    f=fonts[size];anchor='mm' if center else 'lm'
    a,b,c,e=d.textbbox((x,y),line,font=f,anchor=anchor)
    assert a>15 and c<1907 and (y>170 or c<1710),(line,a,c)
    if bg:d.rounded_rectangle((a-17,b-14,c+17,e+14),16,fill=(3,22,35,231))
    d.text((x,y),line,font=f,anchor=anchor,fill=color)
encode = 'ffmpeg -v error -nostdin -n -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 16 -preset medium -bf 0 -x264-params repeat-headers=1:scenecut=0 -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
paths=[Path(l[6:-1]) for l in open('sessions/assembly35.txt').read().splitlines() if l.startswith('file')]
def cut(n,src,filters,seek,draw,assets=None):
 s=S[n];N=s['frames']
 dec=sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(seek),'-i',src,'-vf',filters,'-frames:v',str(N),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 dst=out/f'{n}.mp4'
 writer=sp.Popen(encode.split()+[dst],stdin=sp.PIPE)
 h=hashlib.sha256()
 for i in range(N):
  im=Image.frombytes('RGB',(1920,1080),dec.stdout.read(W*H*3))
  draw(im,i)
  im.paste(logo,mask=logo.getchannel('A'))
  data=im.tobytes();writer.stdin.write(data);h.update(data)
  if i in (0,N//2,N-1):im.resize((400,225)).save(scratch/f'{n}-{i}.jpg',quality=90)
 writer.stdin.close();assert not writer.wait() and not dec.wait()
 dump(dst.with_suffix('.json'),dict(file=str(dst),sha256=sha(dst),assets=assets or s['assets'],source_sha256=sha(src),composited_rgb_sha256=h.hexdigest(),overlay_sha256=None))
 print(n,flush=True)
