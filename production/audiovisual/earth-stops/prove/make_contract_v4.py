"""Draft contract v4 of earth-stops from frozen v3 (never edits v3). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v4.py --at 2026-12-18T09:55:00Z [--write]
Version 4 changes one clause of the production prompt (shot 34 shows a captioned NASA composite) and adds a note;
every other top-level key is asserted equal to v3's."""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v3.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v4.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v3 = json.loads(raw)
v4 = copy.deepcopy(v3)
v4.pop('frozen', None)
v4['version'] = 4
OLD = ("except shot 24, which shows a captioned NASA photograph of today's Earth with the stopped-Earth material in a "
       "schematic inset")
NEW = OLD + ", and shot 34, which shows a captioned NASA composite of satellite data of today's Earth"
assert v4['production_prompt'].count(OLD) == 1, 'the clause about shot 24 must occur exactly once in v3'
v4['production_prompt'] = v4['production_prompt'].replace(OLD, NEW)
v4['notes'] = v4['notes'] + [
    ("Shot 34 (version 4): the only text changed against version 3 is one clause of the production_prompt, which now "
     "excepts shot 34 as well as shot 24: shot 34 shows a captioned NASA composite of satellite data of today's Earth "
     "(NASA's 'Blue Marble 2012' western-hemisphere composite of Suomi NPP VIIRS data of 4 January 2012) in place of the "
     "rendered regional plate PL-11. Why: the rendered close view failed reference R04's cloud attributes at matched view "
     "and the route was stopped; a real NASA satellite composite passed the five still attributes at matched view in an "
     "independent review (docs/media-studio/render/evidence/earth-ref-r04-composite-review-20261218.md). Authority: the "
     "owner's approval of 18 December 2026 (docs/media-studio/OWNER_AMENDMENTS_20261218B.md section I, its standing rule "
     "for verified, commercially permitted photographic alternatives) and owner mandate J item 5 of the same file. "
     "The shot's plan is direction-manifest-v4-amendment-8.md. "
     "No requirement row, threshold, procedure, gate, scorecard weight, rejection criterion or budget is changed. "
     "R-ref-R04 keeps its matched-view procedure and its threshold: the still attributes are judged on shot 34 at matched "
     "view, movement is judged on moving clip MV-3, and the row passes only when every attribute is COMPARABLE or EXCEEDS.")]
v4['supersedes'] = {"version": 3, "sha256": v3['frozen']['sha256'],  # the frozen content hash, as v3 named v2
                    "reason": ("Shot 34 of the Earth flagship shows NASA's 'Blue Marble 2012' western-hemisphere composite of "
                               "satellite data, captioned as what it is, in place of the rendered regional plate PL-11, on the "
                               "owner's approval of 18 December 2026 (section I standing rule, mandate J item 5). The "
                               "production prompt names the exception; nothing else changes. No threshold is lowered."),
                    "by": "root", "at": at}
SAME_EXCEPT = {'version', 'production_prompt', 'supersedes', 'notes', 'frozen'}
for k in set(v3) | set(v4):
    if k not in SAME_EXCEPT:
        assert k in v3 and k in v4 and v3[k] == v4[k], 'unexpected change in ' + k
assert v4['notes'][:len(v3['notes'])] == v3['notes']
out = json.dumps(v4, ensure_ascii=False, indent=1) + '\n'
assert raw.decode('utf-8').startswith('{\n "'), 'v3 formatting is not indent 1'
changed = ['/version', '/production_prompt', '/supersedes', '/notes/%d' % (len(v4['notes']) - 1)]
print('changed paths:'); [print(' ', p) for p in changed]
print('v3 file sha256 (bytes):', hashlib.sha256(raw).hexdigest(), '| frozen content hash named in supersedes:', v3['frozen']['sha256'])
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(out); print('written', dst)
