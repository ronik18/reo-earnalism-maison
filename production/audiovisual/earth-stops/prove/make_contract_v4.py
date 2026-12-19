"""Draft contract v4 of earth-stops from frozen v3 (never edits v3). Run from the repository root.
   python3 production/audiovisual/earth-stops/prove/make_contract_v4.py --at $(date -u +%Y-%m-%dT%H:%M:%SZ) [--write] [--out PATH]
Version 4 (18 December 2026): shot 34 shows NASA's 2012 composite of satellite observations; reference row
R-ref-R04 is judged by its named attributes (owner, section N); scene es08 drops the 'stars invented' credit for shot 34;
a new requirement R-E8 binds shot 34's truthfulness and integrity; R-E5 reads shot 34's caption as an imagery credit.
Every other part of v3 is asserted equal. The draft is not frozen here."""
import json, sys, hashlib, copy
sys.path.insert(0, 'skills/earnalism-audiovisual/software')
from eav import sections as _sections
src = 'production/audiovisual/earth-stops/prove/contract-v3.json'
dst = 'production/audiovisual/earth-stops/prove/contract-v4.json'
at = sys.argv[sys.argv.index('--at') + 1]
raw = open(src, 'rb').read()
v3 = json.loads(raw)
v4 = copy.deepcopy(v3)
v4.pop('frozen', None)
v4['version'] = 4
AM = "docs/media-studio/OWNER_AMENDMENTS_20261218B.md"
# The owner's own words (section N of the second amendments file of 18 December 2026), word for word.
N_APPROVED = ("Approved. Use NASA's 2012 satellite composite for shot 34 and assess R04 against its named visual attributes at "
              "the film's scientifically appropriate cinematic framing, subject to the following mandatory conditions:")
N_KEEP = "Preserve every existing R04 attribute, quality threshold and hard acceptance gate."
N_ASSESS = "Independently assess cloud patterns, planetary staging, cloud layering, morphology, optical depth and movement."
N_MOVE = "Assess movement separately against the actual MV-3 moving footage. Never infer motion quality from a still image."
N_ID = ("Clearly identify the image as a composite of satellite observations from 4 January 2012, not a single photograph, "
        "live observation or visualization of the hypothetical stopped Earth.")
N_PROV = ("Verify original source provenance, applicable commercial-use rights, territorial eligibility and all required "
          "NASA/NOAA credits. Do not imply institutional endorsement.")
N_INTEG = "Preserve photographic and scientific integrity through documented cropping and resampling without misleading alterations."
N_INSUF = "Treat any attribute that cannot be judged at the proposed framing as INSUFFICIENT EVIDENCE, never PASS."
N_REVIEW = "Independently review the finished shot, including compression, continuity and mobile-screen presentation."
N_RECORD = "Record this authorization in the canonical owner amendments and versioned acceptance contract without modifying previously frozen contracts."
M_STARS = 'the "stars invented" credit is dropped for this shot'
J_ITEM2 = "Resolve R04 through an independently verified, scientifically accurate and commercially cleared cloud-detail solution."
QUOTES = [N_APPROVED, N_KEEP, N_ASSESS, N_MOVE, N_ID, N_PROV, N_INTEG, N_INSUF, N_REVIEW, N_RECORD, M_STARS, J_ITEM2]
SRC_SHA = "a2d98cb05cb99433027d24290ef4742aeff58ebb1b7b51ec3c51bdb581cdedd2"
WORKING_CAPTION = "NASA composite of satellite observations, 4 January 2012 \u2014 today's rotating Earth."

# 6. production prompt
OLD = ("except shot 24, which shows a captioned NASA photograph of today's Earth with the stopped-Earth material in a "
       "schematic inset")
NEW = OLD + ", and shot 34, which shows a captioned NASA composite of satellite observations of today's Earth"
assert v4['production_prompt'].count(OLD) == 1, 'the clause about shot 24 must occur exactly once in v3'
v4['production_prompt'] = v4['production_prompt'].replace(OLD, NEW)

reqs = v4['requirements']
def row(rid):
    return [r for r in reqs if r['id'] == rid][0]

# 1. R-ref-R04: attribute comparison (text and threshold unchanged, character for character)
r04 = row('R-ref-R04')
assert r04['threshold'] == _sections.REFERENCE_THRESHOLD and r04['procedure'] == _sections.REFERENCE_PROCEDURE
ATTRS = [("global cloud patterns", False), ("planetary staging", False), ("separate layers", False),
         ("consistent cloud morphology", False), ("restrained optical depth", False), ("movement", True)]
for n, _ in ATTRS:
    assert n in r04['text'], n
r04['comparison'] = 'attributes'
r04['attributes'] = [{'name': n, 'mandatory': True, 'needs_motion': m} for n, m in ATTRS]
r04['framing'] = (
    "Shot 34 as direction-manifest-v4-amendment-8.md frames it (the words of this framing bind, not a later edit of the "
    "amendment): NASA's 2012 composite of satellite observations of 4 January 2012 (source file sha256 " + SRC_SHA +
    "), a crop of that file reduced to the film's size by crop and resampling only, with a slow 2D drift, the corner tag "
    "'Today' and the caption of R-E8. All six named things are judged: global cloud patterns, planetary staging, separate "
    "layers, consistent cloud morphology, restrained optical depth and movement. Each still attribute is judged on EACH of "
    "the finished shots that host R04 in the direction manifest (shot 34; the moving clip MV-3, finished shots 37, 59, 61 "
    "and 64, shot 37 being reused MV-3 frames; and plate PL-1, shot 31), and the attribute's verdict is the lowest any of "
    "them receives. Every attribute is judged on the finished shots at the master's delivery resolution and frame rate; if "
    "the master size changes, the row is judged again. Movement is judged only on the actual MV-3 moving footage "
    "(finished shots 37, 59, 61 and 64), never from a still, and the movement record names the MV-3 files that were "
    "watched: until that footage exists the row does not pass. An attribute that cannot be judged at the film's framing is INSUFFICIENT EVIDENCE, never a pass. The row "
    "passes only when every attribute is COMPARABLE or EXCEEDS.")
r04['authority'] = (
    "owner, 18 December 2026 (" + AM + " section N): '" + N_APPROVED + "' ... '" + N_KEEP + "' ... '" + N_ASSESS + "' ... '" +
    N_MOVE + "' ... '" + N_INSUF + "' ... '" + N_RECORD + "' The picture of shot 34 is the composite on the owner's "
    "answer 'Approve both.' (section M; the option put to the owner named shot 34's picture as \"NASA's 2012 composite, "
    "cropped and resized only, captioned as satellite data of 4 January 2012; " + M_STARS + "\"; those words are root's option text, "
    "approved by the owner's answer 'Approve both.'). Root's reading, not the owner's sentence: this is a refinement of how "
    "the row is compared, as section F did for R02 and R03; the row's text and threshold are word for word the same, no "
    "attribute is dropped, and movement stays a mandatory attribute that needs moving footage.")
r04['procedure'] = _sections.REFERENCE_PROCEDURE_ATTRIBUTES  # the checker requires this wording unchanged

# 3. R-E8 (after R-E7)
e8 = {
    "id": "R-E8", "area": "rights", "kind": "objective", "mandatory": True,
    "text": ("Shot 34 shows NASA's 2012 composite of satellite observations truthfully. Owner, 18 December 2026 (" + AM +
             " section N): '" + N_ID + "'; '" + N_INTEG + "'; '" + N_PROV + "'; '" + N_REVIEW + "'."),
    "threshold": (
        "on the finished shot 34 and on the master, all of: a caption on screen on every frame of the shot at no less than "
        "the 'Source and credit' size of look-spec-v1.md section 4, readable at 480 x 270 and at 390 px wide (cap height at "
        "least 6 px at that width), never covered, that says the picture is a composite of satellite observations of 4 "
        "January 2012 and that it shows today's rotating Earth (the working string is '" + WORKING_CAPTION + "'; the exact "
        "string is set in the shot spec and in amendment 8, any agency name in it follows the published-conditions record of "
        "the image, and no later string may say less); the shot's corner tag is 'Today'; no narration, label, lower third or "
        "description presents the picture as a single photograph, a live observation or the hypothetical stopped Earth, and "
        "the struck-through textbook lower third sits in a marked inset in the black space beyond the limb glow, clear of the "
        "planet's disc and glow on every frame; the caption and these negative clauses hold for every published use of the "
        "image by Earnalism, thumbnails, shorts and social cuts included; the picture is altered by documented crop and resampling only; on the lossless composite frames of shot 34 "
        "(before encoding), the picture region outside the overlay boxes equals, pixel for pixel, the rebuild from the source "
        "file (sha256 " + SRC_SHA + ") by the recorded per-frame crop window and resampling filter, with no retouching, "
        "sharpening, denoising, dither, added glow, added stars, any grade (the encode's colour conversion is not a grade), generated pixels or enlargement; "
        "on the encoded shot and the master no pixel-identity claim is made (X-EF-H4) and the region is checked for encode "
        "defects: no block churn, banding or ringing (X-EF-H3), and the limb band, the brushed thin-cloud patch and the "
        "smooth ocean that the matched-view review recorded (docs/media-studio/render/evidence/"
        "earth-ref-r04-composite-review-20261218.md, defects D1, D2, D4 and D5) are each recorded with prove-defect at their "
        "severity, with a timestamp, on the finished shot at the master's delivery size and at 390 px wide, with zero open "
        "high defects of these kinds (as R-D5); the cuts 33 to 34 and 34 to 35 are judged by "
        "the independent reviewer for continuity, with timestamps; the shot is judged on a phone-width screen (390 px wide); "
        "a break or a defect found in the cuts or at phone width is recorded with prove-defect, with its timestamp; an "
        "independent reviewer watches the finished shot with its sound, at full size and at 390 px wide, and records whether a "
        "first-time viewer could take the picture for a single photograph, a live observation or a view of a stopped Earth, "
        "and a 'yes' fails the row; no NASA or NOAA insignia, logotype or wording "
        "of endorsement anywhere in the film or its description; the plan's credits 'rendered from satellite data, not a "
        "photograph' and 'stars invented' do not appear on this shot; the rights ledger row for the composite carries the "
        "source URL, the sha256 and the credit; the description and the end card carry every credit that NASA's and NOAA's published "
        "conditions require, as the rights row's required credits record them; the row's commercial_use and regions are supported by recorded evidence for every active region (IN, US, "
        "GB, SG, PH, TH) and for each platform the film is published on, or the release gate holds the film"),
    "procedure": (
        "Measure the caption's frames and glyph height on the finished shot and on the master; read every label, lower third "
        "and the narration of shot 34 against the clause above; rebuild the picture region from the source file by the "
        "recorded crop and resampling, frame by frame, and difference it against the shot's lossless composite frames away "
        "from overlays; inspect the full-rate encode and the master for encode defects in the picture region; an independent "
        "reviewer watches the finished shot with its sound, and the cuts into and out of it, at full size and at a phone's "
        "width, and records whether a first-time viewer could take the picture for a single photograph, a live "
        "observation or a view of a stopped Earth (a 'yes' fails the row), with timestamps; read rights/assets.json, "
        "rights/disclosure.json, the end card and the description for the row and its credit; read the release gate's region "
        "and platform rows.")}
i = [k for k, r in enumerate(reqs) if r['id'] == 'R-E7'][0]
reqs.insert(i + 1, e8)

# 4. R-E5
e5 = row('R-E5')
old5 = "and the caption of shot 24 that R-E7 requires, are not such strings,"
assert e5['text'].count(old5) == 1
e5['text'] = e5['text'].replace(old5, "and the captions of shots 24 and 34 that R-E7 and R-E8 require, are not such strings,")

# 2. scene es08
es08 = [s for s in v4['scenes'] if s['scene'] == 'es08'][0]
old_item = ("The lower third 'a picture of a planet heated as ours is today', struck through, then 'a day that lasts a year: not "
            "that picture', over today's clouds tagged 'Today' with 'stars invented' in the plate credit")
k = es08['must_show'].index(old_item)
es08['must_show'][k] = (
    "The lower third 'a picture of a planet heated as ours is today', struck through, then 'a day that lasts a year: not "
    "that picture', in an inset of the textbook cell beside today's clouds tagged 'Today', never over the planet; the picture "
    "of shot 34 is NASA's composite of satellite observations of 4 January 2012 with the caption that R-E8 requires, and it "
    "carries no 'stars invented' credit (the composite has no invented stars; root's option text, which the owner approved "
    "with 'Approve both.' in " + AM + " section M, said: " + M_STARS + "; section N: '" + N_ID + "')")

# 7. notes (replace nothing of v3's; one new note) and supersedes
v4['notes'] = v4['notes'] + [
    ("Shot 34 (version 4). Authority: the owner's words of 18 December 2026 in " + AM + ": section M "
     "('Approve both.', on root's question about shot 34's picture and R04) and section N ('" + N_APPROVED + "' with eight "
     "mandatory conditions, and '" + N_RECORD + "'); mandate J item 2: '" + J_ITEM2 + "'. The approval is a creative decision "
     "and a refinement of how R04 is compared, in the sense of section F for R02 and R03; it is not a rights clearance: the "
     "composite's rights row stays on hold until its source, published conditions, regions and credit wording are on file "
     "(and J item 2 asks for a commercially cleared solution). What changed against version 3: (1) the production_prompt "
     "excepts shot 34 as well as shot 24 (a captioned NASA composite of satellite observations of today's Earth); (2) "
     "R-ref-R04 is judged by its six named attributes at the film's own framing by an independent reviewer (its procedure "
     "changes from the matched-view procedure to the attribute method, the same wording v3 uses for R02 and R03; comparison "
     "'attributes', framing and authority added; text and threshold word for word the same; movement judged only on the "
     "actual MV-3 moving footage); (3) scene es08 no longer asks for 'stars invented' in shot 34's plate credit, because the "
     "composite has no invented stars, and names the picture and the caption instead, and puts the lower third in an inset of the textbook cell, never over the planet; (4) a new requirement R-E8 binds the "
     "caption, the integrity (crop and resampling only) and the credits of shot 34, as R-E7 does for shot 24; (5) R-E5 reads "
     "the captions of shots 24 and 34 as imagery credits, not as an agency speaking. R-B1 speaks of rendered globe shots, so "
     "shot 34 is outside it by its wording and is tested by R-E8 and R-ref-R04. R-D4 has no figure in its text and is "
     "unchanged: shot 34 is no longer a rendered plate, so its seconds leave the count (156 frames at 24 frames per second, "
     "6.5 s), and if it was counted in version 3's 242.5 s against the 201.7 s needed that leaves 236.0 s, still above the "
     "need. No requirement row other than R-ref-R04, R-E5 and the new R-E8, no scene other than es08, and no threshold, "
     "gate, scorecard weight, rejection criterion or budget is changed or lowered; "
     "R-ref-R04 keeps its threshold word for word: the row passes only when every attribute is COMPARABLE or EXCEEDS, and "
     "until the actual MV-3 moving footage has been judged it does not pass. What the independent matched-view review of the "
     "composite found (docs/media-studio/render/evidence/earth-ref-r04-composite-review-20261218.md, a model reviewer's "
     "read of one still at 1920, not an audience and not a person's watch): the five still attributes COMPARABLE, two of "
     "them narrowly (separate layers, which could be called BELOW by a reviewer who weights the limb above the disc; "
     "consistent cloud morphology, which holds at 1920 and which it expected to fall to BELOW at a native 3840 window "
     "unless the limb band is cropped out or hidden); movement INSUFFICIENT EVIDENCE, because a still cannot show it; "
     "overall INSUFFICIENT EVIDENCE, so the row does not pass; better than the stopped render on every still attribute, "
     "worse at the rim (a wide soft glow outside the limb, defect D2) and worse in what it can become on movement; Medium "
     "defects at 1920: D1 (stretched, streaked cloud in the outer limb band) and D2, and D4 (brushed thin cloud) when "
     "uncovered; the reviewer's doubts: a 2D drift of one composite may not be able to meet R04's movement at all; the "
     "layers verdict is narrow and rests on the mid-disc; the morphology verdict holds at 1920 and not at 3840; the "
     "match was bought with a planet 12 per cent larger than R04's, which left almost no drift inside its matched band; "
     "a stricter edge-rise rule favours R04 on a small sample. Not assessed there: movement, the finished shot as graded "
     "and encoded, the layout of panel, tag and caption, and the rights, terms and attribution of the composite (NOAA's "
     "part unchecked). Section N asks for the decision to be recorded in a versioned acceptance contract without modifying "
     "previously frozen contracts: this version is that record, and version 3 is untouched. The shot's plan is "
     "direction-manifest-v4-amendment-8.md (proposed).")]
v4['supersedes'] = {"version": 3, "sha256": v3['frozen']['sha256'],  # the frozen content hash, as v3 named v2
                    "reason": ("Shot 34 of the Earth flagship shows NASA's 2012 composite of satellite observations, captioned "
                               "as what it is, in place of the rendered regional plate PL-11, and reference R04 is judged by "
                               "its named attributes at the film's own framing, with movement judged only on the actual MV-3 "
                               "moving footage, on the owner's words of 18 December 2026 (" + AM + " sections M and N). "
                               "Version 4 adds the requirement R-E8, changes scene es08 and the production prompt for shot "
                               "34, and reads shot 34's caption under R-E5. No threshold is lowered."),
                    "by": "root", "at": at}

# assertions: everything else equals v3
SAME_EXCEPT = {'version', 'production_prompt', 'supersedes', 'notes', 'frozen', 'requirements', 'scenes'}
for key in set(v3) | set(v4):
    if key not in SAME_EXCEPT:
        assert key in v3 and key in v4 and v3[key] == v4[key], 'unexpected change in ' + key
assert v4['notes'][:len(v3['notes'])] == v3['notes'] and len(v4['notes']) == len(v3['notes']) + 1
old_r = {r['id']: r for r in v3['requirements']}
new_r = {r['id']: r for r in v4['requirements']}
assert set(new_r) - set(old_r) == {'R-E8'} and not set(old_r) - set(new_r)
assert [r['id'] for r in v4['requirements'] if r['id'] != 'R-E8'] == [r['id'] for r in v3['requirements']]
CHANGED_REQ = {'R-ref-R04', 'R-E5'}
for rid in old_r:
    assert (old_r[rid] == new_r[rid]) == (rid not in CHANGED_REQ), rid
assert new_r['R-ref-R04']['text'] == old_r['R-ref-R04']['text'] and new_r['R-ref-R04']['threshold'] == old_r['R-ref-R04']['threshold']
old_s = {s['scene']: s for s in v3['scenes']}
new_s = {s['scene']: s for s in v4['scenes']}
assert list(old_s) == list(new_s)
for sid in old_s:
    assert (old_s[sid] == new_s[sid]) == (sid != 'es08'), sid
assert [x for x in old_s['es08']['must_show'] if x not in new_s['es08']['must_show']] == [old_item]
assert old_s['es08']['must_not_show'] == new_s['es08']['must_not_show']

def diff(a, b, path=''):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: out.append(path + '/' + k + ' (added)')
            elif k not in b: out.append(path + '/' + k + ' (removed)')
            else: out += diff(a[k], b[k], path + '/' + k)
    elif isinstance(a, list) and isinstance(b, list) and path.startswith('/requirements'):
        pass
    elif a != b:
        out.append(path)
    return out
changed = ['/version (3 -> 4)', '/frozen (removed: draft)', '/production_prompt (clause for shot 34)', '/supersedes (version 3, reason, at)',
           '/notes/%d (added)' % (len(v4['notes']) - 1)]
for rid in new_r:
    if rid not in old_r:
        changed.append('/requirements/' + rid + ' (added)')
    elif old_r[rid] != new_r[rid]:
        changed += ['/requirements/' + rid + p for p in diff(old_r[rid], new_r[rid])]
for sid in new_s:
    if old_s[sid] != new_s[sid]:
        changed.append('/scenes/%s/must_show/%d' % (sid, k))
out = json.dumps(v4, ensure_ascii=False, indent=1) + '\n'
assert raw.decode('utf-8').startswith('{\n "'), 'v3 formatting is not indent 1'
print('changed paths:'); [print(' ', p) for p in changed]
print('v3 file sha256 (bytes):', hashlib.sha256(raw).hexdigest(), '| frozen content hash named in supersedes:', v3['frozen']['sha256'])
if '--write' in sys.argv:
    target = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else dst
    open(target, 'w', encoding='utf-8').write(out); print('written', target)
