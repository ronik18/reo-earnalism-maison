"""Independent audio transport check around each caption, without decoder timestamp inference."""
from pathlib import Path
import hashlib, json, subprocess
import numpy as np
reg=json.load(open('final34/final-assets.json'))
def decode(path,expected):
 with open(path,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected
 return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a:0','-ar','16000','-ac','1','-f','f32le','-']),dtype='<f4')
x=decode('sessions/balance34/voice.wav',next(r['sha256'] for r in reg['assets'] if r['id']=='levelled-narration'))
y=decode('final34/ocean-master-v3.4.mp4',reg['master_sha256'])
rows=[]
for cue in Path('final34/Ocean.en.srt').read_text().strip().split('\n\n'):
 n,clock,*_=cue.splitlines()
 h,m,s=clock[:12].replace(',','.').split(':')
 a=round((3600*int(h)+60*int(m)+float(s)-.1)*16000)
 b=a+12800
 v=x[a:b].astype(float)
 z=y[a-4800:b+4800].astype(float)
 cross=np.fft.irfft(np.fft.rfft(z,65536)*np.fft.rfft(v,65536).conj())[:9601]
 e=np.r_[0,np.cumsum(z*z)]
 norm=cross/np.sqrt(np.maximum(1e-16,np.sum(v*v)*(e[len(v):]-e[:-len(v)])))
 rows.append(dict(cue=int(n),lag_samples=int(np.argmax(norm)-4800),correlation=round(float(np.max(norm)),6)))
print(len(rows),max(abs(r['lag_samples']) for r in rows),min(r['correlation'] for r in rows))
Path('evidence/34/cue-sync.json').write_text(json.dumps(dict(master=reg['master_sha256'],sample_rate=16000,search_ms=300,window_ms=[-100,700],results=rows),indent=2)+'\n')
