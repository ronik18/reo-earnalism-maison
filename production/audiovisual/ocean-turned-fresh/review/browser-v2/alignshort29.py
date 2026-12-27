from vertical29 import *
import numpy as np
def read(path,n,at=0):
 data=sp.check_output(['ffmpeg','-v','error','-i',path,'-vn','-af',f'aresample=48000,atrim=start_sample={at}:end_sample={at+n},apad=whole_len={n}','-ac','2','-ar','48000','-f','f32le','-'])
 return np.frombuffer(data,'f').reshape(n,2).copy()
for k,F,S,gain in [('waterline',444,82,1.33),('ice',491,6061,.35)]:
 n=F*2000
 v=read('sessions/balance29/voice.wav',n-96000,S*2000)
 b=read('sessions/balance29/bed.wav',n,S*2000)
 v[:1200]*=np.linspace(0,1,1200)[:,None];v[-1392:]*=np.linspace(1,0,1392)[:,None]
 b[:8160]*=np.linspace(0,1,8160)[:,None];b[-67200:]*=np.linspace(1,0,67200)[:,None]
 b[:len(v)]+=v
 x=np.concatenate((b,read(w/'portrait.mp4',144000),read(w/'cta.wav',144000)))*10**(gain/20)
 assert np.max(np.abs(x))<1
 sp.run(['ffmpeg','-v','error','-n','-i',w.parent/'audio-v1'/f'{k}.mp4','-f','f32le','-ar','48000','-ac','2','-i','-','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','faststart',o/f'{k}.mp4'],input=x.astype('f').tobytes(),check=True)
