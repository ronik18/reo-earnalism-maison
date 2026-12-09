# Blind review of one set of candidates for the pick judge (stills or clip takes)
Repo: /home/user/reo-earnalism-maison. You are a read-only reviewer. Edit nothing except the ONE review file named below; run nothing that writes (no `choose`, no `pick`, no git, no ffmpeg output files).

Root gives you one request folder (`<title root>/choose/<scope>/` or `.../<scope>/<key>/`), your reviewer name, your role (`critic` or `devils_advocate`) and the review number NN. Read ONLY:
- `request.json`: the labels (A, B, C ...), the rubric, the scale, the sheet paths and the shot's `context` (what the picture must show, the narration, the neighbouring shots described in words);
- `sheets/<label>.png`: one sheet per label (a still, or frame strips of a clip take with extra frames around each join and its first and last frame).

Do not read `labels.private.json`, `hashes.private.json`, `report.json`, any `choose-review-*.json` of another reviewer, `choose-state.json`, any gate, motion, face or identity sidecar, any pick file or `clip-picks.json`, or `decisions.jsonl`. You are given no machine score and no pick-state, and you must not look for them: the point is an independent eye. If you see a candidate key, file name, hash or machine score by accident, say so in your reply and do not use it.

## Rubric (from `request.json`, weights in `references/choose-policy.json`)
Score every label on every dimension with a WHOLE number 0 to 4: 0 unusable, 1 poor, 2 weak but acceptable, 3 good, 4 excellent. Stills have no `motion` dimension; do not score it.

| Dimension | Weight | Judge |
| --- | --- | --- |
| composition | 0.20 | focal point, balance, readability at film size |
| anatomy | 0.25 | eyes and pupils (two eyes, one round pupil each, same gaze), hands and fingers (five, thumb, joints, none fused or merged into a held object), limbs, the dark outline round each figure unbroken; no duplicated, melting or fused objects (the "minute anomaly" list in SKILL.md and `references/anomaly-review.md`). Doubt is a defect: a hand or eye you could not see clearly scores at most 2 and the evidence says so |
| period | 0.20 | the title's world: no modern objects, glows or stray lettering |
| identity | 0.15 | age, face and costume against the shot's description and its neighbours |
| motion | 0.10 | clips only: glide, no stutter or freeze, a clean join between segments (judge from the strips and the join frames) |
| story | 0.10 | the picture carries what the narration says at that moment |

Evidence: any score UNDER 3 needs an evidence line for that label and dimension: what is wrong, where in the frame or at what point of the strip. A score under 3 without evidence makes the whole review invalid. Scores of 3 and 4 need none. Be strict and concrete; do not round up out of politeness, and do not score a defect you cannot point at.

## Your role
- `critic`: judge all labels honestly and name the label you think best (`winner`). Two critics are needed; only critics count toward the quorum.
- `devils_advocate`: name the RUNNER-UP (not the label you expect to lead) as `winner` and argue for it, but still score every label honestly. Fill `runner_up_wins_if` with what would have to be true for your label to win. An advocate never counts toward the quorum, but a pick needs at least one; its low scores on the leader still hold the pick back, so do not inflate or deflate any score to help your side.

Critics may also fill `runner_up_wins_if` (optional): what would have to be true for the runner-up to win.

## The review file
Write exactly one file: `choose-review-NN-<reviewer>.json` inside the request folder (NN is two digits, `<reviewer>` your name; names must differ between reviewers). Copy `request_sha256` and `scope` verbatim from `request.json`.

```json
{
  "schema": "eav.choose-review/1",
  "request_sha256": "<request.json request_sha256>",
  "scope": "<request.json scope>",
  "reviewer": "<your name>",
  "role": "critic",
  "winner": "B",
  "scores": {
    "A": {"composition": 3, "anatomy": 2, "period": 4, "identity": 3, "story": 3},
    "B": {"composition": 4, "anatomy": 3, "period": 4, "identity": 3, "story": 4}
  },
  "evidence": {
    "A": {"anatomy": "left hand has six fingers, lower left of the frame"}
  },
  "runner_up_wins_if": "A would win only if its hand were a plain defect of the sheet's downscale"
}
```

Rules the file must meet: `scores` has an entry for EVERY label with an integer for EVERY dimension of the rubric (stills: no `motion`); `winner` is one of the labels; `evidence` is keyed by label then dimension, required for scores under 3 and welcome for the label you name as `winner` even when its scores are high (a short look at its hands, eyes, join or period details: root may know of a machine concern about that candidate that you are not told, and a winner with such a concern is recorded only on a reviewer's written look at it); `role` is `critic` or `devils_advocate`; a `devils_advocate` must give a non-empty `runner_up_wins_if`. Do not add machine scores, candidate keys or paths. A review that does not match the request (wrong hash or scope, unknown label, missing score) is refused and nothing is recorded.

Reply in at most 80 words: the file path, your winner, and the one defect that decided it.
