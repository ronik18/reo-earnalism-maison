from pathlib import Path
import numpy as np
import hashlib,sys,subprocess as sp,json
src=Path('sessions/balance31')
dest=Path('sessions/balance32')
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
 for a,b in [(295,319),(490,515)]:
  t=np.arange((b-a)*R)/R+a
  x=read(p,a,b-a).copy()
  # Open a quiet space for sinking, then let the already composed pulse return
  # with the southbound current and widen on the net heat transfer.
  bed=read(src/'bed.wav',a,b-a)
  if a==295:
   gain=np.interp(t,[295,298,300,301.9,303.1,306.4,309.3,311,315.3,316.4,319],[1,.89,.48,.31,.45,.92,1,.88,.71,.65,1])
   width=np.interp(t,[295,301,306,309,318],[1,.35,.95,1.16,1])
   mid=bed.mean(axis=1,keepdims=True)
   new=(mid+(bed-mid)*width[:,None])*gain[:,None]
  else:
   # Join the pre-existing credit music into a single falling phrase.
   new=bed*np.interp(t,[490,493,500,508,513.8,515],[1,.99,.96,.77,.94,1])[:,None]
  x+=new-bed
  assert np.max(abs(x))<1
  buf=sp.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=x.astype('f').tobytes())
  with p.open('r+b') as f:
   assert f.read(1024).index(b'data')==94
   f.seek(102+a*R*6);f.write(buf)
(dest/'gain.json').write_text(json.dumps(dict(inputs={p.name:sha(p) for p in [src/'bed.wav',src/'mix.wav',src/'voice.wav',score,swell,Path(__file__)]},outputs={p.name:sha(p) for p in dest.glob('*.wav')}),indent=2)+'\n')
