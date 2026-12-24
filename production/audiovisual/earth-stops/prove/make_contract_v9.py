"""Contract v9 of earth-stops from frozen v8 (never edits v2 to v8). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v9.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change: the other rules that need a person to watch or listen are met by the Gemini review and an independent
reviewer, and the gate 'human' is the owner's publish decision (owner, 24 December 2026, OWNER_AMENDMENTS_20261223.md CB)."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v8.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v9.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v8 = json.loads(raw)
assert v8['version'] == 8 and v8.get('frozen'), 'v8 must be the frozen version 8'
v9 = copy.deepcopy(v8)
v9.pop('frozen')
v9['version'] = 9


def swap(obj, key, old, new):
    assert obj[key].count(old) == 1, ('expected once', key, old)
    obj[key] = obj[key].replace(old, new)


req = {r['id']: r for r in v9['requirements']}
rej = {r['id']: r for r in v9['rejection_criteria']}
gate = {g['id']: g for g in v9['gates']}

req['R-C4']['threshold'] = "zero mispronounced units or names found by the checks of the procedure"
req['R-C4']['procedure'] = ("Gemini audio review of the final master's whole sound against the pronunciation list of "
                            "voice/audition-plan.md section 4 (its validated pronunciation check, one control), and the "
                            "independent reviewer's comparison of a speech-recognition transcript with the list; every "
                            "listed item is recorded with what checked it, or as judged by nobody.")
swap(req['R-D5'], 'text', "no visible flicker, popping, morphing or identity drift at normal playback.",
     "no flicker, popping, morphing or identity drift found by inspecting the frame sequences.")
req['R-D5']['procedure'] = ("Judged by the independent reviewer on consecutive decoded frames at every cut and on a recorded "
                            "sample of consecutive frames in every moving shot, with frame-to-frame difference measurements "
                            "over every frame of the master and timestamps. The Gemini review of the whole picture is relied "
                            "on only for its validated checks (a blank frame, heavy block corruption, a contradicting "
                            "numeral), none of which is flicker, popping, morphing or drift. Nobody judges motion at normal "
                            "playback, and the publish verdict says so. Each defect recorded with prove-defect.")
rej['X-C5']['text'] = ("Audio and captions: The approved soundtrack is kept; narration is intelligible and correctly "
                       "pronounced as checked by the validated Gemini audio review and speech recognition; captions are "
                       "source-bound and in sync; the whole sound of both output compositions is sent to the validated Gemini "
                       "reviewer, relied on only for its validated checks, with none of its findings left open, and an "
                       "automatic speech transcript alone never accepts audio. Expressive delivery and "
                       "the balance of the mix by ear are judged by nobody and the publish verdict says so; the measured "
                       "loudness rules stand.")
OLD7 = "an independent reviewer watches the finished shot with its sound and records"
NEW7 = ("an independent reviewer inspects the decoded frames of the whole finished shot with its narration and caption "
        "text, the shot with its sound having been sent, alone or within the whole film, to the validated Gemini reviewer and no finding of it on the shot left open, and records")
swap(req['R-E7'], 'threshold', OLD7, NEW7)
swap(req['R-E7'], 'procedure', "an independent reviewer watches the finished shot with its sound, and the cuts into and out of it, and records",
     "an independent reviewer inspects the decoded frames of the whole finished shot and of the cuts into and out of it, "
     "the shot with its sound having been sent, alone or within the whole film, to the validated Gemini reviewer and no finding of it on the shot left open, and records")
swap(req['R-E8'], 'threshold', "an independent reviewer watches the finished shot with its sound, at full size and at 390 px wide, and records",
     "an independent reviewer inspects the decoded frames of the whole finished shot, at full size and at 390 px wide, "
     "with its narration and caption text, the shot with its sound having been sent, alone or within the whole film, to the validated Gemini reviewer and no finding of it on the shot left open, and records")
swap(req['R-E8'], 'procedure', "an independent reviewer watches the finished shot with its sound, and the cuts into and out of it, at full size and at a phone's width, and records",
     "an independent reviewer inspects the decoded frames of the whole finished shot and of the cuts into and out of it, "
     "at full size and at a phone's width, the shot with its sound having been sent, alone or within the whole film, to the validated Gemini reviewer and no finding of it on the shot left open, and records")
swap(req['R-ref-R04'], 'framing', "names the MV-3 files that were watched", "names the MV-3 files whose consecutive decoded frames were inspected")
gate['human']['name'] = "Owner's publish decision on root's written verdict"

v9['notes'] = v8['notes'] + [
    "Version 9 (owner, 24 December 2026: 'Yes, consider no human in the loop.'): no person is asked to watch or listen "
    "for R-C4, R-D5, X-C5, R-E7, R-E8 or the movement record of R-ref-R04, and the gate 'human' is the owner's publish decision on root's written verdict. "
    "Nobody judges motion at normal playback, expressive delivery or the mix by ear; the verdict says so. Rights, "
    "facts, pass marks, measured rules and every other row are unchanged."]
v9['supersedes'] = {"version": 8, "sha256": v8['frozen']['sha256'],
                    "reason": "No person in the review loop (owner, 24 December 2026).", "by": "root", "at": at}

changed = {k for k in set(v8) | set(v9) if v8.get(k) != v9.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements', 'rejection_criteria', 'gates'}, changed
assert sorted(a['id'] for a, b in zip(v8['requirements'], v9['requirements']) if a != b) == ['R-C4', 'R-D5', 'R-E7', 'R-E8', 'R-ref-R04']
assert [a['id'] for a, b in zip(v8['rejection_criteria'], v9['rejection_criteria']) if a != b] == ['X-C5']
assert [a['id'] for a, b in zip(v8['gates'], v9['gates']) if a != b] == ['human']

print('changed: R-C4, R-D5, R-E7, R-E8, R-ref-R04, X-C5, gate human; v8 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v9, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
