from pathlib import Path
import numpy as np
import hashlib,sys,subprocess as sp,json
src=Path('sessions/balance29')
dest=Path('sessions/balance30')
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
 for a,b in [(409,430),(508,521)]:
  t=np.arange((b-a)*R)/R+a
  x=read(p,a,b-a).copy()
  if a==409:
   # Join shore to seabed. Return the opening motif as the question returns.
   tide=read(swell,5,b-a)
   x+=tide*np.interp(t,[409,411,412.7,414,416,430],[0,.003,.005,.003,0,0])[:,None]/max(.001,np.std(tide))
   recall=read(score,0,b-a)
   x+=np.roll(recall,14*R,axis=0)*np.interp(t,[409,423,423.7,425.3,426.3,427.6,428.5,430],[0,0,.10,.15,.11,.08,0,0])[:,None]
  else:
   # Remove the shore recording entirely on the Moon and end on a single taper.
   music=read(score,508,b-a)
   reach=np.interp(t,[508,511,514.55,520.50,520.74,521],[0,0,1,1,0,0])[:,None]
   shape=np.interp(t,[508,514,515,518,520.5,521],[.54,.53,.41,.39,0,0])[:,None]
   x=x*(1-reach)+music*shape*reach
  assert np.max(abs(x))<1
  buf=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=x.astype('f').tobytes())
  with p.open('r+b') as f:
   assert f.read(1024).index(b'data')==94
   f.seek(102+a*R*6);f.write(buf)
(dest/'gain.json').write_text(json.dumps(dict(inputs={p.name:sha(p) for p in [src/'bed.wav',src/'mix.wav',src/'voice.wav',score,swell,Path(__file__)]},outputs={p.name:sha(p) for p in dest.glob('*.wav')}),indent=2)+'\n')
