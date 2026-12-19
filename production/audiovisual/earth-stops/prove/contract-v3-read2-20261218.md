# Second independent read of acceptance contract v3 (Earth flagship), before freeze

Reader: an independent reader who did not write the contract or the first read. Read on 18 December 2026, from
07:33 to 07:36 UTC (`date -u`). Read only: no repository file edited, no network, no paid call, one CPU core.

Files read (sha256 of the file):
- `production/audiovisual/earth-stops/prove/contract-v2.json` 5067e327f8ec... (frozen; equals v3 `supersedes.sha256`)
- `production/audiovisual/earth-stops/prove/contract-v3.json` 872ec17a8a1c... (draft, untracked; prove-check canonical
  form bbeb5e2099cf)
- `docs/media-studio/flagship/earth-stops/direction-manifest-v4-amendment-7.md` 8058d3e5505b... (DRAFT, revision 3,
  07:33 UTC, not adopted)
- the owner's sections D, F (`OWNER_AMENDMENTS_20261217.md`), G (`OWNER_AMENDMENTS_20261218.md`), I and J
  (`OWNER_AMENDMENTS_20261218B.md`); the first read `prove/contract-v3-read-20261218.md`; `rights/assets.json` row
  `nasa-iss071e067117`; `rights/nasa-iss071e067117-evidence.md`; script v7.5 S29; plan v4 rows 23, 24, 56 and the
  R-D4 table; `eav/refcompare.py`.

## Verdict: FREEZE AFTER CHANGES

No threshold of a reference row is lowered, the scorecard, gates, rejection criteria and budget are byte for byte
version 2, and the owner's caption is quoted exactly. But R-E7 does not yet carry all six of the owner's section I
conditions as testable clauses, one of its clauses cannot be met honestly on an encoded file, and the reference rows can
still pass on a still alone. Changes H1 to H3 are required before the freeze; M1 to M7 should go in the same edit.

## 1. The checker, exactly as printed

Run from `skills/earnalism-audiovisual/software`: `python3 -B -m eav.cli prove-check --root .../earth-stops --contract 3`

```
prove-check: contract v3 (draft, sha256 bbeb5e2099cf): 8 problem(s)
  - mandatory requirement R-ref-R02 changed: text ... procedure ... comparison null -> "attributes", attributes null -> [...], framing null -> "Shots 23 and 56 as direction-manifest-v4.md with amendment 7 frames them: plat... (a relaxation: prove-freeze needs --owner-quote with the owner's own words)
  - mandatory requirement R-ref-R03 changed: text ... procedure ... comparison ... attributes ... framing null -> "Shot 24 as direction-manifest-v4.md with amendment 7 (revision 2) frames it: N... (a relaxation: ...)
  - mandatory requirement R-CLASSES changed: threshold "...script v7.3..." -> "...script v7.5...", procedure "Run check-script-v7.3.py..." -> "Run check-script-v7.5.py..." (a relaxation: ...)
  - mandatory requirement R-A1 changed: procedure (check-script-v7.3.py -> v7.5) (a relaxation: ...)
  - mandatory requirement R-A2 changed: procedure (check-script-v7.3.py -> v7.5) (a relaxation: ...)
  - mandatory requirement R-A5 changed: threshold ("script v7.3" -> "script v7.5") (a relaxation: ...)
  - mandatory requirement R-C4 changed: text "Pronunciation of every unit, number and proper name in the pronunciation list ..." -> "... that is spoken, from the p..." (a relaxation: ...)
  - scene es06 changed: must_show [...] -> [...], must_not_show [...] -> [...] (a relaxation: ...)
EXIT 1
```

(Long values are shortened above with "..."; the tool itself shortens them with an ellipsis.) Eight "changed" lines,
exactly the expected eight, and no other problem or warning. prove-freeze was not run.

## 2. Question 1: every difference between v2 and v3 (own JSON diff, matched by id)

| path | change | class |
|---|---|---|
| `/version`, `/supersedes/*`, `/frozen` removed | housekeeping | (a) |
| `/audience/source`, R-CLASSES threshold and procedure, R-A1, R-A2 procedure, R-A5 threshold | v7.3 -> v7.5; count 1,362 -> 1,359; class counts unchanged | (b) covered by section D and section G item 1 word for word (first read checked the two spoken sentences) |
| R-C4 text | surnames out of the spoken list; WGS 84 marked on screen only | (b) covered by section D |
| R-E6 added | credit of the two authors | (a) stricter |
| R-ref-R02, R-ref-R03 text, procedure; `comparison`, `attributes`, `framing`, `authority` added | attribute method | (b) section F (and section I for R03's subject) |
| R-E7 added | the photograph's conditions | (a) stricter |
| `/production_prompt` | "every globe shot rendered from data" gains "except shot 24, which shows a captioned NASA photograph ..." | (b) covered by section I, but **NOT DECLARED** in notes[10] or notes[11] (only in `supersedes.reason`), and **prove-check does not flag it** (no "changed" line), so the freeze would not ask for its owner quote. Finding M1. |
| es06 must_show[2] | 'east' label leaves shot 23 | (b): it moves into shot 24's inset ('sets in the east'), so the scene still shows it; the reason is physical (a view looking west cannot show the eastern horizon; keeping it would be a wrong annotation under X-EF-H2). No owner sentence names it; section F's "scientifically appropriate cinematic framing" is the nearest owner words. Acceptable with that quote. |
| es06 must_show[4] | rendered twilight limb with 'stars invented' -> the photograph, caption and schematic inset | (b) section I word for word |
| es06 must_show[10] | shot 24 corner tag 'Case 3' -> 'Today' | (b) section I ("neither the narration nor the accompanying labels misrepresent ...") with the plan's rule "The tag names the subject of the picture" |
| es06 must_not_show[8] added | | (a) stricter |
| `/notes[10]`, `/notes[11]` added | | (a) |

Nothing else differs: journey, rejection criteria, scorecard (threshold 90, dimension floor 80 per cent), gates,
budget, section profiles, R-ref-R01, R04, R05, R06 and every other requirement are byte-identical (checked in Python).

## 3. Question 2: R-ref-R02 and R-ref-R03 in carried-attribute form

- Threshold: byte for byte v2 for both rows ("verdict COMPARABLE or EXCEEDS; BELOW and INSUFFICIENT EVIDENCE do not
  pass").
- Verdict path for every v2 quality: yes. R02 v2 named edge-on sunrise, atmospheric layering, limb scale, light
  direction, scattering, limb thickness: all seven attributes are mandatory (`/requirements[R-ref-R02]/attributes`).
  R03 v2 named twilight gradient, restrained, thin limb, no neon halo, no hard outline: covered by five mandatory
  attributes, but "no hard outline" is judged under the owner's "restrained, realistic limb without artificial
  outlines". A hard edge that a reviewer calls natural would pass that name; v2 failed any hard outline. Finding L1.
- Framing: R02 is honest and specific. R03 says "amendment 7 (revision 2)", but amendment 7 is now revision 3 (the
  'Today' tag that R-E7 and es06 require is only in revision 3), and R02's framing names no revision. Because
  ref-compare compares framing as a string, the string that is frozen is what every record must copy. A draft file
  that can still change is pinned only by a revision label. Finding M2. Minor: "about 415 km" is the www.nasa.gov
  page's 258 miles; the archive record says 411 km (L2).

## 4. Question 3: R-ref-R03 with a photograph as subject

The owner approved the photograph and the attributes, so the change of subject is not a hidden lowering in itself. But
on an unaltered photograph, "physically thin limb", "no neon halo" and "without artificial outlines" are true by
construction. They become real tests only on the finished shot, where resampling ringing at the bright limb, the
caption plate, the inset and the encode (banding in the twilight gradient, the block churn the photo reviewer already
saw in a low-rate proxy) can add exactly a halo, an outline or broken gradients. "Judged on the still and again on the
finished shot" is only words in the framing string. All five attributes have `needs_motion: false`, and refcompare.py
refuses a still-only record only for an attribute with `needs_motion: true` (line 153). So **one record on the still,
with the framing string copied, passes the row**. The same gap is in R02 (plate versus finished shots 23 and 56).
Finding H1.

## 5. Question 4: R-E7

Caption: character for character equal to section I, including the em dash (U+2014) and the right single quotation
mark (U+2019) in "today’s". It is the same in R-E7 text and in es06 must_show[4].

Corner tag 'Today': this agrees with plan v4 line 15 ("The tag names the subject of the picture"), with es06
must_show[10], must_not_show[7] and [8], and with amendment 7 revision 3.

The six conditions:

| condition (section I) | in R-E7? |
|---|---|
| 1 source, provenance, commercial-use permission, territorial eligibility; URL, hash, attribution in the ledger | Only the ledger part ("source URL, the sha256 and the attribution"; the row has all three). Commercial use and territorial eligibility are not in the threshold. The row lists `regions: ["US"]` only and the evidence note (section 8) leaves IN, GB, SG, PH, TH and the social platforms open. Gate `rights` and X-C1 cover this only generally. Finding M3. |
| 2 caption throughout | Yes, measurable. "Readable at 390 px wide" has no number. At 2.4 per cent cap height a 390 px wide frame gives about 5.3 px, under the 6 px amendment 6 used at that width (L3). |
| 3 narration and labels do not misrepresent; hypotheticals in the inset | Labels: yes, measurable (box mapping). Narration: **only in the procedure** ("read the narration of shot 24 against the caption"), with no pass condition in the threshold. Finding H2 (section 7 below). |
| 4 integrity, no endorsement | No-endorsement: yes. Integrity: "the photograph's pixels equal the declared crop and resampling" is required "on the finished shot 24 and on the master". Both are lossy encodes, so exact equality cannot hold. This contradicts X-EF-H4 ("a re-encoded video gets its own temporal check and no pixel-identity claim"). As written, the clause either always fails or invites a false pass. Finding H3. NASA's terms ask that NASA be acknowledged as source and give a courtesy line. R-E7 requires it only in the ledger, and es15's end-card credit list does not include it. Finding M4. |
| 5 independent review of the completed shot vs all R03 attributes, scientific accuracy, cinematic threshold | Quoted in R-ref-R03's authority, but not enforced (H1). |
| 6 compression, visual continuity, licensing defects resolved | Only through general rows (X-EF-H3, X-EF-H2, the motion_continuity dimension, gate rights). Two risks are specific to this shot and not named: the known block churn in the photograph, and the cut from the rendered west-looking sunrise limb (shot 23) to a real sunset photograph and on to shot 25. Finding M5. |

## 6. Question 5: es06 and other wording that still describes shot 24 as rendered

The es06 changes agree with amendment 7 items 2 to 4 and with section I. Elsewhere:
- **R-B1**: text "Globe shots", threshold "render parameters recorded for every globe shot". notes[11] says R-B1 "speaks
  of rendered globe shots". That is not what the row says. A note does not amend a mandatory threshold, so a reviewer
  applying R-B1 literally must fail shot 24 (no render parameters). Alternatively the reviewer skips it on the note's
  word, which is an unrecorded waiver. Finding M6; wording below.
- **R-E5**: an on-screen string naming NASA is exempt only as an "imagery credit on the end card and in a plate credit".
  Shot 24 is no longer a plate, so the caption is not literally exempt (L4).
- **Plan line 15** puts the credit 'rendered from satellite data, not a live view or a photograph' on every plate shot.
  On shot 24 that credit would be false. es06 must_not_show[8] does not forbid it (M7).
- **R-D4**: shot 24's 4.8 s leave the counted rendered seconds. 242.5 s remain against 201.7 s needed, so the row still
  passes, but the plan's table (rows 231 and 254) is stale (L5).
- 'stars invented' remains only in es08 (shots 33 to 35), which is correct. No other scene, rejection criterion or
  prompt names shot 24 as rendered.

## 7. Question 6: narration over the photograph

S29 is "So almost everywhere it would rise in the west, | set in the east, and come back round only once a year."
The second half is spoken over the photograph of a real sunset, and "set in the east" is heard over a picture of the
Sun setting. The conditional mood comes from "would" in shot 23. The caption and the 'schematic: a stopped Earth' inset
work against the reading, but R-E7's threshold has no clause a reviewer can fail on the narration side. It tests label
placement, not what a viewer hears while looking at the photograph. The owner's condition names the narration
explicitly. The contract needs a testable clause (H2). This review does not propose changing the narration.

## 8. Question 7: scorecard, gates, rejection criteria, budget

Unchanged from v2, byte for byte: threshold 90, dimension floor 80 per cent, the 14 gates, the X- rows, and the budget
(iterations 3, Colab 60 CU, Modal 0, hosted credits 11,700, 96 wall hours). This satisfies section J's list.

## 9. Changes required (exact wording)

**H1 (High; R-ref-R02 and R-ref-R03 `attributes`)**: add one mandatory attribute to each row with `needs_motion: true`.
This is stricter, and it makes a still-only record fail by the tool's own rule:
- R02: `{"name": "finished shots 23 and 56 as cut and encoded keep the sunrise, layering, scattering and limb of the plate, with no banding, ringing or block artefact at the limb", "mandatory": true, "needs_motion": true}`
- R03: `{"name": "finished shot 24 as cut and encoded keeps the photograph's gradients, glow and limb, with no banding, ringing, halo or block artefact added by resampling, overlays or encoding", "mandatory": true, "needs_motion": true}`

Add the attribute to each row's text sentence of carried attributes ("and one condition of the owner's 'judged again on
the finished shot', judged on the finished shot only").

**H2 (High; R-E7 threshold)**: append: "; while the photograph is on screen, the narration contains no word that points
at the picture (this, here, look, you can see, in this photograph) and stays in the conditional mood. The inset holds
the label 'sets in the east' from the cue [set] at 0.0 s, so the words 'set in the east' are heard while that label is
visible inside the marked inset. An independent reviewer watches the finished shot with its sound and records whether a
first-time viewer could take the photograph for a view of a stopped Earth; a 'yes' fails the row". Change the procedure
to: "... watch the finished shot with sound against this clause and record the answer with timestamps".

**H3 (High; R-E7 threshold, integrity clause)**: replace "the photograph's pixels equal the declared crop and
resampling of the source file (sha256 cd0151a9...a9dd) with no retouching ..." with: "on the lossless composite frames
of shot 24 (before encoding), the photograph region outside the overlay boxes equals, pixel for pixel, the rebuild from
the source file (sha256 cd0151a9...a9dd) by the recorded per-frame crop window and resampling filter, with no
retouching, sharpening, denoising, regrading, generated pixels or enlargement; on the encoded shot and the master, no
pixel-identity claim is made (X-EF-H4) and the region is checked for encode defects under X-EF-H3".

**M1 (Medium)**: add `production_prompt` to notes[11] as a declared change, and carry the section I quote for it at the
freeze. For the skill owner: prove-check does not diff `production_prompt`.

**M2 (Medium; R-ref-R03 framing, and R02 for symmetry)**: replace "amendment 7 (revision 2)" with "amendment 7
(revision 3, sha256 8058d3e5505b...)", or the hash of the adopted text. Name the same file and hash in R02's framing.
Freeze only once amendment 7 is adopted at that hash.

**M3 (Medium; R-E7 threshold)**: append "; the ledger row's commercial_use and regions are supported by recorded
evidence for every active region (IN, US, GB, SG, PH, TH) and for each platform the film is published on, or the release
gate holds the film (gate c7)".

**M4 (Medium; R-E7 threshold)**: append "; the end card and the description carry the ledger row's attribution ('Image
courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. Photograph ISS071-E-67117, 8 May 2024
(eol.jsc.nasa.gov).') and acknowledge NASA as the source".

**M5 (Medium; R-E7 threshold)**: append "; the full-rate encode of shot 24 shows no block churn, banding or ringing
(X-EF-H3), and the independent reviewer judges the cuts 23 to 24 and 24 to 25 for continuity of light, colour and
motion, with timestamps".

**M6 (Medium; R-B1)**: set the threshold to "render parameters recorded for every rendered globe shot; measured
equatorial to polar ratio matches F-09 or the labelled factor; shot 24 is a NASA photograph of today's Earth (owner,
18 December 2026, section I) and is tested by R-E7 and R-ref-R03 instead". Carry the section I quote for it. This
adds a ninth "changed" line.

**M7 (Medium; es06 must_not_show[8])**: after "a NASA insignia or logotype" add "; the plate credit 'rendered from
satellite data, not a live view or a photograph' on the photograph".

**L1**: add an R03 attribute "no hard outline" (carried from v2). **L2**: "about 411 km (archive record)". **L3**: in
R-E7, "readable at 390 px wide (cap height at least 6 px at that width)". **L4**: in R-E5, add "or the caption of shot
24 that R-E7 requires". **L5**: update the plan's R-D4 table in amendment 7.

## 10. Owner quotes the freeze must carry (word for word), by "changed" line

- **R-CLASSES, R-A1, R-A2, R-A5**: section D: "Approved. Remove the surnames Deguen and Lasbleis from the spoken
  narration in passage 8." and "Use this smoother wording:" "A calculation in scientific lecture notes suggests that,
  if all motion in Earth's core ceased, its magnetic field would fade through diffusion over about thirty thousand
  years." Section G item 1: "I approve adding the scientifically appropriate qualifier “partly” to the S43 narration:"
  and "“Today's broad wind belts get their shape partly from the planet's turning, so change the rotation and the
  pattern changes.”"
- **R-C4**: section D: "Approved. Remove the surnames Deguen and Lasbleis from the spoken narration in passage 8." and
  "Preserve both researchers' names in a tasteful, legible on-screen citation and retain the complete source reference
  in the video description and scientific evidence ledger."
- **R-ref-R02**: section F: "Approved. Evaluate R02 and R03 against their named visual attributes at the film's own
  scientifically appropriate cinematic framing."; "R02: Realistic sunrise, atmospheric layering, physically accurate
  light scattering and limb thickness."; "The resulting visual experience must meet or exceed the respective reference
  standards. This is a refinement of the comparison methodology, not a relaxation of the quality requirements.";
  "Obtain independent verification and record the decision in contract v3. Where mandatory attributes cannot be
  assessed, retain the insufficient-evidence verdict."
- **R-ref-R03**: the section F quotes above, with "R03: Sophisticated twilight gradients, natural atmospheric glow and a
  restrained, realistic limb without artificial outlines." in place of the R02 line. Add from section I: "Approved. Use
  NASA photograph ISS071-E-067117, dated 8 May 2024, for shot 24, subject to the following mandatory conditions:" and
  "Independently review the completed shot against all R03 attributes, scientific accuracy and the unchanged cinematic
  acceptance threshold."
- **es06**, from section I: "Approved. Use NASA photograph ISS071-E-067117, dated 8 May 2024, for shot 24, subject to
  the following mandatory conditions:"; "Display the following legible caption throughout the shot: “NASA photograph
  from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth.”"; "Ensure neither the narration nor the
  accompanying labels misrepresent the photograph as an observation of Earth after it stops rotating. Move hypothetical
  explanations into the separate schematic inset."; "I authorize this creative substitution without further routine
  approval. Update the production contract, provenance records and compliance ledger, and continue all unblocked
  production activities immediately." For the 'east' label leaving shot 23, from section F: "Approved. Evaluate R02 and
  R03 against their named visual attributes at the film's own scientifically appropriate cinematic framing."
- **production_prompt** (not flagged by the checker, M1) and **R-B1** (if M6 is made): the section I "Approved. Use
  NASA photograph ..." and "Update the production contract ..." sentences above.

The freeze also stands under section J: "Resolve all legitimate outstanding contract amendments and complete the
contract v3 independent review and freeze under recorded owner authority." and "Do not bypass freeze protections,
evidence requirements or budget controls."

## Confirmation read

Read on 18 December 2026, from 07:50 to 07:57 UTC (`date -u`), by the same reader. Read only: no repository edit, no
network, no paid call. The draft is the regenerated `prove/contract-v3.json` (prove-check canonical form 391b3097158a).
Amendment 7 is now DRAFT revision 4, 07:39 UTC.

**Checker** (`prove-check --contract 3`): "contract v3 (draft, sha256 391b3097158a): 10 problem(s)". The ten are
exactly the expected "changed ... (a relaxation: prove-freeze needs --owner-quote ...)" lines: R-ref-R02, R-ref-R03,
R-CLASSES, R-A1, R-A2, R-A5, R-B1, R-C4, R-E5 and scene es06. It printed no other problem or warning.

**Nothing else moved.** My JSON diff against v2 shows the same paths as in my first pass, plus R-B1 threshold and R-E5
text. Byte-identical to v2: scorecard (threshold 90, dimension floor 80 per cent), gates, budget, rejection criteria,
journey, section, section profiles, promise, title and schema. Every requirement outside the ten changed rows and the
two added rows (R-E6, R-E7) is also byte-identical. Both reference thresholds are word for word v2's. **No threshold is
lower than v2's anywhere.** R-B1 and R-E5 change only for shot 24, and R-E7 and R-ref-R03 test that shot instead.

| item | status |
|---|---|
| H1 | APPLIED AS WRITTEN. Each row has a mandatory `needs_motion: true` finished-shot attribute in my wording, named in the text. The R03 framing also says "it passes only with the finished shot judged". |
| H2 | APPLIED AS WRITTEN. "From the cue at 0.0 s" replaces "[set]"; same meaning. The procedure carries the watch with sound and the timestamps. |
| H3 | APPLIED AS WRITTEN. The full sha256 is given instead of the shortened one, which is better. |
| M1 | APPLIED AS WRITTEN. notes[11] declares the production_prompt change and says that the checker does not compare it. |
| M2 | APPLIED DIFFERENTLY; acceptable. See below. |
| M3 | APPLIED AS WRITTEN. |
| M4 | APPLIED AS WRITTEN. |
| M5 | APPLIED AS WRITTEN. |
| M6 | APPLIED AS WRITTEN. |
| M7 | APPLIED DIFFERENTLY; acceptable, with one wording note. The banned string is 'rendered from satellite data, not a photograph' (the es07 and es14 form). Plan v4 line 15's plate credit reads 'rendered from satellite data, not a live view or a photograph'. A literal string check could miss that longer form. Suggested, not blocking: "any credit saying the picture is rendered from satellite data or is not a photograph". Amendment 7 revision 4 already forbids the credit on shot 24, and the R-E7 threshold carries the same clause. |
| L1 | APPLIED. One slip in the R03 text: "for two conditions the version 2 row named ...: physically thin limb; no neon halo; no hard outline" lists three. The parenthesis "(version 2's 'no hard outline' is judged here)" remains under the owner's third attribute, and 'no hard outline' is now also an attribute of its own. This is harmless (stricter). Correct the count to "three" if the text is touched again; it does not block the freeze. |
| L2 | APPLIED AS WRITTEN ("411 km and 116 mm by NASA's archive record"). |
| L3 | APPLIED AS WRITTEN. |
| L4 | APPLIED AS WRITTEN. |
| L5 | APPLIED DIFFERENTLY; acceptable. See below. |

**M2 disposition: acceptable.** Each framing now names "amendment 7 (revision 4 of 18 December 2026; the words of this
framing bind, not a later edit of the amendment)". The framing is itself the frozen text, and refcompare compares a
record's framing to it as a string, so the binding content is inside the contract hash. This is not a relaxation.
Pinning a hash would have been stronger only for reading amendment 7's wider text. The reason given (the status line
changes at adoption) is sound.

**L5 disposition: acceptable.** R-D4 is measured on the master in any case. notes[11] records that 242.5 s are counted
against 201.7 s needed, and amendment 7 revision 4 records the count, the absent rendered-data credit and the courtesy
line. No contract row is weakened.

**Relaxations found: none** beyond those listed below, each covered by the owner's words.

**FREEZE.** Every High and Medium change is in place, as written or in an acceptable equivalent. The checker shows
exactly the ten expected lines and nothing else. No threshold, scorecard, gate, rejection criterion or budget is lower
than v2's. The freeze must carry the owner quotes below for each changed line and must not include the production
change. Amendment 7 stays DRAFT; the R02 and R03 framings bind its revision 4 wording.

**Owner quotes, update of section 10.** R-CLASSES, R-A1, R-A2, R-A5, R-C4, R-ref-R02, R-ref-R03 and es06 are unchanged
from section 10. Add:
- **R-B1**, from section I: "Approved. Use NASA photograph ISS071-E-067117, dated 8 May 2024, for shot 24, subject to
  the following mandatory conditions:" and "I authorize this creative substitution without further routine approval.
  Update the production contract, provenance records and compliance ledger, and continue all unblocked production
  activities immediately."
- **R-E5**, from section I: the same two sentences, and "Display the following legible caption throughout the shot:
  “NASA photograph from the ISS, 8 May 2024 — an orbital sunset on today’s rotating Earth.”" and "Preserve the original
  photographic integrity. Do not imply NASA's endorsement."
- **production_prompt** (not printed by the checker; declared in notes[11]): the two section I sentences given for
  R-B1, recorded with the freeze.
- Over the whole freeze, from section J: "complete the contract v3 independent review and freeze under recorded owner
  authority" and "Do not bypass freeze protections, evidence requirements or budget controls."
