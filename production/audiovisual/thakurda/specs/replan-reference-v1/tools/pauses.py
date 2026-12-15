import sys,json,re,subprocess
sys.path.insert(0,'.')
from common import *
def pauses(wav, db=-30, d=0.05):
    out = subprocess.run(["ffmpeg","-nostats","-i",str(wav),"-af",f"silencedetect=noise={db}dB:d={d}","-f","null","-"],capture_output=True,text=True).stderr
    s=[float(x) for x in re.findall(r"silence_start: (-?[\d.]+)",out)]; e=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",out)]
    return list(zip(s,e))
SPL=[('f01s001',12),('f01s005',11),('f01s007',1),('f01s008',7),('f01s010',13),('f01s011',16),('f01s012',11),('f01s014',9),('f01s015',5),('f01s017',8),('f01s018',15),('f01s020',12),('f01s022',11),('f01s024',5),('f01s025',8),('f01s026',10),('f01s027',14),('f01s028',5)]
out={}
for sid,n in SPL:
    P=pauses(ORIG/'film/film-01/voice'/f'{sid}.wav')
    P38=pauses(ORIG/'film/film-01/voice'/f'{sid}.wav',-38,0.05)
    sp=load(shots_dir(ORIG)/f'{sid}.json'); inp=load(shots_dir(ORIG)/f'{sid}.input.json')
    s=sp['shots'][n-1]; si=inp['shots'][n-1]
    rows=inp.get('timing') or load(shots_dir(ORIG)/f'{sid}.timing.json')['timing']
    print(f"== {sid}#{n} {s['start']}-{s['end']} ({s['end']-s['start']:.2f}s) beats={si['beats']} peak={sp['peak']} plants={s.get('plants')} bm={inp.get('breath_min',{}).get('seconds')} emb={bool(inp.get('timing'))}")
    for i,r in enumerate(rows):
        if r['end']>s['start']-0.01 and r['start']<s['end']+0.01: print('   row',i,r['start'],r['end'],r['text'])
    print('   p30:',[(round(a,3),round(b,3),round(b-a,3)) for a,b in P if b>s['start'] and a<s['end']])
    print('   p38:',[(round(a,3),round(b,3),round(b-a,3)) for a,b in P38 if b>s['start'] and a<s['end']])
    out[f'{sid}#{n}']={'p30':P,'p38':P38}
json.dump(out,open('pauses.json','w'))
