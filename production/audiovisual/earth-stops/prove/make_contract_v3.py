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
                  "section 4, readable at 480 x 270 and at 390 px wide (cap height at least 6 px at that width), never covered; every label that speaks of the "
                  "stopped Earth ('sets in the east', the year clock, the latitude bands) lies inside the schematic inset, "
                  "which is marked as a schematic, and no label, arrow or leader points into the photograph; on the "
                  "lossless composite frames of shot 24 (before encoding), the photograph region outside the overlay boxes "
                  "equals, pixel for pixel, the rebuild from the source file (sha256 "
                  "cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd) by the recorded per-frame crop window "
                  "and resampling filter, with no retouching, sharpening, denoising, regrading, generated pixels or "
                  "enlargement; on the encoded shot and the master no pixel-identity claim is made (X-EF-H4) and the region "
                  "is checked for encode defects: the full-rate encode of shot 24 shows no block churn, banding or ringing "
                  "(X-EF-H3); the cuts 23 to 24 and 24 to 25 are judged by the independent reviewer for continuity of "
                  "light, colour and motion, with timestamps; while the photograph is on screen the narration contains no "
                  "word that points at the picture (this, here, look, you can see, in this photograph) and stays in the "
                  "conditional mood, and the inset shows the label 'sets in the east' from the cue at 0.0 s, so the words "
                  "'set in the east' are heard while that label is visible inside the marked inset; an independent "
                  "reviewer watches the finished shot with its sound and records whether a first-time viewer could take "
                  "the photograph for a view of a stopped Earth, and a 'yes' fails the row; no NASA insignia, logotype or "
                  "wording of endorsement anywhere in the film or its description; the plan's credit 'rendered from "
                  "satellite data, not a photograph' does not appear on this shot; the rights ledger row for the "
                  "photograph carries the source URL, the sha256 and the attribution; the end card and the description "
                  "carry that row's attribution ('Image courtesy of the Earth Science and Remote Sensing Unit, NASA "
                  "Johnson Space Center. Photograph ISS071-E-67117, 8 May 2024 (eol.jsc.nasa.gov).') and acknowledge NASA "
                  "as the source; the row's commercial_use and regions are supported by recorded evidence for every "
                  "active region (IN, US, GB, SG, PH, TH) and for each platform the film is published on, or the release "
                  "gate holds the film"),
    "procedure": ("Measure the caption's frames and glyph height on the finished shot and on the master; map every label's "
                  "box against the inset's box; rebuild the photograph region from the source file by the recorded crop and "
                  "resampling, frame by frame, and difference it against the shot's lossless composite frames away from "
                  "overlays; inspect the full-rate encode and the master for encode defects in the photograph region; "
                  "read the narration of shot 24 against the clause above; an independent reviewer watches the finished "
                  "shot with its sound, and the cuts into and out of it, and records the answers with timestamps; read "
                  "rights/assets.json, rights/disclosure.json, the end card and the description for the row and its "
                  "credit; read the release gate's region and platform rows.")})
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
           "direction agrees with the view; limb scale agrees with the view; and one condition judged on the finished shots "
           "only (a record made of stills cannot pass it): finished shots 23 and 56 as cut and encoded keep the sunrise, "
           "layering, scattering and limb of the plate, with no banding, ringing or block artefact at the limb. Limb "
           "thickness and limb scale are judged "
           "physically, for this viewpoint through the plan's lens, not as a pixel width."),
  'attributes': ['realistic sunrise', 'atmospheric layering', 'physically accurate light scattering', 'limb thickness',
                 'sunrise edge-on at the limb', 'light direction agrees with the view', 'limb scale agrees with the view',
                 ('finished shots 23 and 56 as cut and encoded keep the sunrise, layering, scattering and limb of the '
                  'plate, with no banding, ringing or block artefact at the limb', True)],
  'framing': ("Shots 23 and 56 as direction-manifest-v4.md with amendment 7 (revision 4 of 18 December 2026; the words "
              "of this framing bind, not a later edit of the amendment) frames them: plate PL-7 full frame, the view "
              "from a point 400 km above 5 N 40 E looking west along the horizon at the just-risen Sun, held still, with "
              "the plan's slow 2D move; the lens is the plan's; judged on the plate and again on the finished shots.")},
 'R-ref-R03': {
  'text': ("meets or exceeds reference R03, judged at the film's own framing, for the owner's three named attributes: "
           "sophisticated twilight gradients; natural atmospheric glow; restrained, realistic limb without artificial "
           "outlines (version 2's 'no hard outline' is judged here); and for three conditions the version 2 row named, each "
           "judged as an attribute of its own: physically thin limb; no neon halo; no hard outline; and one condition judged "
           "on the finished shot only (a record made of stills cannot pass it), after the owner's 'Independently review "
           "the completed shot': finished shot 24 as cut and encoded keeps the photograph's gradients, glow and limb, "
           "with no banding, ringing, halo or block artefact added by resampling, overlays or encoding. Thin means as thin as the real atmosphere "
           "is from this viewpoint through the shot's lens, judged physically, not as a pixel width."),
  'attributes': ['sophisticated twilight gradients', 'natural atmospheric glow',
                 'restrained, realistic limb without artificial outlines', 'physically thin limb', 'no neon halo',
                 'no hard outline',
                 ("finished shot 24 as cut and encoded keeps the photograph's gradients, glow and limb, with no banding, "
                  "ringing, halo or block artefact added by resampling, overlays or encoding", True)],
  'framing': ("Shot 24 as direction-manifest-v4.md with amendment 7 (revision 4 of 18 December 2026; the words of "
              "this framing bind, not a later edit of the amendment) frames it: NASA photograph "
              "ISS071-E-067117 (International Space Station, 8 May 2024, an orbital sunset; source file sha256 "
              "cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd), full frame, a 16:9 window 5120 px wide "
              "of the photograph reduced to the film's size by crop and resampling only, never enlarged, with the plan's "
              "slow 2D drift, the corner tag 'Today' and the caption of R-E7; the view and the lens are the photograph's "
              "own (411 km and 116 mm by NASA's archive record); judged on the still and again on the finished shot, "
              "and it passes only with the finished shot judged.")}}
for r in v3['requirements']:
    if r['id'] in ATTR:
        a = ATTR[r['id']]
        assert r['threshold'] == _sections.REFERENCE_THRESHOLD
        r['text'] = a['text']
        r['comparison'] = 'attributes'
        r['attributes'] = [{'name': n if isinstance(n, str) else n[0], 'mandatory': True,
                            'needs_motion': False if isinstance(n, str) else n[1]} for n in a['attributes']]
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
# Shot 24 is a photograph (owner, 18 December 2026, section I): the scene items and the prompt say so.
assert v3['production_prompt'].endswith('and every globe shot rendered from data.')
v3['production_prompt'] = v3['production_prompt'][:-1] + (
    ", except shot 24, which shows a captioned NASA photograph of today's Earth with the stopped-Earth material in a "
    "schematic inset.")
es06 = [s for s in v3['scenes'] if s['scene'] == 'es06'][0]
def swap(lst, old, new):
    k = lst.index(old); lst[k] = new
swap(es06['must_show'],
     "The edge-on sunrise limb with the caption 'view from a point 400 km above 5 N, held still', the labels 'west' and "
     "'east' and the Sun arrow rising on the west side",
     "The edge-on sunrise limb with the caption 'view from a point 400 km above 5 N, held still', the label 'west' on "
     "the horizon under the rising Sun and the Sun arrow rising on the west side (amendment 7: a view about 35 degrees "
     "wide looking west cannot show the eastern horizon)")
swap(es06['must_show'],
     "The twilight limb with the label 'sets in the east' and a year clock completing one lap at 'a year', with 'stars "
     "invented' in the plate credit",
     "Shot 24: NASA photograph ISS071-E-067117 of an orbital sunset, with the caption 'NASA photograph from the ISS, "
     "8 May 2024 \u2014 an orbital sunset on today\u2019s rotating Earth.' on every frame, and one inset marked "
     "'schematic: a stopped Earth' that holds the latitude bands, the label 'sets in the east' and a year clock "
     "completing one lap at 'a year'")
swap(es06['must_show'],
     "Corner tags: 'Today' on shots 21 and 25 (today's Earth and the check sum), 'Case 3: no spin left' on shots 22 to 24 "
     "and 26 to 28",
     "Corner tags: 'Today' on shots 21, 24 and 25 (today's Earth, the photograph of today's Earth and the check sum), "
     "'Case 3: no spin left' on shots 22, 23 and 26 to 28")
es06['must_not_show'].append(
    "The photograph of shot 24 without its caption, with the caption 'view from a point 400 km above 5 N, held still', "
    "with a case 3 corner tag, or with any label, arrow, leader or compass direction on the photograph that presents it "
    "as a view of a stopped Earth; a NASA insignia or logotype")
e7 = [r for r in v3['requirements'] if r['id'] == 'R-E7'][0]
assert e7['threshold'].startswith("on the finished shot 24 and on the master, all of: ")
e7['threshold'] = e7['threshold'].replace(
    "and no label, arrow or leader points into the photograph;",
    "the shot's corner tag is 'Today', and no label, arrow, leader or compass direction lies on or points into the "
    "photograph;")
assert "corner tag is 'Today'" in e7['threshold']
b1 = [r for r in v3['requirements'] if r['id'] == 'R-B1'][0]
assert b1['threshold'] == ("render parameters recorded for every globe shot; measured equatorial to polar ratio matches F-09 "
                           "or the labelled factor")
b1['threshold'] = ("render parameters recorded for every rendered globe shot; measured equatorial to polar ratio matches "
                   "F-09 or the labelled factor; shot 24 is a NASA photograph of today's Earth (owner, 18 December 2026, "
                   "section I) and is tested by R-E7 and R-ref-R03 instead")
e5 = [r for r in v3['requirements'] if r['id'] == 'R-E5'][0]
old5 = "Imagery credits on the end card and in a plate credit are not such strings,"
assert e5['text'].count(old5) == 1
e5['text'] = e5['text'].replace(old5, "Imagery credits on the end card and in a plate credit, and the caption of shot 24 "
                                "that R-E7 requires, are not such strings,")
es06['must_not_show'][-1] += ("; any credit on shot 24 saying the picture is rendered from satellite data or is not a photograph")
v3['notes'] = v3['notes'] + [
    ("Shot 24 and the scene items (version 3): the picture is a photograph, so es06 names it as one; the label 'east' "
     "leaves shot 23 (amendment 7 item 3) and 'stars invented' leaves the credit of shots 23, 24 and 56 (amendment 7 "
     "item 4: the plate has no stars and the photograph is not a plate). The corner tag of shot 24 is 'Today' by the "
     "plan's own rule that the tag names the subject of the picture; the case is carried inside the inset by its "
     "marking. R-B1 speaks of rendered globe shots: shot 24 has no render parameters, its picture is tested by R-E7 "
     "(integrity against the source file) and by R-ref-R03, and nothing in R-B1 is waived for any rendered shot; "
     "R-B1's threshold says so. Also changed for the photograph and declared here: the production_prompt (it said "
     "every globe shot is rendered from data; it now excepts shot 24), which the checker does not compare; R-E5 (the "
     "caption R-E7 requires names NASA as the photograph's source, not as the speaker of a statement); each reference "
     "row gains an attribute judged on the finished shot only, so a record made of stills cannot pass it, and R-ref-R03 "
     "gains 'no hard outline' as an attribute of its own. Second independent read, 18 December 2026: FREEZE AFTER "
     "CHANGES; the changes it asked for are made in this text. R-D4 still holds with shot 24 not counted as a rendered "
     "plate (242.5 s against 201.7 s needed, by that read). "
     "Must-not-show 'Any generative shot' and 'A ground-level view' apply to shot 24 unchanged.")]
v3['supersedes'] = {"version": 2, "sha256": json.loads(raw)["frozen"]["sha256"],  # the frozen content hash, as v2 named v1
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
