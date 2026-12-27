import numpy as np,json,subprocess as sp
from pathlib import Path
x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','sessions/balance34/voice.wav','-ar','16000','-ac','1','-f','f32le','-']),np.float32)
levels=10*np.log10(1e-12+np.mean(x[:len(x)//80*80].reshape(-1,80)**2,axis=1))
a=json.load(open('evidence/34/cue-check.json'))
def val(k,i):return a[k]['start_delta_ms'][i]
rows=[]
for block in Path('final34/Ocean.en.srt').read_text().strip().split('\n\n'):
 i,t,*words=block.splitlines()
 h,m,s=t[:12].replace(',','.').split(':')
 ix=round((3600*int(h)+60*int(m)+float(s))*200)
 w=val('whisper',i);r=val('robust',i)
 lo=ix+round((r or 0)/5)
 def onset(th):
  ix2=lo+15
  while levels[ix2]<th and ix2>lo-28:ix2-=1
  while ix2>lo-180 and max(levels[ix2-7:ix2+1])>=th:ix2-=1
  return (ix2+1-ix)*5
 row=dict(cue=int(i),word=words[0].split()[0],whisper_ms=w,robust_ms=r,energy_ms=[onset(db) for db in (-50,-45,-40)],whisper_window_peak_db=round(float(max(levels[ix+int(w/5)-10:ix+int(w/5)+11])),1) if w else None)
 rows.append(row)
issues=[r for r in rows if r['whisper_ms'] is None or abs(r['whisper_ms'])>200]
def ok(r):return all(abs(v)<=200 for v in r['energy_ms'])
summary=dict(master=json.load(open('final34/master-report.json'))['sha256'],method='Isolated voice 16 kHz, 5 ms RMS blocks. Search for 40 ms silence preceding speech near the second recognizer start, or cue time when absent. Thresholds -50/-45/-40 dBFS. Negative values at search limit indicate continuous speech. Compare with cue-window transport test on master.',total=len(rows),all_three_in_range=sum(map(ok,rows)),whisper_exceptions=len(issues),whisper_exceptions_resolved_all_three=sum(map(ok,issues)),quiet_whisper_starts=sum((r['whisper_window_peak_db'] or 0)<-45 for r in issues),check_continuous=[r['cue'] for r in rows if not ok(r)])
print(summary)
print([r for r in rows if not ok(r) and r in issues])
Path('evidence/34/acoustic.json').write_text(json.dumps(dict(summary,results=rows),indent=2)+'\n')
