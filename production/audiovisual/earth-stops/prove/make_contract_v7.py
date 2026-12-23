"""Contract v7 of earth-stops from frozen v6 (never edits v2 to v6). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v7.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change: shot 24 carries no corner tag (owner, 23 December 2026, OWNER_AMENDMENTS_20261223.md section BN)."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v6.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v7.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v6 = json.loads(raw)
assert v6['version'] == 6 and v6.get('frozen'), 'v6 must be the frozen version 6'
v7 = copy.deepcopy(v6)
v7.pop('frozen')
v7['version'] = 7


def swap(obj, key, old, new):
    assert obj[key].count(old) == 1, ('expected once', key, old)
    obj[key] = obj[key].replace(old, new)


req = {r['id']: r for r in v7['requirements']}
swap(req['R-ref-R03'], 'framing', "the corner tag 'Today' and the caption of R-E7", "no corner tag and the caption of R-E7")
swap(req['R-E7'], 'threshold', "the shot's corner tag is 'Today'", "the shot carries no corner tag")
es = {s['scene']: s for s in v7['scenes']}['es06']
i = [n for n, x in enumerate(es['must_show']) if x.startswith('Corner tags:')]
assert len(i) == 1
swap(es['must_show'], i[0], "'Today' on shots 21, 24 and 25 (today's Earth, the photograph of today's Earth and the check sum)",
     "'Today' on shots 21 and 25 (today's Earth and the check sum), none on shot 24 (the photograph, whose caption says it is today's rotating Earth)")
j = [n for n, x in enumerate(es['must_not_show']) if x.startswith('A corner tag that names a case other')]
assert len(j) == 1
swap(es['must_not_show'], j[0], "or a shot with no corner tag", "or a shot with no corner tag, the photograph of shot 24 alone excepted")

v7['notes'] = v6['notes'] + [
    "Version 7: shot 24 carries no corner tag. The caption on every frame of the shot already says it is an orbital sunset "
    "on today's rotating Earth, so the tag 'Today' repeated it; it also sat over the schematic inset, and the independent "
    "partial check of V11 asked that it not label that inset. Changed: R-ref-R03 framing, R-E7 threshold, scene es06 corner-tag rows. "
    "The caption, the inset, the photograph, R-E8, every other tag, every pass mark and every gate are unchanged."]
v7['supersedes'] = {"version": 6, "sha256": v6['frozen']['sha256'],
                    "reason": "Shot 24 loses its corner tag (owner, 23 December 2026); nothing else changes.", "by": "root", "at": at}

changed = {k for k in set(v6) | set(v7) if v6.get(k) != v7.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements', 'scenes'}, changed
assert [r['id'] for r in v7['requirements']] == [r['id'] for r in v6['requirements']]
assert [a['id'] for a, b in zip(v6['requirements'], v7['requirements']) if a != b] == ['R-ref-R03', 'R-E7']
assert [a['scene'] for a, b in zip(v6['scenes'], v7['scenes']) if a != b] == ['es06']

print('changed: R-ref-R03 framing, R-E7 threshold, es06 must_show and must_not_show; v6 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v7, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
