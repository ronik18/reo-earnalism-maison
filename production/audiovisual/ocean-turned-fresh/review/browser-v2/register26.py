"""Rebuild the spoken-claim index and dimensional checks from the frozen script."""
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,re,sys
D=Path(sys.argv[1])
norm=lambda x:' '.join(x.split())
raw=(D/'script-v1.txt').read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=='40017943b101bfb4cf3b7ae748ecef04d38421f2377e758a7e62e415ac42252e'
absent={7,12,13,15,22,24,44,49,58,62,72,81,82,95,98,107,111,124,130,133}
rows=[(int(x['id'][3:]),x['final_text']) for x in json.loads((D/'fact-review.json').read_text()) if int(x['id'][3:]) not in absent]
assert len(rows)==128 and norm(' '.join(v for k,v in rows))==norm(raw)
script=' '.join(' '.join(x.splitlines()[2:]) for x in Path('final26/Ocean.en.srt').read_text().strip().split('\n\n'))
assert norm(script).lower().replace('’',"'")==norm(raw).lower().replace('’',"'")
grams=F(35,1000)*1000
depth=10*F(1025,1000)
assert (grams,depth,(depth-10)*100,(depth/10-1)*100)==(35,F(41,4),25,F(5,2))
assert F(0)-F(-19,10)==F(19,10)
inventory=1332*10**6*10**9*1000*F(35,1000)
river=4*10**9*1100
assert river/inventory<F(1,10**7)
print('kg',inventory,river,'gross fraction',float(river/inventory))
# Rows grouped only when the same evidence and inference apply.
groups={}
def group(nums,cls,topic):
    for i in nums:
        assert i not in groups
        groups[i]=(cls,topic)
group([1,3,6,8,9,10,39,52,53,54,55,56,57,78,96,108,110,116,120,121,140],'Premise','A')
group([4,5,16,19,23,25,29,34,63,73,80,90,100,104,105,106,109,112,125,129,131,136,145],'Cue','A')
group([2,14,17,18,21,144],'P','B')
group([11,20],'D','B')
group([26,27,28],'S','C')
group([30,33,35,36,37,38,46,47,48,50,51],'S','D')
group([31,32,40,41,42,43,45,146],'P','D')
group([59,60,61,67,68,99],'P','E')
group([64,65,66,69,70,71,74,75],'S','E')
group([79],'D','E')
group([76,77,132,147],'S','F')
group([97,134,135],'P','F')
group([83,84,85,86,87,88,89,91,92,93,94],'S','G')
group([101,102,103,148],'P','G')
group([113,114,115,117,118,119,122,123,138,139],'S','H')
group([126,127,128],'S','I')
group([137],'P','J')
group([141,142,143],'D','J')
assert set(groups)==set(k for k,v in rows)
p=Path('sources.md')
original=p.read_text().split('\n## V2.6 spoken register')[0].rstrip()
out=[original,'','## V2.6 spoken register','',Path('register26.md').read_text(),'','## Narration crosswalk','','Each section letter keys the opened evidence above and its linked independent reading. Scenario premises and directions are identified separately. All other rows are factual or derived.','', '| ID | Class | Evidence | Spoken text |','|---|---|---|---|']
for i,line in rows:
    cls,k=groups[i]
    sentences=re.split('(?<=[.?]) +',line)
    for j,s in enumerate(sentences):
        suffix=chr(97+j) if len(sentences)>1 else ''
        if i==20 and j==0:cls='Premise'
        if i==20 and j==1:cls='D'
        if i==31 and j==1:cls='P'
        if i==31 and j==0:cls='Premise'
        out.append(f'| OC-{i:03d}{suffix} | {cls} | {k} | {s} |')
p.write_text('\n'.join(out)+'\n')
