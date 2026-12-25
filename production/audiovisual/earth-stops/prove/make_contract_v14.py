"""Contract v14 of earth-stops from frozen v13 (never edits v2 to v13). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v14.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change, on the owner's choice of 25 December 2026 (section CO): scene es15's closing hold is no longer silent; the
score carries through it. No other scene line, row, threshold, gate, budget figure or scorecard changes."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v13.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v14.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v13 = json.loads(raw)
assert v13['version'] == 13 and v13.get('frozen'), 'v13 must be the frozen version 13'
v14 = copy.deepcopy(v13)
v14.pop('frozen')
v14['version'] = 14

scene = {s['scene']: s for s in v14['scenes']}['es15']
old = "staying through the silent closing hold"
assert scene['must_show'][0].count(old) == 1
scene['must_show'][0] = scene['must_show'][0].replace(old, "staying through the closing hold, over which the score carries on")

v14['notes'] = v13['notes'] + [
    "Version 14 (25 December 2026, owner choice, section CO): asked \"Should the music continue through the closing hold "
    "(Mix 7) instead of about 2 seconds of silence?\", the owner answered \"Use Mix 7\". Only the word \"silent\" about "
    "es15's closing hold changes, with the score named in its place. Narration, pictures and every row are unchanged."]
v14['supersedes'] = {"version": 13, "sha256": v13['frozen']['sha256'],
                     "reason": "Score carries through the es15 closing hold, chosen by the owner (section CO).",
                     "by": "root", "at": at}

changed = {k for k in set(v13) | set(v14) if v13.get(k) != v14.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'scenes'}, changed
assert [a['scene'] for a, b in zip(v13['scenes'], v14['scenes']) if a != b] == ['es15']
assert len(v13['scenes']) == len(v14['scenes'])

print('changed: scene es15 must_show[0]; v13 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v14, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
