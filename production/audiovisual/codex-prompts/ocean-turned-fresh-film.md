# Codex task: make "What If the Ocean Turned Fresh Overnight?" (film 2 of the Earth series)

You are the producer, director of production and integration owner of this one film. Deliver a finished, publishable
film and its upload pack in one run, without asking me to steer it. Earnalism's first Earth film is the bar: the viewer
should feel the same series, the same care and the same finish.

**Benchmark:** Earth version 9, sha256 `862b06e0cc60e1bb45c0723c829b92d1fd618f1ab70469b47b79dd07287fcd8e` (my copy:
`private-master-v24.mp4` in Downloads). Match its experience and do not repeat its history: it took many versions
because picture faults were found only on finished masters. Version 9 also went out without the final checks. Yours
must pass them.

## 0. Read first (branch `claude/wonderful-bardeen-s9k90x`, then work on `codex/ocean-film`)
1. `AGENTS.md`, `CLAUDE.md` (standing owner rules; they bind you).
2. In `skills/earnalism-audiovisual/`: `SKILL.md`, `references/new-title-runbook.md`, `rights-first.md`,
   `review-brief-by-stage.md`, `bookends.md`, `score.md`, `reference-comparison.md`, `release-pack.md`,
   `youtube-upload.md`, `autonomy.md`. Query `references/intelligence/ledger.jsonl` by stage
   (`eav intelligence ... query`); do not load `lessons.md` whole.
3. `docs/media-studio/preproduction/backlog-20261222/what-if-1.md` (treatment).
4. Earth: `production/audiovisual/earth-stops/prove/contract-v19.json`, `master-v24/` (build tooling), `rights/`,
   `release/`, `sound/`; `docs/media-studio/flagship/earth-stops/look-spec-v1.md`;
   `docs/media-studio/direction/earth/v9-fix-list-20261226.md`.
If any of these is missing or contradicts this prompt, the standing rules win; note it and carry on.

## 1. Fixed creative
- Title: **What If the Ocean Turned Fresh Overnight?** Series playlist: **What If? Earth Explained**.
- Lane "What If"; adults; English narration; a thought experiment, not a forecast, and say so.
- First image: a loaded cargo ship at night, side on, painted load line just above flat black water; silence; the hull
  settles and the line goes under. First sentence: "At midnight the salt leaves the sea, and every ship on Earth sinks
  a little deeper." Then: "That is the harmless part. What else was the salt holding up?"
- The viewer follows one marine animal and one parcel of polar water from midnight onward.
- Acts: midnight (buoyancy) → first hour (the animal's body) → first winter (freezing and the 4 °C layer) → years (deep
  circulation) → ages (rivers bring salt back, far too slowly) → could anything do this? → the answer → the real ocean
  today → ending that gets its own picture.
- **Act 4 (deep circulation) must open on** `production/audiovisual/ocean-turned-fresh/stills/ocean-glimpse-earth-render-v1.png`
  (sha256 `fe96db37f6972bf2c0b4df8e7d2ad4c035231e00d0c420407179d97ff548fcdc`): Earth's ending already promised it.
- `ocean-first-image-v1.png` is only a candidate (AI-made, unreviewed, rights HOLD): clear it or replace it.
- Say exactly what the premise removes (the dissolved salts, not water). Where the salt goes is not modelled; label it.

## 2. Target shape
1920×1080, 24 fps, 8:30 to 9:30, about 55 to 70 shots, 1,050 to 1,200 narrated words. Narrator: ElevenLabs
"Magellan - Deep Documentary Narrator" (voice id `CJlEMfhTiz6ruIfdcWB8`), included plan credits only. Loudness -14
LUFS ±1, true peak ≤ -1 dBTP, narration-only passages ≥ -18 LUFS short-term.

Order, as on Earth: cold open and title → "The question, exactly" → the cases → "Could anything do this?" → "The
answer" → "The real ocean today" → ending → credits card (small, stylish, fully legible, on one dim plain ground) →
"Coming next: Why the Days Are Getting Longer" (a still that film will really use; make and file it) → the approved
Earnalism logo video, unchanged → like and subscribe. Small emblem watermark top right for the whole film (112 px,
48 px margin), never over any text. YouTube chapters for each part.

## 3. Script and facts
- Every factual sentence gets a claim id and class, mapped to a source you opened (as R-A1, R-A2). No number or
  timescale is spoken or shown without one. Die-off scale, oxygen, climate, re-salting time and any sea-level change
  are unverified in the treatment: verify from peer-reviewed or agency sources or leave them out.
- Recompute derived figures by script (e.g. a 10 m draught sits about 25 cm deeper).
- Do not over-generalise biology: some species tolerate both waters.
- A fresh agent who did not write it checks every claim against the sources before narration is recorded.

## 4. Picture rules (each one was a real Earth fault; make them lints where code can)
Text
- Cap height ≥ 40 px where space allows, never under 30 px; readable on a 390 px wide phone screen.
- Every line fully visible for at least max(2.0 s, words ÷ 3 + 1 s). Readable from its first frames, never dim.
- A box appears with all its words: never empty, half filled or showing only a heading.
- White on a solid pill; no grey text on faint pills. No crowding against credits.
Diagrams and labels
- Every arrow, colour and shape has a one-word key from its first frame. No unlabelled glowing blocks.
- A label does not carry across a match cut onto something it does not describe. A schematic drawn over a real or
  rendered picture must not read as a claim about it. A rotation ring lies in the body's plane, not facing the viewer.
- A schematic must not look like a different object. Sizes "not to scale" are labelled; true ratios stay true.
- Animals and ship: freeze reference sheets first; check anatomy; no gore; nothing morphs or changes identity.
Composition and pace
- Subjects large in frame; no tiny object in an empty frame. Dimmed backgrounds are clearly dim.
- Match the size and framing across a continuing cut.
- Nothing on screen unchanged for more than 6 s. No text statement left beside a slow picture: build a picture that
  shows the idea, and give the closing argument its own.
- Vary layouts: no layout template on more than 3 shots in a row (Earth's middle felt repetitive).
- The sea or a body of water is large in frame on at least 35% of all frames; measure it on the master.
Truth
- Nothing generated or drawn is presented as a photograph, record or measurement. Designed underwater sound is not a
  recording of the scenario. No disclaimers beyond what law, platform, licence or the contract need.

## 5. Sound
Calm narration. Original or licensed score following `score.md`: a hook in the first 15 s, a lift at each turn, up in
the pauses, always behind the voice. A hydrophone-style bed that thins act by act until the sea goes quiet: that
silence is the film's strongest effect. Verify takes with two recognisers (word error ≤ 3%).

## 6. Rights and money
- Register and clear every outside file, font, sound and model **before** rendering with it: agency or maker source,
  licence evidence, `commercial_use: "yes"`. Unclear means replaced. Credit lines come from the ledger.
- No new spend, purchase, subscription, top-up or overage. Free local work first; included ElevenLabs credits; GPU
  only by the standing route (six Colab tries, then RunPod inside the existing managed-GPU cap, balance read first and
  worst case reserved in the one ledger); Gemini review inside the existing US$8 soft / US$10 hard month limits, one
  ledger. If something will not fit, design the shot another way.
- Never write keys, balances or private paths into the repository (it is public).

## 7. Production order. Do not pass a gate with an open high finding.
- **G0 Preflight:** tools, `eav` tests, ≥ 15 GB free, narration access; claim the Ocean paths in
  `docs/media-studio/WORKSTREAMS.json`; list what exists and reuse it.
- **G1 Script + evidence dossier** → independent fact check → freeze script.
- **G2 Contract v1:** derived from Earth contract v19: same scorecard (total ≥ 90, every dimension ≥ 80%), same hard
  gates, the rules in section 4, rights and release rows. Independent read, then freeze. Never loosen it afterwards.
- **G3 Narration and timing**, captions from the final audio.
- **G4 Full-length animatic** with the real narration and every text box at final size and timing, placeholder art
  allowed. Run the lints (text size, reading time, empty boxes, watermark overlap, 6 s static, keys, layout runs). A
  fresh reviewer checks its frame sequences in film order. Fix all of it here. **No final render before this passes.**
- **G5 Look:** frozen reference sheets and three benchmark frames compared attribute by attribute with Earth v9.
- **G6 Shots** in parallel lanes, one per act group, exclusive files. Prefer deterministic renders (about half or
  more); generated stills or motion only where they beat a render. Each maker self-checks phone-size frames; a fresh
  agent accepts or sends back each clip.
- **G7 All clips in film order** by one fresh reviewer: joins, size jumps, carried labels, repetition. Fix every
  finding in one batch.
- **G8 Master build** with release checks: watermark never over text, sound meters, full decode, subject share.
- **G9 Whole-film review** by someone who made nothing, plus Gemini picture and sound requests. Fix all findings in
  one batch, retest once. If the same fault fails twice, change the method.
- **G10 Release pack** (start at G1, not at the end): rights ledger, disclosure, narration verification, publication
  records bound to the final sha256; title options; description (credits from the ledger, sources, what is
  illustrative, chapters); tags; `.srt`; three 1280×720 thumbnails (ship with old and new waterline; split sea, salt
  side alive and fresh side empty; spoon lifting salt from the ocean); two Shorts with covers; playlist, one card, one
  quiz (times as M:SS:FF); upload instructions.
- **G11 Verdict:** PUBLISH or DO NOT PUBLISH, naming what was checked, by what, and what nobody checked. Never claim
  you watched or heard what you did not.

## 8. How to work
- Decide creative and technical questions yourself and log them in the title's `decisions.jsonl`. Stop and ask me
  only for: money beyond the limits, a rights fact only I know, publication, or a sign-in I must do.
- Do not ask me to review, listen, watch or pick. No maker approves their own work.
- Scripts for deterministic work, a cheaper model for routine checks, your strongest for script, direction, hard
  faults and independent review. At most four makers at once.
- Reuse the Earth tooling, but parameterise it. Never blind-replace version or title strings in data files (that broke
  Earth's row paths). Commit at every gate; keep media in private storage, not git; never force-push.
- Do not edit the canonical skill; write proposed lessons to `production/audiovisual/ocean-turned-fresh/lessons-proposed.md`.
- **My grant for this film only:** you are its integration owner and may write its Gemini review entries in the one
  shared ledger yourself while the Claude session is unavailable.
- You may upload as **Private** and read YouTube's Checks once the verdict is PUBLISH. Never make it Public.

## 9. Report once, at the end
A short table: file and sha256, duration, score by dimension, open findings, not checked, spend used (no balances),
upload pack paths, and the one thing I do next.
