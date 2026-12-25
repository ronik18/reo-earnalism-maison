"""Contract v12 of earth-stops from frozen v11 (never edits v2 to v11). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v12.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change, on the owner's approval of 25 December 2026 (section CM): the revision cap goes from three to five, in the
budget's iterations_max and in the wording of row R-G1's threshold. No other row, threshold, gate, money figure or
scorecard changes."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v11.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v12.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v11 = json.loads(raw)
assert v11['version'] == 11 and v11.get('frozen'), 'v11 must be the frozen version 11'
assert v11['budget']['iterations_max'] == 3
v12 = copy.deepcopy(v11)
v12.pop('frozen')
v12['version'] = 12
v12['budget']['iterations_max'] = 5

req = {r['id']: r for r in v12['requirements']}['R-G1']
old = "at most three revisions after v1 (iterations_max 3)"
assert req['threshold'].count(old) == 1
req['threshold'] = req['threshold'].replace(old, "at most five revisions after v1 (iterations_max 5)")

v12['notes'] = v11['notes'] + [
    "Version 12 (25 December 2026, owner approval, section CM): asked \"Approve a new contract version that raises the "
    "revision cap from three to five, changing nothing else?\", the owner answered \"Approve five revisions\". "
    "iterations_max and the same figure in R-G1's threshold go from 3 to 5. The baseline stays v1 and every registered "
    "version and prior record stays. No other row, count or figure changes."]
v12['supersedes'] = {"version": 11, "sha256": v11['frozen']['sha256'],
                     "reason": "Revision cap raised from three to five, approved by the owner (section CM).",
                     "by": "root", "at": at}

changed = {k for k in set(v11) | set(v12) if v11.get(k) != v12.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements', 'budget'}, changed
assert [a['id'] for a, b in zip(v11['requirements'], v12['requirements']) if a != b] == ['R-G1']
assert len(v11['requirements']) == len(v12['requirements'])
assert {k for k in v11['budget'] if v11['budget'][k] != v12['budget'][k]} == {'iterations_max'}

print('changed: R-G1 threshold, budget.iterations_max; v11 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v12, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
