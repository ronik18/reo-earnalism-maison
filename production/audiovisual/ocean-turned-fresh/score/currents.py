# SPDX-License-Identifier: MIT
import numpy as np, soundfile as sf,json,functools
R=48000
end=531.75
m=np.zeros((round(R*end),2),'f')
cues=json.load(open('cues.json'))
json.dump([dict(at=a,kind=k,scene=s,mood=u,hit=h) for a,k,s,u,h in cues],open('cue-sheet.json','w'),indent=2)
@functools.lru_cache(None)
def sound(k,bow):
 t=np.arange(R*(9 if bow else 4))/R
 w=t*2*np.pi*440*2**((k-69)/12)
 if bow:
  y=sum(np.sin((1+j*.0016)*w*i+.12*j*np.sin(t*25+j*i))/i**1.85 for i in range(1,5) for j in [-1,0,1])/3
  y*=np.sin(t*np.pi/9)**1.3
 else:
  y=(np.sin(w+.22*np.sin(w*2.01)*np.exp(-4*t))+.39*np.sin(2.002*w)*np.exp(-2*t)+.18*np.sin(4.019*w)*np.exp(-4*t))
  y*=(1-np.exp(-88*t))*np.exp(-1.46*t)*np.minimum(1,4-t)
 return y.astype('f')
def note(a,k,g,p=.5,bow=False):
 y=sound(k,bow)
 for j in range(1 if bow else 5):
  start=round((a+j*.151)*R)
  if start>=len(m):break
  part=m[start:start+len(y)]
  part+=y[:len(part),None]*(g*(1 if not j else .32*.66**j)*np.sqrt([2-2*p,2*p])).astype('f')
  p=1-p
# bass, colour, fifth, ninth or seventh
chords=[(38,53,57,64),(34,50,53,57),(41,57,60,67),(36,52,55,62),(31,46,50,57),(33,52,55,60),(38,54,57,64),(31,47,50,57),(33,49,52,59)]
prog=['012','14','0321','2413','0415','135','054','23','1403','15','20','4310','2013','430','514','','231','1024','321','450','0132','762','6786','7','672786','8','','6']
for i,(a,kind,*_) in enumerate(cues):
 b=cues[i+1][0] if i+1<len(cues) else end
 if not prog[i]:continue
 bars=max(1,round((b-a)/5.45))
 step=(b-a)/bars
 for j in range(bars):
  t=a+j*step
  r,x,y,z=chords[int(prog[i][j%len(prog[i])])]
  for h,(key,pan) in enumerate(zip((r,r+7,x,z),(.5,.36,.68,.26))):
   note(max(0,t-1.48+.18*h),key,[.71,.39,.32,.21][h],pan,True)
  note(t,r+12,.63 if j else 1)
  if i in [3,4,5,6,8,11,13,17,18]:
   for n in range(1,8 if i in [13,18] else 5):
    note(t+n*step/8,[r+12,y,x,y,z,y,x,y][n],.235+.055*(n%2),.29+.42*(n%2))
  phrase=[[r+24,y+12,x+12,z],[z,y,x,r+12],[x+12,y+12,z+12,y],[y,z,r+24,x]][(i+j)%4]
  if i in [0,12,20,22,24,27] and not j:phrase=[62,69,65 if i<22 else 66,64,57]
  if i in [8,9,10,17,25]:phrase=[k+12 for k in phrase]
  if i in [4,6,19]:phrase=[k-12 for k in phrase]
  for n,key in enumerate(phrase):
   if j and (n+j+i)%3==0:continue
   note(t+[0,.11,.34,.43,.65][n]*step,key,(1.05 if not j else .58)*[1,.79,.74,.66,.43][n],.31+.17*((n+j)%3))
# Smooth slow level changes and anticipate voice entrances
pos=np.arange(len(m)//480)*.01
rms=np.sqrt(np.mean(m.reshape(-1,960)**2,axis=1))
v,sr=sf.read('../Ocean-voice-level-v4.wav',dtype='float32')
assert sr==R and len(v)==23459592
vo=np.zeros(len(pos))
vo[:len(v)//480]=np.sqrt(np.mean(v[:len(v)//480*480].reshape(-1,960)**2,axis=1))
duck=np.convolve((vo>.012).astype(float),np.ones(45),'same').clip(0,1)
duck=np.convolve(duck,np.hanning(37)/18,'same')
gain=.037/np.maximum(.42,np.sqrt(np.convolve(rms**2,np.hanning(501)/250,'same')))*(1-.52*duck)
gain*=np.interp(pos,[0,3.6,4,341.7,342.66,346.21,346.24,488.75,490.75,520.49,520.75,523.75,523.78,529.25,531.73],[1,1,.79,.79,0,0,.82,.82,1.32,1.32,0,0,1.3,1.3,0])
gain*=np.interp(pos,[0,17,19.94,488.75,490.75],[1.31,1.31,1.82,1.82,1.29])
for a in range(0,len(m),R):
 chunk=m[a:a+R]
 chunk*=np.interp((a+np.arange(len(chunk)))/R,pos,gain)[:,None]
sf.write('score.wav',m,R,subtype='PCM_24')
