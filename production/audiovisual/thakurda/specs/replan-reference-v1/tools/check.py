import sys,json,copy,itertools
sys.path.insert(0,'.')
from merge import *
from eav import learnrules
LEARNED=(learnrules.load(ORIG) or {}).get('lint') or []
ROUT=orchestra.load_routing()
def lintcodes(sp): return shotlint.lint(sp,pipeline='reference-v1',learned=LEARNED)
def derive_inp(sid,inp):
    return shotplan.plan({**inp,'scene_id':sid,'text':scene_text(sid)},inp.get('timing') or load(shots_dir(ORIG)/f'{sid}.timing.json')['timing'] if inp.get('timing') else load(shots_dir(ORIG)/f'{sid}.timing.json')['timing'],BIBLE)
def derive2(sid,inp):
    if not inp.get('timing'):
        m=load(shots_dir(ORIG)/f'{sid}.timing.json'); inp={**inp,'timing':m['timing'],**({} if 'length_s' in inp else {'length_s':m['length_s']})}
    return shotplan.plan({**inp,'scene_id':sid,'text':scene_text(sid)},inp['timing'],BIBLE)
def pick_cameras(sid,o):
    """choose each part B's camera move among drift/push_in/pull_out with the fewest lint findings (L4 etc.)."""
    inp=o['inp']; Bs=[ci['partB'] for ci in o.get('cutinfo',{}).values()]
    best=None
    for combo in itertools.product(['drift','push_in','pull_out'],repeat=len(Bs)):
        for b,m in zip(Bs,combo): inp['shots'][b-1]['camera']=dict(CAM[m])
        sp=derive2(sid,inp); L=lintcodes(sp)
        score=(sum(1 for c,_ in L if not c.endswith('?')),len(L),sum(1 for m in combo if m=='pull_out'))
        if best is None or score<best[0]: best=(score,combo)
    for b,m in zip(Bs,best[1]): inp['shots'][b-1]['camera']=dict(CAM[m])
    return best
