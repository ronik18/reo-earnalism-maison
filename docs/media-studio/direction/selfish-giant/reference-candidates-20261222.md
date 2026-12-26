# The Selfish Giant: reference sheet candidates, 22 December 2026

Written by the maker (the design agent of the coordinating session, workstream WS-A5), for an independent reviewer.
The maker accepts nothing here. This page is direction and a record: it freezes nothing, approves nothing,
authorises no generation and no spending, and is not a rights clearance.

**Result in one line: there is no candidate to review. Every subject is NO QUALIFYING CANDIDATE. Money spent:
none.** Two pictures were made on 22 December, on the route root opened that morning (section 1.2): one by the
maker's own mistake, never seen, which used most of the day's free allowance; and one of the Giant's hand, which the
maker rejected (a left hand, with six fingers besides the thumb). The day's stop was then reached and the work
halted. What exists is the exact brief for every sheet, tested tooling for the route and for the FV-1 hand-off set,
three measurements the briefs rest on, measured costs for planning the next day, and the freeze rule a sheet from
this route meets in the code (section 7).

The five references the proof shot lacks, as the coordinator listed them on 22 December after the direction was
written (shot bible section 11; handoff request C-3):

| Need | Planned item (appendix) | Today |
|---|---|---|
| 1. The Giant's open hand, palm up, five digits, at the shot's three-quarter camera | 19; then 5 and 6 (palm and back) | NO QUALIFYING CANDIDATE |
| 2. Giant and boy scale, the boy sitting on the palm | 14; then 12 and 13 | NO QUALIFYING CANDIDATE |
| 3. The corner tree in three states at one geometry: snow, buds where the snow left, pink-and-pearl blossom | 15, then 20 or 21, then 16 or 17 | NO QUALIFYING CANDIDATE |
| 4. The corner plate at the shot's camera, no people | 15 | NO QUALIFYING CANDIDATE |
| 5. The linnet | 18 | NO QUALIFYING CANDIDATE |

The prime Giant (items 1 to 4) and the boy (items 8 to 11) follow these: NO QUALIFYING CANDIDATE for both.

Marks: **VERIFIED** = I read the file, the hub record or the tool's own answer today. **ASSUMED** = design judgement,
or something I could not check.

## 1. Why there is no candidate

### 1.1 The first route: free Hugging Face Spaces

The route named for this work was free Hugging Face Spaces on the connected account, preferring a Qwen-Image or
Qwen-Image-Edit Space. On 22 December 2026 every way into it was closed (**VERIFIED**; log:
`route-attempts.jsonl` in the session's private scratch folder, section 8). The call was tried twice, at about
05:29 and 05:46 UTC, the second time after the direction pages were written; both were refused before reaching a
Space:

| Way in | What happened |
|---|---|
| The Space the environment allows, `akhaliq/Qwen-Image-Edit-2511-LoRAs-Fast` (revision `371cd452…`) | The hub reports runtime stage `PAUSED`; the Space answers HTTP 503, "The space is paused, ask a maintainer to restart it". Only its owner can restart it. |
| The connector's `dynamic_space` tool, `invoke` | Refused before reaching any Space: "The invoke operation is disabled because gradio=none is set. To use invoke, remove gradio=none from your headers or set gradio to a space ID." `discover` and `view_parameters` work; nothing can be run. |
| Calling another Space directly from the container | The session's network settings allow `huggingface.co` and the one paused Space; every other `*.hf.space` host tried was refused by the proxy (403). |
| Credentials | The container holds no Hugging Face token. The connected account (free tier, not PRO) is usable only through the connector. |
| The existing sheets as edit inputs | They are private media. The Spaces that take a picture by URL need a public address; the ones that take base64 return base64. Neither can carry a private sheet without publishing it, which was not done. |

Not used, because the task and the standing rules forbid them: Hugging Face jobs, sandboxes and inference providers
(paid), Modal, RunPod, Colab units, and the image generators of any other connected provider. Nothing was uploaded
anywhere; no repository, Space or account setting was created or changed.

**What would open the route (none of these is mine to do):**

1. In the Hugging Face connector's settings, remove `gradio=none` (or set it to the two Spaces below). Calls then
   run on the connected account's allowance, with no change to the environment. This is the smallest change.
2. Or allow two hosts in the environment, `mcp-tools-qwen-image.hf.space` and `upsampler-qwen-image-edit.hf.space`,
   and save a read-only token of the connected account for those hosts. Without a token the calls fall into the
   anonymous allowance.
3. Either way the free allowance is small. The hub's documentation gives a daily ZeroGPU quota of 2 minutes
   unauthenticated and 5 minutes for a free account (**VERIFIED** as the documentation's statement, not measured);
   the text-to-image Space reserves 40 seconds of a large slot per call and the edit Space 21 to 27 seconds
   (**VERIFIED** in each Space's `app.py`). At those figures the six pictures of the five needs fit in one day of
   the free account, the nineteen or twenty first-pass pictures take about three days, and the full budget of 30
   four or more. **ASSUMED** arithmetic; the first call
   will show what a call really costs.
4. The title's own sheets route (Qwen-Image at 50 steps through the sheets job, Colab first) can run the same
   text-to-image briefs today: `plan/sheets-in-v1.json` is written in that job's input shape. That route spends compute units and
   is root's decision under the standing GPU instruction, not part of this free task.

### 1.2 The second route: Cloudflare Workers AI, and the maker's mistake

Root then chose a second route under the owner's delegation (`docs/media-studio/OWNER_AMENDMENTS_20261222.md`,
section AC): the image models of Cloudflare Workers AI in the owner's own account, inside the provider's free
daily allowance, with a stop at 8,000 neurons for the UTC day (the allowance is 10,000). What happened, in order
(**VERIFIED**: `generations.jsonl`, and the provider's own usage meter read through its analytics):

| Time (UTC) | Call | Outcome | Neurons |
|---|---|---|---|
| about 05:50 | Root's test, `flux-1-schnell`, 1024 x 1024, 4 steps | A picture; not part of this work | 172.8 (reported in the response) |
| 05:52 | **Maker's error.** To learn each model's field names, a deliberately incomplete request (one unknown form field, no prompt) was sent to two FLUX.2 models. `flux-2-klein-9b` refused it, as intended. `flux-2-dev` answered with a picture. The answer was cut to its first 900 characters on screen, so the picture and any usage figure were lost. | A picture nobody saw | 7,500 (the provider's meter; the model is not used again) |
| 05:53 | Plan item 19, the open hand, `flux-2-klein-9b`, 1024 x 1024, seed 97204 | A picture, **rejected by the maker** (section 5, subject 2) | 1,363.64 (the provider's meter; the response carried no figure) |
| 05:57 | A second hand brief | Not sent: the runner read the meter at 9,036.44 for the day and stopped | 0 |

The stop is the limit root set, and it held: no call was made past it, nothing was retried around it, and no answer
of the provider spoke of a paid plan or billing. What I got wrong is the probe: a request I expected to be refused is
still a request, and one model's refusal says nothing about another's. The rule the tooling now follows: field
names are learned only from requests that cannot succeed on any model (an empty JSON body where a form is
required), every answer is saved whole before anything is printed, and no call is made unless the provider's meter
can be read first.

Two facts about the meter that the next day's plan depends on (**VERIFIED** by reading it four times): the FLUX.2
models return no usage figure in their response, and the meter shows a call about five minutes late (the hand
picture read 0 neurons three minutes after the call and 1,363.64 six minutes after). The runner therefore waits for
the meter to move after a call that reports nothing, and counts such a call at the single-call ceiling if it never
moves.

### 1.3 What a day of the free allowance buys

At the 8,000 stop, measured prices at 1024 x 1024: 46 pictures of `flux-1-schnell` (text only, no reference image),
or 5 of `flux-2-klein-9b` (takes reference images), or none of `flux-2-dev`. `flux-2-klein-4b`, the two Leonardo
models, and the price at other sizes are **not measured**. A workable day is therefore about three reference-held
pictures on klein-9b (the scale sheet from the boy's sheet, and the bud and blossom states from the picked winter
plate) and about twenty text-only pictures on schnell (the hand, the winter corner, the linnet), in the priority
order of the table above. That is a plan, not a result: schnell has not yet drawn one hand for this title.

## 2. The routes, as read (licence and provenance)

### 2.1 Cloudflare Workers AI

| Model id as called | Terms link the catalogue gives | Licence status | Inputs | Measured |
|---|---|---|---|---|
| `@cf/black-forest-labs/flux-1-schnell` | `https://bfl.ai/legal/terms-of-service` | terms not yet read first-hand: HOLD | JSON: `prompt`, `steps` (up to 8); it refuses `seed` (root's test) | 172.8 neurons, 1024 x 1024, 4 steps |
| `@cf/black-forest-labs/flux-2-klein-9b` | the same | terms not yet read first-hand: HOLD | multipart form: `prompt` (required), `width`, `height`, `seed` (integer); reference images `input_image_0` to `input_image_3` as root describes them, **not yet tried** | 1,363.64 neurons, 1024 x 1024; returns JPEG |
| `@cf/black-forest-labs/flux-2-dev` | the same | terms not yet read first-hand: HOLD | multipart form; it does not require a prompt | 7,500 neurons for one picture at its defaults: **not to be used** |
| `@cf/black-forest-labs/flux-2-klein-4b`, `@cf/leonardo/phoenix-1.0`, `@cf/leonardo/lucid-origin` | not read | HOLD | klein-4b: multipart form; the Leonardo models: JSON with `prompt` | not measured |

No licence is claimed for any of these. The pictures come back as JPEG, 1024 x 1024 here; the title's sheets are
1328 x 1328 PNG from `Qwen/Qwen-Image`. The provider is sent a prompt without the studio's name and, when reference
images are used, the private sheets themselves: root's instruction allows that for this host only, because it is
the owner's own account. None was sent on 22 December.

### 2.2 The Hugging Face Spaces (closed; kept for the record)

| Piece | Hub id | Revision | Licence as the hub states it | Notes |
|---|---|---|---|---|
| Text-to-image Space | `mcp-tools/Qwen-Image` | `bce5b194…` | none stated on the Space card | Loads `Qwen/Qwen-Image` in bf16; 1328 x 1328 at 1:1, 1664 x 928 at 16:9; 16 steps by default, guidance 4. |
| Its model | `Qwen/Qwen-Image` | `75e0b4be…` | apache-2.0 | The model that made the 18 existing sheets. |
| Edit Space | `Upsampler/qwen-image-edit` | `a981aed1…` | apache-2.0 | One input picture by URL. Steps fixed at 4. |
| Its pipeline | `Qwen/Qwen-Image-Edit-2511` | `6f3ccc0b…` | apache-2.0 | |
| Its transformer | `prithivMLmods/Qwen-Image-Edit-Rapid-AIO-V19` | `7409bee9…` | apache-2.0 | A community 4-step merge, stored in fp8. |
| The paused Space | `akhaliq/Qwen-Image-Edit-2511-LoRAs-Fast` | `371cd452…` | apache-2.0 | Base64 in, base64 out. |

All **VERIFIED** from the hub's API on 22 December 2026; a licence here is the card's statement, not a legal
reading. The title's model-licence row (CRR-08) stays open.

## 3. What the briefs rest on: three measurements of the existing sheets

Measured in code on the 1328-pixel sheets (**VERIFIED** numbers; the script is `tools/measure.py`).

1. **Colour.** Prime Giant c2 (`5134777a…`): tunic `#725036`, belt `#422017`, breeches `#492c22`, boots `#562a19`,
   forearm skin `#c87b6a`, hair and beard `#371b16`, ground `#e7d8c1`. Old Giant c2 (`2f50051b…`): tunic `#89735b`,
   shawl `#85817d`, belt `#4a3225`, boots `#673e29`, skin `#ddb29f`, beard `#e7e1dd`. Boy c1 (`2e0eae51…`): hair
   `#dcbca2`, face `#ecc5b4`, cheek `#e7aca3`, smock `#f2efe9`. The two ages of the Giant share the tunic's cut, the
   ribbed hem and cuffs, the belt and the cuffed boots; they differ in skin (ruddy against pale), tunic value and
   sleeve length (elbow against wrist). A reviewer should say whether that reads as one man grown old.
2. **Build.** Prime c2 is 1208 px from hair to sole; hair to the bottom of the beard is about a sixth of that. The
   boy is about 1095 px from curls to sole and between three and four heads tall (I read a little over three; the
   shot bible reads about four).
3. **Hands.** This is the conflict (section 4).

Three layout studies were made from the existing sheets by code alone (matte, crop, resample, ruler lines; nothing
drawn or generated). **They are not candidates and carry every defect of their sources.**

| Study (private scratch, `studies/`) | sha256 | What it is for |
|---|---|---|
| `scale-lineup-study.png` | `9c60ae48597f164b12a708f11c6da17734ec803dc695a5657eacc7455f7251da` | Prime c2 at 5.25 m beside boy c1 at 1.0 m on a metre ruler. Made before ruling 8: the box it draws is the superseded 0.57 m hand, kept as the picture of the conflict the ruling settled. |
| `giant-hands-old-c2-crop.png` | `056e8cba7e6343f9f842c6eef6996c96c478ab2e0b4961fe5ce42446732468a5` | The old Giant's two open hands at twice size. Each shows one thumb and four fingers (I counted at full size). The only palm-side hand of this character that exists. Old state, not prime. |
| `winter-wall-tree-c2-crop.png` | `69d668797ad6d0fea86f54455274fa34bcdad49f3f0cc7c7da66c5ad17b61ad8` | Wall and bare trees of winter plate c2 cropped clear of the castle: line weight, stone and snow colour only. It is not the corner and has no hero tree. |

## 4. The size of the Giant's hand: ruled

The shot bible set the hand at 0.57 m on a 5.25 m Giant (a real man's proportion, 0.11 of his height). Both existing
Giant sheets draw it about one and a half to two times larger (my estimate from gridded pixel readings: on prime c2
the visible half of the clasped hand is about 0.56 m at 5.25 m; on old c2 the open hand is about 220 px on a stooped
figure of about 1170 px). I raised the conflict; root ruled on it the same day (`root-rulings-20261222.md`, ruling
8): **0.85 m from wrist to fingertip, about 0.16 of his height, replacing the 0.57 m wherever it appears**, so that
the same man reads across ages against the existing sheets and the palm visibly takes the whole seated weight of a
1.0 m child with the fingers able to curl behind him. The briefs and `criteria.md` now carry that figure: the boy
standing is a little under one and a fifth hand-lengths tall, and seated he is about two-thirds of a hand-length.
The shot bible's sentence "the curled fingers reach his shins and the thumb reaches his hip" was written for the
smaller hand; its beats 3 to 5 need re-reading against the ruling, which is the direction owner's page, not mine.

Two smaller points of the same kind:

- The blocking previsualisation's child is a stand-in (dark hair, coat, scarf, trousers, boots; **VERIFIED**, frame
  50 viewed). The boy of this film has fair curls, a long white smock and bare feet. The previsualisation fixes
  staging and timing only; nobody should read costume from it.
- The boy's sheet c1 stands in a room. The film direction (section 3.2) says any drift in the boy destroys the
  ending. Whether a new picture is the same child is the first thing to check on it; on the Cloudflare route the
  sheet itself can be given as a reference image, which the Spaces route could not do.

## 5. The subjects, as the task first listed them

One picture was made and rejected (subject 2). Otherwise "tried" below means a route or an approach.

### Subject 1. The Giant in his prime, as the lift needs him: NO QUALIFYING CANDIDATE

- Best existing input: `anchor-giant-prime--c2`, `5134777a422c1d4a0e3e5d168f1b32692eef6a22644e0f451df2a8764da35d9e`,
  not qualified (hands clasped in front; sleeves to the elbow where the old state has cuffs at the wrist).
- Planned: items 1 (standing, hands open), 2 (kneeling, bowed, right hand open on the ground, left hand on the
  raised knee: the pose of the shot), 3 and 4 (the two faces the shot bible names: brows drawn and mouth shut; brow
  lifted and mouth a little open, no broad smile).
- Considered and set aside: a masked edit of c2's arms through the title's reference-fix route. It would repaint far
  more than the 25 per cent that route allows, and changes a pose, which a fix is not for.
- A single multi-view sheet (front, side, back in one picture) is not planned. The brief rules predict lettering and
  merged figures on such sheets; the views are separate pictures.

### Subject 2. The Giant's hand: NO QUALIFYING CANDIDATE

- Best existing input: the old Giant's hands (study above), old state only.
- Planned: item 19 first (open, palm up, lying on the ground, as the shot's camera sees it at held pose K1), then 5
  (palm side), 6 (back) and 7 (cupped, empty). The boy is not in these; scale is subject 4.
- Made and **rejected by the maker**: one picture of item 19 (`flux-2-klein-9b`, 1024 x 1024, seed 97204; JPEG
  sha256 `aac57708c70b24170bee62890cff0194a9370b112c666c9aac47b2fcf68c4374`). Its look is close to the film's (clean
  line, flat ruddy skin, brown sleeve with a ribbed cuff, palm up on a pale ground). Its faults are disqualifying:
  the thumb lies on the far side, which makes it a left hand (a right hand lying palm up, fingers to the right,
  has its thumb nearest the viewer); and at twice size it shows six fingers besides the thumb. It is not offered.
- Learned from it: the wording "one thumb and four fingers ... the thumb on the near side" did not hold the count or
  the side. The second brief, written and not sent, names the digits one by one from the viewer outward. If that
  fails as well, the method changes: the old Giant's open hand (five digits, counted) goes in as a reference image
  and the model is asked only to lay that hand down, or the view is raised until every finger separates.
- One doubt for the reviewer: at the shot's true camera (lens 1.0 m above the snow, 7.5 m away) a palm lying on the
  ground is seen almost edge-on, and its fingers cannot be counted. A sheet "at the shot's camera" and a sheet
  "where each finger can be checked" may have to be two pictures.

### Subject 3. The boy: NO QUALIFYING CANDIDATE

- Best existing input: `anchor-boy-default--c1`, `2e0eae51dc00bcb310780527295f09e2d6358da04f4d89a3c540fe3c6c2b5f0c`,
  a conditional identity input (a room behind him; no seated or rear view; hands small but present).
- Planned: items 8 (same wording, plain ground, hands open), 9 (seated on a bare bough, hands on it, feet hanging),
  10 (crying, fists at his eyes), 11 (three-quarter from behind; expected to fail once and then be dropped).
- Honest limit: without an edit route that can take the private sheet, the new boy is tied to c1 by wording and
  model, not by pixels. If the reviewer finds the two are not one child, the remedy is an image edit of c1 itself
  on a route that can read private media, at full precision.

### Subject 4. Giant and boy scale: NO QUALIFYING CANDIDATE

- Planned: item 14 first (the boy seated in the palm with the fingers at his shins and the thumb at his hip), then
  12 (kneeling Giant beside the standing boy, one picture: the shot bible's own wording of this need) and 13 (the
  boy standing on the open palm).
- These are two-figure pictures, which the brief rules advise against on a sheet. They are attempted once each. If
  the figures merge or the scale is wrong, the method changes: the accepted single figures are composed by code at
  the ruled scale (as the line-up study does), and only the contact pose goes back to an image edit.
- Every result is measured, not judged by eye: boy height over hand length must be 1.18, give or take 0.15 (1.0 m
  over 0.85 m, ruling 8).

### Subject 5. The tree of the farthest corner and its wall: NO QUALIFYING CANDIDATE

- Best existing input: winter plate c2, `49eb8c73df0cc9dd995366696005b14a6dc9027a4fcb7603ea1d8d9d36bb9262`, low
  defects, and the wrong view: a symmetrical garden with two towers, no corner, no hero tree.
- Planned: item 15 (the corner in winter at the shot's own camera: trunk on the right, the low bough reaching left,
  a plain wall behind, open snow at the lower left for the hand; no tower, keep, castle, gate or window anywhere in
  the brief). That one picture is both the corner plate and the tree's first state. The two other states come
  from the picked winter plate by image edit, so that trunk and boughs stay where they are: bare, dark and wet
  with closed buds where the snow has left (item 20), and in blossom (item 16). Each has a text-to-image
  alternative on the winter plate's seed (items 21 and 17), whose geometry must be checked by overlay. The linnet
  has its own sheet (item 18).
- "Spring" here is the state of the shot bible's section 8, not the full spring of scene 1: blossom on this one
  tree, pink at the heart and pearl at the edge, snow still on the ground, the wall and the far trees still frosted,
  no grass, no leaves, no fruit. The colour is root's ruling 3 of 22 December (`root-rulings-20261222.md`): pink
  and pearl here; white blossom, golden branches and silver fruit are kept for scene 14 and are not drawn in this
  set. A full-spring corner for scenes 11 and 12 is a later plate from the same winter pick.

## 6. Review request

There is nothing to accept or reject today. An independent reviewer is asked for two things now, and the rest
when pictures exist.

**Now:**

1. Read the twenty-one briefs in the appendix against the shot bible and the film direction and strike or correct any
   that would draw something Wilde's text or the direction does not have. In particular: the Giant's left hand on
   his raised left knee; the boy's fists at his eyes; a linnet as the bird; blossom on snow.
2. Say whether a boy tied to c1 by wording is acceptable as a candidate at all, or whether only a pixel edit of c1
   may be offered.

**For each picture, when it exists.** Section AA of `docs/media-studio/OWNER_AMENDMENTS_20261222.md` has the review
made "before seeing the maker's notes". The hand-off set is therefore built in two parts (`tools/make_fv1_set.py`,
tested on stand-in files only): a folder `fv1-set/` with each proposed sheet whole under a neutral name
(`ref-01.png`, ...), a `manifest.json` (neutral name, sha256, subject, size, and the generation record: Space,
model, licence as read, seed, inputs by hash; no prompt and no opinion) and `criteria.md`; and, apart from it, a
sealed `maker-notes.json` with the maker's own defect notes, the prompt and the original file name, whose sha256
the manifest carries. Today the set is empty: its manifest says so. The checks, which `criteria.md` states for
the reviewer without any of this page's reasoning:

- Open it at full size. Count every hand: one thumb and four fingers, no fused or extra digit, thumbs on the correct
  side.
- No fused, extra or missing limb; no second figure where one is asked for; no text, letter, number, signature or
  watermark; no frame or border.
- The Giant against prime c2 (`5134777a…`) and old c2 (`2f50051b…`): the same nose, brows, hair and beard colour,
  tunic with ribbed hem and cuffs, belt, boots; one man at two ages. No clasped hands. No neck clasp.
- The boy against c1 (`2e0eae51…`), side by side: fair curls, bare head, round cheeks, small dark eyes, a smock to
  the ankles, bare feet, about four years old, a little over three heads tall. Any drift in age or costume is a
  rejection.
- Scale by measurement on the picture, against the ruling of section 4.
- The corner: no tower, keep, battlement, building, gate, window, railing or brick; a wall of rough squared grey
  stone; the winter tree with no bud, leaf, blossom or fruit; the blossom tree with no leaf, fruit or grass, and no
  blossom on the far trees. Lay the blossom plate over the winter plate: trunk and boughs must coincide.
- The bird: a small brown finch with a grey head and rose-red breast, checked against a real linnet; one bird.
- The look: flat colour, clean confident line, soft cel shading, as the existing sheets; nothing that copies
  another film's or another illustrator's characters.
- Then the pipeline's own gates, which no eye replaces: `check-candidates`, `gate-candidates` (hands and faces, read
  only from the gate's verdict on that very file), the canon review, and the freeze rule (clean, or the owner's
  sign-off of a named sheet with no defect above medium). A picture from the 4-step fp8 edit route is refused at
  freeze whatever it looks like.

## 7. What blocks a freeze

1. No candidate exists (sections 1 and 5).
2. **The code's freeze path does not admit a picture from this route.** Read in
   `skills/earnalism-audiovisual/software/eav` on 22 December, nothing changed:
   - `refsheets.freeze` takes each pick as `{job, file}` and calls `_recorded`, which stops with "is not a recorded
     image of an imported sheets, stills, retouch, touchup or edit job" unless the file is an artifact of an
     imported, un-ended job in the title's record, unchanged since import by sha256. The job must be of kind
     `sheets`, or a `touchup` or `edit` job whose target is `refs`; and the file's name without `--c<N>` must be the
     sheet's own name.
   - `importer.import_job` admits a job only from its build manifest and its ledger reservation, and a sheets job is
     built by `colab_jobs` for `SHEETS_REPO = "Qwen/Qwen-Image"` with `SHEETS_LICENCE_ALLOWLIST = ("apache-2.0",)`,
     bf16 only, at one of `SHEETS_SIZES` (1328 x 1328, 1664 x 928 and five others; 1024 x 1024 is not among them),
     with outputs named `<key>--c<N>.png`.
   - The precision rule (`precision_problem`, `_full_precision`: "a reference is frozen only from a bf16 run")
     applies to `edit` jobs only. It is not what stops a picture from this route, and neither is JPEG as such: the
     picture is stopped earlier, because it is not the output of any imported job, and no command imports a picture
     made elsewhere as a sheets candidate (`adopt` binds media of imported jobs to shots, and its model licence
     table holds the pipeline's own models only).
   - After that, `_clean_check` wants the check line's report for that job to call the same sha256 clean, or a
     sign-off of a reviewed candidate with no defect above medium.
   So a sheet from Workers AI can be reviewed under section AA, and cannot be frozen with `refpipe-freeze` as the
   code stands. Either the code gains a reviewed way to register such a picture (the integration owner's change, not
   made or proposed in code here), or the reviewed picture serves as the design reference from which the title's
   own sheets job draws the sheet that is frozen.
3. Licence: every model of this route is "terms not yet read first-hand: HOLD".
4. Identity with boy c1 and the Giant sheets is untested on the new route: no reference image has been sent yet.
5. After any candidate: the sheet gate, the title's model-licence row, and the freeze step itself, which for this
   title is Codex's FV-1 review by a reviewer who did not make the sheet, finding no open high defect (section AA
   of the 22 December amendments, root's reading of the owner's instruction).

## 8. Where things are

Everything below is in the session's private scratch folder, which is not durable and not in the repository; root
holds its location. Files are named here by sha256. No account identifier is in any of them.

| File | sha256 | What |
|---|---|---|
| `generations.jsonl` | `4b1c5b10269bda0b9388d046747dd1115359f72f289158f31c0cfddb7fb4007a` | The generation record: three rows (root's test, counted for its usage; the unintended picture; the rejected hand), each with model, terms link, licence status, prompt, parameters, inputs, output hash, neurons and time. |
| `rejected/anchor-gianthand-shotview--g03.jpg` | `aac57708c70b24170bee62890cff0194a9370b112c666c9aac47b2fcf68c4374` | The rejected hand, as the model returned it. |
| `contact-giant-hand.jpg` | `aa349dfe75fbc4220196d376d90a243839297f96f1cc4a9de47b310355cf0ba3` | Contact sheet of the one subject with a picture: the rejected hand and its fingers at twice size. No other subject has a picture, so there is no other contact sheet. |
| `STOP` | `5bc0997a11905a8abbb8cbdf56bcdb377b6ed767b9dde592576bc7d1d9553392` | The day's stop, as the runner reads it. |
| `route-attempts.jsonl` | `dbe9c585aa65b64825cf0a2ae103d0ef405e6a73b55b7ce1a9eb3e703df5f5d2` | The refusals of section 1.1 and the stop of section 1.2. |
| `plan/generation-plan.json` | `23e5fb2364c4c8d16ead6d3262d35e89f638d0ba85f6411e84974093c81e3c1e` | The twenty-one briefs with seeds, sizes, order and rejection rules (the appendix below is its text), at the 0.85 m hand. Written for the Qwen route; on the FLUX route a brief is rewritten as plain sentences with no negative prompt, and the exact text sent is in the generation record. |
| `plan/sheets-in-v1.json` | `9a9e871f4e854e6a295b521eaae75ff82d91fc80ad388ac89659cc601b6aa2ba` | The nineteen text-to-image briefs in the title's sheets-job input shape. `sheet-lint`: 6 advice lines, none hard. |
| `tools/run_cf.py` | `a9b46fd60a3ca4b8500adc7db0fac5c94dbdc3281ec97a859b86ba3e3e249234` | The Workers AI runner: one call at a time, reads the provider's meter before and after, stops at 8,000 neurons and 40 pictures, stops a FLUX.2 model whose single call passes 1,500, stops on any answer about a paid plan, retries a throttle twice at 20 s, keeps the account identifier out of everything it writes. Used for one live call. |
| `tools/run_space.py` | `4d55b9b661448b5bd3ce2fd676cebeb2a390af2f7300e5c33e29dd2e964263f8` | The Spaces runner. Tested only against a local stand-in. |
| `tools/make_fv1_set.py` | `eab16723a51719fd38bb958f783d33c98152c65df31153811fa598b8b5202e42` | Builds the hand-off set of section 6 from the maker's picks; turns a returned JPEG into a PNG holding the same decoded pixels and says so in the manifest; refuses a file with no generation record. Tested on the rejected hand in a throwaway folder. |
| `fv1-set/manifest.json` | `27b7619aae58156eb7a031417938dc5dbd481ecedb8ee885cfad7bd4a60c969f` | The hand-off set as it stands: no sheet ("EMPTY: no sheet is offered"). |
| `fv1-set/criteria.md` | `3526b27680fced7b6cc01e632a5d3c0e53af161fd39c1b597ed612f5c8511829` | The sheet criteria for the reviewer, at the 0.85 m hand. |
| `fv1-sealed/maker-notes.json` | `44b1c1c0c255fe081f4604d7e85b4957938fb9882b7cd742be67ccdc720df271` | The sealed maker's notes: none, because no sheet is offered. |
| `contact-inputs-and-studies.jpg` | `5c674ca9aff16b11ff0db6f6c74cf359d5feed279573473eb1fa4a5485f86a6d` | The three studies of section 3 on one board. |
| `candidates/` | | Empty. |

Paths this page did not touch: `production/audiovisual/selfish-giant-ref/**` and
`production/audiovisual/the-selfish-giant/**` (read only), and no file of the skill. Nothing was committed.

## Appendix. The twenty-one briefs

Shared text, written once. Every text-to-image prompt ends with the title's house line, and a plate prompt then
adds the plate clause. A third-party Space is sent the house line without its first three words:

- House line (read from the 15 December sheets job): "Earnalism house style: 2D animated feature-film illustration,
  clean confident line art, soft cel shading with gentle painterly gradients, expressive faces with eyes
  proportioned to age, consistent character designs, cinematic composition, clean image edges and plain uncluttered
  corners, hand-drawn cel animation look."
- Plate clause: "No people, no animals, no lettering."
- `[GIANT]`: the Giant in his prime, an enormous man three times a grown man's height, broad shoulders and a sturdy, well-proportioned body, his head and arms in natural proportion to his body, large broad hands each as long as his face from hairline to the tip of his beard, a ruddy weathered face with a large round nose, heavy dark brown brows, thick dark brown hair and a bushy dark brown beard, a coarse brown woollen tunic to the knee with long sleeves ending in a ribbed knitted cuff at each wrist and a wide plain leather belt with a square brass buckle, brown woollen breeches, great brown leather boots
- `[GIANT-HEAD]`: the Giant in his prime, an enormous man three times a grown man's height, broad shoulders and a sturdy, well-proportioned body, his head and arms in natural proportion to his body, large broad hands each as long as his face from hairline to the tip of his beard, a ruddy weathered face with a large round nose, heavy dark brown brows, thick dark brown hair and a bushy dark brown beard
- `[BOY]`: a tiny four-year-old boy with fair curly hair, bare head, pale round cheeks, wearing a plain loose white smock with a round neck that falls straight down all the way to his ankles and covers his legs completely, only his small bare feet showing below the long hem
- `[HAND]`: one enormous man's right hand and wrist, broad and weathered with ruddy skin, one thumb and four fingers, short square fingernails, the wrist in a coarse brown woollen sleeve ending in a ribbed knitted cuff
- `[N_SHEET]`: frame, border, vignette border, background scenery, window, furniture, room, interior wall, floorboards, doorway, crop marks, guide lines, text, letters, writing, words, numbers, signboard, notice board, watermark, logo, caption, extra fingers, six fingers, fused fingers, missing fingers, mitten hands, deformed hands, extra limbs, extra people, photograph, photorealistic, 3d render, blurry, low quality
- `[N_GIANT]`: clasped hands, hands together, folded hands, hands in front of the belt, hands behind the back, hidden hands, fists, clenched fists, claws, paddle hands, oversized forearms, huge bulging arms, muscle-bound arms, bare arms, short sleeves, rolled sleeves, tiny head, small head, red beard, ginger beard, auburn beard, red hair, ginger hair, grey beard, white beard, neck clasp, brooch, armour, crown, cape, branches, [N_SHEET]
- `[N_BOY]`: knee-length smock, short smock, short dress, tunic above the knee, bare knees, bare shins, bare calves, bare legs, shorts, wrap robe, crossover collar, V-neck, kimono, belt, sash, shoes, hat, cap, wings, halo, wounds, older child, teenager, [N_SHEET]
- `[N_HAND]`: two hands, second hand, whole figure, face, six fingers, extra thumb, two thumbs, claws, long nails, glove, ring, bracelet, bare forearm, short sleeve, hairy hand, veins, [N_SHEET]
- `[N_PLATE]`: tower, towers, round tower, turret, keep, castle, battlements, crenellations, building, house, cottage, chimneys, church, window, door, gate, archway, iron railings, brick wall, hedge, fence, lamp post, bench, statue, snowman, footprints, person, people, man, woman, child, human figure, face, face in a tree, silhouette, animal, fox, squirrel, dog, cat, text, letters, writing, words, numbers, signboard, notice board, watermark, logo, caption, photograph, photorealistic, 3d render, blurry, low quality

Order and budget: Priority as the coordinator set it on 22 December, the five references the proof lacks first: 19 (the open hand at the shot's camera), 14 (the boy seated in the palm), 15 (the corner in winter: the plate, and the tree's first state), then the tree's two other states from the picked winter plate, 20 or 21 (buds) and 16 or 17 (pink-and-pearl blossom), then 18 (the linnet). After those: 5 and 6 (palm and back of the hand), 12, 13, 1, 8, 2, 9, 7, 3, 4, 10, 11. One candidate each: six generations for the first group, nineteen or twenty for everything, of the 30 allowed. A fault that repeats once with the same brief changes the method (split a two-figure item into two pictures, drop a view, move from text-to-image to an edit of the accepted single figure); it is not re-rolled a third time. Stop at 30 generations in all, or below 4 GB free disk.

**1. `anchor-giant-primeopen`** (1 prime Giant; t2i; 1:1; seed 97101)

- Brief: [GIANT], a calm gentle face, standing upright facing the viewer with both arms hanging relaxed at his sides and a clear gap between each arm and his body, both hands open with the palms turned towards the viewer and the fingers slightly spread, one thumb and four fingers on each hand, standing alone on a plain pale ground, full figure from head to boots
- Negative: [N_GIANT]
- Why: The standing figure the redo2 sheets lack: same build and costume as anchor-giant-prime--c2 (5134777a), hands open and countable instead of clasped.
- Reject on: hands clasped or hidden; finger count not 1+4 on either hand; forearms or hands oversized (round 1 fault); beard or hair not dark brown; sleeves short or rolled (the old-Giant sheet has cuffs at the wrist); neck clasp, text, second figure

**2. `anchor-giant-primekneel`** (1 prime Giant; t2i; 1:1; seed 97102)

- Brief: [GIANT], kneeling on his right knee with his left knee raised, seen in three-quarter view from the front and turned towards the right of the picture, his back bowed and his head lowered, his eyes looking down at his own right hand, his right arm stretched forward and down so that the back of his open right hand rests on the ground with the palm upward, fingers together and only slightly curled, his left hand resting on his raised left knee with its five fingers showing, his brows drawn and his mouth shut, alone on a plain pale ground, full figure
- Negative: [N_GIANT]
- Why: The pose of the shot (shot bible sections 4 and 7: kneeling, bowed, left hand on the raised left knee, right hand open on the snow). No sheet of this title shows him anywhere but standing.
- Reject on: either hand not 1+4; right palm not upward; left hand missing from the knee; face turned away or hidden; identity drift from item 1 (nose, brows, beard, tunic, belt, boots); standing or sitting instead of kneeling

**3. `anchor-giant-primefaceheld`** (1 prime Giant; t2i; 1:1; seed 97103)

- Brief: head and shoulders of [GIANT-HEAD], seen in three-quarter view turned towards the right, his head bowed and his eyes looking down, his brows drawn together with worry, his mouth shut, holding his breath, the ribbed round collar of a coarse brown woollen tunic at his neck, plain pale background
- Negative: [N_GIANT]
- Why: Expression for beats 1 to 5 of the shot bible ('brows drawn, mouth shut, breath held').
- Reject on: anger or a scowl instead of worry; smile; identity drift from item 1; hands in frame with a wrong count

**4. `anchor-giant-primefacewonder`** (1 prime Giant; t2i; 1:1; seed 97104)

- Brief: head and shoulders of [GIANT-HEAD], seen in three-quarter view turned towards the right, his head a little raised, his brows lifted, his eyes wide and soft, his mouth a little open in quiet wonder, no broad smile, the ribbed round collar of a coarse brown woollen tunic at his neck, plain pale background
- Negative: [N_GIANT]
- Why: Expression for beats 8 and 9 ('the brow lifts, the mouth comes open a little'; no broad smile in this shot).
- Reject on: broad smile or laugh; teeth drawn large; identity drift from items 1 and 3

**5. `anchor-gianthand-palm`** (2 Giant hand; t2i; 1:1; seed 97201)

- Brief: a close view of [HAND], entering from the left of the picture, the hand held open and flat with the palm facing the viewer, the four fingers side by side pointing to the right and the thumb held apart from them, simple creases across the palm, on a plain pale background
- Negative: [N_HAND]
- Why: Palm side at a size where each finger can be checked (shot bible section 11, need 1).
- Reject on: digit count not 1+4; two thumbs or a thumb on the wrong side for a right hand seen from the palm; cuff missing or not ribbed brown wool; skin tone far from the Giant's ruddy forearm (#c87b6a on 5134777a)

**6. `anchor-gianthand-back`** (2 Giant hand; t2i; 1:1; seed 97202)

- Brief: a close view of [HAND], entering from the left of the picture, the hand held open and flat with the back of the hand facing the viewer, knuckles and short square fingernails showing, the four fingers side by side pointing to the right and the thumb held apart from them, on a plain pale background
- Negative: [N_HAND]
- Why: Back of the same hand (shot bible section 11, need 1: 'palm side and back').
- Reject on: digit count not 1+4; fingernails on the palm side; cuff missing; does not read as the hand of item 5

**7. `anchor-gianthand-cupped`** (2 Giant hand; t2i; 1:1; seed 97203)

- Brief: a close view of [HAND], entering from the left of the picture and resting on the ground with the palm upward, the hand cupped like a shallow bowl, the four fingers curled gently upward together and the thumb curved inward beside them, nothing in the hand, on a plain pale ground
- Negative: [N_HAND]
- Why: The receiving and protective pose: open palm up, fingers curling without closing (beats 1 to 4).
- Reject on: a fist or a grip; digit count not 1+4; palm downward; an object or figure in the hand

**8. `anchor-boy-plain`** (3 boy; t2i; 1:1; seed 97301)

- Brief: [BOY], standing and facing the viewer with both arms a little away from his body and both small hands open and showing, standing alone on a plain pale ground with a plain pale background, full figure
- Negative: [N_BOY]
- Why: The boy of anchor-boy-default--c1 (2e0eae51) on the neutral ground that sheet lacks (it shows a room), with both hands open. Same wording as the sheet that made c1, so the same child is expected; the reviewer must compare the two side by side.
- Reject on: hair not fair and curly, or head covered; smock above the ankles, belt, shoes; a room or wall behind him; age drift (reads older than four, or as a baby); either hand not a small hand with a thumb; face unlike 2e0eae51 (round cheeks with blush, small dark eyes, button nose)

**9. `anchor-boy-seated`** (3 boy; t2i; 1:1; seed 97302)

- Brief: [BOY], sitting on a thick bare dark brown bough that runs level across the picture, his body turned a little to the right, both small hands holding the bough on either side of him, his bare feet hanging below the long hem, his face lifted and calm, plain pale background, full figure
- Negative: [N_BOY]
- Why: Seated on the bough (held pose K3 of the shot bible); the hand-hold and hanging feet fix how he sits.
- Reject on: standing or kneeling on the bough; legs bare above the ankle; hands not on the bough; identity or age drift from item 8; leaves, blossom or snow on the bough (this is the neutral sheet)

**10. `anchor-boy-crying`** (3 boy; t2i; 1:1; seed 97303)

- Brief: [BOY], standing and crying, his head a little bowed, both small fists lifted to his eyes, tears on his round cheeks, his mouth turned down, standing alone on a plain pale ground with a plain pale background, full figure
- Negative: [N_BOY]
- Why: The state he is in when the shot opens (Wilde: 'crying bitterly'; 'his eyes were so full of tears').
- Reject on: smiling; hands with a wrong count where they can be counted; identity or age drift from item 8

**11. `anchor-boy-rearquarter`** (3 boy; t2i; 1:1; seed 97304)

- Brief: [BOY], standing and seen in three-quarter view from behind his right shoulder, the curls at the back of his head and the long back of his smock showing, his face turned so that one round cheek and the tip of his nose show in profile, both arms hanging at his sides, standing alone on a plain pale ground with a plain pale background, full figure
- Negative: [N_BOY]
- Why: The view the shot bible lists as missing ('a back view'): he backs onto the hand. The brief rules (sheet-brief-rules.json, back-view-on-sheet) predict that a sheet asked for a rear view shows a front view instead, so this item is last in the boy's order and is dropped, not re-rolled, if it fails once.
- Reject on: a front view; identity drift from item 8; smock length or hair changed

**12. `anchor-scale-kneel`** (4 scale; t2i; 1:1; seed 97401)

- Brief: two figures on one plain pale ground, full figures. On the left, [GIANT], kneeling on his right knee with his left knee raised, seen in three-quarter view turned towards the right, his back bowed and his head lowered, his left hand on his raised left knee, his open right hand resting on the ground palm upward. On the right, standing just beside that open hand and facing the viewer, [BOY]. The boy is very small beside him: the top of the boy's head is no higher than the Giant's raised knee, the boy's whole height is only a little more than the length of the Giant's hand from wrist to fingertips, and the boy's whole hand is as big as the last joint of the Giant's thumb. Plain pale background
- Negative: [N_GIANT without "extra people"], third figure, boy as tall as the man's waist
- Why: The scale sheet the shot bible asks for (section 11, need 2): kneeling Giant and standing boy in one picture at 5.25 m to 1.0 m, hand 0.85 m (root's ruling 8).
- Reject on: boy taller than the raised knee, or more than one and a half hand-lengths tall; either figure's identity drifts; any hand not 1+4 where countable; the two figures touching or merged
- Note: Measure on the result: boy height / Giant hand length must be 1.18 +/- 0.15 (1.0 m / 0.85 m, ruling 8).

**13. `anchor-scale-palmstand`** (4 scale; t2i; 1:1; seed 97402)

- Brief: a close view of [HAND], entering from the left and held level with the palm upward; standing upright in the middle of the palm, facing the viewer, is [BOY]. The boy's whole height is only a little more than the length of the hand from wrist to fingertips; both his bare feet stand on the palm with room to spare; the four fingers curl gently upward behind him no higher than his knees, and the thumb curves beside him without touching him. Plain pale background
- Negative: second giant hand, six fingers, extra thumb, two thumbs, claws, long nails, glove, ring, bracelet, bare forearm, short sleeve, hairy hand, veins, [N_SHEET], [N_BOY]
- Why: The boy standing on the palm, asked for by the task; fixes the foot-to-palm relation.
- Reject on: boy shorter than the hand is long, or more than one and a half times its length; fingers gripping or squeezing him; digit count not 1+4; boy's identity or smock changed; the boy floating above the palm
- Note: Measure on the result: boy height / hand length 1.18 +/- 0.15 (ruling 8).

**14. `anchor-scale-palmseat`** (4 scale; t2i; 1:1; seed 97403)

- Brief: a close view of [HAND], entering from the left and resting low with the palm upward; sitting in the palm, turned a little to the right, is [BOY], his small hands in his lap. The four fingers curl gently upward behind his back, no higher than his shoulders, and the thumb curves up beside his knees; nothing covers his face or chest. The whole seated boy fits on the palm: seated, he is about two-thirds as tall as the hand is long. Plain pale background
- Negative: second giant hand, six fingers, extra thumb, two thumbs, claws, long nails, glove, ring, bracelet, bare forearm, short sleeve, hairy hand, veins, [N_SHEET], [N_BOY]
- Why: Held pose between beats 3 and 4, at the hand of root's ruling 8 (0.85 m wrist to fingertip): 'the palm must visibly take the whole seated weight of a 1.0 m child with the fingers able to curl behind him'. The shot bible's 'fingers reach his shins, thumb reaches his hip' was written for the 0.57 m hand and is replaced.
- Reject on: fingers closed over him; face or chest covered; digit count not 1+4; identity drift

**15. `plate-corner-winter-day`** (5 tree and wall; t2i; 16:9; seed 97501)

- Brief: the farthest corner of a walled garden in deep winter, seen from inside the garden at a low viewpoint one metre above the snow, in three-quarter view: a high plain wall of rough squared grey stone blocks with a flat stone coping capped with snow runs across the whole background, and a second wall of the same stone meets it at the corner far to the right; on the right of the picture, nearest the viewer, stands one old bare peach tree with a thick dark trunk whose crown runs out of the top of the picture; from the trunk one long bough reaches to the left towards the middle of the picture, bent down low, a little above the height of a small table, with a few short bare twigs along it; every bough and twig is bare, rimed with white frost and loaded with snow along its upper side; deep smooth blue-grey snow covers the ground, and the lower left of the picture is open untrodden snow; behind, in front of the far wall, two or three slender bare young trees stand small and pale; an overcast pale grey sky above the wall; soft slate-blue winter light with no cast shadows
- Negative: leaves, green leaves, buds, pink buds, swollen buds, coloured dots on the branches, blossom, flowers, fruit, peaches, berries, green grass, bird, nest, [N_PLATE]
- Why: The hero tree and the corner at the shot's camera (shot bible sections 6, 7 and 11, needs 3 and 4): trunk at the right, low bough reaching left, wall behind, open snow at the lower left for the hand. No tower, keep or castle: the corner is read against a plain wall, which removes the faults the review found in the garden plates.
- Reject on: any tower, keep, battlement, building, gate or window; buds, leaves, blossom or fruit; no low bough reaching left; trunk not on the right; a figure, face, animal or footprints; brick or modern wall, railings; lettering

**16. `plate-corner-blossom-day`** (5 tree and wall; edit; input aspect; seed 97502)

- Brief: Keep the camera, the walls, the trunk and every bough and twig exactly where they are. Only the tree in the foreground changes: the frost and snow are gone from its boughs, and every bough and twig of that one tree is covered in peach blossom, each flower pink at the heart and paling to pearl white at the edge, with no leaves and no fruit. The snow on the ground stays, a little wet and darker in a ring round the trunk. The far wall and the small trees behind stay grey, bare and frosted. Warm honey-gold sunlight comes from the upper right and the tree casts soft blue shadows on the snow. One small brown linnet with a grey head and a rose-red breast sits on a twig of the low bough.
- Negative: (the Space's fixed negative prompt; it takes none from the caller)
- Why: Same tree, same geometry, in blossom: an image edit of the picked winter plate keeps the branch structure, which two separate text-to-image runs cannot promise. State as in the shot bible section 8, 'Spring on one tree': blossom on this tree only, snow still on the ground, wall and far trees still in winter, no grass yet.
- Reject on: trunk or boughs moved, added or removed against the winter plate (overlay the two); blossom on the far trees, green grass, leaves or fruit; more than one bird, or a bird that is not a small brown finch; a tower or building appearing; a glow, sparkle or light rays
- Note: Edit route runs the Rapid-AIO-V19 4-step merge with fp8 storage: by the skill's reference-fix rule (reference-pipeline.md section 12) refpipe-freeze refuses a candidate of an edit job that ran quantized. A candidate from this route can be reviewed for design; it cannot be frozen as it is. Item 17 is the full-precision alternative.

**17. `plate-corner-blossom-day`** (5 tree and wall; t2i; 16:9; seed 97501)

- Brief: the farthest corner of a walled garden on the first morning of spring, seen from inside the garden at a low viewpoint one metre above the ground, in three-quarter view: a high plain wall of rough squared grey stone blocks with a flat stone coping capped with snow runs across the whole background, and a second wall of the same stone meets it at the corner far to the right; on the right of the picture, nearest the viewer, stands one old peach tree with a thick dark trunk whose crown runs out of the top of the picture; from the trunk one long bough reaches to the left towards the middle of the picture, bent down low, a little above the height of a small table; every bough and twig of this one tree is covered in peach blossom, each flower pink at the heart and paling to pearl white at the edge, with no leaves and no fruit; snow still covers the ground, wet and darker in a ring round the trunk, and the lower left of the picture is open snow; behind, in front of the far wall, two or three slender bare frosted young trees stand small and pale; warm honey-gold sunlight from the upper right, soft blue shadows on the snow, a clearing pale sky
- Negative: leaves, green leaves, fruit, peaches, berries, green grass, lawn, nest, glow, sparkles, light rays, lens flare, [N_PLATE]
- Why: Full-precision alternative to item 16 with the winter plate's seed and sentence order, for the case where the edit route is not accepted. Same geometry is not guaranteed and must be checked by overlay; the bird is left out here (the brief rules advise against naming a being on a plate) and has its own sheet, item 18.
- Reject on: branch structure differs from the picked winter plate beyond a drawing tolerance (overlay); towers, buildings, grass, leaves, fruit; blossom on the far trees

**18. `anchor-linnet-default`** (5 tree and wall; t2i; 1:1; seed 97503)

- Brief: one small linnet, a little brown finch with a streaked chestnut-brown back, a grey head, a short grey conical beak, a rose-red forehead and a rose-red breast, perched on a thin bare twig and seen from the side facing right, the whole bird in view, on a plain pale background
- Negative: second bird, flock, robin, sparrow, parrot, songbird with a long tail, crest, blossom, leaves, nest, [N_SHEET]
- Why: The bird of beat 9 (Wilde's garden has a linnet in scene 7; the shot bible, section 11 need 5, asks that it be checked against a real linnet).
- Reject on: not a small finch; red breast reaching the face like a robin's; two birds; text

**19. `anchor-gianthand-shotview`** (2 Giant hand; t2i; 1:1; seed 97204)

- Brief: a close view of [HAND], seen from a low viewpoint a little above the ground in three-quarter view from the front: the arm enters from the left edge of the picture and the hand lies on the ground with its back down and its palm upward, open and empty, the four fingers pointing to the right and a little towards the viewer, relaxed, slightly spread and slightly curved, the thumb lying apart on the near side, every fingertip in view, simple creases across the palm, on a plain pale ground with a plain pale background
- Negative: [N_HAND]
- Why: The coordinator's first need (22 December): the open hand, palm up, five digits, as the shot's own camera sees it at held pose K1 (lens 1.0 m above the snow, three-quarter front, the hand coming from frame left).
- Reject on: digit count not 1+4; palm downward or the hand on edge; a fist, a grip or a pointing finger; thumb on the far side (that would be a left hand); an object or figure in the hand; cuff missing or not ribbed brown wool; seen from straight above (not the shot's view)

**20. `plate-corner-buds-day`** (5 tree and wall; edit; input aspect; seed 97504)

- Brief: Keep the camera, the walls, the trunk and every bough and twig exactly where they are. Only the tree in the foreground changes: the snow and the frost have fallen from its boughs, the bark is dark and wet, and along every bough and twig of that one tree sit small swollen buds, closed, rose-pink at the tip. No flower is open, and there are no leaves. The snow on the ground stays; a few fresh lumps of fallen snow lie under the tree. The far wall and the small trees behind stay grey, snow-capped and frosted. The light stays overcast, soft and slate-blue, with no cast shadows.
- Negative: (the Space's fixed negative prompt; it takes none from the caller)
- Why: The middle state the coordinator asks for (22 December) and the shot bible's beat 8 describes: 'Wherever snow has left the wood, the bark is dark and wet and carries swollen buds', seen for more than a second before any opens. Same geometry by an edit of the picked winter plate.
- Reject on: trunk or boughs moved, added or removed against the winter plate (overlay the two); any open flower, leaf or fruit; buds on the far trees; snow still loading the hero tree's boughs; green grass; a tower or building appearing
- Note: Same quantized edit route as item 16: reviewable for design, refused at freeze. Item 21 is the alternative.

**21. `plate-corner-buds-day`** (5 tree and wall; t2i; 16:9; seed 97501)

- Brief: the farthest corner of a walled garden at the very end of winter, seen from inside the garden at a low viewpoint one metre above the snow, in three-quarter view: a high plain wall of rough squared grey stone blocks with a flat stone coping capped with snow runs across the whole background, and a second wall of the same stone meets it at the corner far to the right; on the right of the picture, nearest the viewer, stands one old bare peach tree with a thick dark trunk whose crown runs out of the top of the picture; from the trunk one long bough reaches to the left towards the middle of the picture, bent down low, a little above the height of a small table, with a few short bare twigs along it; the snow has fallen from this one tree, its bark is dark and wet, and small closed swollen buds, rose-pink at the tip, sit along every bough and twig; no flower is open; deep smooth blue-grey snow covers the ground with a few fresh lumps of fallen snow under the tree, and the lower left of the picture is open snow; behind, in front of the far wall, two or three slender bare frosted young trees stand small and pale; an overcast pale grey sky above the wall; soft slate-blue light with no cast shadows
- Negative: leaves, green leaves, open flowers, blossom, petals, fruit, peaches, berries, green grass, bird, nest, glow, sparkles, [N_PLATE]
- Why: Full-precision alternative to item 20 on the winter plate's seed and sentence order. Same geometry is not guaranteed and must be checked by overlay.
- Reject on: branch structure differs from the picked winter plate beyond a drawing tolerance (overlay); open blossom, leaves, fruit, grass; buds on the far trees; towers or buildings

Deferred: `plate-corner-golden-day`: the same tree in white blossom on golden branches with silver fruit (scenes 14 and 15; shot bible section 11 need 3). Not needed for f01s010-4; brief to be written from the picked winter plate once that exists.; `anchor-giant-old`: the old Giant: anchor-giant-old--c2 (2f50051b) stays the preferred old-state input; it is outside this shot. Its hands are drawn about 0.18 of his height; root's ruling 8 sets 0.16 (0.85 m), so the old sheet is close to canon on this point.
