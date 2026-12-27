from pathlib import Path
import json,subprocess as sp,sys,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);out=Path('cuts29');scratch=Path('sessions/v29')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-28.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
rows={r['id']:r for r in json.load(open('final28/final-assets.json'))['assets']}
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
paths=[Path(l[6:-1]) for l in open('sessions/assembly28.txt').read().splitlines() if l.startswith('file')]
for n in (21,22,5,19,39,40,59,60,68):
 if (out/f"{n}.json").exists():continue
 s=S[n];src=paths[list(S).index(n)];count=48 if n==68 else s['frames']
 filters='null';seek=0;assets=s['assets']
 if n in (21,22):
  src=scratch/'165969096.webm';assets=['lake29']
  seek=21.82
  filters='fps=24,trim=start_frame='+str(181 if n==22 else 0)+',eq=contrast=1.1:saturation=1.12,unsharp=5:5:0.42'
 if n==5:
  src=D/A['harbor']['file'];seek=38.85
  filters='setpts=(PTS-STARTPTS)/0.29,minterpolate=fps=24:mi_mode=blend,eq=contrast=1.035:saturation=1.03,unsharp=5:5:0.6'
  plate=Image.open('../cut10/5.png').convert('RGBA')
 p=sp.Popen(['ffmpeg','-v','error','-ss',str(seek),'-i',src,'-vf',filters,'-frames:v',str(count),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 dst=out/f'{n}.mp4';writer=sp.Popen(encode.split()+[dst],stdin=sp.PIPE)
 h=hashlib.sha256()
 for i in range(count):
  im=Image.frombytes('RGB',(W,H),p.stdout.read(W*H*3))
  if n in (39,40):
   rgb=np.array(im)
   for lo,hi,warm in [(193,529,True),(529,883,False)]:
    a=rgb[lo:hi,270:1650]
    r,g,b=a.astype('f').transpose(2,0,1)
    if warm:
     weight=np.clip((r-b-8)/55,0,1)
     a[:,:,1]=g*(1-.47*weight)
     a[:,:,2]=b+(255-b)*weight*.19
    else:
     weight=np.clip((g-r-16)/60,0,1)*np.clip((g-90)/70,0,1)
     a[:,:,0]=r+(255-r)*weight*.59
     a[:,:,1]=g*(1-.32*weight)
     a[:,:,2]=b+(255-b)*weight*.91
   im=Image.fromarray(rgb)
  if n==5:im.paste(plate,mask=plate.getchannel('A'))
  if n in (21,22):
   im.paste(logo,mask=logo.getchannel('A'))
   write(im,76,88,'Today   /   Lake trout')
   if n==22 or i>=98:write(im,76,193,'Gills take in ions' if n==22 else 'Kidneys release excess water',59)
  if n==19 and i>=268:
   write(im,960,184,'Salt leaks out through other pathways',56,True,'#ffca70')
  if n==60 or n==59 and i>=78:
   d=ImageDraw.Draw(im);d.rounded_rectangle((38,135,1370,232),16,fill='#061923')
   write(im,74,183,'Could all ocean salt vanish?',59,False,'white',False)
  if i in (0,count//2,count-1):im.resize((480,270)).save(scratch/f'{n}-{i}.jpg',quality=92)
  data=im.tobytes();writer.stdin.write(data);h.update(data)
 writer.stdin.close();assert not writer.wait() and not p.wait()
 dump(dst.with_suffix('.json'),dict(file=str(dst),sha256=sha(dst),assets=assets,source_sha256=sha(src),composited_rgb_sha256=h.hexdigest(),overlay_sha256=sha(Path('../cut10/5.png')) if n==5 else None))
 print(n,flush=True)
