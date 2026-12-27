"""Compare delivered cue starts with ASR word timestamps. Treat discrepancies as review leads."""
from pathlib import Path
import json,difflib,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[4]/'skills/earnalism-audiovisual/software'))
from eav.audiocheck import normalise
script=normalise(Path(sys.argv[1]).read_text())
data=Path(sys.argv[2])
cues=[]
ref=[]
for c in (root/'candidate/Ocean.en.srt').read_text().strip().split('\n\n'):
    num,t,*lines=c.splitlines()
    h,m,s=t[:12].replace(',','.').split(':')
    cues.append((int(num),len(ref),3600*int(h)+60*int(m)+float(s)))
    ref+=normalise(' '.join(lines))
assert script==ref
result={'words':len(ref),'captions':len(cues),'matches_frozen_script':True}
for e in ('robust','whisper'):
    words=json.loads((data/(e+'-timings.json')).read_text())
    raw=[(a,token) for a,b,t in words for token in normalise(t)]
    mapped={i+k:raw[j+k][0] for i,j,size in difflib.SequenceMatcher(None,ref,[t for _,t in raw],autojunk=False).get_matching_blocks() for k in range(size)}
    diffs={n:round(1000*(mapped[i]-start)) if i in mapped else None for n,i,start in cues}
    flags={n:d for n,d in diffs.items() if d==None or abs(d)>200}
    result[e]=dict(start_delta_ms=diffs,unmatched_or_outside_200ms=flags)
    print(e,len(flags),flags)
(data/'cue-check.json').write_text(json.dumps(result,indent=2)+'\n')
