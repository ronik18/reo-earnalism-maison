"""Accent the opening following the existing cue chart, with the film's original instruments."""
from pathlib import Path
import hashlib,subprocess as sp,json
import numpy as np
R=48000
N=64*R
layer=np.zeros((N,2),'f')
src=Path('sessions/balance28b')
dest=Path('sessions/balance28c')
dest.mkdir()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-t','64','-f','f32le','-']),np.float32).reshape(-1,2)
def play(a,n,dur,level,pan,art):
 i=round(a*R)
 t=np.arange(round(dur*R))/R
 f=440*2**((n-69)/12)
 w=2*np.pi*f*t+.075*np.sin(31*t+n)
 if art==0: # bowed ensemble
  y=sum((np.sin(k*w)+.67*np.sin(k*w*1.002+.3)+.5*np.sin(k*w*.997-.8))/k**1.47 for k in range(1,8))
  y*=np.sin(np.pi*t/dur)**1.5*(1+.08*np.sin(21*t))
 elif art==1:
  y=(np.sin(w+.54*np.exp(-8*t)*np.sin(3*w))+.4*np.sin(2.003*w)+.2*np.sin(4.08*w))*np.exp(-4.8*t/dur)*(1-np.exp(-140*t))
 elif art==2:
  y=(np.sin(w)+.3*np.sin(w*2)+.1*np.sin(w*3))*np.sin(np.pi*t/dur)**.7
 else:
  y=np.sin(w+19*(1-np.exp(-29*t)))*np.exp(-9*t)*(1-np.exp(-500*t))
 y*=np.clip((dur-t)*14,0,1)
 for ch,c in enumerate([1-pan,pan]):
  s=i+round(110*abs(ch-pan));layer[s:s+len(y),ch]+=y*(level*c**.5)
# Two answer phrases. Salt traces a rising harmonic series before the air empties.
# The hull answers in contrary motion, ending with a low open fifth at the datum.
for start,root,voicing,duration in [
 (37.1,34,[50,53,60],2.5),(39.65,38,[53,57,62],2.0),(41.68,36,[52,55,62],2.48),
 (45.5,41,[53,57,60],2.55),(48,38,[50,57,65],2.8),(51,34,[53,57,62],2.7),
 (53.78,36,[52,55,62],2.45),(56.53,33,[52,55,60],1.49),(58.08,38,[50,53,57],2.63)]:
 play(start,root,duration,.035,.48,0)
 for j,n in enumerate(voicing):play(start+.04*j,n,duration-.15,.019,.21+.29*j,0)
for start,span,notes in [(37.23,2.3,[62,69,65,72]),(41.75,2.46,[60,64,67,72,76,79,84]),(45.52,4.8,[65,60,57,60,62,65,69,67]),(51,2.8,[62,57,53]),(53.77,2.28,[67,64,62,60]),(56.55,2.78,[69,67,64,60,57,53,50])]:
 for j,n in enumerate(notes):
  at=start+j*span/len(notes)
  play(at,n,1.04,.045 if j==0 else .031,.32+.36*(j%2),1)
  play(at+.19,n,1,.008,.68-.36*(j%2),1)
for at,n in [(42.5,36),(45.51,41),(51,34),(56.54,33),(59.55,38)]:
 play(at,n,.9,.108,.5,3)
 play(at,n+12,1.65,.055,.45,1)
for n in [38,45,62]:play(59.55,n,2.11,.031,.5,2)
bed=read(src/'bed.wav')
voice=read(src/'voice.wav')
t=np.arange(N)/R
blend=np.interp(t,[36.8,37.23,60.5,61.77],[0,1,1,0])[:,None]
room=np.interp(t,[37,41,42.55,43.88,44.34,45.31,45.53,49,51,53,56.3,56.54,58,59.56,61],[.42,.47,.26,.24,.04,.04,.48,.42,.25,.41,.08,.35,.43,.64,.7])
phrase=np.interp(t,[37,39.6,41.4,42.6,44.05,44.38,45.47,45.51,46.3,50,51,53.7,56.12,56.5,56.53,59.7,61],[1.08,.83,.66,.78,.87,0,0,.9,.62,.67,.89,.64,.5,.08,.86,.87,.71])
result=bed*(1-blend)+(bed*room[:,None]+layer*phrase[:,None])*blend
assert np.max(abs(result+voice))<1
for key in ('bed','voice','mix'):
 p=dest/(key+'.wav')
 sp.run(['cp','-c',str(src/p.name),str(p)],check=True)
 if key=='voice':continue
 x=(result if key=='bed' else result+voice)[36*R:62*R]
 buf=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=x.astype('f').tobytes())
 with p.open('r+b') as f:
  assert f.read(1024).index(b'data')==94
  f.seek(102+36*R*6);f.write(buf)
(dest/'gain.json').write_text(json.dumps(dict(inputs={p.name:sha(p) for p in (src/'bed.wav',src/'voice.wav',Path(__file__))},outputs={p.name:sha(p) for p in dest.glob('*.wav')}),indent=2)+'\n')
