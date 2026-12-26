# The Selfish Giant: the lift proof (f01s010 shot 4), prepared to the last step before dispatch (22 December 2026)

This page is a plan. Nothing in it was built, reserved, staged or dispatched: no job spec exists, no ledger row was
written, no request file was made, and no provider was contacted. No reference of this title is frozen yet, so
every hash a command needs is a placeholder. It is not a contract, a media acceptance or a spending authority.

Read at first hand for it: `shot-bible-f01s010-4.md`, `root-rulings-20261222.md`, `handoff-to-codex.md`, the
skill's `film-recipe.md`, `reference-pipeline.md`, `colab-operations.md`, `colab_jobs.py`, `budget.py`,
`shotplan.py`, `scripts/clip_specs.py`, `scripts/grant_breath.py`, `production/audiovisual/rates.json`, the
allowance ledger, `the-selfish-giant/film/film-01/timing.json`, and, on the other owner's branch (read, not
checked out), `prove/unit-boundary-candidate-20261218.json`, `prove/staged-proof-plan-20261218.json` and
`prove/proof-f01s010-4-draft.json`.

Status words: **VERIFIED** = read or computed here; **PROPOSED** = root's to decide; **OPEN** = not known,
with who can settle it.

---

## 0. The short version

| Question | Answer |
|---|---|
| Minimum honest proof | Shot 4 whole (P 0.000 to 17.500, 420 frames), the bible's primary staging, 1280×704, one take, as rows 4a and 4b: four Wan clips in two jobs run one after the other |
| Forecast | 2.02 CU and 27 minutes of GPU per job on an A100; 2.84 CU reserved per job if it carries the L4 fallback. Shot 4: **4.04 CU on A100, 5.68 CU reserved at worst**, 54 to 106 minutes of GPU. The title has 22.43 CU left under its 60 CU cap |
| Route | Native Wan 2.2 TI2V-5B clips in the legacy title root, each row started from one picture. It is the only native-motion route the skill has, and it conditions on the first frame only |
| Biggest risk | Not cost. The route cannot be told where anything ends, and the skill's own lesson for it is "nothing enters, nothing touches". The lift is contact from start to finish. One take, no retry, and a named fallback staging |
| Blocked on the owner | Rule R12 allows one native-motion row per scene; the shot needs two. Only the owner's words lift that (`--allow-wan-over 2`). A person for the silent viewing |
| Blocked on the other owner | Route and file ownership (C-1), word alignment and a listen (C-2), the frozen proof contract (C-4), the plan, the clip sources and the spec in the legacy root, the conform (C-5) |
| Blocked on root | The freeze of the sheets (FV-1), the opening picture as a frozen sheet, the linnet's sheet job, three rulings below |

---

## 1. The clock, proved

Every time in this page is on the **P clock**: seconds from sample 1,396,426 of the decoded take `f01s010.mp3`
(sha256 `9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220`, 44.1 kHz, 80.56 s). Frames are at 24
fps from the shot's first frame.

| Evidence | What it shows | Status |
|---|---|---|
| `prove/unit-boundary-candidate-20261218.json` (other owner's branch) | window = samples [1,396,426, 2,565,233): 1,168,807 samples = 26.50356 s; the join between the two narration units is sample 1,859,582 = P 10.502 | VERIFIED as read; the file's own status is `CANDIDATE_ONLY_NOT_ACCEPTED_CUT_OR_NATURAL_DURATION` (no forced alignment, no person's listen) |
| `the-selfish-giant/film/film-01/timing.json` | on the historical presentation, unit f01s010-004 runs 582.225 to 591.050 (8.825 s) and unit 005 runs 591.050 to 607.015 (15.965 s); the last unit of the film ends at 909.84 s | VERIFIED |
| The two together | the historical unit 004 is 8.825 s long; on the take the same sentence ends at P 9.855 and the unit join is at P 10.502. The historical boundary would fall at P 8.825, inside the spoken words "put him up into the tree". So historical durations cannot time this shot, and are not used | VERIFIED (and stated in the bible, section 2.3) |
| Ruling 7 | P = take time minus 31.665 s; the historical clock meets it at one point only (582.225 s = P 0). The alternate reading of about 11:19 is mapped to nothing | VERIFIED as recorded |

The shot's length comes from the take and nothing else: shot 4 = P 0.000 to 17.500 (the cut to shot 5 lies in the
measured silence P 17.166 to 17.875). It is **provisional by about two frames at word-anchored beats** until the
word alignment and a person's listen exist (handoff request C-2). Silence-anchored frames, which are the only ones
this plan cuts or joins on, are good to about one frame.

---

## 2. The shot as a paper edit

### 2.1 Rows

Ruling 1 makes the shot two same-camera rows joined on a held pose, each under the 12 s ceiling of rule R2.

| Row | P | Frames | Length | Carries | Motion | Size |
|---|---|---|---|---|---|---|
| 4a | 0.000 to 9.958 | 0 to 238 | 9.958 s | beats 1 to 5: the hand stops, the child trusts, the palm takes his weight, the lift, he settles on the bough | wan | 1280×704 |
| 4b | 9.958 to 17.500 | 239 to 419 | 7.542 s | beats 6 to 9: the bough answers, snow falls, blossom, the bird | wan | 1280×704 |

**PROPOSED change to ruling 1's figures.** The ruling joins the rows at frame 244 (10.17 s and 7.33 s). The
builder counts a row's render length as its span plus one frame for the cut and requires the clip chain to cover
that with one frame to spare (`shotplan.render_frames`, `clips_for`, computed here). A chain of two clips plays 241
frames. So:

| Join at frame | Row 4a renders | Clips for 4a | Clips for 4b | Total |
|---|---|---|---|---|
| 244 (the ruling) | 245 | 3 | 2 | 5 |
| 240 | 241 | 3 | 2 | 5 |
| **239 (proposed)** | 240 | **2** | **2** | **4** |
| 237 or 238 | 238, 239 | 2 | 2 | 4 |

Frame 239 (P 9.958) is still inside the held pose K3 (frames 236 to 244) and inside the measured silence
(P 9.871 to 11.134). It also puts every clip join on a held pose: 4a's clips join at frame 120 (K2, 116 to 124);
4b's clips join at frame 239 + 120 = 359 (K5, 356 to 364). At frame 244 the third clip of 4a would be five frames
long and 4b's join would fall at 364, the frame the bird enters. The fifth clip buys nothing.

### 2.2 `cut_at` and `breath_min`

`cut_at` is "the cut before this shot, inside the measured pause that precedes it, instead of the pause's middle";
it is root's to set (the 5 December delegation). All three are PROPOSED.

| Cut | Pause it lies in | Middle of the pause (the default) | Proposed `cut_at` | Reason |
|---|---|---|---|---|
| into 4a | P 0.000 to 0.815, the tail of the pause after "...did not see the Giant coming." | not computable inside the window (the pause begins before it) | P 0.000 | the window's first sample; the proof begins here |
| 4a to 4b | P 9.871 to 11.134 (1.263 s) | P 10.503, frame 252 | **P 9.958** (frame 239) | section 2.1: two clips per row and a join on K3. The default would make 4a 252 frames (three clips) and put the join in beat 6, during the dip of the bough, the one event that must not be cut |
| 4b to shot 5 | P 17.166 to 17.875 (0.709 s) | P 17.521 | **P 17.500** (frame 420) | on a whole frame, on the boy's look toward the Giant (the bible's cut) |

The plan file takes scene seconds, not P. On the take, T = P + 31.665, so the three values are T 31.665, 41.623 and
49.165; the figures of record are the ones `scene-timing` measures on the proof's own timing in the legacy root.

**`breath_min`: none proposed.** It exists to let a cut fall in a pause shorter than the detector's 0.3 s. Every
cut above lies in a measured pause of 0.7 s or more, and no cut is made in the three shorter rests inside the rows.
If the word alignment moves a silence edge so that a cut would lie in a pause under 0.3 s, grant that pause's
measured length and no more (`scripts/grant_breath.py SCENE SECONDS "a-b"`, 0.05 to 0.15 s, "at most the smallest
pause you cut on").

### 2.3 Beats against clips

| Clip | Frames | Starts from | Beats | The one action the prompt carries |
|---|---|---|---|---|
| 4a-1 | 0 to 120 | the opening picture (section 3.2) | 1, 2 | the open hand slides low along the snow, palm up, and comes to rest behind the boy; he lowers his fists and looks down at it (held look K2 at the end) |
| 4a-2 | 120 to 239 | the last frame of 4a-1 (`continue_from`) | 3, 4, 5 | he steps back and sits on the palm, the fingers curl up in front of his shins, the hand rises slowly and level to the bough, he shifts onto the wood (held pose K3 at the end) |
| 4b-1 | 239 to 359 | frame 239 of the picked take of 4a, as a picture | 6, 7, 8 | the hand lowers and stays open beneath him, the bough dips and settles, the snow slides off, buds show on the wet bark and open into pink blossom spreading from where he sits (held pose K5 at the end) |
| 4b-2 | 359 to 419 | the last frame of 4b-1 (`continue_from`) | 9 | a small brown finch flies in from the upper right, lands on a twig above him and sings; he turns his head down toward the Giant |

A row over 6 s needs one `actions` entry per 6 s in the plan (`plan-shots`), which is these four lines. The
skill's prompt rule for a native clip is one physical action, a static locked-off camera, and nothing negative in
the prompt (the builder carries the negative). Clips 4a-2 and 4b-1 each carry three beats: that is more than "one
filmable gesture per action" (lesson of the 26 to 27 November pilots), and it is the plan's weakest point (2.7).

### 2.4 Camera

Unchanged from the bible, section 6: locked off; no push, glide, zoom, focus change or reframing, at the row join
least of all; the field of a 35 mm lens (about 39° by 23°); 7.5 m from the boy; lens at 1.0 m, tilted up 2.5°; the
axis 35 to 40° off the perpendicular to the line Giant, boy, trunk. The frame at the boy's distance is 3.0 m high
by 5.3 m wide. The Giant's side is the left, the tree's the right.

### 2.5 Geometry, from ruling 8

Ruling 8 sets the Giant's hand at 0.85 m from wrist to fingertip and says the palm "must visibly take the whole
seated weight of a 1.0 m child with the fingers long enough to curl up in front of his shins as he sits on the palm
facing them (a size requirement: the fingers are not drawn behind his back)". In this frame (VERIFIED arithmetic on
the bible's 3.0 m by 5.3 m field):

| Thing | Size | Share of the frame | At 1280×704 |
|---|---|---|---|
| The hand, wrist to fingertip | 0.85 m | 16 per cent of the width | about 205 pixels |
| The boy, standing | 1.0 m | 33 per cent of the height | about 235 pixels |
| The boy, seated on the palm | about two-thirds of the hand's length (the scale sheet's brief) | | about 135 pixels |
| A finger's width | about 10 cm | | about 23 pixels |
| The lift | the palm rises from 0.14 m to 1.49 m and travels 0.7 m toward the tree | 45 per cent of the height | about 317 pixels up |

Two consequences for root to record. The bible's layout puts the resting hand at "46 to 56 per cent across", ten
per cent of the width, which was the 0.57 m hand; at 0.85 m it spans sixteen. And the bible's "phone-size" figures
were worked at 1080 lines: at the clip's 704 lines the boy's face is about 38 pixels high. The Giant's five fingers
can still be counted at 23 pixels each; the boy's cannot be drawn singly and must read as a small hand.

### 2.6 What a viewer must understand with the sound off

From the bible's "Read" line of each beat; these are what the silent test asks.

| Beat | Must be readable without sound |
|---|---|
| 1 | a hand big enough to carry the child is laid open on the ground beside him and waits; it is not reaching for him |
| 2 | he has seen the hand, he is not afraid of it, he understands what it is for (three looks: hand, bough, hand) |
| 3 | he got on by himself; the hand took his weight and closed just enough to keep him safe |
| 4 | he is carried slowly and level by something strong that is being careful |
| 5 | he moved from the hand to the tree himself, and the hand has not let go yet |
| 6 | the tree has felt him: the bough dips when the hand lets go |
| 7 | his weight shook the winter off the tree |
| 8 | the tree flowered from the place where he sits |
| 9 | life has come back to this one tree; he is about to turn to the one who put him there |

### 2.7 Reject on sight

Any one of these rejects a take. They are the bible's section 10, ordered by how likely this route is to produce
them.

1. **Contact and support.** The boy floats, slides without contact, hangs in the air between hand and bough, or is
   in the air in any frame from 146 on; the hand or the bough passes through him.
2. **Hands.** More or fewer than five digits on either hand of the Giant, a thumb on the wrong side, fused or
   doubled fingers, a hand that changes size; the boy's hands, feet or face changing shape between frames.
3. **The grab.** The hand comes from above, pinches, scoops or closes over him; he looks seized, startled into a
   scream, struggling or falling. One such frame fails the change of heart.
4. **Scale drift.** The boy grows or shrinks against the hand; the hand is large enough to close round him.
5. **Identity drift.** Either figure becomes another person or age; the smock changes length, colour or neckline;
   shoes appear; the Giant's hair or beard turns grey or white; a second child appears.
6. **Order.** Snow in the air before the bough dips (frame 258); blossom before frame 268, or on the far trees,
   the wall or the ground; flowers that pop on in one frame or fuse into a pink mass; leaves; a bird before frame
   364, two birds, a bird that hovers; the whole garden turning to spring.
7. **Camera and surface.** Any camera movement or reframing; a jump at the row join; texture boil; a background
   redrawn between clips; glow, sparkle, rays or colour wash; any text.
8. **The look.** The boy looks up at the Giant before the last 16 frames (ruling 2).
9. **Timing against the voice.** The route gives no control of when an event happens inside a clip. PROPOSED rule
   for root to set before generation, so that it is not bent afterwards: the picture may be conformed to the voice
   only by trimming or holding frames **inside a held pose**; no speed change through an action; an event that
   cannot be brought inside its beat that way rejects the take.

If the same kind of failure appears in the first take, the owner's rule applies: "If the same issue fails twice,
diagnose its cause and change the approach." The other owner's staged plan allows one iteration and no retry. The
next approach is already written: the bible's alternative 1 (the hand, the boy and the bough at 5 m, the Giant's
face withheld), which halves the figures in frame and doubles the size of every hand; then alternative 2, which is
root's decision to record because it puts a cut inside the nine beats.

---

## 3. References and conditioning

### 3.1 What each beat needs

| Beats | Frozen reference needed | In today's job? | Used how |
|---|---|---|---|
| 1 to 3 | the corner in winter (`plate-corner-winter-day`) | yes | the ground of the opening picture |
| 1 to 9 | the Giant (`anchor-giant-primeopen`), then **kneeling and bowed**, an edit of it | the standing sheet yes; the kneeling edit no | identity; the opening picture |
| 1 to 5 | the hand as the shot sees it (`anchor-gianthand-shotview`), palm and back views | yes | the opening picture; every frame's finger check |
| 1 to 9 | the boy (`anchor-boy-plain`), then **standing and crying**, an edit of it | the plain sheet yes; the edit no | identity; the opening picture |
| 3 to 5 | the boy on the palm (`anchor-scale-palmseat`) | yes | the size ratio, checked on frames; it cannot be fed to the clip model |
| 6 to 8 | the same tree with buds, then in pink-and-pearl blossom, edits of the winter plate with trunk and boughs coinciding | no | the end state, checked on frames; shot 5's opening picture |
| 9 | the linnet | **no: its brief was held for a second job** | the bird, checked against it |

So the sheets of today's job, once frozen, are necessary and not sufficient: four edits and the linnet's sheet are
still owed before the proof's pictures can be checked against frozen references.

### 3.2 What the skill can condition on

| Route | Conditions on | Limits | For the proof |
|---|---|---|---|
| Native Wan 2.2 TI2V-5B, `job film_clips` (legacy pipeline only; `reference-v1` refuses it) | the **first frame** (one PNG) and a text prompt; a later clip of the same shot starts from the previous clip's last frame (`continue_from`) | no last frame, no reference image, no pose or depth control, no second picture inside a shot; a continuation across two shots is refused; 121 frames a clip; one job per Colab session | **the route**, by ruling 6 |
| Qwen-Image-Edit-2511, `refpipe-compose` then `job edit` | a source picture and up to two frozen anchors per pass | full precision needs about 70 GiB; a quantized edit cannot be frozen | makes the opening picture |
| Camera glide over a still (`reference-v1`) | a still and its depth map | no performed action | not a route for a lift (the bible excludes it) |
| Hosted image-to-video (`import-hosted`) | a picked still | credits; at most one shot in ten; the owner's recorded terms | not authorised (ruling 6) |

**The opening picture.** Row 4a starts from one picture of the whole staging at frame 0: the winter corner, the
Giant down on his right knee at the left, bowed, right hand open and palm up low above the snow, the boy standing
under the bough with his fists at his eyes. PROPOSED: make it as a reference sheet in its own right (the scale
sheet for the kneel that `briefs-review-20261222.md` already lists), composed from the frozen plate and the frozen
anchors at a 16:9 size, reviewed and frozen through FV-1 like any sheet. Then the clip source is a frozen picture,
copied byte for byte, and its sha256 is what the clip job names. Made that way it is one of "the edit jobs that
hold identity or geometry" of the title's reference sheets. Whether section AE covers it on that reading is root's
to record (section 4.2).

**Row 4b's start** is frame 239 of the picked take of 4a, extracted as a PNG. It is not a frozen reference; it is
held to the scale sheet and the boy's sheet by review. If that frame needs a repair, the repaired picture differs
from the frame before it and the join shows: a take whose frame 239 needs repair is rejected for the join.

**What the route cannot pin.** The end of 4b (full blossom) is reached by text alone. If it drifts from the frozen
blossom plate, shot 5's opening picture, composed from that plate, will not match across the cut.

---

## 4. The job chain

`L` = `production/audiovisual/the-selfish-giant` (legacy pipeline; the other owner's). `R` =
`production/audiovisual/selfish-giant-ref` (reference pipeline). `RATES` = `production/audiovisual/rates.json`.
`S` = `skills/earnalism-audiovisual/software`. Commands are run from `S` as `python3 -m eav.cli …`.
Placeholders in angle brackets are filled from frozen sheets and do not exist today.

### 4.1 Steps

| # | Step | Command or file | Writes | Writer | Costs |
|---|---|---|---|---|---|
| 1 | Freeze today's sheets | the kit, `sheet-evaluation-kit-20261222.md`, section 1 | `R/refs/refs.json` | see 7.2 | nothing |
| 2 | The edits that follow (kneeling Giant, crying boy, buds, blossom) and the linnet's sheet | `refpipe-sheets-spec`, `job sheets`; `job edit --root R --rates RATES --refs --spec <spec> --job-id <id>` | `R/jobs/**`, `R/sheets/**` | root | a GPU job each (4.2) |
| 3 | The opening picture, as a sheet | `refpipe-compose --root R --shots <shots.json> --out <compose.json>`, then `job edit` on its pass 1, then FV-1 and freeze as step 1 | `R/jobs/**`, then `R/refs/refs.json` | root; see 7.2 | a GPU job |
| 4 | Measure the scene's pauses on the proof's timing | `scene-timing --root L --film 1 --scene f01s010` | `L/film/film-01/shots/f01s010.timing.json` | other owner | nothing |
| 5 | The paper edit | `L/film/film-01/shots/f01s010.input.json`: rows 4a and 4b of section 2 (`motion: "wan"`, `wan_res: "1280x704"`, `transition_in: "cut"`, `cut_at`, two `actions` each, `bible_refs`) | that file | other owner, from this page | nothing |
| 6 | Lay it out and read the rules | `plan-shots --root L --film 1 --scene f01s010 --rates RATES` | `f01s010.json`, `f01s010.av.md`; prints R1 to R3, R12 and the estimate | other owner | nothing |
| 7 | Independent read of the paper edit (R11) | a reviewer who did not write it | a review note | other owner's reviewer | nothing |
| 8 | Approve | `plan-shots --root L --film 1 --scene f01s010 --approve --by <name> --reviewer <other name> --allow-wan-over 2 --reason "<the owner's words>"` | the approval in `f01s010.json` | root decides; **the override is the owner's** | nothing |
| 9 | Bind the frozen opening picture to row 4a | `adopt --root L --spec <adopt.json> --scene f01s010` with `sources: {"<edit job>": {"root": R}}` and `stills: {"f01s010-4": {"job", "file"}}` | the pick in `L` | other owner | nothing (0 CU) |
| 10 | Price, writing nothing | `python3 S/scripts/clip_specs.py L 1 --takes 1 --scenes f01s010 --price RATES` | nothing | anyone | nothing |
| 11 | Build the clip spec | `python3 S/scripts/clip_specs.py L 1 --takes 1 --scenes f01s010` | `L/specs/f01s010.film_clips.json`, `L/clip-sources/f01s010-4.png` (sha256 checked against the pick) | other owner | nothing |
| 12 | Split the spec into the 4a job and the 4b job | by hand: 4b's first item names `image` = frame 239 of 4a's picked take, which does not exist until 4a is made | two spec files | other owner | nothing |
| 13 | Forecast reserved; job built | `job film_clips --root L --rates RATES --film 1 --spec <4a spec> --job-id the-selfish-giant-film-clips-f01-proof4a` | `L/jobs/<id>/`; **a row in the allowance ledger** | **integration owner only** | reserves units |
| 14 | **Dispatch** | Colab first: six allocation attempts 3.5 minutes apart, A100 asked first (`colab-operations.md`, sections 11 to 13) | | integration owner | **not prepared here** |

Steps 1 to 12 reserve nothing. Step 13 is the first that writes a ledger row; it and step 14 are outside this
plan. In step 8, N is the scene's whole count of native-motion rows: 2 if rows 4a and 4b are the only ones, 3 once
shot 5 is a third.

**Lint.** A clip spec has no lint command of its own. The plan is linted at step 6 (`plan-shots` prints rules R1
to R3 and R12 and runs the learned shot lint). The spec is checked by the builder at step 13 before it reserves
anything: key form, size 1280×704 or 896×512, an integer seed, an image inside `art_dir`, a continuation only
inside its own shot, a chain that covers the row with one frame to spare, and the lexical hazard list (read in
`colab_jobs.py`, not run). That list refuses "crown", which today's sheets job already met: no action line or
prompt of this shot may call the top of the tree its crown. The four action lines of section 2.3 do not.

After the 4a job: import, the motion gate, the still review of frames, the pick, extraction of frame 239, then
steps 12 to 14 again for 4b. Then the conform to the voice (the other owner, request C-5), and the proof file
named by sha256.

### 4.2 Which authority covers which step

| Step | Authority | Covered? |
|---|---|---|
| Paper edit, `cut_at`, `breath_min`, clip size, approval after an independent read | the 5 December delegation (autonomous audiovisual production) and rule R11 | yes, root's, recorded in the title's `decisions.jsonl` |
| Two native-motion rows in one scene | rule R12; `--allow-wan-over` is "the owner's override … only the owner gives it" | **no.** No section read here gives it. The owner's sprint words "Prioritize the authorized f01s010-4 proof" authorise the proof; whether they carry two Wan rows for one shot is not for a maker to assume |
| Today's sheets job and "the edit jobs that hold identity or geometry" on RunPod | section AE | yes, for the title's reference sheets, inside the managed-GPU part, balance read first, worst case reserved before dispatch |
| The opening picture's edit job | section AE **if** it is made and frozen as a reference sheet (3.2) | root's reading to record. The managed-GPU part has almost no headroom until the sheets job's row settles (`sheets-job-20261222.md`) |
| The proof's clips | the standing GPU instruction: "Retry 6 times on colab first with a gap of 3.5 minutes each, if no GPU gets allocated on colab even after the last retry, run on runpod." Ruling 6 narrows it for this sprint: Colab units already held, no RunPod | Colab: yes, inside the title's unit cap. RunPod fallback: **no** (ruling 6; section AE says the lift proof's clips are not covered). If the sixth attempt gets no GPU, the job is not started |
| Units | `budget.TITLE_CAP` 60 CU for a title with no entry in `title-caps.json`; this title has none | 37.57 CU used, 22.43 left (the allowance ledger, summed here) |
| The other owner's staged plan | one iteration, at most 14 CU and 1.8 hours, no hosted and no Modal spend | this plan's minimum sits inside it (section 5) |
| A model viewer's pre-check of the proof | section W (the Gemini review budget, through `eav gemini-review`) | yes, as a review; it is recorded as a model's viewing |
| Expansion beyond the proof | section AA: "only when that test and the FV-1 retest pass" | not before |

---

## 5. Forecast

The row is `film_clips` in `production/audiovisual/rates.json`: Wan 2.2 TI2V-5B, 121 frames at 24 fps, 24 steps.
Its clip times are **MEASURED** ("26–27 Nov pilots"): 215 s for a 1280×704 clip on an A100, 900 s on an L4. Its
`decode_s` (900 s) and `export_s` (120 s) are, in the row's own words, "ESTIMATES borrowed from stills … not
measured". The forecast is (clips × clip seconds) × 1.15 + 900 + 120 + the depth step (90 s + 4 s a picture);
units at 4.5 CU an hour on an A100 and 3.2 on an L4. A job that carries the L4 fallback reserves the larger of
the two runs, capped at one session of 4,200 s. Computed here with `budget.gpu_seconds` and `budget.forecast` on a
job of the builder's shape; **the builder's printed forecast at step 13 is the figure of record.**

| Scope | Jobs | 1280×704 clips | A100, no fallback | Reserved with L4 fallback | GPU time |
|---|---|---|---|---|---|
| One row, one take | 1 | 2 | 2.02 CU | 2.84 CU | 27 min (A100) to 53 min (L4) |
| **Shot 4, one take (the minimum)** | 2, one after the other | 4 | **4.04 CU** | **5.68 CU** | 54 to 106 min |
| Shot 4, two takes of each row | 2 | 8 | 5.30 CU | 7.46 CU | 71 to 140 min |
| Shots 4 and 5, one take (the bible's 26.5 s file) | 3 | 6 | 6.06 CU | 8.52 CU | 81 to 160 min |
| For comparison: shot 4 with the ruling's join at frame 244 | 2 | 5 | 4.36 CU | 6.57 CU | |
| For comparison: shot 4 in one job, if the builder let a row continue the row before | 1 | 4 | 2.65 CU | 3.73 CU | 35 to 70 min |

Notes. In a two-clip job, 1,020 of the 1,616 forecast seconds are the estimated set-up and export, so the first
job's actual seconds are the real calibration; the second job's forecast should be re-read against them. Each job
needs its own Colab allocation: up to six attempts, 17.5 minutes, before it starts. The minimum, at its reserved
worst case, leaves 16.75 CU of the title's 22.43. On an L4 the two jobs take 1.77 hours of GPU, just inside the
staged plan's 1.8. The opening picture's edit job and the four sheet edits are not in this table: no spec exists
to price, and the `edit` row of `rates.json` describes the quantized L4 route, which cannot make a frozen sheet.

Why shot 4 alone is the minimum that can honestly be called the proof: the owner's words name "the authorized
f01s010-4 proof"; questions 1 to 5 and 7 of the silent test are all about things inside shot 4; and shot 5 has no
shot bible yet ("shot 5 … needs its own bible before the pair can pass", root's rulings). Less than shot 4 whole
(row 4a alone) cannot answer question 3 or 4 and is a feasibility stage, not the proof. Row 4a is still the right
first job: if the lift fails section 2.7, row 4b is not made and 2.84 CU at most has been reserved.

---

## 6. The silent-viewing comprehension test

Required by the owner "before expanding production beyond the authorized proof"; run inside the FV-1 pipeline
(section AA). The protocol is the bible's section 14; this is how it is applied to the minimum proof.

**What is shown.** The proof file, named by its sha256: shot 4 (17.5 s), or shots 4 and 5 joined (26.5 s) once
shot 5 exists. Sound off, captions off, no title, no description, no sentence of context. Once, at normal speed,
on a phone held sideways. Then the questions. A second viewing is allowed for question 7 only, after the other
answers are written. PROPOSED ruling for root: the test may be run on shot 4 alone; question 6's "at the end" then
has only the last 16 frames to stand on, and it is advisory in any case.

**To whom, truthfully.** The viewer of record is a person who did not make, plan, direct or review the shot, has
not read the bible or any maker's note, and has not seen an earlier version. That excludes root, the other owner's
builder and every agent either launched. No such person is available to an agent session: it is the owner, or
someone the owner names. A viewer is fresh once; a retest after a correction needs another person. The record says
whether they knew the story.

A model may view the same file with the same questions first, as a **pre-check**: through `eav gemini-review`,
with the model's capability on silent video validated before its answers are read, and with what it did not see
recorded (frame sampling is not viewing). A fail there sends the proof back before a person's first viewing is
spent. A pass there is recorded as a model's viewing and is **not a pass of the test**.

**Questions, in this order, answered in the viewer's own words and written down before any discussion.**

| # | Question | Passes if | Fails if |
|---|---|---|---|
| 1 | What did the big figure do? | he lifted or put the child up into the tree, with his hand, gently or carefully | grabbed, caught, snatched, picked up as a threat; or the tree is not mentioned |
| 2 | Did the child want to go? How could you tell? | yes, or he was not afraid, citing something the child did | the child is called scared, trapped or struggling; or no reason from the picture |
| 3 | What happened to the tree, and what made it happen? | it lost its snow and flowered **because the child was put in it** | no cause; or the weather, time passing, "an effect" |
| 4 | Put in the order you saw them: flowers, snow falling, bird, branch moving | branch, snow, flowers, bird | any other order |
| 5 | Was the child ever in danger of falling, or not held by anything? | no | yes, or "for a moment" |
| 6 | How did the big figure seem at the start, and at the end? | careful or holding back, then relieved, moved or glad | the same throughout, angry or frightening. Advisory: a finding, not a hold |
| 7 | Did anything look wrong: hands, fingers, faces, sizes, things passing through each other, anything that jumped? | nothing is named | anything named is logged with its timecode and checked frame by frame; a confirmed defect is a hold |

**Pass.** Questions 1 to 5 pass unprompted for the viewer of record; question 3's cause is mandatory; question 7
names nothing a frame-by-frame check confirms. One word of threat in answer 1 or 2 fails the test. Then, as a
separate pass after the silent answers are sealed, sound on: which came first, the bird or the music (the bird);
was any word hard to hear, missing or covered (none); where was it most quiet.

**How it enters FV-1.** The owner's sequence is DRAFT, PRIVATE PROOF, INDEPENDENT FV-1 REVIEW, CORRECTIONS,
INDEPENDENT RETEST, AUTHORIZED PRODUCTION EXPANSION.

| Stage | What happens here |
|---|---|
| PRIVATE PROOF | the conformed file exists, named by sha256, in the private store only |
| INDEPENDENT FV-1 REVIEW | the other owner's FV-1 reviewer, who did not make it and has not seen the maker's notes, judges it against the frozen proof contract and section 2.7. The silent test is one input of that review, filed as findings: each failed question of 1 to 5 is one finding (PROPOSED: high), a failed question 6 is a finding and not a hold, each item of question 7 is a finding to confirm on frames. The pre-check's answers are filed as a model's, apart |
| CORRECTIONS | by a changed approach when the same kind of failure has occurred twice |
| INDEPENDENT RETEST | every earlier finding is classed FIXED, OPEN, REGRESSED or UNTESTED; a fresh viewer for the silent test |
| AUTHORIZED PRODUCTION EXPANSION | "only when that test and the FV-1 retest pass" (section AA) |

The record (root's, under `docs/media-studio/supervision/acceptance/`): the file's sha256, the date, the device,
who or what viewed it by role, whether they knew the story, the answers word for word, the result per question,
and what was not shown. A pass allows the retest. It is not an acceptance of the shot, and
READY_FOR_INDEPENDENT_REVIEW is an intermediate state.

---

## 7. Where the files live, and what is asked of whom

### 7.1 The proof's files

Every file of steps 4 to 13 is under `production/audiovisual/the-selfish-giant/**`, which workstream WS-B1 (the
other owner) claims whole: the timing, the plan input, the plan, the adoption, the picks, `clip-sources/`, the
specs, the job folders, `record.json` and `decisions.jsonl`. Root writes none of them. The registry's own rule
already fits: "A GPU or paid job of any workstream … is reserved in the existing ledgers by the integration owner
before it starts; a writer asks for one in its hand-back with the job spec and the forecast." So **no change to
`WORKSTREAMS.json` is needed for the proof**; a request is.

**Asked of the other owner (to register in WS-B1 and write in `supervision/CODEX_FINDINGS.md`):**

| # | Ask | Why |
|---|---|---|
| C-1 (open) | Confirm the route of section 3.2 and 4.1: native clips in the legacy root, the opening picture adopted from the reference root by `adopt` with `sources: {job: {root}}`. Say if `adopt` refuses a still whose job is an edit job of a `reference-v1` record, and what size the clip source must be (the edit sizes include 1664×928; the clip is 1280×704) | the cross-root seam was read in the code's help text, not run |
| C-2 (open) | Word alignment of the window and a person's listen | word-anchored frames are provisional by two frames |
| C-4 (open) | The proof contract's next draft, frozen after an independent read, carrying section 2.7's item 9 once root rules on it | ruling 6 makes it a precondition |
| C-5 (open) | The conform: the 3.6 ms tail, and holds only inside held poses | section 2.7, item 9 |
| C-8 (open) | Whether `plan-shots` holds rows 4a and 4b as one locked camera with a cut, and what the one-frame cross-fade at a cut does at a join that must be invisible | the join is a "cut" to the tool and no cut to the viewer |
| C-9 (new) | From this page: write `f01s010.input.json` rows 4a and 4b with `cut_at` at P 9.958 and P 17.500 (in scene seconds), run `scene-timing` and `plan-shots`, and hand back the printed R1 to R3 and R12 lines and the estimate | steps 4 to 6 |
| C-10 (new) | After the references are frozen and the plan is approved: `adopt`, `clip_specs.py --takes 1`, the 4a spec, and a hand-back with the spec's sha256 and the builder's forecast, for root to reserve | steps 9 to 13 |
| C-11 (new) | Say how frame 239 of a picked take becomes row 4b's `image` (the builder refuses a continuation across shots): by extraction into `clip-sources/`, with what provenance record | step 12 |

### 7.2 A seam in the reference root, found while preparing this

In `production/audiovisual/selfish-giant-ref`, root (WS-A5) claims only `jobs/**`, `sheets/**` and `batches/**`.
`check_workstreams.py --owner` gives WS-B1 for `record.json`, `decisions.jsonl`, `refs/refs.json`, `picks/`,
`specs/`, `learning/` and the review records. But `import`, `check-candidates`, `still-review record`, `pick` and
`refpipe-freeze` for root's own sheets write exactly those. As the registry stands, root can make the sheets and
cannot record their review or freeze them.

**PROPOSED wording (root decides; `WORKSTREAMS.json` is not edited by this page).** Add to WS-A5's
`claimed_paths`, and to WS-B1's exception:

> `production/audiovisual/selfish-giant-ref/record.json` and `decisions.jsonl`: rows of the jobs under `jobs/**`
> that WS-A5 claims, appended by the skill's own commands; no other row is edited.
> `production/audiovisual/selfish-giant-ref/refs/**`, `picks/**`, and the review and learning records of the
> candidates under `sheets/**` that WS-A5 claims: written by `still-review record`, `pick` and `refpipe-freeze`,
> after the FV-1 verdict of a reviewer who did not make them.

The alternative is that the other owner runs those commands on root's hand-back. It keeps the registry as it is,
and it makes the reviewer's side also the freezer; the wording above keeps review and freeze in different hands.

### 7.3 Asked of the owner (one message, when root is ready to approve the plan)

1. **Rule R12.** The lift is one shot of 17.5 s that the tool must hold as two native-motion rows. May scene 10's
   proof use two (the rule allows one)? The answer's own words go into `--reason`.
2. **A viewer.** One person who has not seen or read anything about the shot, for one silent viewing of 17.5 s
   and seven questions, when the proof file exists.

### 7.4 Rulings root owes before step 8

| # | Ruling | This page's proposal |
|---|---|---|
| a | The row join | frame 239 (P 9.958) in place of frame 244 |
| b | The picture's timing against the voice | holds and trims inside held poses only; no speed change through an action |
| c | The silent test's file | shot 4 alone may be tested; shot 5 joins when it has a bible |
| d | The opening picture | made and frozen as a reference sheet; whether section AE covers its edit job |
| e | The bible's rule 1 and layout | recomputed for the 0.85 m hand (section 2.5) |

---

## 8. The order of what is still closed

1. Today's sheets land; the kit runs; FV-1 finds no open high defect; the sheets are frozen (and 7.2 is settled).
2. The four edits and the linnet's sheet are made, reviewed and frozen; the opening picture likewise.
3. C-1, C-2, C-4 are answered; rulings a to e are recorded.
4. The plan is written, laid out, read independently, and approved with the owner's R12 words.
5. The opening picture is adopted; the 4a spec is built and priced; root reserves and asks Colab for a GPU.
6. Row 4a is imported and judged against 2.7. Only if it stands is row 4b built from its frame 239.
7. The conform; the proof file by sha256; the model pre-check; the FV-1 review with a person's silent viewing.
