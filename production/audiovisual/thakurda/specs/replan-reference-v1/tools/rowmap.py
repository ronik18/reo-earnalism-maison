import sys,json
sys.path.insert(0,'.')
from cands import *
PA=json.load(open('pauses.json'))
for key in sys.argv[1:]:
    sid,n=key.split('#');n=int(n)
    sp=load(shots_dir(ORIG)/f'{sid}.json'); inp=load(shots_dir(ORIG)/f'{sid}.input.json')
    s=sp['shots'][n-1]; rows=inp.get('timing') or load(shots_dir(ORIG)/f'{sid}.timing.json')['timing']
    P=[tuple(x) for x in PA[key]['p30']]; P38=[tuple(x) for x in PA[key]['p38']]
    for r in rows:
        if not(r['end']>s['start'] and r['start']<s['end']): continue
        inside=[q for q in P if r['start']<q[0] and q[1]<r['end']]
        words=r['text'].split(); print(key,'ROW',r['start'],r['end'],len(words),'words')
        for q in inside:
            i1,i2,est,ds=est_words(r,q,P); t=r['text']
            o38=max([min(q[1],b)-max(q[0],a) for a,b in P38]+[0])
            print(f'   {q[0]:.3f}-{q[1]:.3f} {q[1]-q[0]:.3f} (-38 overlap {o38:.3f})  {len(t[:i1].split())}w: ..{" ".join(t[:i1].split()[-2:])} | {" ".join(t[i1:].split()[:2])}  agree={i1==i2}')
