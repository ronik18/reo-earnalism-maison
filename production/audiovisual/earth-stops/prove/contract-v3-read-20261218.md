# Independent read of acceptance contract v3 (Earth flagship), before freeze

Reader: an independent reader (did not write the contract). Read on 18 December 2026, 04:23 to 04:40 UTC (`date -u`).
Read only. No repository edit, no network. Working files: this folder (`diff.py`, `diff.txt`).

Files read (sha256):
- `production/audiovisual/earth-stops/prove/contract-v2.json` 5067e327f8ec... (frozen; equals v3's `supersedes.sha256`)
- `production/audiovisual/earth-stops/prove/contract-v3.json` 8c34a6c1c33b... (draft; prove-check reports cfe2fd43b12c for its own canonical form)
- `docs/media-studio/flagship/earth-stops/script-v7.3.md` a8f3bfd6e662..., `script-v7.5.md` 838090f17562...

## Verdict: READY AFTER CHANGES

No threshold is lowered and no owner wording is misquoted. Two framing/method points must be fixed before the freeze
(C1, C2); C3 to C5 are small corrections that should go in the same edit. C6 and C7 are optional.

## 1. Field-by-field diff (script: `diff.py`, output `diff.txt`)

Every path that differs between v2 and v3:

| path | change |
|---|---|
| `/version` | 2 -> 3 |
| `/audience/source` | script-v7.3.md -> script-v7.5.md |
| `R-ref-R02` text, procedure | changed; `comparison`, `attributes`, `framing`, `authority` added |
| `R-ref-R03` text, procedure | changed; `comparison`, `attributes`, `framing`, `authority` added |
| `R-CLASSES` threshold, procedure | v7.3 -> v7.5, count 1,362 -> 1,359 words, class counts unchanged; checker v7.3 -> v7.5 |
| `R-A1` procedure | checker v7.3 -> v7.5 |
| `R-A2` procedure | checker v7.3 -> v7.5 |
| `R-A5` threshold | "script v7.3" -> "script v7.5" (nothing else) |
| `R-C4` text | pronunciation list limited to what is spoken; surnames moved to R-E6 |
| `R-E6` | added (mandatory, area rights, objective) |
| `/notes` | one note appended (the v3 change list); the ten v2 notes unchanged |
| `/supersedes` | version 1 -> 2, sha256, reason, at |
| `/frozen` | removed (draft) |

Nothing else differs: journey, scenes, rejection criteria, scorecard, gates, budget, section profiles, and R-ref-R01,
R04, R05, R06 are byte-identical. The appended note names every substantive change (1 script rows, 2 R-C4, 3 R-E6,
4 R02/R03) and everything it names is present. It does not name `version`, `supersedes` and the removed `frozen`
block; these are housekeeping and need no mention. Each claim in the note is true (checked below).

## 2. Requirement by requirement

### Script rows (audience.source, R-CLASSES, R-A1, R-A2, R-A5): SAME STANDARD

Spoken-text diff of script-v7.3.md against script-v7.5.md: exactly two spoken sentences differ.

1. S48 (passage 8, change C36). v7.3: "One calculation, in lecture notes by Deguen and Lasbleis, says that with no
   motion in the core at all, the field would fade away by diffusion over about 30,000 years." v7.5: "A calculation in
   scientific lecture notes suggests that, if all motion in Earth's core ceased, its magnetic field would fade through
   diffusion over about 30,000 years." This is the owner's section D wording word for word, with "thirty thousand"
   written as digits (spoken as the owner wrote it; audition-plan section 4 lists "30,000 years" as "thirty thousand
   years"). The limiting-case sentence after it is unchanged, as section D asks.
2. S43 (change C37). "get their shape from" -> "get their shape partly from". Equals section G item 1 word for word.

All other differences are header, status table, change-list and count-block text, not spoken words.
Counts: both checkers exit 0 with "problems: none". v7.3: 1,362 words; v7.5: 1,359 words (30 -> 26 words in S48,
+1 in S43: 1,362 - 4 + 1 = 1,359). Both: 77 tagged, 53 factual (S 17, D 22, P 12, M 2), 21 meta, 3 unknown. The
recorded figures in R-CLASSES are true. Tags and classes of both sentences are unchanged ([F-19.2, F-19.3, M];
[F-17.4, F-17.5, F-17.6, P-04, P]). The independent reads R-A5 needs exist: S48 SUPPORTED
(`production/audiovisual/earth-stops/rights/script-clearance-v2.md`, section 4), S43 SUPPORTED
(`docs/media-studio/flagship/earth-stops/review-s43-20261218.md`). Judgement: same standard applied to the newly
approved text; the change of claim strength in S48 ("says" -> "suggests") is the owner's own wording.

### R-C4: SAME STANDARD (one wording slip, C4)

v2 required correct pronunciation of Deguen and Lasbleis; they are no longer spoken, so nothing that is spoken has
left the check. Every other item of audition-plan section 4 is still covered, including "30,000 years". The new words
in S48 ("diffusion", "ceased") are ordinary words, as before. Slip: the parenthetical "(among them WGS 84 ...)" now
sits under "that is spoken", but audition-plan section 4 says WGS 84 is shown on screen only and never spoken (the
same slip was in v2, harmless there; it now contradicts its own sentence).

### R-E6 (new): STRICTER (adds a mandatory requirement); threshold measurable except one term (C3)

It keeps the owner's credit: shot 39 source line naming both authors ("tasteful, legible on-screen citation") and the
full reference in the description and in sources.md ("complete source reference in the video description and
scientific evidence ledger"); sources.md rows F-19.2, F-19.3, F-34 do carry authors, title, year and arXiv 1905.10416.
It quotes section D correctly. Measurable: 5.0 s minimum and to the last frame, not covered, no logo/portrait/
affiliation, the description content list, a diff of three ledger rows. Not measurable as written: "the smallest
caption size of look-spec-v1.md". look-spec-v1.md section 4 defines no caption role; its smallest size is "Source
and credit, Inter Regular, at least 2.4 per cent [cap height of frame height], readable at 480 x 270" (Eyebrow is also
2.4). "Tasteful" is carried only by proxies (no logo, portrait, affiliation, endorsement); that is acceptable.

### R-ref-R02 and R-ref-R03: DIFFERENT METHOD, same threshold (C1, C2 needed)

- Threshold: identical to v2 and to `sections.REFERENCE_THRESHOLD`, word for word (checked in Python).
- Procedure: identical to `sections.REFERENCE_PROCEDURE_ATTRIBUTES`. Per-attribute verdicts; BELOW dominates;
  a mandatory attribute that cannot be assessed holds the row at INSUFFICIENT EVIDENCE (section F's last condition).
  "independent reviewer" is in the procedure; reference-comparison.md line 45 adds "is not the maker", which the
  contract does not say (C6).
- Attribute names equal section F: R02 "realistic sunrise", "atmospheric layering", "physically accurate light
  scattering", "limb thickness"; R03 "sophisticated twilight gradients", "natural atmospheric glow", "restrained,
  realistic limb without artificial outlines" (the article "a" dropped). All mandatory, all still-capable.
- Every v2 quality is still named, but not every one is judged. v2 R02 named edge-on sunrise, atmospheric layering,
  limb scale, light direction, scattering, limb thickness; v3 judges four attributes and carries "edge-on", "light
  direction" and "limb scale" only in a sentence of the text ("As in version 2 ..."). v2 R03 named twilight gradient,
  restrained, thin, no neon halo, no hard outline; v3 carries "thin" and "no neon halo" only in the text. The procedure
  says "each named attribute judged separately" and the overall verdict is derived from attributes only, so the
  text-only conditions have no verdict path: a reviewer could pass the row without judging them. That is a silent
  loosening against v2 (C2).
- Authority: the three quoted passages are section F word for word, correctly dated 18 December 2026. It omits the
  owner's two attribute lines and "Obtain independent verification and record the decision in contract v3." (C7).
- R01, R04, R05, R06: untouched, matched-view threshold and procedure, as the note says.
- prove.py note: `_comparison_problems` checks threshold and attribute names in text but not that the procedure equals
  `REFERENCE_PROCEDURE_ATTRIBUTES`, and nothing checks text-only conditions. Not a contract defect; for the skill owner.

### Framing sentences (C1)

R02: "Shots 23 and 56 as the plan frames them: plate PL-7 full frame, the view from a point 400 km above 5 N held still,
with the plan's slow 2D move; judged on the plate and again on the finished shots." True to plan v4 rows 23, 56 and
PL-7 and to draft amendment 7. Fixes no lens: good.
R03: "Shot 24 as the plan frames it: plate PL-8 full frame, the same view in twilight, ...". Under the adopted plan this
is false: plan v4's PL-8 row is 600 km above 10 N 60 E, rolled 25 degrees, a different view (amendment 7, H1, found
this). Only `direction-manifest-v4-amendment-7.md` (DRAFT, not adopted) moves PL-8 to the same point (400 km above
5 N 40 E, looking east). "As the plan frames it" therefore points at a plan that contradicts the sentence. Amendment 7
also fixes the look directions (PL-7 west at sunrise, PL-8 east after sunset), which the framing sentences omit.
Lens change: the framing sentences still hold if the lens lengthens (they name viewpoint, plate and shots, not a field
of view). But amendment 7 item 1 says "pitch, field of view and limb height as the row gives them" (row: 20 degrees
vertical), so the longer-lens remake needs amendment 7 updated, or the contract's "as the plan frames them" binds the
old lens. And "the limb is thin" (R03, carried from v2) and "limb scale / limb thickness agree with the view" (R02):
with a longer lens the limb's apparent pixel thickness grows in proportion; "thin" must be read as physically thin
for that viewpoint and lens, not as a pixel width, or a correct longer-lens plate could be failed (or a wrong
wide-lens plate passed) on the word.

## 3. prove-check

`python3 -m eav.cli prove-check --root ../../../production/audiovisual/earth-stops --contract 3` (from
`skills/earnalism-audiovisual/software`): "contract v3 (draft, sha256 cfe2fd43b12c): 7 problem(s)", exit 1. The seven
are exactly the expected "changed ... (a relaxation: prove-freeze needs --owner-quote ...)" lines: R-ref-R02, R-ref-R03,
R-CLASSES, R-A1, R-A2, R-A5, R-C4. No other problem (no method_problems, no validate_contract problem). Not a finding.

## 4. Changes required (exact wording)

C1 (R-ref-R02 and R-ref-R03 `framing`; freeze only after amendment 7 is adopted, with its field-of-view line updated
for the longer lens). Replace the two framing values with:
- R02: "Shots 23 and 56 as direction-manifest-v4.md with amendment 7 frames them: plate PL-7 full frame, the view from a
  point 400 km above 5 N 40 E looking west along the horizon at the just-risen Sun, held still, with the plan's slow 2D
  move; the lens is the plan's; judged on the plate and again on the finished shots."
- R03: "Shot 24 as direction-manifest-v4.md with amendment 7 frames it: plate PL-8 full frame, the view from the same
  point (400 km above 5 N 40 E) looking east just after sunset, with the plan's slow 2D drift; the lens is the plan's;
  judged on the plate and again on the finished shot."

C2 (both rows, `procedure`): append to the attribute procedure: "; the reviewer also records PASS or FAIL for each
condition the text carries from version 2, and a FAIL makes the row BELOW". And make the text sentences conditions:
- R02 text, last sentence: "As in version 2, these conditions must also hold: the sunrise is edge-on at the limb, and
  the light direction, the scattering, the limb scale and the limb thickness agree with the view."
- R03 text, last sentence: "As in version 2, these conditions must also hold: the limb is thin, with no neon halo and
  no hard outline."
(Stricter than the bare attribute procedure, equal to v2's coverage; consistent with section F, "not a relaxation".)
If the tool requires the procedure to equal `REFERENCE_PROCEDURE_ATTRIBUTES` exactly, put the PASS/FAIL sentence in the
text instead; it must be somewhere with a verdict path.

C3 (R-E6 threshold): replace "at no less than the smallest caption size of look-spec-v1.md" with "at no less than the
'Source and credit' size of look-spec-v1.md section 4 (cap height at least 2.4 per cent of the frame height, Inter
Regular), readable at 480 x 270".

C4 (R-C4 text): replace "(among them WGS 84 and the units of speed, length and time)" with "(among them '30,000 years'
and the units of speed, length and time; WGS 84 is shown on screen only)".

C5 (R03 text, with C2): "the limb is thin" -> "the limb is as thin as the real atmosphere is from this viewpoint
through the plan's lens (judged physically, not as a pixel width)". Same reading note may be added to R02's "limb scale
and limb thickness agree with the view".

Optional: C6, add "who is not the maker" after "independent reviewer" in both procedures (reference-comparison.md line
45 already requires it). C7, add to both `authority` values the owner's attribute line for that row and "Obtain
independent verification and record the decision in contract v3."

Outside the contract (script housekeeping, not freeze blockers): script-v7.5.md status table says C36 "has not yet had
its independent read" (it has: script-clearance-v2.md section 4, SUPPORTED); line 47 names `check-script-v7.4.py` as
the checker; the editorial cell lacks a full stop before "The one changed sentence of v7.4"; line 3's "character for
character" claim refers to the v7.2 proposal and does not cover C36/C37.

## 5. Owner quotes the freeze must carry (word for word)

- R-CLASSES, R-A1, R-A2, R-A5 (script v7.5):
  - OWNER_AMENDMENTS_20261217.md section D: "Approved. Remove the surnames Deguen and Lasbleis from the spoken
    narration in passage 8." and "Use this smoother wording: "A calculation in scientific lecture notes suggests that,
    if all motion in Earth's core ceased, its magnetic field would fade through diffusion over about thirty thousand
    years.""
  - OWNER_AMENDMENTS_20261218.md section G item 1: "I approve adding the scientifically appropriate qualifier “partly”
    to the S43 narration:" and "“Today's broad wind belts get their shape partly from the planet's turning, so change
    the rotation and the pattern changes.”"
- R-C4 (and as the basis of R-E6): section D: "Approved. Remove the surnames Deguen and Lasbleis from the spoken
  narration in passage 8." and "Preserve both researchers' names in a tasteful, legible on-screen citation and retain
  the complete source reference in the video description and scientific evidence ledger."
- R-ref-R02 and R-ref-R03: section F: "Approved. Evaluate R02 and R03 against their named visual attributes at the
  film's own scientifically appropriate cinematic framing."; for R02 "R02: Realistic sunrise, atmospheric layering,
  physically accurate light scattering and limb thickness."; for R03 "R03: Sophisticated twilight gradients, natural
  atmospheric glow and a restrained, realistic limb without artificial outlines."; "The resulting visual experience
  must meet or exceed the respective reference standards. This is a refinement of the comparison methodology, not a
  relaxation of the quality requirements."; "Obtain independent verification and record the decision in contract v3.
  Where mandatory attributes cannot be assessed, retain the insufficient-evidence verdict."

## 6. Dispositions by root (2026-12-18T04:31:29Z)

Filed as the reader wrote it (sections 1 to 5 above). The draft it read had file sha256 8c34a6c1c33b...; the draft
regenerated after these changes has file sha256 435acc66367b3476... (prove-check canonical form f8ac6dd10b4e), still a
draft, untracked and not frozen. Its generator is `production/audiovisual/earth-stops/prove/make_contract_v3.py`
(sha256 9fa2324709f66c64...; run from the repository root with `--at <UTC> --write`).

| item | disposition |
|---|---|
| C1 framing names amendment 7 and the look directions | ACCEPTED, both framing values replaced with the reader's wording. The freeze waits until amendment 7 is adopted with its lens line updated for the plates actually used. |
| C2 version 2 conditions with no verdict path | ACCEPTED, done more strictly than proposed: each carried condition is a mandatory attribute of its own (R02: sunrise edge-on at the limb; light direction agrees with the view; limb scale agrees with the view. R03: physically thin limb; no neon halo), so the tool's record check gives each a verdict and BELOW or cannot-assess on any of them holds the row. 'No hard outline' is judged under the owner's third R03 attribute, and the text says so. The procedure stays the skill's constant. |
| C3 R-E6 size | ACCEPTED, the 'Source and credit' size of look-spec-v1.md section 4. |
| C4 R-C4 WGS 84 | ACCEPTED. |
| C5 'thin' read physically | ACCEPTED, in both rows' text. |
| C6 'not the maker' in the procedure | NOT CHANGED in the contract: the procedure is the skill's constant and the record check already refuses a reviewer who is the maker or not independent. |
| C7 authority carries the attribute line and 'Obtain independent verification...' | ACCEPTED, per row. |
| prove.py does not check the procedure equals the skill's constant | NOTED for the skill backlog. |
| script-v7.5.md housekeeping (four small errors) | NOT CHANGED: the script file is bound by hash to the take, the timing and the clearance. Recorded here; corrected in the next script version if one is made. |

prove-check on the regenerated draft: the same seven expected "changed" lines, each needing the owner's quote at the
freeze (section 5), and no other problem. The carried-attribute form was not read by this reader: a short re-read of
the two rows is owed before the freeze.
