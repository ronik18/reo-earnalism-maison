# eav hosted-clip route (design note for owner approval)

Date: 7 December 2026. Status: APPROVED 2026-12-07. The owner wrote in chat on 7 Dec 2026: "Approve the hosted-clip design note and proceed." (the one place the sentence is quoted; code and decisions rows cite only that the route was approved in chat on that date). The decisions and the terms record below are as approved; the terms are still open. Skill: `skills/earnalism-audiovisual` (mirrored in `.agents/skills/earnalism-audiovisual`). File and line references are to the repository at the time of writing.

## Why

You approved hosted routing as caps: 900 vidIQ credits per film, 3,600 per month, within the US$10-per-title cap (as reported to me; the repository's `decisions.jsonl` records only the 6 Dec pilot and says routing "needs the owner's approval of a design doc", `production/audiovisual/thakurda/decisions.jsonl` line 42). The scene-1 pilot made 14 MiniMax H3 clips for 400 credits and they passed the integrity review. But `eav adopt` refuses them, so nothing hosted can enter a film with receipts. This note proposes the smallest change that lets it, without weakening any gate.

## What blocks adoption today (each checked in code)

1. **Plan motion.** `_adopt_clips` (`software/eav/cli.py:10739`) refuses any shot whose approved plan motion is not `wan` (line 10744-10745). Thakurda shots f01s001-5, 8, 9, 10, 13 are `glide` stills. Motion values are only `wan|glide|static` (`software/eav/shotplan.py:46`).
2. **Resolution.** `shotplan.WAN_RES = ("1280x704", "896x512")` (`shotplan.py:47`); a Wan shot needs one of them (`shotplan.py:258-259`) and adoption compares each take's size to the plan's `wan_res` (`cli.py:10767-10770`). Hosted clips are 1344x768 (MiniMax) and 1280x720 (Veo): both refused.
3. **Source job.** A clip must come from a `film_clips` or `clip_touchup` job (`cli.py:10751-10754`) with a COMPLETE outputs manifest of schema `earnalism.audiovisual-outputs.v1`, a matching `inputs.zip` hash and a recorded outputs hash per file (`software/eav/adopt.py:181-201`). The pilot `manifest.json` has schema `pilot.hosted-scene1/1`, job ids, credits and file names only: no hashes, no prompts, no retrieval time, no `inputs.zip`.
4. **Licence.** An adopted job's model must be in `MODEL_LICENCES` (`adopt.py:27`, enforced `adopt.py:98-100`); MiniMax, vidIQ and Veo are not, and `references/model-licences.md` has no entry for them. Also, `references/free-stack.md:38` lists paid generators, Veo among them, as forbidden, and line 51 says changing the stack is a design deviation needing your approval. This note is that request.

## Proposed design

| # | Proposal | Who decides |
|---|---|---|
| 1 | **New job kind `hosted_clips`, imported by hash.** `eav import-hosted --spec hosted.json` reads a spec listing, per clip: provider (vidIQ), model, resolution, prompt, start-still sha256, vidIQ job id, credits, file, sha256, `retrieved_at`. eav re-hashes each file and refuses a mismatch, then writes the same kind of adoption record and `clips/<key>.mp4` copy that Wan clips get (provenance, sha256 receipt). Root runs the vidIQ call; eav never calls the provider. | my call |
| 2 | **Owner-approved `hosted` per shot.** Add `hosted` to the plan motion values, as a per-shot choice set in the planner input and approved only through the existing `plan-shots --approve --by --reviewer`. The adopt step never edits the approved plan (R11, `shotplan.py` `require_approved`). A hosted shot renders through the existing clip path (`film._encode_wan`, `film.py:566`). R12's Wan-shot limit (`shotplan.py:360`, `cli.py:220-226`) would not count hosted shots; instead a hosted-shots-per-film limit is set by your credit caps. | adding the value: needs your decision; limit size: needs your decision |
| 3 | **Sizes.** Keep `WAN_RES` unchanged. Add a separate `HOSTED_RES = (1344x768, 1280x720)`. No crop at import. The existing encoder already scales a clip to 2016 px wide and centre-crops to the 1920x1080 canvas (`film.py:566-577`, canvas `film.py:479`); for 1344x768 that is a 1.5x scale and about 4.8% trimmed per side horizontally and 3.1% vertically. The receipt records source size, scale factor and the crop. Rule: pure scale to the canvas, then crop only that overscan; anything with a different aspect ratio is refused. | my call |
| 4 | **Same gates, unchanged.** Motion gate (recorded verdict hashed, else gated on adoption, as at `cli.py:10771-10775`); face gate with `--expect-no-face` for faceless shots (`facegate.py:616-673`, `cli.py:6584`) and `expect_face` where the plan names a character (`cli.py:6300`); identity gate for characters; and a **drift check** between the hosted clip and its start still (first and last frame against the approved still), as in the pilot where shot 14 drifted on faces (that finding is not in the repository: unverified). A failed gate holds that clip; it is never waived by the route. | my call |
| 5 | **Credit accounting.** Each import adds a ledger row (credits, job id, film, month) and one `decisions.jsonl` row. The import refuses a clip that would push the film past 900 credits or the month past 3,600, and the dollar equivalent past US$10 for the title. The vidIQ credit-to-dollar rate must be a figure you give (unverified; I do not know it). | caps: yours; wiring: my call |
| 6 | **Licence and terms record.** A `hosted_models` entry per model (MiniMax H3, Veo 3.1 Lite/Fast) in `model-licences.md` and in adoption, holding the terms version, read date and who read them. Adoption refuses a hosted model with no recorded terms. I have not read these terms and will not state them. | OPEN: needs your decision |
| 7 | **Shots longer than one clip.** A hosted clip must cover its shot on its own (about 4.4 s for MiniMax, 8 s for Veo) plus the one-frame margin (`shotplan.CHAIN_MARGIN`, `cli.py:10782`). No freezing, looping or slowing; a longer shot is re-planned or stays a glide. Continuations from a last frame are out of scope for v1. Source frame rate (24 fps assumed by the encoder, `film.py:567`) must be measured and recorded: unverified. | my call |

## Out of scope

No generation inside eav; no new provider or plan; no spending in eav code; no change to the Wan/Colab route, any gate threshold, or the publication policy; no automatic switching of any existing glide shot to hosted.

## Cost and effort

Roughly 1.5 working days for one agent, with review.

- `software/eav/shotplan.py`: `hosted` motion, `HOSTED_RES`, validation, hosted limit. `software/eav/adopt.py`: hosted source, terms check. `software/eav/cli.py`: `import-hosted` command, `_adopt_clips` accepting `hosted` shots, budget checks, decisions row. `software/eav/film.py` and `qc.py`: route a `hosted` shot through the clip path and gates; small edits (about 10 other modules name `"wan"` and need a check: `filmestimate.py`, `colab_jobs.py`, `langedit.py`, `makequote.py`, `scenevoice.py`, `retention.py`, `rubric.py`, `shotscore.py`, `film_quality.py`).
- Tests: new cases in `tests/test_adopt.py` and `tests/test_shotplan.py` (hash mismatch refused, wrong aspect refused, over-cap refused, unapproved `hosted` refused, missing terms refused, gates still failing a bad clip), plus one end-to-end test with a synthetic clip. No network, no provider call in any test.
- Docs: new `references/hosted-clips.md` holds all the rules. `SKILL.md` is 259 lines of the 260 limit, so it gets at most a one-line pointer, and only if it fits; otherwise `references/film-recipe.md` carries the pointer. `references/model-licences.md` and `free-stack.md` get the owner-approved wording after your decision.
- Mirror: `.agents/skills/earnalism-audiovisual` is a real copy of the skill (not a symlink) and must be synced in the same commit.

## Open questions for you (most important first)

1. Do you approve adding hosted clips to the film route at all, as a deviation from `free-stack.md:38` (paid generators, Veo named), and for which models?
2. Will you read and record the MiniMax, vidIQ and Veo terms (commercial use of outputs, attribution, retention) and give me the version and date? Nothing hosted can be adopted until you do.
3. What is the vidIQ credit-to-dollar rate you want counted against the US$10 title cap, and is it per title or does it share the cap with Modal?
4. Should `hosted` be a plan motion you approve per shot (proposed), or a per-scene switch?
5. How many hosted shots per film are allowed, alongside the credit caps?

## Approvals needed

- [ ] Deviation: paid hosted generators permitted for film clips (free-stack Forbidden list and R12 baseline)
- [ ] Models allowed: MiniMax H3 768p, Veo 3.1 Lite/Fast 720p (strike any not wanted)
- [ ] Terms for each model read and recorded by you (version, date)
- [ ] `hosted` as a new plan motion, approved per shot through the existing plan approval
- [ ] Credit-to-dollar rate and the 900 / 3,600 / US$10 caps confirmed as hard refusals in the import
- [ ] Hosted-shots-per-film limit
- [ ] Scale-and-centre-crop rule (pure scale to 1920x1080, overscan crop only, other aspect ratios refused)
- [ ] Go-ahead to implement (about 1.5 days) and to sync the `.agents` mirror
