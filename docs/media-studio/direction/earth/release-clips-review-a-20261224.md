# Earth: the re-built composite clips for release, group A (24 December 2026)

**27 of 27 ACCEPT AS CLIP. None sent back. No High or Medium finding; one Low is open (shot 16).**
These are clip verdicts, not acceptance of the film or of any reference row. Watching in real time: UNTESTED.
Sound: UNTESTED.

Reviewer: a model, claude-sonnet-5-6. It made none of these clips and read no maker fix note or sidecar note.
It read the rows of `production/audiovisual/earth-stops/master-v15/inputs/picture-fixes.json` (the `pending`
list, folder `composite-master-v15b`), contract v9, the direction plan and release-pack rule 8.

## Verdicts

| Shot | sha256 | Verdict |
|---|---|---|
| 1 | 0d6acd75cbdbe642f0e04a0634761e3d61330f932080b4132167481394538642 | ACCEPT AS CLIP |
| 2 | dc0230ebdf7c3f1b7e000186ff6252f8264cf11bc4b44a9fb84555455d048f4a | ACCEPT AS CLIP |
| 3 | 70a881eefe8a6ed9860992edd525842a270cf95ba3d7d16772ea9528d4903647 | ACCEPT AS CLIP |
| 4 | 14ef47749e82f900054877782274f76ba39b960ea5e07a8c2a5512fbba8a7d1d | ACCEPT AS CLIP |
| 5 | 8d3c9056bf58a88f8059aeaa534de30db2199e51ff56256532430720753772c9 | ACCEPT AS CLIP |
| 8 | 0f9d59242eb35d6a149483cc423270099113ee17d2c8732fcc7f2ce8ae300520 | ACCEPT AS CLIP |
| 13 | da96ad947a54a4dfef9b34bc4f44e07b104ce643db21510d4135da63b295a268 | ACCEPT AS CLIP |
| 15 | 5b155e6a7ac1ca1c04cf64c83c49ddc67c905bbc7768214891d63f7ebf157ea8 | ACCEPT AS CLIP |
| 16 | af2fcf10c356674f826af0f78f1d696fb31d3410b5afa616f9ebc8466d1d5904 | ACCEPT AS CLIP |
| 18 | 95ce721e7aeda36d882a7a7dccfb00dc499c79cea487c065e765fcdb8e096fed | ACCEPT AS CLIP |
| 19 | 17c313fb3c1ba68f4f38a061a5fc59451d0cacf2e4889766d27fd866195f78dd | ACCEPT AS CLIP |
| 23 | 4a9040802e5e9365621f6bf134817b96747ec5ea8159fda957c2015ed207428d | ACCEPT AS CLIP |
| 26 | b62c83edf4eb285fe21e1feee2b419d888e48c36d1c6ec9a1ea65dc363ca6b31 | ACCEPT AS CLIP |
| 29 | 38aa6adaf4fbe5ecafb8b280a6a079255207042cf905071a0e6915900f52ec09 | ACCEPT AS CLIP |
| 36 | 8fe3accbd4bb335a0cce0e6dbe89f0459f74c7ed73dbaa51cb94efb2c714e098 | ACCEPT AS CLIP |
| 40 | 16732df2da8b9df7876c03352bab72e2a53c194c4b73669ce480cbf880cb2305 | ACCEPT AS CLIP |
| 42 | d8728d3e7e1db4fb6b6d3b1b2202529a40bece5842ad78ba9eb759cb53dcfd6a | ACCEPT AS CLIP |
| 43 | 4fba5f8f14ec74a2a57ce96e5a9aa19924b29d228a08b2eaf72b2b8937b0c5a8 | ACCEPT AS CLIP |
| 45 | 6b3cb5e997e1e0cf4ea60d9644993e8a0677eaa25d8db4ead54ade853b63852a | ACCEPT AS CLIP |
| 46 | c7fee9520e6ded2235a030b9772f728b2411b6462139ac2b0c6ab67bba603241 | ACCEPT AS CLIP |
| 49 | 1954700eb23072f1c3ce0f33a4a9389a99a5980bc4c7a0bc5db14de9247f1bbe | ACCEPT AS CLIP |
| 50 | 4c947cc67489cd5861d6045ac0ab62b4b662d0aa6240a97d222ad111951b6259 | ACCEPT AS CLIP |
| 54 | bfc17ff33bf8df96cd0e5c24269c083ed363459e283ea2d18c10de3cca730687 | ACCEPT AS CLIP |
| 56 | 772318cadfd605b6e912feafc4fa9892d9231c74466e54cc9f2f877efe910ef3 | ACCEPT AS CLIP |
| 57 | 555631809333a6db0c3253a437d154c49c668c0a7df7a2111c31d4b2068a078b | ACCEPT AS CLIP |
| 59 | 20e51c982425a37c9fc1735116ab95a6ce2b0f47f6b939e6605d4214eb96b659 | ACCEPT AS CLIP |
| 65 | 0c10e3aa8bbfee80f0fcc6bd1dfab2ce42beafac6548cee8c3bd1d3f8d6e67df | ACCEPT AS CLIP |

## Checked

- All 27 files hash to the sha256 of their rows.
- Every frame decoded. Frame counts equal the rows and the replaced clips. No decode error. Near-black frames are
  the composition itself or the closing fade, and no corrupt frame was seen in the samples.
- Every frame compared with the replaced clip. Apart from shot 65, pixels differing by more than 24 of 255 lie only
  where text was removed or changed (and, on shot 8, the chart leader). The one exception is a few pixels on 8 frames
  of shot 18. So picture, motion and held frames carry over from the replaced clips; their earlier findings were not
  re-judged.
- Seven frames of each shot looked at against the replaced clip; fine text at 1920 x 1080; one frame of each at
  390 px wide.
- No text found under the top-right watermark box on any frame (`filmcheck` text-frame check). No text clipped or
  overlapped in the frames looked at.
- Contract label items for these shots are on screen: the case or `Today` tags; `time-lapse: about 1,400 times real
  speed` (1, 59); `rendered from satellite data, not a photograph` (59); `Earth held still for the question` (3, not
  on 4); `ground: stopped`, `air and sea: still moving east` and the `schematic` inset (2); `air, illustrative` (5); the chart's axis, unit and three markers (8); `Not modelled` panels (13, 29);
  `schematic, not to scale` (16, 18) and the radii (16); `faster than rock can flow (...)` and `relative to the land`
  (19); `night side lightened` (18); `today's clouds, for place only` (23, 56); the composite label and `today's
  lights, for place only` (26, 29, 40); the field title, question and `spin: none` (36, no cloud layer so no cloud caption); the shot 40 lower-third words; `Not answered` (42); the tide, satellite and
  recap labels (43 to 57).
- Shot 8: the leader now runs from "cosine of latitude" to the curve, with its dot on the curve (V15-01 fixed).
- Shot 65: the five credit strings match contract v9 (es15) word for word, larger than before, all inside the frame.

## Findings

Times are film times, start frame / 24.

| Id | Shot, time | Severity | Status | Finding |
|---|---|---|---|---|
| A-01 | 16, by 2:07, to 2:18 | Low | OPEN | A thin grey rule (x 1487 to 1820, y about 700) is left under "schematic, not to scale". In the replaced clip it separated that caption from the basis credit now removed; alone it reads as a stray underline. It covers no text and drops no contract item, so the clip is accepted. Remove it at the next rebuild of this shot. |
| A-02 | 1, 2, 3, and 65 (before the card) | Info | OPEN, root's call | Shots 1, 2 and 65 still carry a "rendered from satellite data ..." credit, and shot 3 "stars invented". No contract v9 row asks for them on these shots, so rule 8 would allow their removal. They are truthful. |
| A-03 | 19 (2:41), 26, 29, 40 | Info | Noted | "night side lightened" is gone. Contract v9 asks for it on shot 18 (es04) and shot 27 (es06) only; the direction plan (v4 amendment 6, item 4) had listed it on 19, 26 and 29 as well. Shot 19 shows the same lifted plate as 18: if "where it is (shot 18)" is read to cover every shot with the lift, 19 needs the line back. |
| A-04 | 65 (8:49) | Info | Noted | The owner's section BD asks for the credits card at a smaller size; this card is larger than the one it replaces, as this round intended. "(eol.jsc.nasa.gov)." stands on a line of its own. |
| A-05 | small captions, all composite shots | Info | Not changed | At 390 px the small grey captions are very small. Their size is the same as in the replaced clips. |

## Replaced clips compared (first 12 of the sha256)

Those not on disk were read from the media store, read-only, and hashed to their manifest entries first.

- `composite-master-v11`: 1 (`b0e5b991e13f`), 3 (`64a46cf16726`), 16 (`c98dc6383f7f`), 36 (`34b6a3139c0e`), 42 (`fbe24cfbbc5c`), 45 (`77d7fb28ebec`), 46 (`80b020291713`), 49 (`f9911e46c33d`), 56 (`8a08e3eb122a`), 57 (`0c127180b1c6`), 59 (`5f37015d5325`)
- `composite-master-v14`: 13 (`199ff9dff36e`), 43 (`63d6af077aac`), 50 (`b36ff57a48c3`), 65 (`6ac80d7f36d7`)
- `composite-master-v15`: 8 (`34896fcb2d6b`), 26 (`3f382ced9d01`), 29 (`1075d0942032`), 40 (`833ddb4409ea`)
- `composite-master-v7-fv1`: 18 (`66acf72b1183`), 54 (`4474b8543321`)
- `composite-master-v7-fv2`: 19 (`861a1a0e6ae4`)
- `composite-moving-mv2-shot05-r2`: 5 (`b018d7b6775c`)
- `composite-openend-r2`: 2 (`c01c4799347f`), 4 (`e2288605ce67`)
- `composite-packageC-r4`: 15 (`2a04553ea8cd`)
- `composite-rollout-r3`: 23 (`54d6032d3394`)

## Not inspected

Real-time playback, sound, narration sync, cuts between shots, the assembled master with its watermark and captions,
the platform encode, shot 27 and every other shot outside this group, reference rows, rights, and the science of the
figures (unchanged words were not re-verified). Timing rules (for example when the shot 3 caption comes on) were not
re-measured. A label could fade between the frames looked at; the frame comparison limits this to the places where
text was removed or changed.
