import sys,json
sys.path.insert(0,'.')
from cands import *
PA=json.load(open('pauses.json'))
REV={(x['scene'],x['shot']):x for x in json.load(open(REPLAN/'review.json'))}
M=0.01  # keep a cut_at this far inside a pause edge
def choose(key):
    sid,n=key.split('#');n=int(n)
    sp=load(shots_dir(ORIG)/f'{sid}.json'); inp=load(shots_dir(ORIG)/f'{sid}.input.json')
    s=sp['shots'][n-1]; rows=inp.get('timing') or load(shots_dir(ORIG)/f'{sid}.timing.json')['timing']
    W=window(s,sp['peak']); P=[tuple(x) for x in PA[key]['p30']]; P38=[tuple(x) for x in PA[key]['p38']]
    C=[]
    def place(a,b):
        mid=round((a+b)/2,3)
        for tag,lo,hi in W:
            if lo<=mid<=hi: return mid,None,tag
            l2,h2=max(lo,a+M),min(hi,b-M)
            if l2<=h2:
                c=h2 if abs(h2-mid)<abs(l2-mid) else l2
                c=min(max(c, l2+min(0.02,(h2-l2)/2)), h2-min(0.02,(h2-l2)/2))   # keep 0.02 s inside the window where the pause allows
                c=round(c,3); return c,c,tag
        return None
    for i in range(len(rows)-1):
        a,b=rows[i]['end'],rows[i+1]['start']
        if not (s['start']<a and b<s['end']): continue
        pl=place(a,b)
        if not pl: continue
        punct=shotplan._ends_punct(rows[i]['text'])
        q30=max([min(b,y)-max(a,x) for x,y in P]+[0])
        C.append(dict(kind='row_boundary',tier=0 if punct else 1,row=i,pause=(a,b),gap=round(b-a,3),cut=pl[0],cut_at=pl[1],peak_part=pl[2],
                      before=rows[i]['text'].split()[-1],after=rows[i+1]['text'].split()[0],punct=punct))
    for q in P:
        row=next((r for r in rows if r['start']<q[0] and q[1]<r['end']),None)
        if row is None: continue
        pl=place(*q)
        if not pl: continue
        i1,i2,est,ds=est_words(row,q,P); t=row['text']
        left=t[:i1].split(); right=t[i1:].split()
        o38=max([min(q[1],y)-max(q[0],x) for x,y in P38]+[0])
        punct=shotplan._ends_punct(left[-1])
        L=q[1]-q[0]
        tier=2 if punct else 3 if L>=0.15 else 4 if o38>=0.05 else 5
        C.append(dict(kind='row_split',tier=tier,row=rows.index(row),pause=q,gap=round(L,3),o38=round(o38,3),cut=pl[0],cut_at=pl[1],peak_part=pl[2],
                      before=left[-1],after=right[0],punct=punct,agree=i1==i2,idx=i1,amb=[round(x,2) for x in ds]))
    C.sort(key=lambda c:(c['tier'],-c['gap'],not c.get('agree',True)))
    return s,sp,W,C
if __name__=='__main__':
    out={}
    for key in PA:
        s,sp,W,C=choose(key)
        c=C[0] if C else None
        print(key, f"{s['start']}-{s['end']}", 'N cands',len(C))
        for x in C[:3]: print('   ',{k:x[k] for k in ('kind','tier','gap','cut','cut_at','peak_part','before','after') }, x.get('o38'), x.get('agree'))
