import sys, json, copy, pathlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software')
from eav import shotplan, shotlint, motionplan, orchestra
S = pathlib.Path('/tmp/claude-0/-home-user-reo-earnalism-maison/003be0f2-5053-5579-8db4-26cf3d2f164a/scratchpad')
ORIG = pathlib.Path('/home/user/reo-earnalism-maison/production/audiovisual/thakurda')
COPY = S / 'replan-check/thakurda'
REPLAN = S / 'k-fix/replan'
def shots_dir(root): return root / 'film/film-01/shots'
def load(p): return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
_plan = load(ORIG / 'plan.json')
def scene_text(sid):
    for f in _plan['plan']['films']:
        for sc in f['scenes']:
            if sc['scene_id'] == sid: return sc['text']
BIBLE = load(ORIG / 'specs/world-bible.json')
def derive(root, sid, inp=None):
    D = shots_dir(root)
    inp = inp or load(D / f'{sid}.input.json')
    timing = inp.get('timing')
    if not timing:
        m = load(D / f'{sid}.timing.json'); inp = {**inp, 'timing': m['timing'], **({} if 'length_s' in inp else {'length_s': m['length_s']})}
    sc = {**inp, 'scene_id': sid, 'text': scene_text(sid)}
    return shotplan.plan(sc, inp['timing'], BIBLE), sc
