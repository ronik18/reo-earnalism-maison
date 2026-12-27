"""Accent the opening following the existing cue chart, with the film's original instruments."""
from pathlib import Path
import hashlib,subprocess as sp,json
import numpy as np
R=48000
N=64*R
layer=np.zeros((N,2),'f')
src=Path('sessions/balance28')
dest=Path('sessions/balance28b')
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
for a,r,accent in [(3.6,38,1),(8.18,34,1),(11.84,34,0),(14.76,31,1),(19.945,38,1),(23.665,38,1),(29.545,36,0),(33.925,41,0),(36.945,34,1),(39.67,34,1),(41.73,34,0),(45.53,41,1),(50.33,41,0),(54.5,31,0),(56.54,31,1),(59.56,31,1)]:
 play(a,r,1.2,.085 if accent else .043,.48,3)
 play(a,r,3.4,.049,.5,0)
 play(a+.015,r+19,2.6,.036,.29,1)
 play(a+.082,r+24,1.96,.041,.68,1)
 if a in (11.84,36.945,56.54):
  for j,n in enumerate([24,19,15,12,7,0]):play(a+j*.39,r+n,1.22,.039,.72-j*.09,1)
 if a==45.53:
  for j,n in enumerate([0,7,12,16,19,24,28,33]):play(a+j*.35,r+n,2.16,.03,.25+.43*(j%2),1)
bed=read(src/'bed.wav')
voice=read(src/'voice.wav')
t=np.arange(N)/R
blend=np.minimum(1,np.clip((64-t)/2,0,1)*np.clip((t-2)/1.5,0,1))[:,None]
# Preserve the unscored room entrance. Limit short-term energy relative to the previous bed.
raw=bed*(1-.36*blend)+layer
def env(x):return np.mean(x.reshape(-1,12000,2)**2,axis=(1,2))
amp=np.minimum(1,np.sqrt((env(bed)*.85+.000004)/(env(raw)+1e-9)))
gain=np.interp(t,np.arange(len(amp))*.25+.125,amp)
result=bed*(1-blend)+raw*blend*gain[:,None]
assert np.max(abs(result+voice))<1
for key in ('bed','voice','mix'):
 p=dest/(key+'.wav')
 sp.run(['cp','-c',str(src/p.name),str(p)],check=True)
 if key=='voice':continue
 x=result if key=='bed' else result+voice
 buf=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=x.astype('f').tobytes())
 with p.open('r+b') as f:
  assert f.read(1024).index(b'data')==94
  f.seek(102);f.write(buf)
sp.run(['ffmpeg','-v','error','-n','-i',str(dest/'mix.wav'),'-c:a','aac','-b:a','320k',str(dest/'mix.m4a')],check=True)
(dest/'gain.json').write_text(json.dumps(dict(inputs={p.name:sha(p) for p in (src/'bed.wav',src/'voice.wav',Path(__file__))},outputs={p.name:sha(p) for p in dest.iterdir()}),indent=2)+'\n')
