# Hosted clips: the vidIQ route for film shots (owner approval, 7 Dec 2026)

The owner approved this route in chat on 7 Dec 2026 (the design note `docs/superpowers/specs/2026-12-07-eav-hosted-clip-route-design.md`, Status APPROVED, quotes the approval once), a **deviation from [free stack](free-stack.md)** for film clips: clips made on vidIQ's hosted route may enter a film, for these models only and at these sizes only. The **terms of each model are not yet recorded**: nothing hosted is imported until the owner has read and recorded them (below). eav never calls a provider and never spends: root makes the clip in vidIQ (inside the owner's caps), writes a spec, and eav imports it by hash.

## What is allowed

| model (spec `model`) | resolution | source size | covers |
|---|---|---|---|
| `minimax-h3` | `768p` | 1344x768 | about 4.4 s |
| `veo-3.1-lite`, `veo-3.1-fast` | `720p` | 1280x720 | 8 s |

Provider is `vidIQ`. Any other hosted model, provider or resolution is refused. A hosted clip is image-to-video from the owner's **picked still** of that shot. It is for film shots only: `clip-touchup`, promos, reels and derived languages do not take hosted clips (their licence checks list only `adopt.MODEL_LICENCES`; a derived language plans its own shot or imports its own hosted clip).

## The plan: `hosted` is a per-shot motion, approved with the plan

Put `"motion": "hosted", "hosted_res": "1344x768"|"1280x720"` on a shot of the planner input (no `camera` needed, no `wan_res`). It is approved only by the ordinary `plan-shots --approve --by --reviewer`, which records `approved.hosted_shots`; `require_approved` refuses a stored plan whose hosted shots differ from that list or that has no plan hash, so adoption never edits the plan and a hand edit never adds a hosted shot. A hosted shot is **not a Wan shot**: R12 does not count it, no Colab/Modal job item may name it, it is priced in vidIQ credits (not CU), and R1/R2 hold it to the ordinary limit (6 s). It needs a picked still like any glide or static shot: the stills job, gate and pick run first. The scene state after the stills is `hosted_import` (waits on the operator). Hosted shots per film: **no limit beyond the credit caps** (root's call, 7 Dec 2026).

## The spec and the command

`eav import-hosted --root R --spec hosted.json` (0 CU, no network, never run by `orchestrate`):

```
{"schema": "eav.hosted-clips/1", "scene": "<scene id>",
 "clips": [{"shot": 1, "provider": "vidIQ", "model": "minimax-h3", "resolution": "768p", "prompt": "...",
            "start_still_sha256": "<sha256 of the picked still>", "job_id": "<vidIQ job id>", "credits": 20,
            "file": "s1.mp4", "sha256": "<sha256 of the file>", "retrieved_at": "2026-12-07T05:00:00Z",
            "key"?: "<scene>-1h", "expect_no_face"?: true}]}
```

`file` is a relative path inside the spec's own folder (no absolute path, no `..`, no symlink on the way). eav re-hashes the file, runs the gates on a hash-verified staged copy (removed afterwards) and refuses a mismatch. It then writes the same adoption record as a Wan take (`jobs/<id>/adoption.json`, an adopted `film_clips` job) and a **copy** (never a hard link) at `film_clips/<id>/clips/<key>.mp4`, which `film --shots` re-hashes against the adoption's recorded sha256 before it renders (a changed clip is refused), so `film --shots`, `qc`, `shot-score` and the face and identity gates read it through the clip path (`film.render_shot`, `film._encode_wan`). The adoption's `binding.hosted` is the receipt: provider, model, vidIQ job id, credits, prompt, start-still sha256, retrieval time, source size, **measured fps**, frames, the film frames it covers, the scale factor, the crop and the recorded terms. One clip per shot per import; a second take of a shot needs its own `key` and `clip-picks.json`.

## Rules the import enforces (all hard refusals, nothing written)

1. **Terms.** `references/hosted-terms.json` (schema `eav.hosted-terms/1`) has an entry per allowed model with `terms_version`, `read_on` (YYYY-MM-DD), `read_by` and `commercial_use`. The shipped file leaves all four null. The import refuses a model whose entry is not fully filled (a blank `read_by`, a `read_on` that is not a date or lies in the future), or whose `commercial_use` is not `true`. Only the owner fills it, after reading the provider's terms; eav and root state no provider terms.
2. **Size.** The clip's size must be the plan shot's `hosted_res` and the model's own size. The encoder scales to 2016 px wide and centre-crops to 1920x1080 (`film.CLIP_SCALE_W`): pure scale, then only that overscan is cropped (1344x768: x1.5, 48 px each side horizontally and 36 vertically; 1280x720: x1.575, 48 and 27). Any other size or aspect ratio is refused.
3. **Length and fps.** One clip must cover its shot alone plus `shotplan.CHAIN_MARGIN` frame at 24 fps, by its **measured** fps (ffprobe; not assumed): `floor(frames x 24 / fps)`. Never frozen, looped or slowed; no continuations. A clip below 23.5 fps (it would repeat frames) or above 60.5 fps is refused; a faster clip drops frames, never interpolated. A longer shot is re-planned or stays a glide.
4. **Caps (credits).** 2,640 credits per film (900 until 7 Dec 2026; raised on the owner's words for the 22-clip Bharat Chapter 1 film plus one retake of half) and 3,600 per calendar month (the UTC month of the import, read from the clock when `import-hosted` runs, never from the spec's `retrieved_at`, which is an audit value that may not be in the future; all titles), from the hosted credit ledger `<allowance ledger>.hosted-credits.json` (under the allowance ledger's lock). A vidIQ job id is counted once (a retry of the same job and clip after a crash is not refused and not counted twice; the same job with another clip is refused). A failed import takes its rows back; a ledger that is missing rows' fields, malformed or unreadable refuses every import (never counts as empty).
5. **Dollar cap.** US$10 per title applies only with the owner's `usd_per_credit` in `references/hosted-policy.json`. The owner has not given one, so the import prints, records in the adoption and in `decisions.jsonl` that the dollar check is **unchecked**; it never invents a rate.
6. **Gates, not waived by the route.** The motion gate (a failed take needs a reason in `picks/gate-overrides.json`, `{"<key>": ...}`); the face gate with `expect_face` where the plan names a character or frames a person, and `expect_no_face` (spec) for a faceless shot (override key `faces:<key>`); a **drift check** of the clip's first frame (mean difference of a 64x36 greyscale, limit 0.10) and last frame (colour-histogram distance, limit 0.45) against the start still (override key `drift:<key>`); the thresholds are uncalibrated first cuts, recorded in the receipt. The identity gate runs in `film --shots` on every clip, hosted ones included. A held clip is not imported and its credits are not counted.
7. **Start still.** `start_still_sha256` must equal the scene's picked still of that shot.

Every import writes a ledger row and one `decisions.jsonl` row (kind `hosted`, facts only: the clip keys, vidIQ job ids, model, terms version and who read them when, clip sha256 and the cap totals; authority: the route approved by the owner in chat 7 Dec 2026).

## Open

- The owner has not read or recorded the model terms (rule 1): until then every import is refused.
- The credit-to-dollar rate is not given (rule 5); the US$10 title cap is not shared with Modal in this check.
- Drift thresholds are uncalibrated (rule 6).
