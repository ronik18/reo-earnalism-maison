from pathlib import Path
import json,subprocess as sp,sys,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);out=Path('cuts30');scratch=Path('sessions/v30')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-29.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
rows={r['id']:r for r in json.load(open('final29/final-assets.json'))['assets']}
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
    if bg:d.rounded_rectangle((a-17,b-14,c+17,e+14),16,fill=(3,22,34,231))
    d.text((x,y),line,font=f,anchor=anchor,fill=color)
encode = 'ffmpeg -v error -nostdin -n -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 14 -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
paths=[Path(l[6:-1]) for l in open('sessions/assembly29.txt').read().splitlines() if l.startswith('file')]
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
if __name__=='__main__':
 for n,at in [(21,19.35),(22,2.95)]:
  def fish(im,i):
   write(im,76,88,'Today   /   Lake trout')
   if n==22 or i>=98:write(im,76,193,'Gills take in ions' if n==22 else 'Kidneys release excess water',59)
  src=Path('sessions/v29/165969096.webm')
  assert sha(src)==A['lake29']['sha256']
  cut(n,src,'setpts=(PTS-STARTPTS)/0.61,minterpolate=fps=24:mi_mode=blend,eq=contrast=1.09:saturation=1.12,unsharp=5:5:0.4',at,fish)
