"""Contract v11 of earth-stops from frozen v10 (never edits v2 to v10). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v11.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change, on the owner's approval of 24 December 2026 (section CG): row R-G1's baseline is the next registered
master instead of the first complete render. No other row, threshold, gate, budget figure or scorecard changes: the
budget's iterations_max 3 already means v1 and three revisions."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v10.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v11.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v10 = json.loads(raw)
assert v10['version'] == 10 and v10.get('frozen'), 'v10 must be the frozen version 10'
assert v10['budget']['iterations_max'] == 3
v11 = copy.deepcopy(v10)
v11.pop('frozen')
v11['version'] = 11

req = {r['id']: r for r in v11['requirements']}['R-G1']
req['text'] = ("The next Earth master registered under this version is kept immutable as the baseline (v1). Every "
               "complete master built before it stays on record by sha256 and is not a version. An independent "
               "adversarial multimodal review produces a timestamp-level defect list; corrections are revalidated.")
req['threshold'] = ("v1 registered by sha256, with the title's cumulative spend, before any correction or edit made after it was built; every defect "
                    "recorded with a timestamp; every correction revalidated; at most three revisions after v1 "
                    "(iterations_max 3), none of them with a new paid or metered call")

v11['notes'] = v10['notes'] + [
    "Version 11 (24 December 2026, owner approval, section CG): \"Yes, use the next registered Earth master as the "
    "baseline and allow up to three further no-cost revisions. Preserve all prior records and checks.\" R-G1 was not "
    "shown under version 10: the first complete render (master v7, sha256 b74621fb40b54131daccbf24505f3edecfc90fe7b8e"
    "7e78a05602fa2eb8eb064) was never registered before it was corrected, and it is not registered now. The complete "
    "masters built before the new baseline are listed in docs/media-studio/direction/earth/prior-masters-20261224.md. "
    "Cumulative spend is counted from the start of the title and is not reset. No other row, count or figure changes."]
v11['supersedes'] = {"version": 10, "sha256": v10['frozen']['sha256'],
                     "reason": "R-G1 baseline and further revisions, approved by the owner (section CG).",
                     "by": "root", "at": at}

changed = {k for k in set(v10) | set(v11) if v10.get(k) != v11.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements'}, changed
assert [a['id'] for a, b in zip(v10['requirements'], v11['requirements']) if a != b] == ['R-G1']
assert len(v10['requirements']) == len(v11['requirements'])

print('changed: R-G1; v10 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v11, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
