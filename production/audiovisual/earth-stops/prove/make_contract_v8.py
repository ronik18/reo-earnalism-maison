"""Contract v8 of earth-stops from frozen v7 (never edits v2 to v7). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v8.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change: the rules that asked for a person's review are met by the Gemini review and an independent reviewer
(owner, 24 December 2026, OWNER_AMENDMENTS_20261223.md section CA)."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v7.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v8.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v7 = json.loads(raw)
assert v7['version'] == 7 and v7.get('frozen'), 'v7 must be the frozen version 7'
v8 = copy.deepcopy(v7)
v8.pop('frozen')
v8['version'] = 8

req = {r['id']: r for r in v8['requirements']}
rej = {r['id']: r for r in v8['rejection_criteria']}
gate = {g['id']: g for g in v8['gates']}

req['R-F1']['text'] = ("Captions: an English SRT/VTT reviewed against the sound by the validated Gemini reviewer, "
                       "timing within 200 ms, matching the narration.")
req['R-F1']['threshold'] = ("timing within 200 ms; text equals the narration; reviewed by the validated Gemini reviewer "
                            "with no open finding")
req['R-F1']['procedure'] = ("Caption diff; timing against the heard onsets; Gemini review of the master's sound with "
                            "the captions.")
rej['X-C7']['text'] = ("Release: The exact candidate was reviewed end to end, every second of sound and picture, by the "
                       "Gemini reviewer and by an independent reviewer that did not make it, each finding checked "
                       "against the frames or the sound, and what neither could judge written down; not by snippets, "
                       "scores or CI; the platform check and the rights check passed; the destination and time are "
                       "authorised and the returned platform identity is verified; a held or unverified artifact is "
                       "never published. The release decision is the owner's.")
gate['human']['name'] = "Owner's publish decision on root's written verdict"

v8['notes'] = v7['notes'] + [
    "Version 8 (owner, 24 December 2026): no person is asked to review the captions (R-F1) or to watch the whole film "
    "(X-C7); the validated Gemini reviewer and an independent reviewer do. The gate 'human' is the owner's publish "
    "decision. The Gemini reviewer's controls cover wrong words, numbers, joins and gross picture faults; they do not "
    "cover pace, feeling, loudness evenness or subtle motion, and the publish verdict names those as judged by nobody. "
    "Every other requirement, rejection criterion, pass mark and gate is unchanged, X-EF-H7 included."]
v8['supersedes'] = {"version": 7, "sha256": v7['frozen']['sha256'],
                    "reason": "Person reviews replaced by the Gemini and independent reviews (owner, 24 December 2026).",
                    "by": "root", "at": at}

changed = {k for k in set(v7) | set(v8) if v7.get(k) != v8.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements', 'rejection_criteria', 'gates'}, changed
assert [a['id'] for a, b in zip(v7['requirements'], v8['requirements']) if a != b] == ['R-F1']
assert [a['id'] for a, b in zip(v7['rejection_criteria'], v8['rejection_criteria']) if a != b] == ['X-C7']
assert [a['id'] for a, b in zip(v7['gates'], v8['gates']) if a != b] == ['human']
assert len(v7['requirements']) == len(v8['requirements'])

print('changed: R-F1, X-C7, gate human; v7 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v8, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
