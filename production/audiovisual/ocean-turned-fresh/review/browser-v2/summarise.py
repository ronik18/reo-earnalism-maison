"""Summarise browser events independently of the reviewer's qualitative verdict."""
import json,sys,hashlib
from pathlib import Path
session=Path(sys.argv[1])
log=session/'playback.jsonl'
rows=list(map(json.loads,log.read_text().splitlines()))
summary={'identity':json.loads((session/'identity.json').read_text()),
         'events_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'runs':[]}
for run in dict.fromkeys(x['run'] for x in rows):
    events=sorted([x for x in rows if x['run']==run],key=lambda x:x['elapsed'])
    play=next((x for x in events if x['event']=='playing'),None)
    if not play:
        summary['runs'].append(dict(run=run,started=False))
        continue
    stop=next((i+1 for i,x in enumerate(events) if x['event']=='ended'),len(events))
    post=events[stop:]
    events=events[:stop]
    last=events[-1]
    warnings=[]
    for x in events:
        if (x['event'] in ('error','waiting','stalled','failure','seeking','seeked','ratechange','resize')
            or x['visibility']!='visible' or x['rate']!=1 or x['muted'] or x['audio']!='running'
            or x['volume']==0 or x['caption']!='showing' or (x['paused'] and x['t']<531.74)):
            warnings.append([x['event'],x['t']])
    summary['runs'].append(dict(run=run,mode=play['mode'],start_epoch=play['time'],
       viewport=play['viewport'],native=play['native'],start_s=play['t'],end_s=last['t'],
       elapsed_s=last['elapsed'],ended=last['event']=='ended',warnings=warnings,
       after_end=[x['event'] for x in post],
       maximum_clock_difference_s=max(abs(x['elapsed']-x['t']) for x in events),
       captions_observed=last['seen'],total_frames=last['frames'],dropped=last['drops'],
       peak=last['peak'],audio_signal_observations=last['active'],audio_observations=last['samples']))
print(json.dumps(summary,indent=2))
