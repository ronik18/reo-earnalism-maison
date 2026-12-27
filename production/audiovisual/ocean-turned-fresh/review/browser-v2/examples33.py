"""Recover pan displacement directly from the native image and sample in camera distance."""
from field33 import *
def source(p,t,N):
 return sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(t),'-i',p,'-frames:v',str(N),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
def read(proc):
 return Image.frombytes('RGB',(W,H),proc.stdout.read(W*H*3))
def track(im):
 a=np.asarray(im.convert('L'))[280:708:4,160:-160].astype('f')
 return np.fft.rfft(a*np.hanning(a.shape[1]),axis=1)
def pan(n,t,N):
 p=D/A['harbor']['file'];assert sha(p)==A['harbor']['sha256']
 pos=[0.]
 with source(p,t,N) as dec:
  for j in range(N):
   b=track(read(dec))
   if j:
    cross=last*b.conj()
    power=np.abs(cross)
    c=np.fft.irfft(cross/(power+1e3),axis=1).mean(0)
    k=c.argmax();a0,a1,a2=c[k-1],c[k],c[(k+1)%len(c)]
    step=(k if k<100 else k-len(c))+.5*(a2-a0)/(2*a1-a0-a2)
    pos.append(pos[-1]+step)
   last=b
 print(n,np.round(pos[:14],2),np.round(pos[-4:],2),flush=True)
 sign=1 if pos[-1]>0 else -1
 distance=np.maximum.accumulate(sign*np.array(pos))
 assert distance[-1]>85
 count=S[n]['frames']
 targets=np.linspace(distance[2],distance[-3],count)
 dst=out/f'{n}.mp4'
 h=hashlib.sha256()
 enc=sp.Popen(encode.replace('crf 19','crf 20').split()+[dst],stdin=sp.PIPE)
 with source(p,t,N) as dec:
  im=read(dec);j=0
  for i,d in enumerate(targets):
   while j<N-1 and d>.5*(distance[j]+distance[j+1]):
    im=read(dec);j+=1
   shift=sign*d-pos[j]
   assert abs(shift)<12
   # Ease in to the boat in the foreground and follow the waterline.
   f=i/(count-1);r=.838-.118*f*f*(3-2*f)
   cx=1090-238*f
   x0=max(18,min(W-W*r-18,cx-960*r))
   y0=H-H*r-15
   fr=im.transform((W,H),Image.Transform.AFFINE,(r,0,x0+shift,0,r,y0),Image.Resampling.BICUBIC)
   x=(1364-(d-targets[0])-x0)/r;y=(823-y0)/r
   write(fr,76,85,'Today   /   Displacement')
   pen=ImageDraw.Draw(fr,'RGBA')
   # Track the boat rather than the pier. The pointer stops just outside the bow.
   pen.line((x+93,y-38,x+167,y-181,x+224,y-181),fill=(3,19,30,220),width=13)
   pen.line((x+93,y-38,x+167,y-181,x+224,y-181),fill='#ffcf71',width=7)
   pen.ellipse((x+81,y-50,x+105,y-26),fill='#ffcf71')
   write(fr,int(x+246),int(y-181),'Hull',60)
   fr.paste(logo,mask=logo.getchannel('A'))
   if i in (0,count//2,count-1):fr.resize((400,225)).save(scratch/f'{n}-{i}.jpg')
   data=fr.tobytes();h.update(data);enc.stdin.write(data)
  for _ in range(j+1,N):read(dec)
 enc.stdin.close();assert not enc.wait()
 dump(dst.with_suffix('.json'),dict(file=str(dst),sha256=sha(dst),assets=['harbor'],source_sha256=sha(p),composited_rgb_sha256=h.hexdigest(),overlay_sha256=None))
 dump(Path(f'evidence/33/track{n}.json'),dict(source_positions=pos,target_positions=list(targets)))
if __name__=='__main__':
 for n,t,N in [(5,49.15,92)]:
  if not (out/f'{n}.json').exists():pan(n,t,N)

def other(im,i):
 write(im,74,84,'Today   /   Another fish')
 write(im,76,204,'Batfish',68,False,'#ffcf71')
if not (out/'17.json').exists():
 p=D/A['79']['file'];assert sha(p)==A['79']['sha256']
 cut(17,p,'fps=24,eq=contrast=1.04:saturation=1.02',15,other)
