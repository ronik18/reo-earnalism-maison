import sys,json,copy
sys.path.insert(0,'.')
from check import *
from eav import shotplan as SP
o=build()
COPYD=shots_dir(COPY)
res={}; allshots=[]; problems=[]
hosted_rec={c['shot']:c['start_still_sha256'] for c in load(ORIG/'pilot/hosted-scene1/hosted.json')['clips']}
for sid,v in o.items():
    if v['splits']: pick_cameras(sid,v)
    inp=v['inp']; sp=derive2(sid,inp)
    for s in sp['shots']:
        si=inp['shots'][s['n']-1]
        if si.get('motion_tool'): s['motion_tool']=si['motion_tool']; s['motion_role']=si['motion_role']
    old=load(shots_dir(ORIG)/f'{sid}.json')
    # outer spans & untouched shots
    for on,news in v.get('nmap',{}).items():
        os_=old['shots'][on-1]
        if len(news)==1:
            ns=sp['shots'][news[0]-1]
            if abs(ns['start']-os_['start'])>1e-6 or abs(ns['end']-os_['end'])>1e-6: problems.append((sid,on,'moved',os_['start'],os_['end'],ns['start'],ns['end']))
        else:
            a,b=sp['shots'][news[0]-1],sp['shots'][news[1]-1]
            if abs(a['start']-os_['start'])>1e-6 or abs(b['end']-os_['end'])>1e-6: problems.append((sid,on,'outer moved'))
            for x in (a,b):
                if x['end']-x['start']>6.0: problems.append((sid,x['n'],'>6'))
    if not v.get('nmap'):
        for a,b in zip(old['shots'],sp['shots']):
            if abs(a['start']-b['start'])>1e-6 or abs(a['end']-b['end'])>1e-6: problems.append((sid,a['n'],'moved'))
    sc={**inp,'scene_id':sid,'text':scene_text(sid)}
    if not sc.get('timing'): sc['timing']=load(shots_dir(ORIG)/f'{sid}.timing.json')['timing']
    un=SP.unheard_splits(sc,sc['timing'])
    res[sid]=dict(sp=sp,R=SP.check(sp),V=SP.validate(sp),ref=shotlint.reference(sp['shots'],LEARNED),lint=lintcodes(sp),unheard=un,
                  old_unheard=(old.get('approved') or {}).get('unheard_splits') or [],stale=None)
    for s in sp['shots']:
        r=dict(s); 
        if s.get('motion_tool') and sid=='f01s001': r['start_still']=hosted_rec.get(s['n'])
        allshots.append(r)
    # write to copy
    (COPYD/f'{sid}.input.json').write_text(json.dumps(inp,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    SP.write(shots_dir(COPY).parent, sp)
M=motionplan.check(allshots,ROUT)
json.dump({'problems':problems,'motion':M,'total':len(allshots),'hosted':sum(1 for s in allshots if s['motion']=='hosted')},open('final_checks.json','w'),indent=1,ensure_ascii=False)
import pickle; pickle.dump((o,res),open('state.pkl','wb'))
print('problems',problems); print('motion',M,'total',len(allshots),'hosted',sum(1 for s in allshots if s['motion']=='hosted'),'cap',int(0.1*len(allshots)))
for sid,r in res.items():
    hard=[c for c,_ in r['R'] if not c.endswith('?')]+[c for c,_ in r['lint'] if not c.endswith('?')]
    print(sid,'V',r['V'],'hard',hard,'ref',r['ref'],'unheard',[(u['shot'],u['at_s'],u['pause_s']) for u in r['unheard']],'old',len(r['old_unheard']))
