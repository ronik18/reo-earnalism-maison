# Model licences and compliance

Determined 25 November 2026 from the licence texts on the Hugging Face Hub (read via the Hub
connector): the `diffusers/stable-diffusion-xl-1.0-inpainting-0.1` card (`license: openrail++`,
base model `stabilityai/stable-diffusion-xl-base-1.0`), that base model's `LICENSE.md`
("CreativeML Open RAIL++-M License dated July 26, 2023", Copyright (c) 2023 Stability AI), and the
`CIDAS/clipseg-rd64-refined` card (`license: apache-2.0`). This is a reading of the licence text
for this skill's use, not legal advice.

## SDXL inpainting (CreativeML Open RAIL++-M): what governs our use

- **Outputs are ours to use, including commercially.** Section III, paragraph 6: "Except as set
  forth herein, Licensor claims no rights in the Output You generate using the Model. You are
  accountable for the Output you generate and its subsequent uses. No use of the output can
  contravene any provision as stated in the License." Publishing retouched stills in films on
  Maison (paid or free) and in reels/trailers on YouTube is a use of Output.
- **Distribution conditions do not apply to us.** Paragraph 4 (pass the licence on, carry the
  use restrictions into downstream agreements, mark modified files) applies to distributing
  "the Model or Derivatives of the Model", which includes hosting it as a service. We only run
  the unmodified model in our own Colab job and publish images. We never ship, host or
  fine-tune the weights. If that ever changes, paragraph 4 applies in full.
- **Use restrictions (Attachment A) apply to every use.** We may not use the model: unlawfully;
  to exploit or harm minors; for verifiably false information meant to harm; to generate
  harmful personal data; to defame or harass; for adverse fully automated decisions; to
  discriminate or to exploit a group's vulnerabilities; for medical advice; or for justice,
  law-enforcement, immigration or asylum administration. Illustrating public-domain literature
  (Tagore, Wilde) falls outside every item.
- **The minors clause in practice.** Several stories have child characters (বিচারক's Hemshashi
  is a 14-year-old child widow; the children and the boy in The Selfish Giant). The skill already
  limits retouch to small masked areas of finished stills and to story-faithful, non-sexual,
  dignified depiction. Never retouch a child character's body or clothing beyond restoring the
  story's described dress (for example a plain white widow's sari or bare forehead), and never
  in a way that sexualises, demeans or endangers a child. The pick review checks this.
- **"Research purposes" on the model card.** The card's "Direct Use" says "intended for research
  purposes only". The licence itself grants a "perpetual, worldwide, non-exclusive, no-charge,
  royalty-free, irrevocable copyright license", says it is "informed by the model card", and
  sets only Attachment A as the binding use restrictions. We treat the card text as the
  developers' guidance on fitness, not as a ban on commercial use of outputs: the licence
  grants output use expressly. The residual risk is low. To remove it entirely, a stricter
  route is to retouch only with Apache-2.0 models.
- **No attribution is required for outputs.** Nothing about AI is shown on screen in any film
  or reel (R9, owner, 28 Nov 2026): the AI disclosure lives off-screen, written into each media
  file's metadata and shown on Maison's title page and player. We record the generator and
  licence per still.
- **No warranty, including on training data.** Section IV disclaims non-infringement. As for
  every generator here, the pick review rejects any still that resembles a recognisable real
  person, logo or existing artwork.
- **Trademarks.** We never use Stability AI's names or logos or suggest endorsement.

## CLIPSeg (Apache-2.0)

Masks are internal working files, never published. Apache-2.0 allows commercial use. Its notice
obligations attach to redistributing the model or its source, which we do not do.

## Qwen-Image-Edit-2511 (Apache-2.0): edit

`job edit` uses `Qwen/Qwen-Image-Edit-2511` (Hub card `license: apache-2.0`, tag
`diffusers:QwenImageEditPlusPipeline`, ~20.4B parameters; its text encoder is Qwen2.5-VL-7B,
shipped in the same repo under the same card), read 25 November 2026 through the Hugging Face
connector. Apache-2.0 permits commercial use of the model and places no restriction on outputs;
its notice and attribution obligations attach to redistributing the weights or code, which we do
not do (we run the unmodified model in our own Colab job and publish images). There is no
use-restriction attachment as in OpenRAIL; our own rules still apply: the child-depiction rule
below and the pick review against likenesses of real people, logos or existing artwork. The
notebook re-reads the card's `license` field before any download and refuses anything but
`apache-2.0` (its own allowlist; the retouch allowlist is not reused). Edit follows the same
child-depiction rule as retouch and touch-up: an edit of a child character only restores the
story's described age, dress and bare skin (a plain white sari, a bare forehead, earlobes or
wrists, a child's face), never alters a child's body, and never sexualises, demeans or endangers
a child.

## OpenCV (Apache-2.0): touch-up

`eav touchup` uses `opencv-python-headless` (Apache-2.0 since OpenCV 4.5.0; the wheel bundles
FFmpeg and other libraries under their own permissive or LGPL licences, which we do not
redistribute). It is a library run in our container, not a generative model: no weights, no use
restrictions, no attribution on outputs. The Telea and Navier-Stokes inpainting algorithms are
patent-free. Touch-up follows the same child-depiction rule as retouch: only restore the story's
described dress or bare skin (a plain white sari edge, a bare forehead, earlobes or wrists), never
alter a child's body, and never in a way that sexualises, demeans or endangers a child.

The face and eye gate (`eav facegate`, `qc` faces, 28 Nov 2026) uses the same OpenCV library and **no model**:
classical sclera and pupil geometry, nothing downloaded, nothing published (its sheets are review files). MediaPipe
Face Landmarker was not used locally: it needs a downloaded `.task` model and is built for photographs, and its
eye-openness check had already missed the scene 14 double pupil. If the OpenCV import fails the gate does not run
and `qc` records `not_run:faces`, a failure (fail closed).

## Cinematic film models (27 November 2026)

Determined from each card's `license` field as the notebooks re-read it at run time (the check
fails closed: a card that cannot be read means the model is not loaded).

- **Wan 2.2 TI2V-5B** (`Wan-AI/Wan2.2-TI2V-5B-Diffusers`): Apache-2.0, commercial use of the model
  and its output permitted; no OpenRAIL attachment. Generator audio is always muted. `film_clips`
  allowlist: `apache-2.0` only.
- **Depth Anything V2 Small** (`depth-anything/Depth-Anything-V2-Small-hf`): Apache-2.0. **Base and
  Large are non-commercial and excluded**; the notebook raises on any other depth repo. Depth maps are
  working files for the glide, never published.
- **MediaPipe Face and Hand Landmarker**: Apache-2.0, declared in the notebook (there is no Hub card to read); gate-only, nothing published.
- **OWLv2** (`google/owlv2-base-patch16-ensemble`) and **DINOv2-small** (`facebook/dinov2-small`):
  Apache-2.0 on the Hub (read 27 Nov 2026). Gate-only. Run-time allowlist for gate models:
  `apache-2.0`, `mit`.
- **CLIP is excluded.** Its model card carries no licence and puts any deployed use, commercial or
  not, out of scope; the character-lock check uses DINOv2-small instead. Adding a model needs a card
  that grants commercial use and the owner's approval.
- **Whisper** (`openai/whisper-large-v3-turbo`, MIT card): permits commercial use; runs the narration word check
  in Colab (`software/eav/templates/words_cell.py.txt`). The cell reads the card's licence at run time and
  allows only `mit` or `apache-2.0` (the other `openai/whisper-*` cards read apache-2.0, read 2026-11-27);
  anything else stops the cell before any download. The revision is resolved at run time and recorded in
  `transcripts.json`.
- **Eleven v4 narration**: ElevenLabs Creator plan, whose paid tier carries the commercial licence for
  generated audio (owner decision 24 Nov 2026, v4 chosen 26 Nov); credits only, never top-ups.
- **Sound effects**: only CC0 files, or public-domain files whose author released them to the public
  domain worldwide (Commons categories show the author's own release); country-limited or age-based
  public-domain files (PD-US, PD-old, PD-Art …) are refused because the 47-region publication policy
  needs worldwide status. Original synthesis is dedicated to CC0. Each file's page and licence are
  recorded.
- The child-depiction rule above applies to every new still, clip and edit: named minors only in
  dignified close-ups.

## How the record and clearance carry this

- Each retouch job records the model repos, resolved revisions and the card licence
  identifiers printed by the notebook preflight, which refuses anything outside
  `openrail++`/`apache-2.0`/`mit`.
- A title's clearance evidence (`publishing.md`, "generator and music licences") lists, for any
  film that uses retouched stills, "SDXL Inpainting 0.1, CreativeML Open RAIL++-M (2023-07-26),
  outputs only; Attachment A use restrictions reviewed: none applicable", with the retouch job
  ids.
- Each edit job records the model repo, resolved revision, the `apache-2.0` card licence the
  preflight printed, the pinned and installed diffusers versions and the precision used. A title
  whose film uses an edited still lists "Qwen-Image-Edit-2511, Apache-2.0, outputs only" with the
  edit job ids.
- Platform rules sit on top of this and are handled elsewhere: AI-content labels on social
  posts and the 2026 IT Rules disclosure (reel recipe), and Maison's 47-region publication
  policy.

## YuNet (MIT) and SFace (Apache-2.0): the identity gate

The character-consistency gate (`eav/identitygate.py`, `qc` gate `identity`) runs two OpenCV Model Zoo ONNX files on
CPU through OpenCV. They are downloaded only by `python3 -m eav.cli fetch-models`, checked against the size and sha256
pinned in `software/models-identity.txt` (the Git LFS oids at opencv_zoo commit
`48b10fa505aeb51fbd127fc60a5c660040e823b7`), stored as `<name>-<sha256[:12]>.onnx` in `$EAV_MODEL_DIR` or
`production/audiovisual/models/` (gitignored) and never committed or redistributed.

| name | URL | sha256 | licence (file) | use |
|---|---|---|---|---|
| yunet | `https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/face_detection_yunet_2026may.onnx` (229738 bytes) | `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0` | MIT (`models/face_detection_yunet/LICENSE`) | face boxes and five landmarks |
| sface | `https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/face_recognition_sface_2021dec.onnx` (38696353 bytes) | `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` | Apache-2.0 (`models/face_recognition_sface/LICENSE`) | embedding: assigns faces to characters; its cosine is advisory, never a verdict |

Both licences allow commercial use; their notice obligations attach to redistributing the files, which we do not do.
SFace's training data carries its own terms: the gate uses it only as an internal measurement of our own stills and
takes, and nothing it produces appears in published media.

## Hosted models on vidIQ: MiniMax H3 768p, Veo 3.1 Lite and Fast 720p (film clips)

Owner approval, 7 Dec 2026: these three models, at these sizes only, may make film clips on the vidIQ hosted route
(a deviation from the free stack, [free stack](free-stack.md)). **Their terms are not recorded.** This file states no
provider terms: the owner reads each model's terms and records the version, the date read, who read them and whether
commercial use of the outputs is allowed in `references/hosted-terms.json` (all null as shipped); the import refuses a
model whose entry is not fully filled. Rules, caps and gates: [hosted clips](hosted-clips.md). Hosted clips are not in
`adopt.MODEL_LICENCES`, so `clip-touchup` and promos refuse them.

## ACE-Step v1 3.5B (the score model): what is read and what is not

Hub id `ACE-Music/ACE-Step-v1-3.5B` (the Hub moved it from the `ACE-Step/` namespace; the old id still redirects, and
`colab_jobs.MUSIC_REPO` now names the new one). Read at first hand on 18 December 2026, 04:20 UTC, with curl from this
runtime, at revision `82cd0d7b6322bd28cd4e830fe675ddb6180ce36c` (last modified 22 May 2025). This is a reading of what the
repository publishes for this skill's use, not legal advice.

| What | Received | Bytes | sha256 |
| --- | --- | --- | --- |
| `https://huggingface.co/ACE-Music/ACE-Step-v1-3.5B/raw/main/README.md` (the model card), HTTP 200 | 18 Dec 2026 04:20 UTC | 3513 | `b5674b0c01f5b8e6e38291f1d36baa749a60f5cd5c450b70d23e247a772d930f` |
| `https://huggingface.co/api/models/ACE-Music/ACE-Step-v1-3.5B` (metadata), HTTP 200 | 18 Dec 2026 04:20 UTC | 2875 | `ad16c830806523d3461e7ba1360d66d586e91ffa7f790e1de113edf421aba6e6` |
| `.../raw/main/LICENSE`, HTTP 404; the repository lists no licence file (14 files, none named LICENSE) | 18 Dec 2026 04:20 UTC | none | none |

The files are kept outside git (receipts of this session); only the hashes are recorded here. Licence tag: `license:
apache-2.0` in the card's front matter; "**License:** Apache 2.0" under Model Details. The card says nothing else about
licence terms, so the weights' published licence evidence is the card's declaration alone.

Quoted exactly from the card:

- Commercial use: no sentence speaks of commercial use or of the ownership of generated music.
- Training data: no sentence speaks of the training data or its rights.
- Out-of-scope use: "The model should not be used for: - Generating copyrighted content without permission - Creating
  harmful or offensive content - Misrepresenting AI-generated music as human-created".
- User responsibility: "Users should: - Verify originality of generated works - Disclose AI involvement - Respect
  cultural elements and copyrights - Avoid harmful content generation".

Cross-check with the second reader's receipts (`production/audiovisual/earth-stops-second-host/sound-licences-20261218.json`
on `origin/codex/earth-support-20261217`, read through git): the same card hash, byte length and revision, the same absent
LICENSE (HTTP 404), and the same finding that no generated-output clause exists. It also hashed the pinned code
repository's Apache-2.0 `LICENSE` (sha256 `1402dd74e3b2fecdfc7cd4427a924b93cbd134eb96f09d0df80dcd01fc29102a`, 11359 bytes) and
README; this reading did not open those and relies on that record for them. No disagreement.

- **What that supports.** Apache-2.0 places no field-of-use limit on running the model, and the skill only runs the
  unmodified model in its own job and publishes audio; it does not ship, host or fine-tune the weights. It is not a
  statement that the output is owned, copyrightable or free of third-party claims.
- **What a release row must therefore say.** `origin` `ai_generated`, `ownership_claim` `owner_authorised_use` (never
  `exclusive_owned`), `commercial_use_clause` quoting the grant relied on (Apache-2.0 sections 2 and 3 as to the licensed
  Work, with the card's absence of any output clause stated), `restrictions` "none stated in the licence as read", a
  Content ID check, and the synthetic-music disclosure ([release compliance](release-compliance.md)).
- **Not yet bound, and required before a score made with it is released.** The music notebook pins the code to one
  commit and resolves the weight revision when it runs; the job's generation record carries the revision and the weight
  hashes it used. Until a job has run, this section covers the repository as read, not the files a job used.
- **Not settled by a licence.** Whether generated music is original enough to publish, and how AI involvement is
  disclosed, are the owner's calls (rights and the synthetic-content disclosure). A stem that resembles a known work is
  rejected at the listen, whatever the licence says.
