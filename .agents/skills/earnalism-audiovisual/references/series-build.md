# Series build: a book manuscript as a series of chapter films

This page is the reference for building a series from a book manuscript, one film per chapter: the terms, the style
pack the series uses and, as later tasks add them, the commands and gates that carry a chapter from paper to a release
pack held for the owner. Everything here is advisory-or-hold: nothing on this page approves, schedules, uploads, pays
or calls a service. The series commands build on [make](make.md) (`--series`), [style packs](style-packs.md) and
[sources](sources.md); the owner's decisions stay the owner's.

## Terms

- **Episode (series)** = one chapter film = an eav **film** (`film-NN`). `season.py` already maps `episodes[].film`.
- **eav `episodes`** = the 3-5 minute parts that `episodes --plan` cuts *inside* a film (gate E1-E4 stays untouched; a
  12-minute chapter film simply has 3-4 parts).
- **Title** = one eav title record for the whole book (data, not code: no title or slug literal lives in the skill).

## Documentary pack

`references/style-packs/political-history-documentary.json` (schema `eav.style-pack/1`, label "Political history
documentary") is the pack for a series about politics and public events. It is a data file in the same layout as
`history.json`; a pack cannot extend another, so every key is written out.

What it allows:

- **Pictures without people.** The prefix asks for archival maps with animated routes, period papers and documents,
  objects (a rifle, a wireless set, a briefcase), architecture and landscapes, hands and the backs of heads at a
  distance, silhouettes, instruments and timelines, in muted ochre, ink-blue and newsprint grey, in wide frames. No word
  of the `visual` block names a face, a portrait, an expression or a likeness (a test holds this); the hard gate that
  checks the pictures is `facegate --expect-no-face`.
- **Pacing.** `shot_seconds_hint` is `[5.0, 6.0]` with `cut` and `dissolve` transitions, longer pauses than `history`
  and a slower score (every mood's tempo sits below `history`'s). The hint is advice for `plan-shots`; R1 still allows
  no more than 6 s of narration per shot or Wan beat, which is why the upper bound is 6 and not the 8 s a still may hold
  with a Wan beat.
- **Classification.** `classifier.source_kinds` is `["series"]` only and its cues are political (prime minister,
  parliament, cabinet, viceroy, partition and the like), so a Maison export or a plain text source is never proposed
  this pack and `history` keeps its own sources.

What it does not do:

- **Reconstructions are labelled on screen.** Where a picture stages something that was not photographed or filmed (a
  meeting, a speech, a scene reconstructed from a written account), the film shows the label "Reconstruction" on that
  shot. A pack carries look, voices and score only, so the label is the script's and the shot plan's job, not the
  pack's, and the reviewer's plan approval checks it.
- **No price.** The pack carries no priced key (`candidates`, `wan_res`, `cap`, `usd` and the rest); pricing comes from
  the quote only.
- **No choice.** The classifier only proposes. The owner chooses the pack with `make-confirm --choose
  political-history-documentary`; nothing that depends on the pack runs or is priced before that.
