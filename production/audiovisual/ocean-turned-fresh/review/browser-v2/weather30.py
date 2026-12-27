from field30 import *
import os
work=scratch
exe=work/'mineral'
sp.run(['clang++','-O3','-std=c++17','-ffast-math','-fno-modules','mineral30.cpp','-o',exe],env=dict(os.environ,TMPDIR=str(work.resolve())),check=True)
plate=D/A['nps14-0']['file']
assert sha(plate)==A['nps14-0']['sha256']
texture=sp.check_output(['ffmpeg','-v','error','-ss','1','-i',plate,'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
def animate(mode,length):
 proc=sp.Popen([exe,str(mode),str(length)],stdin=sp.PIPE,stdout=sp.PIPE)
 surface=texture
 if mode:
  rock=D/A['6']['file']
  assert sha(rock)==A['6']['sha256']
  surface=sp.check_output(['ffmpeg','-v','error','-ss','54','-i',rock,'-frames:v','1','-vf','crop=960:420:350:510,scale=1920:1080,eq=contrast=1.22:saturation=0.3:brightness=0.14','-f','rawvideo','-pix_fmt','rgb24','-'])
 proc.stdin.write(surface);proc.stdin.close()
 return proc
def bead(d,x,y,r,col):
 for j,s in enumerate([.42,.83,1]):
  k=r*(1-.25*j)
  d.ellipse((x-k,y-k,x+k,y+k),fill=tuple(int(v*s) for v in col)+(255,))
  x-=.135*r;y-=.13*r
 d.ellipse((x-r*.18,y-r*.18,x+r*.18,y+r*.18),fill='white')
def render(n,i,im):
 t=i/24
 if n==28:
  write(im,78,91,'Today   /   Fresh water')
  if i>=53:write(im,960,460,'Densest near 4 °C',91,True)
  return
 if n==60:
  write(im,74,88,'Today   /   Under ice')
  write(im,960,364,'Can freezing remove all the salt?',73,True)
  return
 write(im,74,88,'Today' if n==53 else 'Thought experiment' if n==59 and i>=78 else 'Today   /   Salty ocean')
 if n==59 and i>=78:
  write(im,960,387,'Imagine midnight again',61,True)
  write(im,960,514,'What if all salt vanished?',83,True,'#ffda91')
  return
 if n==58 and i<46:return
 j=i if n==53 else i-46 if n==58 else 126+i
 T=j/24
 ov=Image.frombytes('RGBA',(1080,760),gen.stdout.read(1080*760*4))
 d=ImageDraw.Draw(ov)
 for m in range(44):
  pos=(m*.618+T*.18)%1
  y=72+pos*586
  u=y+18*T
  x=555+62*math.sin(.012*u)
  amp=102+31*math.sin(u*.024)
  if n==53 and y>T*365:continue
  side=1 if m%2 else -1
  if n==53:
   phase=min(1,max(0,(T-3.15-m%9*.28)/2))
   x+=side*(amp+32-(61+25*math.cos(m))*phase)
  elif T<5.25:
   x+=side*(42+13*math.cos(m))
  else:
   phase=min(1,(T-5.25)/2.3)
   x+=side*((amp+22)*(1-phase if side<0 else phase))
  r=(4+m%7)*min(1,pos*11,(1-pos)*11)
  bead(d,x,y,r,(255,195,75) if n==53 or side<0 else (126,240,255))
 im.paste(ov,(766,121),ov)
 write(im,1300,227,'Model   /   Rock fracture',56,True)
 if n==53:
  write(im,362,449,'Weak acid',63,True)
  if i>=82:write(im,364,548,'Minerals change',61,True)
 elif n==58:
  write(im,363,442,'Seawater seeps in',58,True)
  if i>=101:write(im,364,543,'Heat and reaction',58,True)
 else:
  write(im,374,440,'Ions into water',61,True,'#ffcf81')
  write(im,374,545,'Ions into rock',61,True,'#92edff')
for n in [53,58,59,60,28]:
 if (out/f"{n}.json").exists():
  if n==58:
   gen=animate(1,204)
   for _ in range(126):assert len(gen.stdout.read(1080*760*4))==1080*760*4
  continue
 if n==53:gen=animate(0,196)
 if n==58:
  if 'gen' in globals():assert gen.wait()==0
  gen=animate(1,204)
 s=S[n];k=s['assets'][0];src=D/A[k]['file']
 assert sha(src)==A[k]['sha256']
 cut(n,src,'fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,eq=contrast=1.04:saturation=1.04',s['offset'],lambda im,i:render(n,i,im),[k]+(['6'] if n==58 else []))
assert gen.wait()==0
