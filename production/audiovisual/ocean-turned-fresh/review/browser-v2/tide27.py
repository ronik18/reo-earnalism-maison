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
# Extend the existing original cue harmony with independent lines, bowed harmonics and tuned pulses.
R=48000
prev=root/'sessions/balance26'
v=dest/'voice.wav'
shutil.copyfile(prev/'voice.wav',v)
bed=raw(prev/'bed.wav').copy()
old=dev/'score-full/score.wav'
assert sha(old)=='cd2141eb39a7ee84fe6742ccc6de50d7e6939954c1939d97fade78bceaaa20c3'
score=raw(old).copy()
cues=json.load(open('../../score/cues.json'))
prog=['012','14','0321','2413','0415','135','054','23','1403','15','20','4310','2013','430','514','','231','1024','321','450','0132','762','6786','7','672786','8','','6']
chords=[(38,53,57,64),(34,50,53,57),(41,57,60,67),(36,52,55,62),(31,46,50,57),(33,52,55,60),(38,54,57,64),(31,47,50,57),(33,49,52,59)]
layer=np.zeros_like(score)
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
for i,(a,*_) in enumerate(cues[:25]):
 if i in [0,1,15,17,19]:continue
 b=cues[i+1][0]
 bars=max(1,round((b-a)/5.45))
 beat=(b-a)/bars
 for j in range(bars):
  t=a+j*beat
  r,h,k,p=chords[int(prog[i][j%len(prog[i])])]
  if i in (2,3,4,5,6,11,13,18,20,22):
   # diving figure, then crossing 3 against 2 in the two current layers
   for q in range(6):
    if i in (3,5,11) and q%2:continue
    play(t+q*beat/6,[r+12,k,h,p,k,h][q],1.25,.020 if q%3 else .031,.25+.47*(q%2),1)
   if i in (2,6,13,18,22):
    for q in (0,.5,.75):play(t+beat*q,r-5,.53,.035,.5,3)
  if i in (8,9,10,11):
   play(t,k+12,beat,.021,.24,2)
   play(t+.5*beat,h+12,beat*.5,.017,.73,2)
   if i==10:play(t,p+12,beat,.026,.58,1)
  if i in (4,6,7,8,12,13,14,16,20,21,22,23,24):
   for q,n in enumerate([r,h,k]):
    play(t+q*.08,n,beat*1.09,[.023,.016,.011][q],[.5,.24,.75][q],0)
   for q,n in enumerate(([k,p,h,k] if i<20 else [h,k,p,k])):
    play(t+q*beat/4,n+12*(i in (12,21,23,24)),beat*.32,.012+.005*(q==0),.36+.2*(q%2),2)
auto=np.load('sessions/balance2/automation.npz')
g=auto['grid']
for j in range(0,len(bed),R*5):
 s=slice(j,j+5*R)
 t=(j+np.arange(len(bed[s])))/R
 mod=np.interp(t,[0,17,21,81,85,135,140,171,182,210,233,244,270,281,285,313,336,341.4,346.4,350,362,364,398,401,410,412,426,431,453,459,474,490,505,513,514],[0,0,.56,.56,.76,.68,.91,.6,.92,.56,.4,.84,.55,.39,1,.78,.65,0,0,.89,.36,0,0,.88,.65,0,0,.64,.4,.95,.68,1,.9,.25,0])
 duck=10**(-np.interp(t,g,auto['duck'])/20)
 # Distinct sound fields. Preserve the recorded rain sequence, answer and logo.
 env=np.interp(t,[0,75,84,138,141,162,181,201,234,244,277,281,287,309,315,337,342,345,348,363,365,395,401,412,422,425,426,441,449,457,459,480,488,512,515],[1,1,.63,.63,.8,.62,.73,.75,.38,.63,.51,.47,.16,.55,.64,.61,1,1,.9,1,1,1,.81,1,1,1,1,.7,1,.97,.78,.74,.8,.68,1])
 music=score[s]*duck[:,None]
 bed[s]=(bed[s]-music)*env[:,None]+music*(1-.61*mod[:,None])+layer[s]*(mod*duck)[:,None]
del score
stem=save('orchestration.wav',layer)
del layer
b=save('bed.wav',bed)
y=raw(v)
bed[:len(y)]+=y
assert np.max(abs(bed))<1
m=save('mix.wav',bed)
(dest/'gain.json').write_text(json.dumps(dict(inputs={i.name:sha(i) for i in [old,prev/'bed.wav',v,Path(__file__)]},outputs={i.name:sha(i) for i in [m,b,v,stem]}),indent=2)+'\n')
sp.run(['ffmpeg','-v','error','-n','-i',str(m),'-c:a','aac','-b:a','320k',str(dest/'mix.m4a')],check=True)
