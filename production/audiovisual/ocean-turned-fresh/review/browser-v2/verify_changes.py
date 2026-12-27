"""Compare ordered encoded access units on the two sides of every edit."""
from pathlib import Path
import subprocess,json,hashlib,sys
here=Path(__file__).resolve().parent
def packets(file):
    obj=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v',
        '-show_entries','packet=pts,duration,data_hash','-show_data_hash','sha256','-of','json',file]))
    packets=sorted(obj['packets'],key=lambda p:p['pts'])
    assert len(packets)==(12522 if 'final35' in str(file) else 12762)
    for i,p in enumerate(packets):assert p['pts']==1000*i and p['duration']==1000
    return [p['data_hash'] for p in packets]
def fingerprint(values):
    return hashlib.sha256(('\n'.join(values)+'\n').encode()).hexdigest()
revision='--clarify' in sys.argv
old=packets(sys.argv[1])
if '--v35' in sys.argv or '--v34' in sys.argv or '--v33' in sys.argv or '--v32' in sys.argv or '--v31' in sys.argv or '--v30' in sys.argv or '--final29' in sys.argv or '--revised' in sys.argv or '--finish' in sys.argv or '--direct' in sys.argv:
    ver=35 if "--v35" in sys.argv else 34 if "--v34" in sys.argv else 33 if "--v33" in sys.argv else 32 if "--v32" in sys.argv else 31 if "--v31" in sys.argv else 30 if '--v30' in sys.argv else 29 if '--final29' in sys.argv else 28 if "--revised" in sys.argv else 27 if '--direct' in sys.argv else 26
    new=packets(here/f'final{ver}/ocean-master-v{ver//10}.{ver%10}.mp4')
    diff=[]
    for a,b in zip(*[json.loads((here/f'conform-{v}.json').read_text())['shots'] for v in [ver-1,ver]],strict=True):
        assert a['id']==b['id']
        x,y=[fingerprint(t[s['start']:s['start']+s['frames']]) for t,s in [(old,a),(new,b)]]
        diff.append(dict(id=b['id'],old=x,new=y,changed=x!=y))
    changed=sorted(i['id'] for i in diff if i['changed'])
    assert changed==json.loads((here/f'final{ver}/master-report.json').read_text())['changed_shots_only'],changed
    (here/f'evidence/comparison{ver}.json').write_text(json.dumps(diff,indent=2)+'\n')
    print(changed)
    sys.exit()
new=[] if '--continuity' in sys.argv or '--polish' in sys.argv else packets(here/'final23/ocean-master-v2.3.mp4') if revision else packets(here/'final/ocean-master-v2.2.mp4')
if '--continuity' in sys.argv:new=packets(here/'final24/ocean-master-v2.4.mp4')
if '--polish' in sys.argv:new=packets(here/'final25/ocean-master-v2.5.mp4')
report=[]
for s in json.loads((here/('conform-23.json' if revision else 'conform-22.json')).read_text())['shots']:
    a=s['start']
    b=a+s['frames']
    report.append(dict(shot=s['id'],start_frame=a,end_exclusive=b,changed=old[a:b]!=new[a:b],
        old=fingerprint(old[a:b]),new=fingerprint(new[a:b])))
diff=[r['shot'] for r in report if r['changed']]
print('Changed shots',diff)
if '--polish' in sys.argv:
    assert diff==[18,21,22,26,31,53,58]
    (here/'evidence/comparison25.json').write_text(json.dumps(report,indent=2)+'\n')
    sys.exit()
if '--continuity' in sys.argv:
    assert diff==[5,18,26,27,28,39,59]
    (here/'evidence/comparison24.json').write_text(json.dumps(report,indent=2)+'\n')
    sys.exit()
assert diff==([19,21,29,30,31,32,33,34,53,58,59] if revision else [27,35,60])
(here/('evidence/comparison23.json' if revision else 'evidence/packet-comparison.json')).write_text(json.dumps(report,indent=2)+'\n')
