from pathlib import Path
import numpy as np
import hashlib,sys,subprocess as sp,json
src=Path('sessions/balance28c')
dest=Path('sessions/balance29')
dest.mkdir()
R=48000
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
surf=Path(sys.argv[1])/'look/surf.mp3'
assert sha(surf)=='372d12d439a03b5ca1e4eb87b0c7305e352f0a3492adecf99636cfc3813d92f4'
def read(p,start,duration):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',p,'-t',str(duration),'-ac','2','-ar','48000','-f','f32le','-']),np.float32).reshape(-1,2)
wash=read(surf,0,6)
wash=wash/np.sqrt(np.mean(wash**2))
for key in ['bed','mix','voice']:
 p=dest/(key+'.wav')
 sp.run(['cp','-c',src/p.name,p],check=True)
 if key=='voice':continue
 for a,b in [(342,348),(489,521)]:
  t=np.arange((b-a)*R)/R+a
  x=read(p,a,b-a).copy()
  if a==342:
   # Carry quiet moving water through the breath. Leave the spoken response untouched.
   x+=wash*np.interp(t,[342,344,344.85,345.15,345.94,346.6,348],[0,.001,.005,.004,.005,.002,0])[:,None]
  else:
   # Continuous surf decays once into the protected sting at 520.75.
   for start in [489,493.6,498,502.5,507,511,514.7]:
    u=t-start
    active=(u>=0)&(u<6)
    env=np.interp(u[active],[0,1.5,4.2,6],[0,1,1,0])*np.interp(t[active],[489,494,505,513,518,520.45],[0,.011,.009,.011,.006,0])
    x[active]+=wash[:len(env)]*env[:,None]
   x*=np.interp(t,[489,491,510,515,520,520.65],[1,.92,.88,.85,.9,1])[:,None]
  assert np.max(abs(x))<1
  buf=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=x.astype('f').tobytes())
  with p.open('r+b') as f:
   assert f.read(1024).index(b'data')==94
   f.seek(102+a*R*6);f.write(buf)
(dest/'gain.json').write_text(json.dumps(dict(inputs={p.name:sha(p) for p in [src/'bed.wav',src/'mix.wav',src/'voice.wav',surf,Path(__file__)]},outputs={p.name:sha(p) for p in dest.glob('*.wav')}),indent=2)+'\n')
