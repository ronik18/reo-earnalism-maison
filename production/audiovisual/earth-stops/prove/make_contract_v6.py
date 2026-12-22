"""Draft contract v6 of earth-stops from frozen v5 (never edits v2 to v5). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v6.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write] [--out PATH]
One row changes: scene es15, must_show item 2, the end card (finding M-01 of the whole-film review of master b74621fb40b5).
The card's lines are read from the card's shot spec, not retyped. The v5 words 'clouds estimated from a satellite composite'
are KEPT: the card as built does not carry them, and master v7's shot 07 uses a derived cloud estimate
(rights row derived-cloud-estimate-8192). So the draft row is not met by the card as built; the card has to change.
The draft is NOT frozen and no approval of it is recorded."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v5.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v6.json'
CARD = 'docs/media-studio/render/vector/shots/shot-65.json'
REVIEW = 'docs/media-studio/direction/earth/fv1-full-master-review-b74621fb40b5.md'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v5 = json.loads(raw)
assert v5['version'] == 5 and v5.get('frozen'), 'v5 must be the frozen version 5'
v6 = copy.deepcopy(v5)
v6.pop('frozen')
v6['version'] = 6

card_raw = open(CARD, 'rb').read()
s = json.loads(card_raw)['strings']
lines = [s[k] for k in ('maps', 'views', 'courtesy', 'composite')]
KEPT = "clouds estimated from a satellite composite"
OLD = ("The end card 'Earnalism' with the credits line crediting NASA Earth Observatory, Visible Earth, Blue Marble and Earth at "
       "night via Wikimedia Commons, 'rendered by Earnalism from satellite data, clouds estimated from a satellite composite' "
       "and 'No NASA endorsement implied'")
NEW = ("The end card '" + s['earnalism'] + "' with these credit lines, word for word: " +
       ', '.join("'" + x + "'" for x in lines) +
       "; and the card also says '" + KEPT + "' (the version 5 words, kept: a shot of this film uses a cloud map that is a "
       "derived estimate)")
es15 = [x for x in v6['scenes'] if x['scene'] == 'es15'][0]
assert es15['must_show'][2] == OLD, 'the v5 row is not the expected text'
es15['must_show'][2] = NEW

v6['notes'] = v5['notes'] + [
    "Version 6 (DRAFT, not frozen): the end card row only, scene es15 must_show item 2, on finding M-01 of " + REVIEW +
    ". The four credit lines are the strings of " + CARD + " (sha256 " + hashlib.sha256(card_raw).hexdigest() + "). The "
    "version 5 words '" + KEPT + "' stay, because master v7 carries shot 07 E+, whose cloud map is the derived estimate of "
    "rights row derived-cloud-estimate-8192 (HOLD); the card as built does not say so and has to gain that line. The general "
    "credits of version 5 (Blue Marble by name, Earth at night via Wikimedia Commons, 'from satellite data') leave the card's "
    "row; they stand in the description credits of rights/disclosure.json, which R-E1 and R-E2 still govern. This note is not "
    "a rights clearance."]
v6['supersedes'] = {"version": 5, "sha256": v5['frozen']['sha256'],
                    "reason": ("The end card row asked for credit wording that the card no longer carries (finding M-01); it now "
                               "names the card's own lines and keeps the cloud-estimate disclosure. No pass mark, gate, "
                               "scorecard figure, budget figure, rejection criterion or requirement row changes."),
                    "by": "root", "at": at}

# assertions: everything else equals v5
for key in set(v5) | set(v6):
    if key not in {'version', 'supersedes', 'notes', 'frozen', 'scenes'}:
        assert key in v5 and key in v6 and v5[key] == v6[key], 'unexpected change in ' + key
assert v6['notes'][:len(v5['notes'])] == v5['notes'] and len(v6['notes']) == len(v5['notes']) + 1
old_s = {x['scene']: x for x in v5['scenes']}
new_s = {x['scene']: x for x in v6['scenes']}
assert [x['scene'] for x in v6['scenes']] == [x['scene'] for x in v5['scenes']]
for sid in old_s:
    if sid != 'es15':
        assert old_s[sid] == new_s[sid], sid
assert set(old_s['es15']) == set(new_s['es15'])
for k in old_s['es15']:
    if k != 'must_show':
        assert old_s['es15'][k] == new_s['es15'][k], k
o, n = old_s['es15']['must_show'], new_s['es15']['must_show']
assert len(o) == len(n) and [i for i in range(len(o)) if o[i] != n[i]] == [2]
assert KEPT in n[2] and 'No NASA endorsement implied' in n[2]

out = json.dumps(v6, ensure_ascii=False, indent=1) + '\n'
print('changed paths: /version (5 -> 6), /frozen (removed: draft), /supersedes, /notes/%d (added), /scenes/es15/must_show/2' % (len(v6['notes']) - 1))
print('v5 file sha256 (bytes):', hashlib.sha256(raw).hexdigest(), '| frozen content hash named in supersedes:', v5['frozen']['sha256'])
if '--write' in sys.argv:
    target = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else dst
    open(target, 'w', encoding='utf-8').write(out); print('written', target)
