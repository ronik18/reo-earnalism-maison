"""Contract v10 of earth-stops from frozen v9 (never edits v2 to v9). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v10.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change: the lower third of shot 34 no longer strikes out a sentence the narrator affirms (independent review of
master V15, finding V15F-03; earlier finding E9). Root's decision as a review fix (owner, 24 December 2026, section BY);
no threshold, gate, figure or narration word changes."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v9.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v10.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v9 = json.loads(raw)
assert v9['version'] == 9 and v9.get('frozen'), 'v9 must be the frozen version 9'
v10 = copy.deepcopy(v9)
v10.pop('frozen')
v10['version'] = 10


def swap(obj, key, old, new):
    assert obj[key].count(old) == 1, ('expected once', key, old)
    obj[key] = obj[key].replace(old, new)


req = {r['id']: r for r in v10['requirements']}
swap(req['R-E8'], 'threshold', "and the struck-through textbook lower third sits in a marked inset",
     "and the textbook lower third sits in a marked inset")
scene = v10['scenes'][7]['must_show']
assert scene[1].count("The lower third 'a picture of a planet heated as ours is today', struck through, then") == 1
scene[1] = scene[1].replace("The lower third 'a picture of a planet heated as ours is today', struck through, then",
                            "The lower third 'textbook picture: assumes today's heating', not struck through, then")

v10['notes'] = v9['notes'] + [
    "Version 10 (24 December 2026, review finding V15F-03): the narrator says the textbook picture is a picture of a "
    "planet heated as ours is today, so the screen no longer strikes those words out; it names what the textbook picture "
    "assumes. The second line, the inset, the caption and every other row are unchanged."]
v10['supersedes'] = {"version": 9, "sha256": v9['frozen']['sha256'],
                     "reason": "The strike-through read against the narrator (V15F-03).", "by": "root", "at": at}

changed = {k for k in set(v9) | set(v10) if v9.get(k) != v10.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements', 'scenes'}, changed
assert [a['id'] for a, b in zip(v9['requirements'], v10['requirements']) if a != b] == ['R-E8']
assert [i for i, (a, b) in enumerate(zip(v9['scenes'], v10['scenes'])) if a != b] == [7]

print('changed: R-E8, scene 8 must_show; v9 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v10, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
