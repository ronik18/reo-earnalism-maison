# EAV quality rescue: identity-safe, hand-safe production pipeline

Status: DRAFT for owner approval (9 Dec 2026). Nothing in section 6 is built or spent until the owner approves. The
30 s comparison renders (section 7) are labelled throwaway spikes.

Evidence: `reports/AI character animation pipeline options.md` (research report, scratchpad of the 9 Dec session; every
price in it is a search-summary or reseller figure and must be re-checked live) and the owner's 3/10 review with ~20
screenshots of the 27:50 Thakurda film.

## 1. Intent

The owner rates the current Thakurda cut 3/10: wrong finger counts, misplaced hands, three hands on one person, no stable
outline while a character moves, identity that changes between scenes, "ভালো" spoken as "Bhal", pauses in the wrong
places, no opening hook or subscribe appeal, and no animated Earnalism logo at the end. qc and film-score pass (94.6)
because they test what a gate can see; they do not test whether the film is worth watching. This design makes the pipeline
produce a film that stands out, with 3D-feeling animation that fits the story being read.

## 2. What I found (root causes, not symptoms)

1. **The defects are in the stills, not only the motion.** In the 33.6 s slice of scene f01s021 (20:00-20:33), six of seven
   shots are depth-glides of a single FLUX.1-schnell still; only shot 3 is a Wan clip. A glide cannot add a finger. Each
   still is drawn alone, so nothing ties Kailas's face in shot 5 to shot 7 or to the bible (chin canon: clean-shaven; the
   picked still of shot 5 still has a goatee).
2. **"Bhal" is the source spelling, not a voice fault.** The 1900s text writes ভাল (15 times), and past-tense verbs
   such as ছিল, হইল, গেল, দিল, করিল, লাগিল, উঠিল, পাইল (about 45 tokens in Thakurda) without the final ো that speakers
   say. A TTS reads what is written. The owner's examples ("Jailo" read as "Jail", "Pailo" as "pail") are the same class.
3. **Pause placement is left to the voice.** Takes are 20-45 s of text; the voice decides where to breathe.
4. **The film opens cold and ends on a static card.** No hook, no subscribe appeal, no animated logo.
5. **Gates measure compliance, not quality.** qc passed all checks on a film the owner rates 3/10.

## 3. Goals, non-goals, anti-goals

Goals: recurring characters look like the same person in every shot; hands have the right count and attach to the right
arm; outlines stay stable in motion; narration says every word as spoken Bengali and pauses at clause ends; a hook in the
first 10 s; one subscribe ask after value; an animated logo outro; each fixed defect becomes a gate so it cannot return.

Non-goals: rewriting the approved architecture, publishing, clearance, buying a new provider plan.

Anti-goals (a failure even if it technically works): a prettier film that costs more than the caps; a gate that passes
because it cannot see; altering the official logo pixels; inventing a face for a real person; hiding AI disclosure.

## 4. Constraints that bind the choice (all from AGENTS.md and the skill's own references)

- Modal per-title cap US$10 (title overrides in rates.json); hosted route caps 2,640 credits per film and 3,600 per month,
  hosted models `minimax-h3` 768p and `veo-3.1-lite/fast` 720p only, image-to-video from the picked still, and the
  model terms are not yet recorded by the owner (so a hosted clip cannot be imported today).
- Six active regions (IN, US, GB, SG, PH, TH). Hunyuan3D 2.1's licence excludes the UK, so it is out. FLUX.1 Kontext
  [dev] is non-commercial, so it is out. Mixamo's terms restrict AI-training use, so prefer CC0 animation (Quaternius).
- Spending, provider choice and plan changes, the owner's picks and approvals, and deviation from the approved design stay
  with the owner. Root decides and logs tooling judgement calls (autonomy amendment, 5 Dec 2026).

## 5. Approaches considered

| | A. Rigged 3D, cel-shaded (Blender) | B. Hosted reference-conditioned video | C. Identity-locked stills + short Wan clips (Modal) |
|---|---|---|---|
| Hands / identity / outline | fixed by construction; bad poses still possible | reduced, not guaranteed; no independent benchmark | stills repairable (Qwen-Image-Edit + HandRefiner); video loosely held |
| Cost per 30 s | near zero GPU, ~30+ min CPU render per 30 s of a simple scene | list $1.80-12 single pass; 3-10x with retakes (assumption) | ~$0.2-0.4 video, plus keyframes |
| Cost per 30 min | ~29 CPU hours at 2.4 s/frame, needs GPU or more cores | $108-720 single pass | $11-24 single pass, $25-100+ with retakes (cap is $10) |
| Main risk | building 3-4 characters, rigs, hand acting, lip sync in Bengali; Freestyle outline unverified here | terms unrecorded; Seedance 2/2.5 not on the approved list | over the $10 cap at full length unless most shots stay glides |

Recommendation (my judgement, to be approved): **C as the spine, B for hero close-ups, A only if a cast of three can be
built once and reused across the whole Tagore series.** C fixes the actual root cause (the stills) cheaply and inside the
caps. Use hosted H3 (approved model) for the few shots where a face or both hands carry the moment. Start A with a proof
of one character before any commitment, because it is the only route with guarantees but also the largest build.

## 6. The pipeline (what changes), pending approval

1. **Character canon per title.** One reference sheet per recurring character (front, three-quarter, profile, hands,
   costume, props), made once, hash-recorded, owner-picked. Every still, edit and clip cites the sheet.
2. **Identity-locked stills.** Qwen-Image-Edit-2511 (Apache-2.0) edits from the sheet (existing `edit` job); best-of-N per
   shot; picks gated by face identity, hand count and finger count on the picked still before any motion is bought.
3. **Motion by risk.** Hands in frame or a face speaking: hosted H3 image-to-video or a short Wan clip from the gated still;
   everything else: glide. Any clip whose hands fail the hand gate is rejected, never overridden by default.
4. **Hand gate.** Count visible hands per person (more than two fails), fingers per hand (five), arm attachment. MediaPipe
   misses many stylised hands, so a miss means human review, not pass. The owner's screenshots become the test set.
5. **Narration lexicon.** A per-title `specs/pronunciation.json`: rule-based respelling (final ো for past-tense -িল/-ইল/-েল
   forms and ভাল, with a noun exception list such as তৈল, শাল, কাল for time) applied only to the text sent to the voice, so
   captions and the source stay unchanged. Because eav's reserve step requires the script's words to equal the take's
   words, the respelling is either (a) an ElevenLabs alias dictionary (script unchanged), or (b) a recorded
   `tts_text` layer that the words check hashes separately. Which of the two works on Bengali is unverified, so the first
   step is a 10-sample A/B the owner can listen to.
6. **Pause plan.** Generate per clause, insert recorded silences (comma 250-400 ms, sentence 600-900 ms; my suggestions),
   verify the placed pauses by forced alignment. Replaces voice-chosen breaths.
7. **Hook and outro.** First 8-10 s: the film's most striking shot with one Bengali line, then the title; one subscribe
   ask after the first story beat; animated Earnalism logo outro (5 s, final frame pixel-identical to the card, end screen
   placement in the last 5-20 s per YouTube Help) with an audio sting. Built and verified in this session (section 7).
8. **Quality gates beyond qc.** A scorecard judged on the owner's own failure list (hands, identity, outline, pronunciation,
   pause positions, hook, outro); a failing item blocks a "ready for the owner" claim even when qc is green.

## 7. Spikes run on 9 Dec 2026 (throwaway, for comparison)

- Slice: scene f01s021 shots 1-7, 33.6 s, film time 19:59.8-20:33.4 (Kailas reads to the disguised friend; gold plate in
  two hands; Ganesh holds two objects; Kailas close-up).
- Shared: animated logo outro and hook card, built from the official logo file with masks and uniform scale only.
- B (hosted): MiniMax H3 768p with reference images, shots 2, 3, 5, 6 rendered (132 credits). The auto-mode check denied
  shots 1, 4 and 7, so those use the current glides. These clips are not importable under the approved route (they used
  reference ingredients, not the picked still, and the terms are unrecorded).
- A and C: not rendered. C needs an `edit` job and Wan clips on Modal (~20-30 min on the workflow); A needs one character
  built and rigged. Both are quoted in the owner message, not started.

## 8. Left to the builder

Reference-sheet format and hashing; the hand gate's detector (MediaPipe plus a VLM check); the lexicon's exception list;
the alignment tool for pause verification; how the hook line is written per title (Bengali first, English second).

## 9. Open decisions for the owner

1. Approve C-spine + B-hero (or choose A).
2. Approve running the C comparison on Modal (within the US$10 cap) and the three denied H3 shots (about 84 credits).
3. Record the vidIQ model terms (`hosted-terms.json`) and a `usd_per_credit` so the dollar cap can be checked.
4. Approve the narration-lexicon approach and a 10-sample listen for ভালো and the past-tense forms.
5. Confirm the hook line and whether the subscribe ask may appear once after the first story beat.
