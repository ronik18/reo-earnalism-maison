from pathlib import Path
import numpy as np
import hashlib,sys,subprocess as sp,json
src=Path('sessions/balance30')
dest=Path('sessions/balance31')
dest.mkdir()
R=48000
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
score=Path(sys.argv[1])/'score-full/score.wav'
swell=Path(sys.argv[1])/'look/swell.mp3'
assert sha(score)=='cd2141eb39a7ee84fe6742ccc6de50d7e6939954c1939d97fade78bceaaa20c3'
assert sha(swell)=='2229c35696ab37905119f5960fdb90b4002cb41e2ef4707b76ed2c9581cac53c'
def read(p,start,duration):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',p,'-t',str(duration),'-ac','2','-ar','48000','-f','f32le','-']),np.float32).reshape(-1,2)
for key in ['bed','mix','voice']:
 p=dest/(key+'.wav')
 sp.run(['cp','-c',src/p.name,p],check=True)
 if key=='voice':continue
 for a,b in [(489,524)]:
  t=np.arange((b-a)*R)/R+a
  x=read(p,a,b-a).copy()
  # Take the unlooped score into one continuous swell leading up to the logo wash.
  music=read(score,489,b-a)
  swell_audio=read(swell,0,31)
  sea=np.zeros_like(x)
  sea[3*R:34*R]=swell_audio/np.std(swell_audio)
  sea*=np.interp(t,[489,492,497,509,515,519,521.2,523,524],[0,0,.004,.003,.003,.010,.011,0,0])[:,None]
  shape=np.interp(t,[489,498,507,515,520.7,524],[.60,.58,.58,.53,.48,0])[:,None]
  reach=np.interp(t,[489,490.4,520.72,521.9,524],[0,1,1,0,0])[:,None]
  gain=np.interp(t,[489,520.72,521.5,523.4,523.74,524],[1,1,.68,.77,1,1])[:,None]
  x=x*gain*(1-reach)+music*shape*reach+sea
  assert np.max(abs(x))<1
  buf=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=x.astype('f').tobytes())
  with p.open('r+b') as f:
   assert f.read(1024).index(b'data')==94
   f.seek(102+a*R*6);f.write(buf)
(dest/'gain.json').write_text(json.dumps(dict(inputs={p.name:sha(p) for p in [src/'bed.wav',src/'mix.wav',src/'voice.wav',score,swell,Path(__file__)]},outputs={p.name:sha(p) for p in dest.glob('*.wav')}),indent=2)+'\n')
