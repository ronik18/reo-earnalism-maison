from field36 import *
import os
work=scratch
exe=work/'mineral'
sp.run(['clang++','-O3','-std=c++17','-ffast-math','-fno-modules','mineral36.cpp','-o',exe],env=dict(os.environ,TMPDIR=str(work.resolve())),check=True)
plate=D/A['nps14-0']['file']
assert sha(plate)==A['nps14-0']['sha256']
texture=sp.check_output(['ffmpeg','-v','error','-ss','1','-i',plate,'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
def animate(mode,length):
 proc=sp.Popen([exe,str(mode),str(length)],stdin=sp.PIPE,stdout=sp.PIPE)
 surface=texture
 if mode:
  rock=D/A['6']['file']
  assert sha(rock)==A['6']['sha256']
  surface=sp.check_output(['ffmpeg','-v','error','-ss','54','-i',rock,'-frames:v','1','-vf','crop=960:420:350:510,scale=1920:1080,eq=contrast=1.22:saturation=0.3:brightness=0.035','-f','rawvideo','-pix_fmt','rgb24','-'])
 proc.stdin.write(surface);proc.stdin.close()
 return proc
def bead(d,x,y,r,col):
 for j,s in enumerate([.42,.83,1]):
  k=r*(1-.25*j)
  d.ellipse((x-k,y-k,x+k,y+k),fill=tuple(int(v*s) for v in col)+(255,))
def section(n,gen):
 count=S[n]['frames']
 dst=out/f'{n}.mp4'
 enc=sp.Popen(encode.split()+[dst],stdin=sp.PIPE)
 k='nps14-0' if n==53 else '6'
 h=hashlib.sha256()
 for i in range(count):
  im=Image.frombytes('RGBA',(1920,1080),gen.stdout.read(1920*1080*4)).convert('RGB')
  d=ImageDraw.Draw(im)
  T=(i+(172 if n==59 else 0))/24
  for m in range(63):
   pos=(m*.618034+T*(.065+.012*(m%4)))%1
   y=1080*pos
   u=y+29*T+(0 if n==53 else 815)
   cx=960+112*math.sin(u*.0041)+54*math.sin(u*.0097+1.6)
   bank=213+37*math.sin(u*.0071+2)
   if y>T*330-25 and n==53:continue
   side=1 if m%2 else -1
   phase=0
   if n==53:
    phase=min(1,max(0,(T-3.8-(m%9)*.23)/2.2))
    dist=bank+58+27*math.sin(m)-(162+70*math.cos(m))*phase
   elif n==58:
    dist=49+34*math.cos(m) if side>0 else bank+82+34*math.cos(m)
   else:
    phase=min(1,max(0,(i-(0 if side<0 else 62)-m%6*3)/(42 if side<0 else 66)))
    dist=49+34*math.cos(m)+(bank+33)*(phase if side>0 else 1-phase)
   if n==59:phase=phase*phase*(3-2*phase);dist=49+34*math.cos(m)+(bank+33)*(phase if side>0 else 1-phase)
   x=cx+side*dist
   r=(5+m%11)*min(1,pos*13,(1-pos)*13)
   col=(255,189,65) if n==53 or side<0 else (228,148,255)
   if n==59 and phase>0 and phase<1:
    d.line((x-155*(1-phase)*phase,y-16,x,y),fill=col,width=4)
   bead(d,x,y,r,col)
  write(im,72,83,'Model   /   Rock on land' if n==53 else 'Model   /   Ocean floor')
  if n==53:
   if i<86:write(im,375,369,'Rainwater',69,True)
   else:
    write(im,364,377,'Weak acid',68,True)
    write(im,1546,643,'Minerals change',64,True,'#ffd58e')
  if n in (58,59):
   write(im,945,94,'Dots = ions',56,True)
  if n==58:
   if i<92:
    u=396+29*T+815; x=int(960+112*math.sin(u*.0041)+54*math.sin(u*.0097+1.6))
    for col,w in [('#04202e',16),('#9af6ff',8)]:
     d.line((480,396,x,396),fill=col,width=w)
     d.ellipse((x-w-6,390-w,x+w+6,402+w),fill=col)
    write(im,357,396,'Seawater',68,True)
   else:write(im,1546,632,'Heat and reaction',62,True,'#ffd58e')
  if n==59:
   if i<62:write(im,361,441,'Ions into water',65,True,'#ffcf81')
   else:write(im,1540,450,'Ions into rock',65,True,'#e8afff')
  im.paste(logo,mask=logo.getchannel('A'))
  if i in (0,52,111,count-1):im.resize((448,252)).save(scratch/f'{n}-{i}.jpg',quality=94)
  data=im.tobytes();enc.stdin.write(data);h.update(data)
 enc.stdin.close();assert not enc.wait()
 dump(dst.with_suffix('.json'),dict(file=str(dst),sha256=sha(dst),assets=[k,'mineral36'],source_sha256=sha(D/A[k]['file']),composited_rgb_sha256=h.hexdigest(),overlay_sha256=None))
 print(n,flush=True)
if __name__=='__main__':
 g=animate(0,196)
 section(53,g);assert not g.wait()
 g=animate(1,327)
 section(58,g);section(59,g);assert not g.wait()
