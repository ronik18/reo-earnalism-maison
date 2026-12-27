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
import shutil
prev=root/'sessions/balance2'
s=dev/'look/surf.mp3'
assert sha(s)=='372d12d439a03b5ca1e4eb87b0c7305e352f0a3492adecf99636cfc3813d92f4'
v=dest/'voice.wav'
shutil.copyfile(prev/'voice.wav',v)
x=raw(prev/'bed.wav').copy()
surf=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(s),'-ar','48000','-ac','2','-f','f32le','-']),np.float32).reshape(-1,2)
u=np.arange(6*48000)/48000+341
amp=np.interp(u,[341,342.5,343,344.35,344.87,345.1,345.9,346.27,347],[0,1,1,.69,0,0,.74,.29,0])
x[341*48000:347*48000]+=surf[:len(u)]*(amp*.009/np.sqrt(np.mean(surf**2)))[:,None]
b=save('bed.wav',x)
y=raw(v)
x[:len(y)]+=y
m=save('mix.wav',x)
(dest/'gain.json').write_text(json.dumps(dict(inputs={i.name:sha(i) for i in [s,prev/'bed.wav',v]},outputs={i.name:sha(i) for i in [m,b,v]}),indent=2)+'\n')
sp.run(['ffmpeg','-v','error','-n','-i',str(m),'-c:a','aac','-b:a','320k',str(dest/'mix.m4a')],check=True)
