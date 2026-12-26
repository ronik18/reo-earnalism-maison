"""Contract v13 of earth-stops from frozen v12 (never edits v2 to v12). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v13.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write]
One change, on the owner's approval of 25 December 2026 (section CN): row R-C1 counts another written form of the same
spoken words as a match, by the table pinned below. The 3 per cent limit and every other row, threshold, gate, budget
figure and scorecard are unchanged."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v12.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v13.json'
table = 'production/audiovisual/earth-stops/sound/r_c1_forms_v2.py'
PINS = {table: 'fa3d197832139dbe67e1559036cd879791393d395feb0521a334dd54a2ec3f8a',
        'production/audiovisual/earth-stops/sound/r_c1_forms.py': '02f9455a0351cba0f9e88023dfc52d7e5e6d4cb9b4a667b35ee5b21d9e8fa9a4',
        'skills/earnalism-audiovisual/software/eav/audiocheck.py': 'c4f6ba5327ba6cfa5a5b255a7734f69a85b3dccc9136f5ebd8328c02fe0b23d5'}
at = sys.argv[sys.argv.index('--at') + 1]
for path, sha in PINS.items():
    assert hashlib.sha256(open(path, 'rb').read()).hexdigest() == sha, path + ' changed'
raw = open(src, 'rb').read()
v12 = json.loads(raw)
assert v12['version'] == 12 and v12.get('frozen'), 'v12 must be the frozen version 12'
v13 = copy.deepcopy(v12)
v13.pop('frozen')
v13['version'] = 13

req = {r['id']: r for r in v13['requirements']}['R-C1']
req['text'] = ("Narration intelligibility: speech-to-text of the master matches the script at a word error rate of no "
               "more than 3 per cent, measured after normalising numbers, units and punctuation the same way on both "
               "sides, where another written form of the same spoken words counts as a match.")
req['threshold'] = "word error rate no more than 3 per cent after normalisation and the written-forms table"
req['procedure'] = (
    "Transcribe the master and compare it with the script using `eav audio-check` (word error rate by edit distance; case "
    "folded, punctuation dropped, thousands commas removed, decimals kept, digit and letter runs split). Then apply "
    "score() of " + table + " to the same two texts, with these files at these sha256: "
    + "; ".join(k + " " + v for k, v in PINS.items()) + ". It rewrites only another written form of the same spoken words "
    "(a digit token or number words in English number order, of equal value and sign; a unit symbol and its word, "
    "singular and plural words staying different; x and times; listed British and American spellings; a listed pair "
    "written as one word) and logs every rewrite. The row is judged on the mapped rate; the strict rate is reported "
    "beside it. The independent reviewer reads the logged rewrites, and any that changes a value, a word or the word "
    "order counts as an error.")

v13['notes'] = v12['notes'] + [
    "Version 13 (25 December 2026, owner approval, section CN): asked \"May the word-error check count the same word "
    "written differently (digits, \"km\", US spelling) as a match?\", the owner answered \"Count them as matches\". "
    "Only R-C1 changes. This supersedes version 12's sentence that number words and digits are not treated as equal."]
v13['supersedes'] = {"version": 12, "sha256": v12['frozen']['sha256'],
                     "reason": "R-C1 written forms count as matches, approved by the owner (section CN).",
                     "by": "root", "at": at}

changed = {k for k in set(v12) | set(v13) if v12.get(k) != v13.get(k)}
assert changed == {'version', 'frozen', 'supersedes', 'notes', 'requirements'}, changed
assert [a['id'] for a, b in zip(v12['requirements'], v13['requirements']) if a != b] == ['R-C1']
assert len(v12['requirements']) == len(v13['requirements'])

print('changed: R-C1; v12 bytes', hashlib.sha256(raw).hexdigest())
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(json.dumps(v13, ensure_ascii=False, indent=1) + '\n')
    print('written', dst)
