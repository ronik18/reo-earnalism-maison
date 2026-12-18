"""Draft contract v3 of earth-stops from frozen v2 (never edits v2). Run from the repository root.
   python3 make_contract_v3.py --at 2026-12-17T21:30:00Z [--write]"""
import json, sys, hashlib, copy
src = 'production/audiovisual/earth-stops/prove/contract-v2.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v3.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v2 = json.loads(raw)
v3 = copy.deepcopy(v2)
v3.pop('frozen', None)
v3['version'] = 3
changed = []
def walk(o, path=''):
    if isinstance(o, dict):
        for k in list(o):
            o[k] = walk(o[k], path + '/' + k)
        return o
    if isinstance(o, list):
        return [walk(x, path + '/%d' % i) for i, x in enumerate(o)]
    if isinstance(o, str):
        n = (o.replace('script-v7.3.md', 'script-v7.5.md').replace('check-script-v7.3.py', 'check-script-v7.5.py')
              .replace('script v7.3', 'script v7.5').replace('for v7.3 on 17 December 2026', 'for v7.5 on 18 December 2026')
              .replace('1,362 spoken words', '1,359 spoken words'))
        if n != o:
            changed.append(path)
        return n
    return o
keep_notes = v3['notes']
v3['notes'] = []
walk(v3)
v3['notes'] = keep_notes  # version 2's own history notes are not rewritten
for r in v3['requirements']:
    if r['id'] == 'R-C4':
        r['text'] = ("Pronunciation of every unit, number and proper name that is spoken, from the pronunciation list of "
                     "voice/audition-plan.md section 4, is correct (among them '30,000 years' and the units of speed, length and time; WGS 84 is shown on screen only). "
                     "Deguen, Lasbleis and Phobos, also in that list, are not spoken in script v7.5: the two authors' names are "
                     "shown on screen instead (R-E6).")
i = [k for k, r in enumerate(v3['requirements']) if r['id'] == 'R-E5'][0]
v3['requirements'].insert(i + 1, {
    "id": "R-E6", "area": "rights", "kind": "objective", "mandatory": True,
    "text": ("The lecture notes behind the magnetic-field decay figure are credited to their authors on screen and in full in "
             "the description: shot 39 carries the source line naming both authors (Deguen and Lasbleis), and the description "
             "carries the complete reference. Owner, 17 December 2026 (amendments section D): the names leave the spoken "
             "narration and stay 'in a tasteful, legible on-screen citation', with 'the complete source reference in the video "
             "description and scientific evidence ledger'."),
    "threshold": ("the source line of shot 39 as direction-manifest-v4-amendment-4.md gives it: on screen to the shot's last "
                  "frame and for at least 5.0 s, at no less than the 'Source and credit' size of look-spec-v1.md section 4 (cap height at least 2.4 per cent of the frame height, Inter Regular), readable at 480 x 270, never covered, "
                  "with no logo, portrait or affiliation; the description's reference names both authors, the title, the year "
                  "and arXiv:1905.10416; sources.md rows F-19.2, F-19.3 and F-34 unchanged"),
    "procedure": ("Measure the line's frames and glyph height on the finished shot 39 and on the master; read the description "
                  "draft against the arXiv record; diff the three sources.md rows against their state at this freeze.")})
j = [k for k, r in enumerate(v3['requirements']) if r['id'] == 'R-E6'][0]
v3['requirements'].insert(j + 1, {
    "id": "R-E7", "area": "rights", "kind": "objective", "mandatory": True,
    "text": ("Shot 24 shows NASA photograph ISS071-E-067117 truthfully. Owner, 18 December 2026 (amendments of 18 December, "
             "second file, section I): 'Display the following legible caption throughout the shot: “NASA photograph from "
             "the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth.”'; 'Ensure neither the narration nor the "
             "accompanying labels misrepresent the photograph as an observation of Earth after it stops rotating. Move "
             "hypothetical explanations into the separate schematic inset.'; 'Preserve the original photographic "
             "integrity. Do not imply NASA's endorsement.'; 'Record the source URL, asset hash and required attribution "
             "in the rights ledger.'"),
    "threshold": ("on the finished shot 24 and on the master, all of: the caption, word for word as the owner gave it, on "
                  "screen on every frame of the shot at no less than the 'Source and credit' size of look-spec-v1.md "
                  "section 4, readable at 480 x 270 and at 390 px wide, never covered; every label that speaks of the "
                  "stopped Earth ('sets in the east', the year clock, the latitude bands) lies inside the schematic inset, "
                  "which is marked as a schematic, and no label, arrow or leader points into the photograph; the "
                  "photograph's pixels equal the declared crop and resampling of the source file (sha256 cd0151a9...a9dd) "
                  "with no retouching, sharpening, denoising, regrading, generated pixels or enlargement; no NASA insignia, "
                  "logotype or wording of endorsement anywhere in the film or its description; the rights ledger row for "
                  "the photograph carries the source URL, the sha256 and the attribution"),
    "procedure": ("Measure the caption's frames and glyph height on the finished shot and on the master; map every label's "
                  "box against the inset's box; rebuild the photograph region from the source file by the recorded crop and "
                  "resampling and difference it against the shot's frames away from overlays; read the narration of shot "
                  "24 against the caption; read rights/assets.json for the row.")})
# Owner approval of 18 December 2026 (amendments section F): R02 and R03 by named attributes at the film's own framing.
sys.path.insert(0, 'skills/earnalism-audiovisual/software')
from eav import sections as _sections
OWNER_F = ("owner, 18 December 2026 (docs/media-studio/OWNER_AMENDMENTS_20261217.md section F): 'Approved. Evaluate R02 and "
           "R03 against their named visual attributes at the film's own scientifically appropriate cinematic framing.' ... "
           "'The resulting visual experience must meet or exceed the respective reference standards. This is a refinement "
           "of the comparison methodology, not a relaxation of the quality requirements.' ... 'Where mandatory attributes "
           "cannot be assessed, retain the insufficient-evidence verdict.'")
OWNER_F_ROW = {
 'R-ref-R02': " The owner's attribute line for this row: 'R02: Realistic sunrise, atmospheric layering, physically accurate light scattering and limb thickness.'",
 'R-ref-R03': " The owner's attribute line for this row: 'R03: Sophisticated twilight gradients, natural atmospheric glow and a restrained, realistic limb without artificial outlines.'"}
OWNER_F_TAIL = (" Also: 'Obtain independent verification and record the decision in contract v3.' The attributes after the "
                "owner's own are conditions the version 2 row already named, carried so that each still has a verdict; they add, "
                "and relax nothing.")
OWNER_I = (" The subject of this row is a photograph on the owner's approval of 18 December 2026 "
           "(docs/media-studio/OWNER_AMENDMENTS_20261218B.md section I): 'Approved. Use NASA photograph ISS071-E-067117, "
           "dated 8 May 2024, for shot 24, subject to the following mandatory conditions' ... 'Independently review the "
           "completed shot against all R03 attributes, scientific accuracy and the unchanged cinematic acceptance threshold.'")
ATTR = {
 'R-ref-R02': {
  'text': ("meets or exceeds reference R02, judged at the film's own framing, for the owner's four named attributes: "
           "realistic sunrise; atmospheric layering; physically accurate light scattering; limb thickness; and for three "
           "conditions the version 2 row named, each judged as an attribute of its own: sunrise edge-on at the limb; light "
           "direction agrees with the view; limb scale agrees with the view. Limb thickness and limb scale are judged "
           "physically, for this viewpoint through the plan's lens, not as a pixel width."),
  'attributes': ['realistic sunrise', 'atmospheric layering', 'physically accurate light scattering', 'limb thickness',
                 'sunrise edge-on at the limb', 'light direction agrees with the view', 'limb scale agrees with the view'],
  'framing': ("Shots 23 and 56 as direction-manifest-v4.md with amendment 7 frames them: plate PL-7 full frame, the view "
              "from a point 400 km above 5 N 40 E looking west along the horizon at the just-risen Sun, held still, with "
              "the plan's slow 2D move; the lens is the plan's; judged on the plate and again on the finished shots.")},
 'R-ref-R03': {
  'text': ("meets or exceeds reference R03, judged at the film's own framing, for the owner's three named attributes: "
           "sophisticated twilight gradients; natural atmospheric glow; restrained, realistic limb without artificial "
           "outlines (version 2's 'no hard outline' is judged here); and for two conditions the version 2 row named, each "
           "judged as an attribute of its own: physically thin limb; no neon halo. Thin means as thin as the real atmosphere "
           "is from this viewpoint through the plan's lens, judged physically, not as a pixel width."),
  'attributes': ['sophisticated twilight gradients', 'natural atmospheric glow',
                 'restrained, realistic limb without artificial outlines', 'physically thin limb', 'no neon halo'],
  'framing': ("Shot 24 as direction-manifest-v4.md with amendment 7 (revision 2) frames it: NASA photograph "
              "ISS071-E-067117 (International Space Station, 8 May 2024, an orbital sunset; source file sha256 "
              "cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd), full frame, a 16:9 window 5120 px wide "
              "of the photograph reduced to the film's size by crop and resampling only, never enlarged, with the plan's "
              "slow 2D drift and the caption of R-E7; the view and the lens are the photograph's own (about 415 km, "
              "116 mm); judged on the still and again on the finished shot.")}}
for r in v3['requirements']:
    if r['id'] in ATTR:
        a = ATTR[r['id']]
        assert r['threshold'] == _sections.REFERENCE_THRESHOLD
        r['text'] = a['text']
        r['comparison'] = 'attributes'
        r['attributes'] = [{'name': n, 'mandatory': True, 'needs_motion': False} for n in a['attributes']]
        r['framing'] = a['framing']
        r['procedure'] = _sections.REFERENCE_PROCEDURE_ATTRIBUTES
        r['authority'] = OWNER_F + OWNER_F_ROW[r['id']] + OWNER_F_TAIL + (OWNER_I if r['id'] == 'R-ref-R03' else '')
v3['notes'] = v3['notes'] + [
    ("What version 3 changes against version 2, in full: (1) the script named (v7.5 for v7.3, with its checker and its "
     "recorded count of 1,359 spoken words; the class counts are unchanged) in audience.source, R-CLASSES, R-A1, R-A2 and "
     "R-A5; two sentences changed, each in the owner's own wording: passage 8 (change C36, amendments section D) and the "
     "wind-belt sentence S43, which gains the qualifier 'partly' (change C37, owner authorization of 18 December 2026, "
     "section G); (2) R-C4 "
     "no longer lists the two authors' surnames as spoken; (3) a new mandatory requirement R-E6 keeps their credit on screen "
     "in shot 39 and in the description, as the owner directed; (4) "
     "R-ref-R02 and R-ref-R03 are judged by their named attributes at the film's own framing (shots 23 and 56 on plate "
     "PL-7; shot 24 on NASA photograph ISS071-E-067117, which replaces the rendered plate PL-8 on the owner's approval "
     "of 18 December 2026, amendments of 18 December second file section I, with its conditions carried by the new "
     "requirement R-E7) instead of side by side at the reference's close view, on the owner's approval of 18 "
     "December 2026 (amendments section F); the threshold is word for word the same, every quality the version 2 rows "
     "named is still judged (those outside the owner's named attributes are carried as attributes of their own, so each has "
     "a verdict), the framing is the plan's with amendment 7, an attribute that cannot be assessed keeps INSUFFICIENT EVIDENCE, and R-ref-R01, R04, R05 and "
     "R06 keep the matched-view procedure. No threshold is lowered; two requirements are added.")]
v3['supersedes'] = {"version": 2, "sha256": hashlib.sha256(raw).hexdigest(),
                    "reason": ("The owner approved a new wording for one sentence of passage 8 on 17 December 2026 (script v7.4, "
                               "change C36): the two authors' surnames are no longer spoken and are credited on screen and in "
                               "the description instead; on 18 December 2026 the owner approved the qualifier 'partly' in "
                               "sentence S43 (script v7.5, change C37). Version 3 names script v7.5, moves the credit from R-C4's pronunciation "
                               "list to a new requirement R-E6, and, on the owner's approval of 18 December 2026, judges "
                               "R02 and R03 by their named attributes at the film's own framing; shot 24 shows a NASA "
                               "photograph in place of a rendered plate, on the owner's approval of 18 December 2026, with a "
                               "new requirement R-E7 for its caption, integrity and credit. No threshold is lowered."),
                    "by": "root", "at": at}
out = json.dumps(v3, ensure_ascii=False, indent=json.loads('1') if raw.startswith(b'{\n "') else 2) + '\n'
print('changed string paths:', len(changed)); [print(' ', p) for p in changed]
left = [p for p in ['7.3'] if p in json.dumps({k: v for k, v in v3.items() if k not in ('notes', 'supersedes')})]
print('v7.3 still named outside notes/supersedes:', left)
if '--write' in sys.argv:
    open(dst, 'w', encoding='utf-8').write(out); print('written', dst)
