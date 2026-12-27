"""Recover pan displacement directly from the native image and sample in camera distance."""
from field32 import *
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
 enc=sp.Popen(encode.split()+[dst],stdin=sp.PIPE)
 with source(p,t,N) as dec:
  im=read(dec);j=0
  for i,d in enumerate(targets):
   while j<N-1 and d>.5*(distance[j]+distance[j+1]):
    im=read(dec);j+=1
   shift=sign*d-pos[j]
   assert abs(shift)<12
   fr=im.transform((W,H),Image.Transform.AFFINE,(.985,0,14.4+shift,0,.985,8.1),Image.Resampling.BICUBIC)
   write(fr,76,85,'Today')
   if n==5:write(fr,72,190,'Displacement',65)
   fr.paste(logo,mask=logo.getchannel('A'))
   if i in (0,count//2,count-1):fr.resize((400,225)).save(scratch/f'{n}-{i}.jpg')
   data=fr.tobytes();h.update(data);enc.stdin.write(data)
  for _ in range(j+1,N):read(dec)
 enc.stdin.close();assert not enc.wait()
 dump(dst.with_suffix('.json'),dict(file=str(dst),sha256=sha(dst),assets=['harbor'],source_sha256=sha(p),composited_rgb_sha256=h.hexdigest(),overlay_sha256=None))
 dump(Path(f'evidence/32/track{n}.json'),dict(source_positions=pos,target_positions=list(targets)))
if __name__=='__main__':
 for n,t,N in [(5,49.15,92),(68,45.12,48)]:
  if not (out/f'{n}.json').exists():pan(n,t,N)
