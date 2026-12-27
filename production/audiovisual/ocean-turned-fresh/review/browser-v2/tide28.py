"""Ocean 2.8. Ride the recorded stems on their original clock."""
import hashlib, json, re, subprocess as sp, sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[4]/'skills/earnalism-audiovisual/software'))
from eav import audiocheck as meter
R = 48000
dev = Path(sys.argv[1])
assert sys.argv[2] == 'balance28'
dest = root/'sessions/balance28'
assert not dest.exists()
prev = root/'sessions/balance27'
voice = prev/'voice.wav'
base = root/'sessions/balance26/bed.wav'
old = dev/'score-full/score.wav'
parts = prev/'orchestration.wav'
auto = root/'sessions/balance2/automation.npz'
cuefile = root/'../../score/cues.json'
pins = json.loads((prev/'gain.json').read_text())
ff = ['ffmpeg','-v','error','-n']
fmt = ['-f','f32le','-ar','48000','-ac','2']
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def raw(path, *filters):
    data = sp.check_output(ff+['-i',str(path),*filters,*fmt,'-'])
    return np.frombuffer(data,'<f4').reshape(-1,2)

def save(name,x):
    p = dest/name
    sp.run(ff+fmt+['-i','-','-c:a','pcm_s24le',str(p)],
           input=memoryview(x).cast('B'),check=True)
    return p

inputs = {p.name:sha(p) for p in (voice,base,old,parts,auto,cuefile,Path(__file__))}
for p in (voice,parts,base,old):
    assert inputs[p.name] == pins['outputs' if p in (voice,parts) else 'inputs'][p.name]
cues = json.loads(cuefile.read_text())
a = np.load(auto)
grid, duck = a['grid'], a['duck']
bed = raw(prev/'bed.wav').copy()
assert len(bed)==25524000
# Entry, original phrase, counterline, location, stereo width, low-pass blend.
# Crossfade the two existing readings of each chord. Keep rests and exposed
# recordings outside the edit regions untouched.
rides = [
 [(42, .66,.56,.64,1,0),(61,.9,.19,.92,1,0),(78,.53,.69,1,.98,0),
  (83,.27,.8,.94,.42,.93),(106,.46,.59,.82,.52,.86),
  (115,.83,.21,.72,.7,.64),(134,.45,.75,.55,.85,.46),
  (139,.24,.92,.63,.57,.71),(153,.48,.64,.55,.8,.43),
  (161,.92,.12,.92,1.1,0),(177,.82,.18,.89,1.1,0),
  (184,.44,.79,.74,1.28,0),(211,.33,.71,.59,1.3,0),
  (217,.16,.84,.39,1.36,0),(235,.12,.51,.27,1.38,0),
  (237,.37,.98,.34,1.33,0),(244,.18,.66,.3,1.32,0),
  (247,.83,.26,.81,.76,.39),(264,.39,.74,.6,.91,.22),
  (280,.22,.4,.35,.75,.5),(283,.85,.49,.87,1.22,0),
  (303,.42,.77,.77,1.12,0),(310,.84,.36,.86,1.05,0),
  (327,.26,.94,.65,1.16,.11),(330,.73,.22,.71,.84,.36),
  (339,.31,.21,.62,.63,.6)],
 [(400,.73,.38,.94,1,0),(410,.38,.81,.83,1.1,0),
  (414,.85,0,.96,.42,.91),(424,.5,0,.69,.5,.84),
  (427,.29,.95,.83,1.23,0),(445,.82,.29,.8,1,0)],
 [(466,.41,.81,.76,1,0),(471,.91,.19,.87,1.18,0),
  (484,.58,.67,.92,1.1,0),(491,.67,.45,1,1.04,0),
  (504,.58,.42,1.06,1,0),(513,.56,.24,1.11,.98,.09),
  (515,.53,0,1.13,.96,.13),(519,.39,0,1.04,.92,.25),
  (520.49,.2,0,1,.95,.36)]]
source = raw(base)
music = raw(old)
line = raw(parts)
for points in rides:
    keys = np.array(points).T
    start,end = keys[0,[0,-1]]
    lo,hi = round(start*R),round(end*R)
    for j in range(lo,hi,4*R):
        s = slice(j,min(j+4*R,hi))
        t = np.arange(j,s.stop)/R
        phrase,reply,field,width,shade = [np.interp(t,keys[0],k) for k in keys[1:]]
        gain = 10**((.15-np.interp(t,grid,duck))/20)
        room = source[s]-music[s]*gain[:,None]
        # Follow the source bar lengths. Dive in pairs, then sweep in
        # three against four around the ocean loop.
        for i in (4,5,6,12,13,18,20,22):
            left,right = cues[i][0],cues[i+1][0]
            if right<=t[0] or left>=t[-1]: continue
            bar = (right-left)/max(1,round((right-left)/5.45))
            u = (t-left)/bar
            w = np.clip(np.minimum(t-left,right-t),0,1)
            beats = 2 if i<=6 else 3 if i in (12,13) else 4
            swing = np.cos(2*np.pi*beats*u)
            phrase *= 1+w*(.25*swing-.11)
            reply *= 1+w*(.28*np.cos(2*np.pi*(4 if beats==3 else 3)*u)-.1)
            field *= 1+.17*w*np.sin(2*np.pi*u)
            room[:,0] *= 1+.21*w*np.sin(np.pi*u)
            room[:,1] *= 1-.21*w*np.sin(np.pi*u)
        x = room*field[:,None]+music[s]*(gain*phrase)[:,None]+line[s]*(gain*reply)[:,None]
        x += (x-x.mean(axis=1,keepdims=True))*(width-1)[:,None]
        # Symmetric triangular smoothing, with a dry path for articulation.
        smooth = x
        for _ in range(2):
            acc = np.pad(smooth,((18,17),(0,0)),mode='edge').cumsum(axis=0)
            smooth = (acc[35:]-acc[:-35])/35
        x += (smooth-x)*shade[:,None]
        fade = np.clip(np.minimum((t-start)/2,(end-t)/(.06 if end>520 else 2)),0,1)
        bed[s] += ((x-bed[s])*(.5-.5*np.cos(np.pi*fade))[:,None]).astype('f')
del source,music,line
# Meter the proposed PCM in memory. Apply only local shoulders where needed.
log = sp.run(['ffmpeg','-hide_banner','-nostats',*fmt,'-i','-','-af','ebur128','-f','null','-'],
             input=memoryview(bed).cast('B'),stderr=sp.PIPE,check=True).stderr.decode()
levels = {round(float(t),1):float(l) for t,l in re.findall(r't:\s*([\d.]+).*? S:\s*(-?[\d.]+)',log)}
windows = meter.speech_windows(meter.short_term_series(voice),meter.speech_spans(voice),.5)
dip = np.zeros_like(grid)
for t,l in windows:
    deficit = 12.4+levels[round(t,1)]-l
    if deficit>0:
        edge = np.clip((np.abs(grid-(t-1.5))-1.55)/.85,0,1)
        dip = np.maximum(dip,deficit*(.5+.5*np.cos(np.pi*edge)))
for points in rides:
    start,end = points[0][0],points[-1][0]
    for j in range(round(start*R),round(end*R),4*R):
        s = slice(j,min(j+4*R,round(end*R)))
        t = np.arange(j,s.stop)/R
        fade = np.clip(np.minimum(t-start,end-t)*2,0,1)
        bed[s] *= (10**(-fade*np.interp(t,grid,dip)/20))[:,None]
y = raw(voice)
assert len(y)==23459592 and np.max(np.abs(bed[:len(y)]+y))<1
dest.mkdir()
v = dest/'voice.wav'
sp.run(['/bin/cp','-c',str(voice),str(v)],check=True)
assert sha(v)==inputs['voice.wav']
b = save('bed.wav',bed)
bed[:len(y)] += y
m = save('mix.wav',bed)
aac = dest/'mix.m4a'
sp.run(ff+['-i',str(m),'-c:a','aac','-b:a','320k',str(aac)],check=True)
report = dict(inputs=inputs,reference_bed=sha(prev/'bed.wav'),max_extra_duck_db=float(dip.max()),
              outputs={p.name:sha(p) for p in (m,b,v,aac)})
(dest/'gain.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
