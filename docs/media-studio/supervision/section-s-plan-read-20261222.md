# Section S plan read, 22 December 2026 (Thakurda V2, f01s008 shot 4)

Independent literary and paper-edit read of the regenerated proposal at commit
`9f44b1b28588916e62cd2c52ad1fe71dac2cdc69`, folder `production/audiovisual/thakurda/proposals/section-s-20261222/`.
The reviewer made none of it. Read-only, no paid call. This is not media acceptance, and it is one of the two
approvals the run needs.

## Verdict

| Item | Hash read | Verdict |
|---|---|---|
| A, neighbour | `80dd0ef4c8a78c983d06cc0da968392069d7b7d4f7a623f046adfe644b8e029a` | **APPROVE WITH NAMED FIXES** (F1) |
| B, principal | `320c2cffad65b051aef4b3c63eefc799d5df95940b21c5d1c930538d8249a72d` | **APPROVE WITH NAMED FIXES** (F2) |
| Overall | | **APPROVE WITH NAMED FIXES; do not build on the two hashes above** |

The approval attaches to the corrected items only, whose canonical hashes, computed here with the repository's own
`section_s_item_sha256`, are:

- A corrected: `89f43c78366f374b34cce54fd73212f0526fe2ad5da351888e7ffb4e025952f6`
- B corrected: `375f14510a9d7a9172ea9f5288cb50eae136cd328518a9f81cdecad440b3837e`

If the corrected spec gives any other hash, this approval does not cover it. The plans need no change: the fixes touch
only the job's closing sentences and the negatives, not shot 4's subject.

**I passed these prompts on 18 December and did not raise the point below. That was a miss.** It came out only when I
set the prompts beside the earlier rounds' prompts and results.

## Hashes checked

Recomputed and equal to what is stated: `edit.UNAPPROVED.json` `1cc0bad5…5829`, `review.json` `78dd4ae8…cac7`,
`geometry.patch` `c5406743…7cf6`, `README.md` `6e48b419…a14f`, plan A `f302d2f7…71cf`, plan B `865b2257…7b70`, plan
digest `1436cd19…2ae9`, both item hashes, and the three frozen sheets against `refs/refs.json` and the local files
(`97fe4147…`, `a48d434b…`, `0b7f0e29…`). The crop's decoded pixels (`aff4898d…`, 265×320) reproduce exactly from the frozen sheet.

## 1. The six corrections

"Present" means the substance is there; the proposal paraphrases my sentences rather than copying them.

| # | Correction | Result |
|---|---|---|
| 1 | He speaks, not "attends" | Present: "mouth open mid-speech as he addresses Kailas babu seated off screen" |
| 2 | Eyeline written out | Present: "looking screen-right and slightly up" (B: "screen-left and slightly down") |
| 3 | "short grey hair", "about 45" | Present, exact |
| 4 | Relabel as plan choices | Present: `plan_choice_not_source_fact` and the fidelity notes in both plans |
| 5 | Rename the self-check schema | Present: `eav.implementer-paper-self-check/1`, status "not root or independent approval" |
| 6 | Name the principal's reaction as the paired alternative, criteria first | Present; criteria file `9aba910a…fa9a` is unchanged |

None is weakened or missing.

## 2. The items as the job would carry them

Settings, both: 1344×768, 40 steps, CFG 4.0, seed 1788442679, one candidate. The section S cell uses that size directly
and refuses any other. The prompts and negatives are byte-identical to the 18 December ones; only the size changed.

**Treatment.** Both describe what the owner authorised.

**Faithfulness.** The moment is "পাড়ার লোকে তাঁহাকে ঠাকুর্দ্দামশাই বলিত". The source names no individual, and both
plans say the single face is a plan choice. No event or words are added.

### The defect: daylight and picture roles

1. **The closing sentence works against daylight.** Both prompts end "preserve the reference illustration line, palette
   and identity cues". The references' palette is night: the crop has a dark door behind the head, the room plate has a
   lit candle and a black window, and the principal's sheet is a candle-lit street. Only "in plain bright daylight" and
   two or three negative words oppose it.
2. **This failure has already happened on this plate.** Round 2a asked for "plain bright daylight" with "night, dark
   window, lit candle" in the negative, and both stills came back with a black window (`2c70e10b`, `d301a3ac`, both
   HIGH for light). From round 3 the prompt said "bright blue daytime sky between its bars", and every shot 4 still
   since has a daylight window. Item B drops that phrase.
3. **The pictures have no stated role.** Earlier prompts said "Picture 1 is the room", "picture 2 is the man". The
   pipeline labels its inputs that way, but these prompts never use the labels.
4. **A has no background at all**, and the crop faces **screen-left** while the prompt asks for screen-right. The model
   must turn the head without being told that this is a change from its input.

Criterion 2 rejects a night window or a frame mean L* below 65 (the crop measures about 40), and there is no second
run. So this is a fix before the build, not advice.

### F1. Item A, exact text

In `instruction`, replace the final sentence "Exactly one visible face; preserve the reference illustration line,
palette and identity cues." with:

> Picture 1 is this man: keep his face, short grey hair, black moustache and costume exactly as in Picture 1, but his head is turned to look screen-right. Behind him is only the plain whitewashed wall of a room in daylight. Exactly one visible face; hands stay out of frame. Keep the illustration line of Picture 1.

Append to `negative`:

> , night, dark background, dark doorway, looking screen-left, malformed hands

### F2. Item B, exact text

Replace the same final sentence with:

> Picture 1 is his room and Picture 2 is this man: keep his face, hair, moustache and costume exactly as in Picture 2. Behind him are the whitewashed wall and the iron-barred window of Picture 1, with bright blue daytime sky between its bars. Exactly one visible face; hands stay out of frame. Keep the illustration line of Picture 1.

Append to `negative`:

> , night, dark window, malformed hands

Lengths are 721 and 780 characters (limit 900), and neither trips the house-style conflict list.

### Known failures

| Failure | A | B |
|---|---|---|
| Identity drift | Better guarded than before: one man's crop replaces the three-man sheet that includes the black-haired man. Untested. Main risks are the turn and a 265×320 source | Low: single stills of the principal have kept his identity |
| Second old man | Low: one figure in the source. His name is in the prompt, guarded by "off screen" and "one visible face" | Low: the plate is empty and the sheet shows one man |
| Black-haired young man | In the negative, and gone from the conditioning | In the negative, not in the conditioning |

### Who is on screen in shots 3, 4 and 5

- Shot 3 (`0e202be7`): the young black-haired man and the elder with grey-white hair. The man of item A is **not** there.
- Shot 5 (`669dbc9d`): the principal, and five men from behind, every head white. No black-haired man.
- The repair worker is right: shot 5 loses the young man of shot 3. **Neither treatment breaks this further, and neither
  repairs it.** It is a shot 5 defect and stays open there.
- A brings in a third neighbour, whom shot 5 does not show recognisably either. The source's "neighbourhood" allows
  it. Whether a viewer reads him as one more neighbour is for the 3→4→5 strip.
- B puts the principal between the two group shots, so the change of cast is less directly compared. It masks the
  defect; it does not cure it.

### Geometry

The size change is handled safely. The cover fit trims 12 native rows, and the planned move shows about 734 rows at the
start and 708 at the end. A head-and-shoulders or waist-up figure fits. "Hands stay out of frame" removes the one part
the wide frame could cut. No packet belongs in shot 4; it is the elder's, in shot 7. Neither prompt asks for headroom,
so face height is measured on the native, first and last frames, as the restated criteria say.

## 3. Free reuse and continuity checks

Done, but incomplete. `review.json` lists ten pictures with reasons, and its observations agree with what I see. It
lists only one of the **eight** existing shot 4 stills. I viewed the other seven, and none qualifies:

| Still | Why not |
|---|---|
| `e8f3d7bb`, `c9c0069d` | Outdoors; the principal is missing |
| `2c70e10b`, `d301a3ac` | The principal is missing; black window |
| `65999a18` | Nearest to A: grey hair, right moustache, chadar and eyeline, speaking. But the back of his head is cut by the frame, any wide crop that holds his head also holds the principal, his hair measures L* about 44 against the required 45, and a crop would not be native |
| `41c33cb1`, `be1f8d39` | Black-haired neighbour |

For B I also viewed the stills of shots 1, 7 and 8. The nearest is the principal in shot 7 (`85995263`): right eyeline
and daylight, but the usable area is a small enlarged crop of a held picture, with an open-mouthed smile.

Codex's conclusion, that no existing picture qualifies, is **confirmed**. **F3 (record only):** add these seven rows to
the reuse table.

## 4. The restated criteria

File: `docs/media-studio/direction/thakurda/section-s-criteria-1344x768-20261222.md`, sha256
`ed967c2de13ba03fd9f67f7423d18bf07e8cf55454973540cc791a2d77d3ab14`.

**Accepted.** The only number replaced is the picture size. The other changes are stricter: the paste test takes the
highest of several placements at the same 0.85, and face height must hold on three frames. Strictly it is therefore a
size change plus tighter readings, not size alone. Nothing is loosened.

On the question it leaves open: the 0.85 limit should bind for the principal's sheet and be reported only for the room
plate. B is built on that plate, and the original sentence covered neither. The reviewer must still look at the figure
and seat for a pasted or untouched region.

The measuring script should be tried on an existing still before the run, so that no reading is chosen afterwards.

## 5. A real choice?

Yes. The two differ in person, source picture, framing, eyeline and dramatic job (the address against its reception).
The shared seed does not make them two tries at one idea. If both pass, the earlier rule stands: superior treatment
first, and the neighbour on a tie, because B sits close to shot 8's pleased beat.

## 6. What must stop the run

1. **Either item built with its present hash.** Apply F1 and F2 first.
2. **The crop file is not in the commit or in this checkout.** The build needs the PNG with sha256 `014e6dd9…6aeb7` at
   the path the spec names. I could verify its pixels, not its bytes.
3. **`geometry.patch` must not be applied.** The work branch already holds 1344×768; the patch was cut from an older base.
4. `plan_approvals` is empty, so a build refuses. Root's own approval must bind the same corrected hashes.
5. The forecast is marked provisional and nothing is reserved. Live listing and the reservation remain root's and Codex's.

## What I could not establish

- Whether the model will turn and relight the man in A and keep him the same man. No existing still tests this crop alone.
- Whether F1 and F2 will work. The sky phrase has a record on this plate; the rest is reasoned from the earlier rounds.
- The 35 model file hashes and the pinned revision (no network check was made), and the live listing.
- Anything about motion, sound or the finished cut.
