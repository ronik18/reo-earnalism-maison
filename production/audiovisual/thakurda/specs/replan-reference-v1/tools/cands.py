import sys,json,re
sys.path.insert(0,'.')
from common import *
from eav import scenevoice
PA=json.load(open('pauses.json'))
MARKS=shotplan._MARKS
def nn(s): return re.sub(r"\W+","",s)
def window(s, peak):
    a,b=s['start'],s['end']; H=6.0-1e-3
    lo,hi=b-H,a+H   # A<=H -> c<=a+H ; B<=H -> c>=b-H
    wins=[]
    if peak and peak['shot']==s['n']:
        at=peak['at']; P=4.0+1e-3
        # peak in A: c>at, c-a>=P
        w=(max(lo,at+0.05,a+P),hi)
        if w[0]<=w[1]: wins.append(('A',)+w)
        w=(lo,min(hi,at-0.05,b-P))
        if w[0]<=w[1]: wins.append(('B',)+w)
    else: wins.append(('-',lo,hi))
    return wins
def est_words(row, p, allp):
    """voiced-time estimate (retime_rows.legal) and position estimate (scenevoice._split_by_position)"""
    txt=row['text']; n=len(nn(txt))
    inside=[q for q in allp if row['start']<q[0] and q[1]<row['end']]
    segs=[];t=row['start']
    for q in inside: segs.append((t,q[0])); t=q[1]
    segs.append((t,row['end'])); voiced=sum(b-a for a,b in segs) or 1
    acc=0
    for k,q in enumerate(inside):
        acc+=segs[k][1]-segs[k][0]
        if abs(q[0]-p[0])<1e-6: break
    est=acc/voiced*n
    ends=[(len(nn(txt[:i])),i) for i,c in enumerate(txt) if c==' ' and nn(txt[:i]) and nn(txt[i:])]
    c1,i1=min(ends,key=lambda w:(abs(w[0]-est),w[0]))
    sv=scenevoice._split_by_position(row,p)
    i2=len(sv[0]['text']) if sv else None
    # second-nearest distance in chars (ambiguity)
    ds=sorted(abs(w[0]-est) for w in ends)
    return i1,i2,est,ds[:2]
if __name__=='__main__':
  for key,v in PA.items():
    sid,n=key.split('#');n=int(n)
    sp=load(shots_dir(ORIG)/f'{sid}.json'); inp=load(shots_dir(ORIG)/f'{sid}.input.json')
    s=sp['shots'][n-1]; rows=inp.get('timing') or load(shots_dir(ORIG)/f'{sid}.timing.json')['timing']
    W=window(s,sp['peak'])
    print(f"== {key} {s['start']}-{s['end']} wins={[(w[0],round(w[1],3),round(w[2],3)) for w in W]}")
    P=[tuple(x) for x in v['p30']]
    for q in P:
        for tag,lo,hi in W:
            if q[1]>=lo and q[0]<=hi and s['start']<q[0]<s['end']:
                row=next((r for r in rows if r['start']<q[0] and q[1]<r['end']),None)
                mid=(q[0]+q[1])/2
                if row is None:
                    rb=next((i for i,r in enumerate(rows[:-1]) if abs(r['end']-q[0])<0.4 and abs(rows[i+1]['start']-q[1])<0.4),None)
                    print(f"   [{tag}] pause {q[0]:.3f}-{q[1]:.3f} ({q[1]-q[0]:.3f}) mid {mid:.3f} ROW BOUNDARY? {rb}")
                    continue
                i1,i2,est,ds=est_words(row,q,P)
                t=row['text']
                print(f"   [{tag}] pause {q[0]:.3f}-{q[1]:.3f} ({q[1]-q[0]:.3f}) mid {mid:.3f} in_win={lo<=mid<=hi} voiced: ...{t[max(0,i1-25):i1]}|{t[i1:i1+25]}...  pos_agree={i1==i2} amb={ds}")
