# Independent read of draft contract v4, Earth flagship (earth-stops), before its freeze

Read 2026-12-18, 09:52 to 09:57 UTC, by a model reader who did not write v4, amendment 8 or the rights row. Read
only: no repository file edited, no network, no paid call, no commit. No file under a `refpack` folder and no
`private-notes.md` was opened. Not legal advice and not a clearance.

Files read (container snapshot of the repository, HEAD 4a10f5f6, working tree with the draft files untracked):
- `production/audiovisual/earth-stops/prove/contract-v3.json` (frozen; file sha256 00278967...a22cb, frozen content
  hash 34192c2d...b96c), `contract-v4.json` (draft, untracked), `make_contract_v4.py`, `test_contract_v4.py`,
  `contract-v2.json` (for the supersedes chain), the two v3 reads (form only).
- `docs/media-studio/render/evidence/earth-ref-r04-composite-review-20261218.md` (the composite review, "CR" below)
  and `earth-ref-r04-matched-review-20261218.md` (the stopped-render review, "MR").
- `docs/media-studio/flagship/earth-stops/direction-manifest-v4.md`, amendments 3, 6, 7 (parts) and 8; `script-v7.5.md`
  (the weather passage).
- `docs/media-studio/OWNER_AMENDMENTS_20261218B.md` sections I and J; the AGENTS.md summaries;
  `skills/earnalism-audiovisual/references/autonomy.md` (row on photographs) and `reference-comparison.md` ("When the
  subject is a photograph").
- `production/audiovisual/earth-stops/rights/assets.json` row `nasa-bm2012-west-8000`; `decisions.jsonl` rows 147 to 218
  touching R04; `skills/earnalism-audiovisual/software/eav/prove.py` (freeze, check_frozen, validate_supersession).

During the read another session committed the drafts (HEAD moved to dcac7472 then 49d83220, about 09:57Z). At 09:58Z
the committed contract-v4.json still has canonical hash 5209c8908eea (prove-check unchanged), and v3 is not in the diff
4a10f5f6..HEAD, so this read applies to the committed v4. A `__pycache__` under `docs/media-studio/render/vector/`
dated 09:48:22Z predates this read and is not this reader's.

Severity: P0 blocks the freeze; P1 must be fixed before the freeze; P2 fix soon; P3 note.

---

## 1. Byte level, supersedes, v3 unchanged

My own code (not the maker's assertion), loading both files with `json`:

- Top-level keys that differ: `frozen` (absent in v4), `notes`, `production_prompt`, `supersedes`, `version`. Every other
  key (`audience`, `budget`, `gates`, `journey`, `promise`, `rejection_criteria`, `requirements`, `scenes`, `schema`,
  `scorecard`, `section`, `section_profiles`, `title`) is deep-equal. Confirmed.
- `notes`: v4 has 13 entries; the first 12 equal v3's exactly; entry 12 is new.
- `production_prompt`: a single insertion (difflib), after "...in a schematic inset": ", and shot 34, which shows a
  captioned NASA composite of satellite data of today's Earth". Nothing else in the string changes.
- `version` 4. `supersedes` = {version 3, sha256 34192c2d2a5b0ec7fc6842b90f77c7732277fcdcf6f28b0e38074fc182b2d96c,
  reason, by root, at 2026-12-18T09:50:00Z}. That sha256 equals v3's `frozen.sha256` (the canonical content hash), which
  is what `prove.check_frozen` and `prove.freeze` compare (`old["frozen"]["sha256"] != supersedes.get("sha256")`), and it
  follows the chain's own precedent (v3's supersedes names v2's frozen hash 1dd57bdd...4b9a, equal to v2's frozen block).
  It is not the v3 file's byte hash (00278967...), correctly.
- Regenerating v4 in memory with the maker (`--at 2026-12-18T09:50:00Z`) gives a file byte-equal to the one on disk.
- `prove-check` exact output, run from `skills/earnalism-audiovisual/software`:
  - `python3 -B -m eav.cli prove-check --root /home/user/reo-earnalism-maison/production/audiovisual/earth-stops --contract 4`
    -> `prove-check: contract v4 (draft, sha256 5209c8908eea): no problem` (exit 0)
  - same with `--contract 3` -> `prove-check: contract v3 (frozen, sha256 34192c2d2a5b): no problem` (exit 0)
  - Directly: `prove.relaxations(v4)` = [], `reference_method_changes` = [], `validate_contract` = [], `freeze_holds` = [];
    v4 canonical hash 5209c8908eeafff5eb2bfcbc0cbfbdcd27327813fc3f2ac8a43ed7c6ff733785.
  - Caveat (already found by the second v3 read, M1): the checker does not compare `production_prompt` or `notes` at all,
    so "no problem" says nothing about the one change v4 makes. The freeze would go through with no owner quote.
- Git: `git diff --quiet HEAD -- .../contract-v3.json` true; `git status` shows v3 unmodified; contract-v4.json,
  make_contract_v4.py and test_contract_v4.py untracked. The 4 tests pass (`python3 -B -m unittest ...`). No
  `__pycache__` was left.

Finding 1: byte-level claim TRUE; supersedes correct; v3 untouched. P3 (note: the tool cannot see this kind of change).

---

## 2. Is it a relaxation, in wording or in effect?

### 2a. R-ref-R04: the "stills on shot 34, movement on MV-3" split (P0 as worded)

Frozen row (byte-equal in v4): text "...separate layers, consistent cloud morphology and movement, restrained optical
depth"; procedure "side-by-side at matched view and resolution, independent reviewer; ...; stills support still
attributes only"; threshold COMPARABLE or EXCEEDS.

What the documents say about where R04 is judged:
- Plan v4 (`direction-manifest-v4.md` lines 194, 263, 440 decision N-1): R04 is hosted by the moving full-disc clip MV-3
  (shots 59, 61, 64; "global cloud patterns and planetary staging on the full disc, separate layers, cloud morphology and
  the layer's movement ... judged on the moving full-disc clip MV-3") and PL-1 (shot 31); "the regional oblique plate
  PL-11 in shot 34 is supplementary only". So under the plan ALL attributes, the still ones included, were to be judged on
  the rendered MV-3/PL-1.
- Amendment 3 ("Not changed here"): "Whether R04 may be judged on a full disc is a change to how a frozen mandatory
  contract row is judged and is the owner's decision". After this, the matched-view work moved to a close limb view (shot
  34's slot): decision 160 (R04 close view), MR, CR.
- Both independent reviews say what decides movement: MR "the moving shot 34 ... at delivery resolution and frame rate,
  full length, judged beside R04's source moving imagery"; CR (f) "the moving shot 34 at delivery resolution and frame
  rate, full length, beside R04's source moving imagery", and CR warns that a 2D drift of one composite "shows rigid
  translation only" and "if R04's moving imagery shows cloud motion or a turning globe, a 2D drift of one composite cannot
  match it and (f) would be expected to come out BELOW" (doubt 1).
- v4 note 12 and amendment 8 item 6: "the still attributes are judged on shot 34 at matched view, movement is judged on
  moving clip MV-3"; amendment 8 adds "as before" and "plate PL-1 (shot 31) as before".

Reading: this takes each attribute from whichever host is easier. Still attributes come from shot 34 (the composite,
where they pass), not from MV-3/PL-1 (the render, whose cloud map failed (c) and (d) at the close view, MR). Movement
comes from MV-3, a full disc at 5.2 R, which is not R04's matched view (amendment 3 itself says judging R04 on a full
disc is the owner's decision), and not from the moving shot 34, where both reviewers put it and where the composite is
expected to fail. Under either consistent hosting the row is harder to pass: plan-v4 hosting needs the rendered MV-3
and PL-1 to pass the still attributes too; matched-view hosting needs the moving shot 34 to pass movement. The mixed
host lets the row pass with movement never judged at matched view and with the still attributes of the 23 s of
rendered cloud (MV-3, PL-1) never judged at all. That is a change in effect to how a frozen mandatory row is judged,
which the plan itself assigns to the owner, and it is not named by the checker because it lives in `notes`, which the
checker does not read. `reference-comparison.md` also says a photograph as a row's subject needs the row re-framed
"first (a draft change, frozen with the owner's words)".

The sentence in note 12 is contract text and would be frozen. It also contradicts note 12's own "No ... procedure ... is
changed" and decision 217's wording ("R-ref-R04 passes only when the finished shot 34 is reviewed as cut and encoded
AND movement is judged COMPARABLE or better on MV-3").

Fix before the freeze: delete the hosting sentence from note 12 (and the matching sentence of `supersedes.reason` if
any), and say instead that R-ref-R04 is judged as the frozen row says, every attribute at matched view and resolution,
movement on moving picture at that view; that CR's overall verdict is INSUFFICIENT EVIDENCE; and that where movement is
hosted is not decided by v4. If root wants MV-3 to host movement while shot 34 hosts the stills, that is the owner's
decision (amendment 3), asked as one question, and if granted it goes into the row (a draft change frozen with the
owner's words), not into a note. Amendment 8 item 6 needs the same correction.

Nothing else lets the row pass with movement unjudged: the row's own "stills support still attributes only" and its
threshold still hold, and `prove` compares the row byte for byte (it is equal).

### 2b. Scene es08 requires a plate credit that would now be false (P1)

Frozen scene es08 (unchanged in v4), must_show: "...over today's clouds tagged 'Today' with 'stars invented' in the
plate credit". The composite has no stars (CR D8; amendment 8 says nothing is painted). v3 note 11 says what binds in
a scene label includes the qualification and "a label that drops the qualification ... fails the item". So shot 34 as
amendment 8 plans it either fails es08's must_show or carries a false credit. For shot 24 the same problem was solved in
v3 by changing es06 and withdrawing 'stars invented' (amendment 7 item 4; v3 note 11; the frozen block lists "scene
es06" among the relaxations with the owner's sentence). v4 makes no such change. A change to es08 is a scene change,
which `validate_supersession` names, so the freeze then needs an owner quote. Also, amendment 6's credit rule says the
credit "applies to shot 34 (PL-11)"; amendment 8 does not withdraw it.

### 2c. Companion changes v3 made for shot 24 and v4 does not make for shot 34 (P1 / P2)

v3 note 11 lists what changed for the shot 24 photograph: es06, R-B1's threshold (names shot 24 and says it is tested
by R-E7 and R-ref-R03 instead), R-E5 (excepts "the caption of shot 24 that R-E7 requires"), a new mandatory row R-E7
(caption word for word on every frame at a stated size, no label on the picture, pixel identity with the source rebuild
by the recorded crop and filter, no pointing words in the narration, finished-shot review with sound), and an R-D4
recount. v4 has none of these for shot 34:
- No R-E7-like row (P1). The caption, the crop-and-resample-only integrity, "no label on the picture", the drift window
  and the Today tag of shot 34 are bound only by amendment 8, a PROPOSED plan, and by the prompt's word "captioned".
  Nothing in the contract measures them. Adding a mandatory row only adds (the checker does not name it as a
  relaxation), so this can be done in v4 without owner words.
- R-E5 (P2): its exceptions are "imagery credits on the end card and in a plate credit, and the caption of shot 24".
  The shot 34 caption "NASA composite of ..." is arguably an imagery credit, but the row names shot 24's caption
  specifically; v3 changed R-E5 for exactly this reason. Say in the note how the shot 34 caption is read under R-E5, or
  add it to the row (adding an exception to a mandatory row is a text change the checker names).
- R-B1 (P3): applies to "every rendered globe shot", so shot 34 is out of it by wording, but the threshold names only
  shot 24 as the non-rendered exception. A sentence in the note suffices.
- R-D4 (P2): shot 34 was a counted rendered plate (manifest row 236). Its seconds leave the count. Amendment 7 rev 4
  recounted for shot 24 (242.5 s against 201.7 s needed); minus shot 34 (about 6.5 s at 156 frames, 8.4 s at 150 wpm)
  about 234 s, still above 201.7 s. Neither v4 nor amendment 8 says so; it should be recorded.
- R-E2, R-B2, R-E1 (no conflict): the composite is a dataset/real-Earth image whose commercial-use licence is not on
  file; these mandatory rows will fail until the record exists. Good: they hold the shot, so v4 cannot let it through
  on rights.

Other searches ("rendered", "NASA", "photograph", "real", "caption", "generated", "truth", "source"): R-D5 (temporal
coherence) applies to the drift and CR flags D1/D5 shimmer to check; X-EF-H6 (no implied NASA endorsement) is met by the
plan's wording; es08 must_not_show "Any generative shot" is met (not generated); journey line 5 unaffected. No other
conflict found.

---

## 3. Truthfulness of note 12, supersedes.reason and amendment 8 against CR

| Statement | Where | CR says | Reading |
|---|---|---|---|
| "a real NASA satellite composite passed the five still attributes at matched view" | v4 note 12 | (a) (b) (e) COMPARABLE; (c) "COMPARABLE (narrowly)", "a reviewer who weights the limb above the disc could call it BELOW"; (d) "COMPARABLE (narrowly) at 1920", "At 3840 I would expect (d) to fall to BELOW"; overall INSUFFICIENT EVIDENCE, "It does not pass" | OVERSTATED (P1): "passed" is not the review's word; omits "narrowly" twice, the 1920 condition, and the overall verdict |
| "COMPARABLE with R04 on the five still attributes at 1920 wide" | amendment 8 Why | as above | accurate, but omits two "narrowly" and the overall INSUFFICIENT EVIDENCE (P2) |
| "better than the stopped render on every still attribute" | amendment 8 | "Better on every still attribute; worse on the movement the shot can show"; (b) and (c) "worse at the rim" | half-told (P2): decision 217 has "worse at the rim and on movement", amendment 8 and note 12 do not; this matters to the standing rule's "demonstrably outperform" |
| crop "x 0, y 936, w 3328, h 1872" | amendment 8 item 2 | box E, same | accurate |
| drift "64 source pixels ... about 37 px at 1920" | amendment 8 item 2 | from E the drift has about 4 px at 1920 before the limb leaves the 45 px matched band; a 38 px drift ends at about -63 px at 1024, "about the finder's crop's mismatch"; a larger start crop (0,1040,3136,1764 or 0,1128,2992,1683) buys room (doubt 4) | OMITTED (P1 for amendment 8): the planned drift takes the end of the shot out of the matched view the stills were judged at; the review's remedy is not taken or discussed |
| "D1 ... and D2 ... are Medium at 1920; D3 to D8 are Low" | amendment 8 item 7 | D4 "Medium if uncovered; Low under the panel"; D5 "Medium if the ocean is graded up" | slightly inaccurate (P2): D4's Low depends on the lower-third panel covering it, D5's on no grade; bind both |
| "would be High at a native 3840 window" | amendment 8 item 7 | D1 High at 3840 | accurate |
| "The master is 1920 x 1080." | amendment 8 item 7 | (CR: "Delivery resolution decides the verdict") | NOT SETTLED (P2): contract R-F4 says "1920x1080 or larger"; `assembly/assemble.py` says the size "is left open and not chosen here". If a 3840 master is chosen, shot 34 needs re-review; amendment 8 should say that rather than state the master size |
| "Movement cannot be judged on a still." | amendment 8 | yes | accurate |
| caption reviewed | CR section 6 judged "Composite of NASA/NOAA Suomi NPP satellite data ... projected as a globe" | the planned caption is "NASA composite of Suomi NPP satellite data, ..." | the reviewer did not see the final wording (P3); also CR: "projected as a globe" covers the view, not NASA's added glow |
| authority "mandate J item 5" | note 12, supersedes.reason | J item 5 is "Finalize the acceptance contract ... complete the contract v3 independent review and freeze under recorded owner authority" | weak citation (P2): item 2 ("Resolve R04 through an independently verified, scientifically accurate and commercially cleared cloud-detail solution") is the relevant one and carries a condition not yet met (commercially cleared); decision 217 and amendment 8 cite items 2 and 5, note 12 only 5 |

Left out that a later reader needs (P1, add to note 12 or amendment 8): CR's overall verdict INSUFFICIENT EVIDENCE; its
doubts 1 to 4 (movement may be unreachable by a 2D drift; (c) narrow and limb-weak; (d) holds at 1920 only; the drift has
no room inside the matched band); "not softened because the picture is real or NASA's"; CR section 8 (rights, NOAA terms
unchecked, grading/encoding not seen).

---

## 4. Authority: does section I's standing rule cover this substitution now?

Owner's words: "For future equivalent decisions, autonomously select verified, commercially permitted photographic
alternatives when they demonstrably outperform synthetic rendering, provided factual representation, copyright
compliance and cinematic quality are preserved." Root's conditions (AGENTS.md; autonomy.md row "Replacing a rendered or
generated picture with a real photograph"), each checked:

| Condition | State now |
|---|---|
| source and bytes verified and hashed | MET (file and two page hashes recorded; CR verified the file hash) |
| source's published terms permit commercial use | NOT MET: rights row `commercial_use: "unverified"`, `licence_evidence.pending`: "the published-conditions record for this image is not on file"; NOAA's terms unread. autonomy.md: "Still the owner's: terms that are unclear" |
| independent reviewer finds it better than the render against the same row | PARTLY: better on every still attribute; worse at the rim (D2) and "worse in what it can become" on movement; overall neither passes. "Demonstrably outperform" holds for stills, not for the row |
| captioned as what it is, nothing presents it as something else | PLANNED, not yet built or reviewed; caption accurate; glow not mentioned (Low per CR); see section 5 on "That is a picture" |
| not altered beyond crop and resampling | PLANNED (crop, Lanczos, a moving crop window) |
| rights rows filled truthfully | MET as HOLD (truthful) |
| logged in decisions.jsonl | MET (row 217) |
| "real photograph" / "photographic alternative" | DOUBTFUL: it is a multi-orbit composite of radiometer swaths projected by NASA with an added glow, not a single photograph (the row and amendment 8 say so). The owner's "photographic alternatives" can reasonably include true-colour satellite imagery; root's own summary says "a real photograph". A judgement call that the owner, not root, should settle the first time |

Does freezing before the conditions are met harm anything? The prompt clause only describes what shot 34 shows, and the
release gate (rights row HOLD) plus R-E1/R-E2/R-B2 hold the rights, so no unlicensed picture can be published because of
the freeze. But: (i) note 12 and supersedes.reason would freeze, as permanent contract text, a claim of authority under
the standing rule whose conditions are not met and whose "unclear terms" case is expressly reserved to the owner; (ii) a
frozen contract that names a picture which may prove unusable must be superseded again (v5) if the terms fail; (iii) the
es08 change v4 needs (2b) is a scene change, so the freeze needs an owner quote anyway, and the only owner words on
offer are the standing rule, whose conditions are unmet.

Plainly: the freeze may NOT go ahead under the standing rule now. It must wait for the published-conditions record (NASA
image pages, and NOAA's terms for the Suomi NPP data) showing commercial use is permitted. Because the picture is a
composite rather than a photograph, because it is worse than the render on the movement the shot can show, and because
v4 needs an owner quote for es08 and for any MV-3 movement hosting, I recommend one consolidated owner question rather
than relying on the standing rule alone. If root prefers to freeze now on the standing rule, note 12 must at least say
the authority is conditional and which conditions are open; I would still not freeze while the es08 credit and the R04
hosting sentence stand.

---

## 5. The caption, the 'Today' tag and S40 (P1 for the deictic, P3 for the date)

Script v7.5, "The weather" (lines 148 to 151): "Next, the weather." / "The textbook picture is that, without rotation,
air would simply flow back and forth between the equator and the poles." (shot 33, the vector cell) / S40 "That is a
picture of a planet heated as ours is today, not of a planet whose day lasts a year." (shot 34, cue 0.0 at the cut) /
"Today's broad wind belts get their shape partly from the planet's turning, ..." (shot 35).

- What the picture is: the caption says it plainly ("NASA composite of Suomi NPP satellite data, 4 January 2012,
  projected as a globe"). A first-time viewer is unlikely to take it for a single photograph or for a stopped Earth: the
  tag is 'Today', the caption says "today's rotating Earth", and the lower third ends "a day that lasts a year: not that
  picture". Low risk, as CR found.
- Date: "4 January 2012" beside "today's rotating Earth" and a 'Today' tag may read as a contradiction to some viewers.
  The owner approved the same pattern for shot 24 ("8 May 2024 - ... today's rotating Earth"), so it is consistent. P3.
- "That is a picture": in the script, "That" points back to the textbook picture of S39 (shot 33's diagram). Shot 34
  cuts in on the word "That". With PL-11 (a rendered plate credited "rendered from satellite data, not a photograph") this
  was already a risk; with a real satellite image captioned as a picture, "That is a picture of a planet heated as ours
  is today" now lands on the image on screen, and the lower third 'a picture of a planet heated as ours is today' sits
  over it and is then struck through. A viewer can take the sentence, and the strike-through, as being about the NASA
  image rather than the textbook model: the sentence stays true of the image (it is today's planet), so nothing false is
  said about the stopped Earth, but the scientific point (the textbook model assumes today's heating) is muddled, and a
  strike-through across a NASA image can read as rejecting the image. For shot 24 the frozen R-E7 forbids pointing words
  while the photograph is on screen ("this, here, look, you can see, in this photograph"); "That is a picture" is the same
  kind of word in effect. The narration is not changed by v4 (and changing it would need the owner unless it is a minor
  refinement under section D). Remedies within the plan: keep shot 33's textbook cell on screen through "That is a
  picture" and cut to shot 34 at "not of a planet" or later, or put the lower third's struck line on a panel clearly
  attached to the textbook cell (for example a small inset of the cell), never across the satellite image. This belongs
  in amendment 8 and in a contract row for shot 34 (see 2c).

---

## 6. Other points

- P2: the rights row's `non_endorsement.line` reads "Neither NASA nor NOAA reviewed or endorsed this film." while the
  same row, amendment 8 item 5 and decision 218 say the second agency's initials are kept out of the caption and credit
  because the package checker refuses them while the identification-clause question is open. If that line reaches the
  description it either trips the checker or breaks the stated rule. Align it.
- P2: the v4 maker's docstring gives `--at 2026-12-18T09:55:00Z`; the file says 09:50:00Z. Harmless; the regenerated
  file matches with 09:50.
- P3: `prove` does not diff `production_prompt` or `notes` (known since the second v3 read). Both changes in v4 live
  there, so the tool's "no problem" and an empty relaxation list are not evidence that nothing was relaxed. The skill
  owner may want the checker to at least list prompt and note changes for the freeze record.
- P3: CR is a model reviewer's read at 1920 of a still; it judged no layout, grade or encode. Nothing in v4 or amendment 8
  says otherwise, which is good.

---

## Findings, by severity

- P0-1 (2a): note 12 freezes a mixed hosting of R-ref-R04 (stills on shot 34, movement on full-disc MV-3) that lets the
  row pass without movement at matched view and without the rendered MV-3/PL-1 meeting the still attributes; amendment 3
  makes such a change the owner's; both reviews put movement on the moving shot 34. Remove it from v4; ask the owner if
  wanted.
- P1-1 (2b): frozen es08 must_show requires 'stars invented' in shot 34's plate credit; false for the composite. Change
  es08 (scene change, needs an owner quote) as v3 did for es06.
- P1-2 (2c): no R-E7-like mandatory row binds shot 34's caption, integrity (crop and resample only), no labels on the
  picture, 'Today' tag and finished-shot review. Add one (it only adds).
- P1-3 (3): note 12 says the composite "passed" the five still attributes; the review's overall verdict is INSUFFICIENT
  EVIDENCE, two still attributes narrowly, (d) expected BELOW at 3840. Restate exactly and add the doubts.
- P1-4 (4): the standing rule's conditions are not met (terms not on file, which is expressly the owner's; better on
  stills only; a composite, not a photograph). Wait for the published-conditions record, and put one consolidated
  question to the owner.
- P1-5 (3, amendment 8): the planned 37 px drift leaves the matched band within about 4 px at 1920; the review's larger
  start crops are not taken or discussed.
- P1-6 (5): "That is a picture" and the struck-through lower third now land on a real satellite image; plan the cut or
  the panel so they attach to the textbook cell.
- P2: R-E5 reading of the shot 34 caption; R-D4 recount not recorded (still holds, about 234 s against 201.7 s); D4/D5
  conditions; "The master is 1920 x 1080" not settled (R-F4 open); J item 5 a weak citation (item 2 and its "commercially
  cleared" condition omitted); "better than the render" half-told; rights row non-endorsement line names the second
  agency.
- P3: byte-level claim true and supersedes correct; checker blind to prompt and notes; date versus 'Today'; R-B1 sentence;
  maker docstring time; CR judged a different caption wording.

VERDICT: FREEZE AFTER FIXES - (1) remove the R04 hosting sentence from note 12 and amendment 8 item 6, keeping R04 as the frozen row says, or obtain the owner's words for MV-3 hosting; (2) change es08 to withdraw 'stars invented' for shot 34, with an owner quote; (3) add a mandatory shot 34 truthfulness row like R-E7; (4) restate the review verdicts and doubts exactly in note 12 and amendment 8; (5) do not claim the section I standing rule until the published-conditions record shows commercial use is permitted, and put the composite-not-photograph and movement questions to the owner in one request; (6) fix the drift window and the S40/lower-third placement in amendment 8; then the P2 items.
