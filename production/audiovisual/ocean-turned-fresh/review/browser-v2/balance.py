"""Repair speech-window levels on the frozen timeline. No new recordings or score."""
import hashlib,json,subprocess as sp,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[4]/'skills/earnalism-audiovisual/software'))
from eav import audiocheck as meter
dev=Path(sys.argv[1])
dest=root/'sessions'/sys.argv[2]
dest.mkdir()
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def raw(p):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-']),dtype='<f4').reshape(-1,2)
def save(name,x,limit=False):
    p=dest/name
    cmd=['ffmpeg','-n','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-']
    if limit:cmd+=['-af','aresample=192000,alimiter=limit=0.70:attack=5:release=100:level=0:latency=1,aresample=48000']
    sp.run(cmd+['-c:a','pcm_s24le',str(p)],input=memoryview(np.ascontiguousarray(x)).cast('B'),check=True)
    return p
mix=dev/'sound3/mix.wav'
voice=dev/'Ocean-voice-level-v4.wav'
assert sha(mix)=='3b71ef81827c278775af77cd932c859063b615038da7215f52ee839c7c2503ec'
assert sha(voice)=='dda8a347d641abf96cd0070628399eaeb78b5bbe6e254cf141f8822ce5cac065'
x=raw(mix).copy()
y=raw(voice)*np.float32(10**(.15/20))
assert len(x)==25524000 and len(y)==23459592
x[:len(y)]-=y
prior=Path(sys.argv[3]) if len(sys.argv)>3 else None
bed=prior/'original-bed.wav' if prior else save('original-bed.wav',x)
spans=meter.speech_spans(voice)
series=meter.short_term_series(voice)
background={round(t*10):s for t,s in meter.short_term_series(bed)}
# Extend a smooth raised-cosine shoulder around each affected three-second window.
grid=np.arange(0,531.8,.01)
vg=np.zeros_like(grid)
duck=np.zeros_like(grid)
for t,s in meter.speech_windows(series,spans,.47):
    t=round(t,1)
    edge=np.maximum(0,np.abs(grid-(t-1.5))-1.55)
    w=.5+.5*np.cos(np.minimum(edge/1.25,1)*np.pi)
    boost=max(0,-17.6-(s+.15))
    reduce=max(0,12.45-(s+.15+boost-background[round(t*10)]))
    vg=np.maximum(vg,boost*w)
    duck=np.maximum(duck,reduce*w)
if prior:
    # Measure the first render after limiting. Recalculate speech coverage and
    # correct only the remaining low windows, using the original source again.
    oldv=prior/'voice.wav'
    v=meter.short_term_series(oldv)
    iv=meter.speech_spans(oldv)
    noise={round(t*10):s for t,s in meter.short_term_series(prior/'bed.wav')}
    extra=np.zeros_like(grid)
    dip=np.zeros_like(grid)
    for t,s in meter.speech_windows(v,iv,.46):
        deficit=-17.8-s
        margin=12.25-s+noise[round(t*10)]
        if deficit<=0 and margin<=0:continue
        edge=np.maximum(0,np.abs(grid-(round(t,1)-1.5))-1.55)
        w=.5+.5*np.cos(np.minimum(edge/.9,1)*np.pi)
        extra=np.maximum(extra,(deficit*1.25+.25)*w if deficit>0 else 0)
        dip=np.maximum(dip,margin*w)
    vg+=extra
    duck+=dip
def apply(samples,curve):
    for i in range(0,len(samples),480000):
        z=samples[i:i+480000]
        gain=np.interp((np.arange(len(z))+i)/48000,grid,curve)
        z*=np.float32(10**(gain/20))[:,None]
apply(y,vg)
apply(x,-duck)
voice2=save('voice.wav',y,True)
bed2=save('bed.wav',x)
del y
fixed=raw(voice2)
assert len(fixed)==23459592
x[:len(fixed)]+=fixed
assert abs(x).max()<1
out=save('mix.wav',x)
report=dict(inputs={p.name:sha(p) for p in (mix,voice)},outputs={p.name:sha(p) for p in (voice2,bed2,out)},peak=float(abs(x).max()),max_boost_db=float(vg.max()),max_duck_db=float(duck.max()),voice_seconds=float(np.sum(vg>0)/100),duck_seconds=float(np.sum(duck>0)/100))
print(report,flush=True)
(dest/'gain.json').write_text(json.dumps(report,indent=2)+'\n')
np.savez(dest/'automation.npz',grid=grid,voice=vg,duck=duck)
