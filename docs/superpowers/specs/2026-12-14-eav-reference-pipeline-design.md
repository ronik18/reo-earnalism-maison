# eav reference pipeline: stable pictures, bounded motion, autonomous check-and-fix and learning

Status: APPROVED by the owner on 14 Dec 2026, in chat: "Yes, approved, start the subagents in parallel - test it on
"The Selfish Giant" story. The eav-skill should be autonomously learning intelligently to ensure no mistake is repeated
in figures, hands, fingers, legs, gestures, edges, identity mismatch, violence breach, pronunciation errors, quality,
perfection etc."

The approval covers the design laid out in chat on 14 Dec 2026, in three messages answered with that "Yes":
- the reference-locked stills and the automatic check-and-fix line;
- the hosted motion roles (Kling 4, Veo 3.1 Lite, Seedance 2.5);
- the speed plan.

Scope: the next video onward. Thakurda keeps its per-still fixes (owner, 14 Dec 2026: "Wait, for Thakurda fix the
per-stills", and "i proposed the new pipeline changes for our next video onwards"). The pilot title is The Selfish
Giant (Oscar Wilde, English, public domain).

## 1. Why

### What Thakurda showed (production/audiovisual/thakurda/review/model-audit-20261214.md)

- **FLUX.1-schnell.** It made 363 of the film's still shots. Every one of the owner's 23 flagged still defects came from it: hands, arms without shoulders, floating or headless figures, an extra horse, faces in coins and windows, hair edges, and a beard on the clean-shaven Kailas.
- **Wan 2.2 TI2V-5B.** It made 23 motion shots in 85 takes, up to 11 takes for one shot, and produced the "ghost figures" defect.
- **Qwen-Image-Edit-2511.** 17 of its repairs entered the film, and none was flagged by the owner afterwards.
- **The cost of the loop.** About one owner review round a day, over five versions (g to k).

### What the hosted comparison showed (decisions.jsonl, 9 Dec 2026, scene f01s021)

The hosted video tools are clean when they start from a correct still, and they drift when they invent from text.

| Tool | From a repaired still | From text only |
|---|---|---|
| Kling 4 (ElevenLabs) | 3 of 3 clips clean: two hands, props, clean-shaven chin | wrong costume |
| Veo 3.1 Lite (vidIQ) | the best acting | full Veo 3.1 added a goatee to Kailas in every clip |
| Seedance 2.5 (vidIQ) | animates faithfully, defects included: a floating box, a detached hand, a goatee | — |

Seedance 2.5 also refused one shot through its content filter.

### The owner's goal

- Pictures right the first time.
- Checking and fixing done automatically before the owner sees anything.
- A skill that learns, so that no mistake repeats in figures, hands, fingers, legs, gestures, edges, identity, violence, pronunciation or quality.
- A much shorter turn-around per film.

## 2. Goals, non-goals, anti-goals

### Goals

- **G1. No free-drawn people.** Every still that shows a person or an animal is a Qwen-Image-Edit composition from owner-approved reference pictures.
- **G2. Motion that cannot ghost a figure.**
  - The default is a camera move over a checked still. It has no depth parallax unless the rendered frames pass the tear check.
  - Hosted image-to-video (Kling 4, Veo 3.1 Lite, Seedance 2.5) is allowed only from a still that passed every check, on at most 1 shot in 10 of a film, with one retake. After that, the shot falls back to a camera move.
- **G3. An autonomous check-and-fix line.**
  - It runs on every candidate before the pick and on the cut before delivery.
  - A fix recipe is set for each defect kind.
  - There are at most two fix rounds, then a fallback (crop or reframe, a camera move, or another shot).
- **G4. Learning.**
  - Every defect found, by the owner, a reviewer or a gate, becomes a durable rule or check that prevents it on the next generation. The rule lives in the lessons registry, the prompt-guard rules, shotlint and the detector thresholds.
  - A defect kind seen twice without a gate fails the film score until a gate exists.
- **G5. Pronunciation first time.**
  - Before any narration is bought, the source is scanned for words the voice is known to misread, and the spoken-forms list is proposed.
  - For Bengali: the owner's hasanta-ending forms কোন→কোনো, ভাল→ভালো, জুটিল→জুটিলো, পদাহত→পদাহতো, কখন→কখনো, এসেছ→এসেছো.
  - For English: names and archaic words.
- **G6. Speed.** About 2 days from approved text to the owner's review copy for a 25-minute film.
  - The owner's approvals happen in one sitting at the start: cast and location sheets, voice, pronunciation list.
  - Narration, pictures and music run in parallel.
  - GPU work runs as batched jobs on several pods.
  - Scenes are assembled as they pass.
  - Provider balances and credits are checked before any job starts.

### Non-goals

- Changing Thakurda's pipeline.
- New providers beyond those already accepted in `references/hosted-terms.json`.
- 3D rigs.

### Anti-goals

- **A1.** No FLUX.1-schnell still and no Wan clip in a title on this pipeline; the code refuses them.
- **A2.** No text-to-video.
- **A3.** No gate is lowered, and no `--accept*` is used to pass a defect.
- **A4.** The owner's picks, approvals, spending past caps, publishing and rights stay the owner's.
- **A5.** No violence or gore depicted. A "dark damp patch" must not read as blood (Thakurda lesson, 14 Dec).

## 3. The design

### 3.1 Policy

- A title opts in with `"pipeline": "reference-v1"` in its record or orchestrate settings. A new title defaults to it from 14 Dec 2026.
- `references/model-policy.json` lists the allowed models per role:
  - plates and sheets: `Qwen/Qwen-Image`;
  - shot stills and fixes: `Qwen/Qwen-Image-Edit-2511`;
  - motion: `kling-4`, `veo-3.1-lite`, `seedance-2.5` (hosted, image-to-video only), plus the camera glide.
    Owner amendment, 14 Dec 2026: "Include vidIQ's minimax tool in the new pipeline of the eav-skill as well." `minimax-h3` (vidIQ) joins the motion tools for object inserts and wide atmosphere shots with no recurring character, inside the same 1-in-10 cap and one-retake rule.
- Builders refuse FLUX.1-schnell stills jobs and Wan `film_clips` jobs for such a title, with a Stop that names the policy.

### 3.2 Reference sheets (owner's one approval sitting)

- **Character sheets.** For each bible character, and each costume state, make an anchor sheet:
  - front, three-quarter and profile;
  - hands visible and correct (five fingers each);
  - on a plain ground;
  - with Qwen-Image (the text-to-image sibling, Apache-2.0).
- **Location plates.** For each location and time of day, an empty plate with no people or animals, from Qwen-Image.
- **Candidates.** 3 per sheet or plate. The check line (3.4) runs first, then the owner picks once in a single sitting.
- **Freezing.** The picks are frozen by sha256 in `refs/refs.json`. The world bible names them.

### 3.3 Shot stills (composition, never free drawing)

- **Each shot with a figure** is an edit item:
  - the source is the location plate;
  - the refs (max 2, `MAX_EDIT_REFS`) are the character anchors;
  - the instruction comes from the shot's subject, framing and action;
  - the prompt guards come from the learned rules (3.5).
- **More than two characters.** These shots are composed in two passes (place A and B, then add C with C's anchor). Shot design keeps it rare (3.6).
- **Shots without figures** are a Qwen-Image-Edit reframe of the plate, or the plate itself.
- **Candidates.** 3 per shot. The first-pass pass rate is recorded. When it is at least 0.8 over 40 shots, root may drop to 2 candidates and logs a decision.
- **Batching.** One job covers a batch of scenes (40 to 60 shots), and several jobs run in parallel on RunPod. A faster editing variant (a Lightning 8-step LoRA for Qwen-Image-Edit-2511) is trialled on 20 shots. It is adopted only if its check pass rate is at least the full model's.

### 3.4 Check-and-fix line (before any pick and before delivery)

**Detectors** (local, CPU, deterministic). A detector the environment cannot run counts as unreviewed, never as a pass.
- hands and fingers count (the existing hand and face gates);
- face count against the shot's cast;
- identity similarity to the anchor (identitygate);
- extra figure or animal count;
- lettering (OCR);
- edges (edgegate);
- blood-like red regions near figures (the violence check);
- black bands.

**Review.**
- Independent review sub-agents read a batch sheet (`still-review sheet` over candidates, not only the cut) with canon.md and the learned review list.
- They record defects with severity and kind.
- An item is clean only with no high and no medium defect.

**Pick.** Root's pick is the clean candidate with the best `shot-score`. The owner does not pick shot stills; their review is the film.

**Fix recipes** (`references/fix-recipes.json`, kind → ordered actions):
- **hands, fingers, limbs, extra figures:** remove or hide with an edit, then re-compose from the anchors, then reframe or crop to exclude, then swap the shot.
- **identity:** re-compose with the anchor as ref 1.
- **lettering, smears:** a local touch-up (OpenCV bridge or inpaint, 0 CU).
- **violence or blood:** recolour or remove, then re-compose.
- **edges or parallax tear:** set the camera flat.

**Bounds.** At most 2 fix rounds per shot, then the fallback. Every round is logged in decisions.jsonl.

**On the cut.** `still-review` on the cut stays the film-score gate (from 14 Dec), with motion defects bound to the glide camera. Rendered glides and hosted clips get frame samples (first, middle and last, plus the motion-gate peaks) through the same review.

### 3.5 Learning (no mistake repeated)

- **A typed taxonomy.** `references/defect-kinds.json` holds the defect kinds with their aliases: hands, fingers, limbs, legs, gesture, extra_figure, floating_part, identity, costume, hair_edge, face_in_object, lettering, blood_violence, edge_tear, ghosting, pronunciation, pacing, audio.
- **Every recorded defect** (`still-review record/flag`, an owner flag, a gate fail) is appended to `learning/defects.jsonl` with the kind, the shot's features (framing, cast count, action words, hands visible) and its source.
- **`eav learn`** turns the defects into durable rules. It runs automatically after every review round and before every generation job:
  - **prompt guards:** per-kind instruction clauses for the editing model, for example "each hand has five fingers and joins its arm at the wrist" or "no faces or figures on coins, windows or fabric";
  - **shotlint rules:** a risk pattern in shot text (hands in action, more than 3 faces, animal groups, weapons, wounds, blood-coloured stains on a body or floor) becomes advice. After two hits it becomes a hard rule, and the paper edit must reframe;
  - **review-list lines** in the bible;
  - **detector thresholds:** proposed via `calibrate`, never lowered.
- **Registry entries.** Each rule is a `lessons-registry.json` entry naming its gate. A kind seen twice with no gate holds `film-score` below 80 ("lessons owed").
- **Pronunciation is learned the same way.** An owner-corrected word becomes a spoken-forms rule for every later title in that language (`references/spoken-forms-<lang>.json`, the global list), and `eleven spoken` applies it before any take is bought.

### 3.6 Shot design rules (shotlint, reference-v1)

- Hands rest or stay out of frame unless the action needs them. A needed hand action is a close shot of one hand.
- At most 3 faces per shot. Crowds are silhouettes or backs.
- No animal groups of more than 2. A horse and carriage is drawn from a side view, with the horse count stated.
- No lettering. No weapons pointed. No wounds or blood.
- Motion shots (hosted) are at most 1 in 10 per film, and each names its role:
  - Kling 4: hands, props, two people;
  - Veo 3.1 Lite: a facial expression or gesture close-up;
  - Seedance 2.5: background motion without close faces.

### 3.7 Speed

- **`make` opens with the one owner sitting:** sheets, voice, pronunciation list, quote.
- **Narration, sheets and music jobs start together.** Shot batches start as each scene's plan is approved, and scenes render as soon as their stills pass, using the shots-cache.
- **Preflight** (`eav preflight-spend`) reads the RunPod balance (API), the ElevenLabs credits and the vidIQ credits before any job. It stops with what is missing instead of queuing jobs that fail. On 14 Dec, 17 Thakurda jobs failed with "balance too low".
- **Delivery is one step:** rebuild, film-score, qc, the 7-part split and the R2 upload.

## 4. What is left to the builder

- Exact module boundaries inside each lane.
- Detector implementations where the environment lacks a model. Such a detector reports `unreviewed`, never pass.
- Test fixtures.
- The pilot's scene plan.

## 5. Pilot: The Selfish Giant

- **Title root.** A new title root `production/audiovisual/selfish-giant-ref`; the old `the-selfish-giant` root is untouched.
- **Narration.** It reuses the existing ElevenLabs English narration takes (archived set in `the-selfish-giant/takes`) where the owner approved them, else a quote for new ones.
- **Spend.**
  - RunPod (Qwen-Image, Qwen-Image-Edit) runs inside the repository caps through the runpod-jobs workflow, once the RunPod account has funds. On 14 Dec it had none; adding funds is the owner's.
  - Hosted clips run inside the recorded caps.
- **Owner steps.** The owner's sitting (sheets) and the owner's watch stay the owner's.
- **What it measures:**
  - first-pass check pass rate;
  - fix rounds per shot;
  - defects reaching the owner;
  - GPU and credit spend;
  - wall-clock from plan approval to review copy.
