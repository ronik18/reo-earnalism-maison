---
name: "earnalism-reels"
description: "Produce @theearnalism Reels/Shorts (Bengali or English, any topic) with @watchsquint's experience: paradox hook on frame 1, looping one-subject story, calm narration, fact-checked script, shot prompts, caption."
---

# Earnalism Reels — Squint-grade knowledge shorts on any topic

Use this whenever the user wants a reel, short, video script, voiceover, shot list, AI video prompts, caption or full production pack for Earnalism (Bengali or English), or says things like "make an earnalism reel about X", "turn this fact into a short", "squint-style video", "write the hook/script for our next reel", or hands over clips/voiceover to assemble.

Every reel should make a viewer stop on frame 1, stay for the whole cycle, rewatch the loop,
and send it to someone with "did you know this?!". Content can be any topic the owner picks
(science, nature, culture, history, books, the body, everyday objects); the *experience* is fixed.

Before the first reel in a session, read Part A (Squint DNA) below — it is the
reverse-engineered blueprint of the reference channel and explains *why* each rule below exists.

## Standing owner rules for every video and post (December 2026)

These come after this file was first written and override anything in it that says otherwise.
The canonical text is in `AGENTS.md` and the `earnalism-audiovisual` references.

- **End sequence** on every video: a short hold, a truthful glimpse of the next film of the same
  line, the approved Earnalism logo video unchanged, then Like and Subscribe
  ([bookends.md](https://github.com/ronik18/reo-earnalism-maison/blob/main/skills/earnalism-audiovisual/references/bookends.md)).
- **Watermark:** the official emblem alone, small, top right, no words and no glow, and never over
  on-screen text. A master that covers text fails.
- **Audience:** never declare a video "made for kids"; films are made for a general adult audience.
- **Background score** follows the score arc: a hook in the first 15 seconds, a lift at each turn,
  up in the pauses, always behind the voice ([score.md](https://github.com/ronik18/reo-earnalism-maison/blob/main/skills/earnalism-audiovisual/references/score.md)).
- **Disclosures:** only what law, the platform's policy or a licence requires. Licence credits,
  rights records and the platform's own synthetic-content declaration stay, answered truthfully.
- **Ready means the ready bar** (1 January 2027): a reel is called ready only when `ready_check.py` prints
  READY for that exact file: claims with evidence, every question answered, three fresh reviews by reviewers who made
  none of it, 95 or more (or the mark the owner gave its series in `release-marks.json`), nothing unjudged. Under 95
  it is never called 9.5
  ([ready-bar.md](https://github.com/ronik18/reo-earnalism-maison/blob/main/skills/earnalism-audiovisual/references/ready-bar.md)).
  The contact sheet of step 6 is a maker's look, not a review.
- **No person in the review loop:** no one is asked to review, listen, watch or pick. Use validated
  model checks, measurements and an independent reviewer that did not make the work, and state what
  nobody judged. The owner alone publishes.

For this skill they replace: "no subtitles, stickers, logos" (the emblem watermark is on every frame),
"no CTA" for the end sequence only (the voice still carries none), the burned-in AI label unless a law,
platform policy or licence requires it, and the native-speaker approval of voices.

## First-time setup in a session
The helper scripts live in Part C of this file. Before step 1, write each one to
`earnalism_tools/scripts/<name>.py` exactly as given (only once per session), and run them from
there. Every `references/<name>.md` mentioned below refers to the matching section in Part B.
Requires ffmpeg/ffprobe for assembly and QC.

## What you deliver
A reel folder (scaffold with `python scripts/new_reel.py "<topic>" --duration 60 --lang en,bn`)
containing:
1. `brief.md` — the truth, the loop moment, stages, tie-in, 5 hook candidates, world bible
2. `fact_sheet.md` — every claim with 2 independent sources
3. `script_en.txt` (+ `script_bn.txt` when Bengali is wanted) — VO-ready text (numbers as words)
4. `shotlist.csv` — one row per shot with keyframe prompt, motion prompt, negatives
5. voice direction (engine, voice, style prompt, tags) inside `production_pack.md`
6. `caption.md` — Title-Case hook + emoji, full script (digits), sources line, ≤5 hashtags
7. If clips + voiceover exist: the assembled master `reel_<slug>.mp4` and its contact sheet

Unless the user asked only for files, also present the finished pack as one readable document
(a Docs artifact if available), with the hook and script up front.

## Workflow

### 1. Pick the angle (the most important 5 minutes)
- Find the **one surprising, true thing** about the topic. If nothing is genuinely surprising,
  say so and suggest a better angle — a weak truth can't be rescued by production.
- Find the **cycle or journey** hidden in the topic and the **loop moment** (the strangest
  image, which will be both the first and last frame). `references/script-writing.md` §1 has a
  table for turning any topic type into a loop arc.
- Find a **Bengal / South-Asian tie-in** if one exists honestly (local name, food, craft,
  place). This is Earnalism's equivalent of Squint's makhana moment and the main comment/share
  trigger for our audience.
- Choose length: 60 s for one striking fact, 90–120 s for a full cycle. Never ≥180 s.

### 2. Research & verify before writing
Search the web for every fact you intend to use; don't trust memory for numbers. Build
`fact_sheet.md` per `references/fact-check-and-compliance.md`. Two independent sources per
number/superlative; hedge with "up to / about / can". Cut anything you can't verify — a wrong
number turns the comments into a correction thread and Instagram de-recommends exaggeration.

### 3. Write the hook and script
Follow `references/script-writing.md`. Write 5 hooks, pick the truest/shortest/most visual.
Structure: hook → explain the hook → stages (one sentence = one shot) → tie-in → loop close.
Then run:
```
python scripts/check_script.py script_en.txt --duration 60
python scripts/check_script.py script_bn.txt --duration 60 --lang bn
```
Fix every FAIL; fix warnings unless you have a reason. Bengali is re-written, not translated.

### 4. Shot list & visual prompts
Follow `references/visual-generation.md`: world bible → reference stills → one keyframe per
shot → image-to-video, 5–8 s per shot, mute generator audio. Shot 1 literally shows the hook.
The last shot ends on (a near-copy of) the first frame so the replay is seamless. Write prompts
for the model the owner uses (default Kling 4.0; budget Wan 3.0 / MiniMax H3). If the session
has a video- or image-generation tool, generate; otherwise deliver copy-paste-ready prompts.

### 5. Voice
Follow `references/voice-and-audio.md`. One fixed channel narrator voice per language
(default ElevenLabs Eleven v4; Bengali by listening test vs Gemini TTS). Calm, warm, intimate,
unhurried — wonder, never hype. Voice starts at 0.1 s. Rhythm comes from the text (short
sentences, line breaks, an occasional ellipsis), not SSML. Generate the hook 3–5 times and keep
the best read.

### 6. Assemble & QC (when clips and VO are available)
```
python scripts/assemble_reel.py --clips shots/ --vo audio/vo_en.wav --bed audio/bed.mp3 \
       --out reel_<slug>.mp4 --grade --ai-label "AI-generated visuals"
python scripts/contact_sheet.py reel_<slug>.mp4 --frames 24
```
The assembler fills 9:16, fits the timeline to the voice, soft-crossfades, ducks the bed under
the voice and masters to −14 LUFS / −1 dBTP at 1080×1920@30. Open the contact sheet and check
anatomy, stray text, colour jumps, and that the last frame flows into the first. Fix by
regenerating shots, not by keeping wrong pictures.

### 7. Package & publish
Follow `references/publishing-and-growth.md`: caption format, ≤5 hashtags, cover = frame 1,
AI label toggled on Instagram and YouTube ("Altered or synthetic content"), music licence noted.
Suggest a Trial Reel A/B (two hooks or two first frames) when the account has 1,000+ followers.

## The non-negotiables (and why)
- **True paradox hook on frame 1, picture proves it.** The first second decides the scroll;
  a hook that isn't paid off is clickbait and gets de-recommended.
- **One subject, one world, time moving forward.** Continuity is what makes AI footage feel
  like a real documentary instead of a slideshow — and it's what keeps YouTube from classifying
  us as templated "inauthentic" AI content.
- **Loop close.** The ending re-enters the opening so replays feel like continuation.
- **Clean frame by default** — no subtitles, stickers, logos. The image is the hero. (Small
  first-3-second AI label is the one exception, for India's IT Rules 2026.)
- **No CTA or engagement bait in voice or caption.** It breaks the spell and Instagram penalises bait.
- **Every number sourced.** Credibility is the brand.
- **Vary the template.** Rotate topic types, lengths, hook patterns, music; never post
  near-duplicates. Mass sameness is what platforms demonetise.

## Adapting when things are missing
- No video tools/credits: deliver the full pack with prompts; the owner generates and returns
  clips, then run step 6.
- No TTS access: deliver the VO text with direction notes; any good human read also works —
  keep the same calm register.
- Owner supplies only a topic: do everything from step 1. Owner supplies a script: still run
  steps 2–3 checks and flag weak hooks or unverified numbers before producing.
- Bengali requested: produce both languages; have a native speaker approve the first few voices.

Model names, prices and platform rules below are current as of Nov 2026; when a
reel depends on them (e.g. choosing a video model), one or two searches to confirm the model
still exists and its clip length/price is enough — don't let it become a research project.

Anything only the owner can decide (native-speaker approval of a Bengali voice, music licence
purchase, spoken AI disclosure) goes in an "Owner decisions" list at the top of
`production_pack.md` and in your final message.

---

# Part A + B — References

## [references/squint-dna.md] The Watch Squint DNA (reverse-engineered, Nov 2026)

Source: direct analysis of @watchsquint reels (frame contact sheets, captions, audio envelope,
engagement numbers). This is the "feel" every Earnalism reel should reproduce.

### 1. Channel facts
- Bio: "Nature up close, one Short at a time". ~73 posts, ~33k followers, yet top reels hit
  5.8M and 2.9M views — reach is driven by non-followers via shares/sends, not by the follower base.
- Every reel carries Instagram's **"AI content"** label. The footage is fully AI-generated,
  photoreal, and nobody minds — viewers argue about the *facts* in the comments, not the pixels.
- Engagement signature: very high shares relative to likes.
  - Antlion reel: ~2.9M views, 90.8K likes, **53.8K shares**, 3K comments.
  - Water hyacinth reel: ~5.8M views, 228.5K likes, 17.7K shares, 5.2K reposts in 14 hours.
- Length: exactly **60 s** or **120 s**. Delivered at 720×1280 (9:16).

### 2. One sentence
*One living thing, seen impossibly close, narrated calmly through one full cycle of its life,
opening on its strangest moment and ending on that same moment, so the video loops forever.*

### 3. The seven signature mechanics
1. **Paradox hook, said on frame 1.** A ≤8-word claim that sounds wrong:
   "This flower drowns itself on purpose." / "Every seed wears a life jacket." /
   "This tree doesn't drop seeds. It gives birth." / "This leaf can't get wet." /
   "This hole in the sand is a trap." Pattern = `This [ordinary thing] + [verb that breaks expectation]`.
   The voice starts on the first frame — there is no intro, no logo, no "did you know".
2. **The picture proves the hook.** Frame 1 literally shows the claim (flowers being pushed
   underwater; a field of sand pits). Viewer sees it *and* hears it in the same second.
3. **Loop arc.** The story starts mid-cycle at the strangest moment, runs through the whole cycle,
   and the final line + final shot return to the opening moment ("…and every seed gets a life
   jacket again"). The last frame cuts cleanly into the first frame, so auto-replay feels like
   continuation → rewatches → watch-time > 100%.
4. **One subject, one place, one continuous world.** No montage of random clips. The same plant,
   the same pond, the same light family, shot after shot. It feels like a single camera stayed
   there for a year.
5. **Time-lapse progression.** A new shot every ~5–7.5 s; each shot is a step forward in time
   (seed → sprout → colony → bloom → wilt). Novelty every few seconds keeps the thumb still,
   and the steady pace never feels frantic.
6. **Small, specific, checkable numbers.** "up to 20 years", "double every two weeks",
   "over 2 metres wide", "about 5 weeks", "up to about 30 cm". Hedged with *up to / about / can*.
7. **One human tie-in.** A local name or human use that lets a slice of the audience say "I know
   this!" — makhana (fox nuts) for South Asia, "doodlebugs" in North America, "never-wet".
   This is the comment-and-share trigger (Bangladeshi, Malayali, Nigerian viewers chimed in).

### 4. Visual grammar
- Photoreal documentary look, natural light (soft morning / golden hour), shallow depth of field.
- Camera at the subject's scale: macro eye-level, low ground-level, and the signature
  **split-level waterline shot** (half above the surface, half below).
- Mostly locked-off or very slow push-in; time-lapse motion comes from the subject, not the camera.
- Clean frame: **no text overlays, no subtitles, no logo, no stickers.** The image is the hero.
- Colour stays consistent across the reel (one location, one light family).
- Shot list for a 60 s reel ≈ 8–12 shots; for 120 s ≈ 16–24 shots.
- Opening frame = the most visually bizarre moment (also the cover/thumbnail).

### 5. Audio grammar
- Single narrator, calm, warm, unhurried, intimate — wonder without hype. Never shouty.
- Voice runs from frame 1 to the end with natural micro-pauses (sentence gaps ~0.3–0.8 s).
- Quiet bed underneath (ambient nature / soft score) audible in the pauses; it never competes.
- Track listed as "Original audio".

### 6. Script grammar
Short declarative sentences, present tense, the subject is "it" (a protagonist), concrete verbs,
zero jargon except one scientific name. Roughly:

```
HOOK (1 line, ≤8 words, paradox)                    → "This flower drowns itself on purpose."
WHY/HOW of the hook (2–3 sentences)                  → what it's doing and why
CYCLE (4–8 sentences, each = one shot)               → stage by stage, each with one vivid detail
                                                        and at most one number
HUMAN TIE-IN (1 sentence, optional but powerful)    → local name / human use / record
LOOP CLOSE (1 sentence that re-enters the hook)      → "…and the stalk begins to bow toward the water."
```

Annotated real example (water hyacinth, 5.8M views, 120 s):
- Hook: "This flower drowns itself on purpose." (paradox + intent)
- Explains the hook immediately (bloom over → stalk pushes flowers underwater → seeds wait 20 years).
- Cycle: sprouts → grows its own floats (spongy leaf stalks) → feathery purple roots → clones on
  runners, doubles every two weeks → one night a flower stalk shoots up → all flowers open at once
  at dawn → wilt by nightfall.
- Loop close: "…the stalk begins to bow toward the water." (→ cuts to frame 1: flowers going under)

Annotated real example (prickly water lily / makhana):
- Hook: "Every seed wears a life jacket."
- Tie-in: "whose seeds are the fox nuts (makhana) eaten across South Asia."
- Loop close: "…until it bursts, and every seed gets a life jacket again."

### 7. Caption & packaging
- Caption line 1 = a Title-Case version of the hook + 1 emoji ("This Leaf Can't Get Wet 💧").
- Then the **full narration script** as the caption body (people read along, save, and quote it).
- Exactly ~5 hashtags: 2–3 broad (#nature #lifecycle #timelapse) + 1–2 specific (#antlion).
- No CTA begging ("follow for more") in voice or caption.

### 8. Why it spreads (the share engine)
- The hook is a *quotable fact*: people send it with "did you know this?!" → sends/shares per reach,
  which Instagram weights heavily for reaching non-followers.
- The loop inflates average watch time and replays.
- The local tie-in sparks comments in many languages ("We eat this flower", "Terror of Bengal").
- Mild controversy (invasive species, "it's a killer!") feeds comments without the creator
  having to provoke anything.

### 9. Evolution of the format
- Older (≈Oct 2026): 120 s, title "X Life Cycle | The Bud That Floats Back Up", opener
  "One year in the life of … from one X back to the next." Solid, fewer breakout hits.
- Newer (Nov 2026): curiosity-hook titles + emoji, many 60 s cuts, hook line said first.
  The breakout hits (2.9M, 5.8M) are in the new style. Lesson: **lead with the paradox, not the
  label.** "Life cycle" is the structure, never the headline.

---

## [references/script-writing.md] Writing an Earnalism reel script

### 1. Any topic → a loop arc
Squint uses life cycles because a cycle naturally ends where it begins. Earnalism covers science,
facts, culture, books and history, so find the *cycle or transformation* hidden in the topic:

| Topic type | The "cycle" to tell | Loop moment (open + close on it) |
|---|---|---|
| Living things | birth → growth → reproduction → next generation | strangest life stage |
| Physical/earth science | a process that repeats (water cycle, rock cycle, a star's life, a lightning strike, tides) | the dramatic peak |
| Everyday objects | the object's journey (a grain of sand → glass → sand; a coin minted → worn → melted) | the object in its surprising form |
| Food & culture | from source to plate and back (makhana pond → snack → seed again; indigo leaf → dye → cloth) | the unexpected origin |
| History | a recurring pattern or a thing that comes back (a lost manuscript found, a festival's yearly rebirth, a word that travelled and returned) | the moment of return |
| Books/literature | a story's journey (a poem written → banned → rediscovered → recited) | the line or object at the centre |
| Human body | a cell's/organ's daily cycle (red blood cell's 120-day loop, sleep cycle) | the weirdest step |

If no honest cycle exists, use a **"follow one thing"** arc: one object or creature followed
through one journey, ending on an image that rhymes with the opening. Never fake a loop with
false facts.

### 2. Hook bank
Rules: ≤8 words, says something that sounds wrong but is true, uses the visible subject
("This…"), present tense, no question marks, no "Did you know".

Patterns:
- `This [thing] [does something only a person would do]` — "This flower drowns itself on purpose."
- `Every [thing] [has an unexpected human object]` — "Every seed wears a life jacket."
- `This [thing] doesn't [expected verb]. It [unexpected verb].` — "This tree doesn't drop seeds. It gives birth."
- `This [thing] can't [basic property].` — "This leaf can't get wet."
- `This [harmless-looking thing] is a [threat/tool].` — "This hole in the sand is a trap."
- `[Thing] [impossible number].` — "This snack waited 20 years to be born."
- `You've [common action] this, and never [hidden truth].` — "You've eaten this seed, and never seen it float."

Cross-topic examples:
- Physics: "This raindrop is shaped like a hamburger bun." / "Metal isn't colder than wood."
- Space: "The Moon is leaving us." / "This star is already dead."
- Body: "Your bones are replaced every ten years." (check the number!)
- History/culture: "This ink was made from a bug." / "This poem was smuggled out in a shoe."
- Books (Bengali culture): "This alphabet was redesigned by one man."

Write 5 hooks, then pick the one that is (a) truest, (b) shortest, (c) most visual.

### 3. Script template
Pick length first (60 s for one striking fact; 90–120 s for a full cycle; never ≥180 s).
Narration pace target ≈ 120 words per minute including pauses (nature narration runs ~115–130).

| Part | 60 s reel | 120 s reel | Job |
|---|---|---|---|
| Hook | 1 line (≤8 words) | 1 line | Stop the scroll on frame 1 |
| Hook explained | 2 sentences (~25 words) | 2–3 sentences (~40 words) | Pay off the curiosity fast so they trust you |
| Cycle / journey | 4–5 sentences (~55 words) | 8–10 sentences (~125 words) | One stage per sentence = one shot |
| Human tie-in | 1 sentence (~15 words) | 1–2 sentences (~25 words) | Local name, use, record — the share trigger |
| Loop close | 1 sentence (~10 words) | 1 sentence | Re-enter the hook moment |
| **Total** | **~100–125 words** | **~200–245 words** | (90 s ≈ 150–185) |

Use `scripts/check_script.py` to verify budget, hook length, and loop close.

### 4. Sentence-level rules (and why)
- **Short sentences, one idea each.** A listener can't re-read; each sentence must land alone.
- **Concrete verbs over adjectives.** "It lifts off the mud and drifts away" beats "it is buoyant".
- **One number per sentence, max.** Numbers are memorable only when isolated. Hedge honestly:
  "up to", "about", "can".
- **The subject is a protagonist ("it"), but never lie about intent.** "on purpose" is fine as a
  figure of speech for an evolved behaviour; never claim an organism thinks/feels/plans.
- **Name it once.** Common name first, scientific/technical name once, in passing.
- **No filler.** Cut "basically", "actually", "interestingly", "in this video", "let's".
- **No CTA in the voiceover.** It breaks the spell and the loop.
- **Callback.** The last sentence reuses a key word from the hook (life jacket → life jacket again).
- Write numbers as the narrator should say them for TTS ("twenty years", "two metres") in the
  VO version; keep digits in the caption version.

### 5. Bengali + English
Earnalism's audience reads Bengali and English. Produce:
- `script_en` (master), and when asked `script_bn` — a *re-written* Bengali script, not a
  literal translation: natural spoken Bengali (চলিত ভাষা), same beats, same hook energy, same
  numbers. Keep scientific names in Latin script.
- Bengali hooks also follow the paradox pattern: "এই ফুল ইচ্ছে করে নিজেকে ডুবিয়ে দেয়।"
- Bengali speech is a little slower per word; aim ~10% fewer words for the same duration.
- Add a Bengali tie-in where honest (local name, a Tagore line *referenced not quoted*,
  a Bengal-specific use) — this is Earnalism's version of Squint's makhana moment.

### 6. Worked examples (non-nature)
These show *style and structure* only. Never reuse their wording or numbers — research every
reel fresh; the numbers below were simplified for illustration.

**Metal vs wood (physics, 60 s)**
Hook: "Metal isn't colder than wood."
Explain: Leave a spoon and a wooden spatula in the same room overnight. By morning, both are
exactly room temperature. The metal only *feels* colder.
Journey: Your hand is warmer than the room. Touch wood, and heat leaves your skin slowly, because
wood is a poor conductor. Steel carries heat more than a hundred times better, so it draws heat
from your fingertip much faster. Your skin doesn't read the object's temperature. It reads how
fast it is losing heat. (Note the precision: "conducts 100× better" ≠ "cools your skin 100×
faster" — keep the number attached to the right claim.)
Tie-in: That's why a steel glass of water in a Kolkata summer feels so cool against your lips.
Loop close: Same room, same temperature — and the metal still feels colder.

**Lac / alta (culture, 60 s)**
Hook: "This red dye comes from a bug."
… journey: tiny lac insects on palash/kusum trees → resin crust → scraped, washed → dye and
shellac → bangles, alta, varnish … loop close: back to the insect on the branch, starting again.

### 7. Self-check
- Does the hook sound wrong at first and true after 10 seconds?
- Can every sentence be shown in a single shot?
- Is every number sourced in the fact sheet?
- Does the last line make the first frame feel like the next frame?
- Would someone send this to a friend with "did you know this?!"

---

## [references/fact-check-and-compliance.md] Fact-checking & compliance

Earnalism's credibility is the product. Squint's comment sections fight about facts, never about
the AI footage — one wrong number and the comments become a correction thread.

### 1. Source hierarchy (best → weakest)
1. Peer-reviewed papers / review articles (read the paper, not the press release)
2. Government & intergovernmental bodies (NASA, NOAA, USDA, ICAR, BSI/ZSI India, IUCN Red List, WHO)
3. University extension services, museums, botanical gardens (Kew, Smithsonian, NHM)
4. Encyclopaedias (Britannica) and established science outlets
5. Wikipedia — **only** as a lead to the sources in its references

### 2. The fact sheet
Every reel ships with `fact_sheet.md`: one row per factual sentence in the script.

| # | Script sentence | Claim (atomic) | Source 1 (URL) | Source 2 (URL) | Confidence | Phrasing used |
|---|---|---|---|---|---|---|

- **Every number, superlative ("only", "largest", "first") and causal claim needs 2 independent
  sources.** Two pages copying the same Wikipedia line are not independent.
- Confidence: High (2+ strong sources agree) / Medium (one strong source) / Low → rewrite or cut.
- If sources disagree, use the conservative figure and hedge ("up to", "about", "can").
- Use WebSearch/WebFetch to verify; never rely on memory for numbers.

### 3. Claim rules & phrasing
- "up to X" for maxima, "about X" for estimates, "can" for behaviours that don't always happen.
- Describe behaviour, not inner motives. "on purpose"/"gives birth" are fine as clearly figurative
  hooks when the explanation immediately gives the real mechanism.
- Animal studies ≠ humans; correlation ≠ cause; one study ≠ consensus.
- Don't invent quotes; don't quote copyrighted lines (song lyrics, modern poems) — refer to them.
- Local names: confirm with at least one regional source (e.g., Bengali names via a botanical survey
  or a regional university page).

### 4. Myth traps & risky topics
- Classic myths to check: "goldfish 3-second memory", "we use 10% of our brain", "bulls hate red",
  "lightning never strikes twice", "humans swallow spiders", "tongue taste map".
- **Invasive species** (water hyacinth, etc.): never suggest planting, releasing or sharing them.
- **Edible / medicinal claims**: add "don't eat wild plants/fungi without expert identification";
  never give dosage or cure claims.
- **Dangerous animals**: no "how to handle" advice.
- **Real people / news events**: don't depict real people or real disasters with AI footage.
- **Health, law, finance**: avoid an "expert persona" voice; YouTube demonetises AI personas posing
  as experts in these areas.

### 5. Visual accuracy
AI generators invent anatomy. For each shot check: correct number of legs/petals/wings, correct
colours and habitat, correct scale, correct season/light, no impossible morphing, no text/garbage
glyphs. If the generator can't show it correctly, change the shot, don't keep a wrong picture —
viewers screenshot errors.

Also check that no *visual device* contradicts the science (e.g., a thermal-camera shot would
show shiny steel as "colder" because of its low emissivity — the opposite of a metal-vs-wood
reel's point). Prefer visuals that demonstrate the mechanism honestly.

### 6. Platform & legal labelling (status as of Nov 2026)
- **Instagram/Facebook (Meta):** use the "AI info"/AI label toggle when posting photorealistic
  AI-generated video or realistic AI voice. Meta also auto-labels from C2PA/IPTC metadata — keep
  generator metadata intact. Squint posts carry the "AI content" label and still go viral; the
  label doesn't kill reach.
- **Meta originality rules (2025–26):** content you produce yourself counts as original; stitched
  third-party clips, narration over others' footage, and reposts get demoted. Our pipeline
  generates its own footage, so we're on the right side — never drop in downloaded clips.
- **YouTube Shorts:** set "Altered or synthetic content → Yes" in Studio. YouTube's "inauthentic
  content" policy (clarified July 2026) demonetises templated, mass-produced, low-educational-value
  AI content. Defence: each reel has a real, researched narrative, unique script and fact sheet.
  Don't publish near-duplicates.
- **India — IT (Intermediary) Amendment Rules 2026** (in force 20 Feb 2026): photoreal synthetic
  audio/video must be declared and labelled; removing labels/metadata is prohibited.
  Default for Earnalism: (1) always declare AI on upload, (2) burn a small, unobtrusive corner
  label "AI-generated visuals" for the first ~3 s (`assemble_reel.py --ai-label`), (3) keep
  metadata. Whether a spoken disclosure is also needed for an AI narrator is not settled in the
  sources found — flag it to the owner and let them decide; if wanted, add a soft spoken tag
  after the loop close, never before the hook.
- **Music:** use only tracks you hold a licence for (own/royalty-free/Meta Sound Collection).
  Record the licence in the production pack.

---

## [references/visual-generation.md] Visual generation (AI footage)

Goal: footage that feels like one patient camera crew spent a year with one subject.

### 1. Model choice (status Nov 2026 — re-check the Artificial Analysis video arena)
| Use | Pick | Notes |
|---|---|---|
| Best continuity across many shots | **Kling 4.0** | 3–30 s clips up to 4K, start/end frame + up to 10 keyframes, up to 10 reference images; separate negative-prompt field |
| Best quality/price for photoreal | **MiniMax H3** (~$0.13/s) or **Wan 3.0** (~$0.20/s @1080p) | Top of Artificial Analysis text-to-video (Nov 2026); Wan takes up to 10 refs |
| Premium image-to-video | **Seedance 2.5** | #1 image-to-video, native 4K, many refs; expensive, limited availability |
| Google stack | **Gemini Omni Flash** (successor to Veo 3.1 previews) / Veo 3.1 GA | Omni native ≤720p (upscaled above); ask for "single continuous shot" or it adds cuts; no negative field |
| Gone | Sora 2 | API shut down Sep 2026 |

Default: keyframe stills → **Kling 4.0** (or Wan 3.0 / MiniMax H3 on a budget) image-to-video,
5–8 s per shot. Generators add their own audio — **mute it**; our audio is built separately so the
narrator stays consistent.

### 2. Keyframe-first pipeline (why: text-to-video drifts; stills lock the world)
1. **World bible** (one paragraph, reused in every prompt): subject + species/material, location,
   season, light, lens family, colour palette.
2. **Reference stills**: 2–3 hero stills of subject + location with a strong image model
   (Nano Banana / FLUX / Midjourney — pick by test). These are the anchors.
3. **Keyframe per shot**: generate the opening still of every shot from the references.
4. **Animate** each keyframe with image-to-video, passing the same 2–3 references every time.
5. **Chaining**: last frame of clip N = first frame of clip N+1; re-anchor to the reference stills
   every 2–3 hops (prevents drift).
6. **Loop shot**: use the first keyframe as the *end frame* of the last clip.
7. Generate 2–3 takes per shot; pick the most natural.

### 3. Shot list rules
- One shot per script sentence (roughly). 60 s ≈ 9–12 shots; 120 s ≈ 16–22 shots; 5–7.5 s each.
- Shot 1 = the hook picture, literally showing the claim. Most bizarre, cleanest composition.
- Alternate scales: macro detail → medium habitat → split-level/cross-section → wide → macro.
- Time moves forward each shot — never repeat a state.
- Camera: locked-off or slow push-in; motion comes from the subject.
- Keep subject centred in the middle 4:5 area and away from the bottom ~20% and right edge (UI).
- Non-living topics: use cross-section, macro, slow-motion and time-lapse to make physics visible.

### 4. Prompt template
Order: `[Subject + exact state] + [action over time] + [world bible] + [camera & lens] + [light] + [style] + [exclusions]`

```
{subject in this stage, precise visual detail}, {what changes during the shot},
in {world bible: location, season}. {shot type}, {lens}, {camera move}.
{light}. Photorealistic nature documentary, BBC-style macro cinematography,
natural colours, shallow depth of field, fine texture detail, 9:16 vertical.
Single continuous shot. No text, no people, no cuts, no camera shake.
```

Shot-type library:
- Macro eye-level: "extreme macro, 100mm macro lens, eye-level with the subject, f/4"
- Split-level waterline: "split-level half-underwater shot, waterline across the middle of the
  frame, above: {…}, below: {…} in clear green-tinted water with floating particles"
- Ground-level: "camera resting on the ground, wide-angle macro, low horizon"
- Time-lapse: "time-lapse, {days/weeks} compressed into seconds, the {subject} {grows/opens/wilts}
  smoothly, light shifts naturally"
- Cross-section: "cutaway cross-section through {soil/stem/object}, museum-diorama realism"
- Slow motion: "high-speed slow motion, 1000 fps look, {droplet/impact} in sharp detail"
- Wide habitat: "wide establishing shot, 24mm, {subject} small in its environment"

### 5. Exclusions
Adapt them to the topic: nature reels exclude people, but a physics or culture reel may need
hands — then allow "a single adult hand, natural skin, five fingers" and add a finger-count check
to the shot's QC notes. Never show identifiable faces of real people.
- Kling / Wan (negative field): "text, watermark, logo, subtitles, people, extra limbs, deformed
  anatomy, morphing, flicker, camera shake, cuts, cartoon, CGI look, oversaturated".
- Veo / Omni (no field): write it in plain words at the end of the prompt.

### 6. QC & finishing
- Run `scripts/contact_sheet.py` on every clip and the final reel; inspect anatomy, morphing,
  stray text, colour jumps, species details.
- Upscale to 1080×1920 if needed (Topaz-class, or the lanczos fallback in `assemble_reel.py`).
- Grade once at the end (`assemble_reel.py --grade`).

### 7. Cost guide (90 s reel, ~3× overgeneration = 270 s)
≈ $22 MiniMax H3 · $28 Omni Flash · $54 Wan 3.0 · $108 Veo 3.1 · $154 Seedance 2.5.
Draft at 720p, re-render only chosen takes at 1080p+.

---

## [references/voice-and-audio.md] Voiceover & audio

Target feel: a calm, warm, intimate documentary narrator who sounds genuinely amazed but never
excited — the listener should feel let in on a secret.

### 1. TTS engine choice (status Nov 2026)
| Need | Default | Why |
|---|---|---|
| English master narration | **ElevenLabs Eleven v4** (released 28 Sep 2026) | Most natural long-form narration, natural-language direction + inline audio tags, 90+ languages; commercial licence from the Starter plan |
| Bengali / Hindi / Indian-English | Try **ElevenLabs v4**, then **Google Gemini TTS** (2.5 Pro) | Pick by listening test; a native speaker approves the first few |
| Free / offline | Chatterbox (MIT) or Higgs Audio V2 (Apache) | Expressive open models; below v4 |
| Avoid for new work | OpenAI gpt-4o-mini-tts / tts-1 | Shutdown 6 Jan 2027 |

Lock ONE voice per language for the channel — a recognisable narrator is the brand. Only clone a
real person's voice with their written consent.

### 2. Directing the voice
- v3/v4 ignore SSML `<break>`. Control rhythm with text: short sentences, line breaks between
  beats, an ellipsis for a held breath ("By nightfall… they've all wilted.").
- Audio tags sparingly (≤2 per reel), e.g. `[softly]` on the loop close.
- Style prompt: "Calm, warm, intimate nature-documentary narrator. Quiet wonder. Unhurried. Lowers
  pitch and slows down slightly for surprising facts. Never sells, never shouts."
- Numbers in words in the VO text. Spell tricky names phonetically if the engine stumbles.
- Speed 0.9–1.0; stretch pauses in the edit. Generate the hook 3–5 times; keep the best.

### 3. Pacing
- Nature narration ~115–130 WPM. Squint's 120 s reel carries ~190 words.
- Budgets (120 WPM): 60 s → ~100–125 words; 90 s → ~150–185; 120 s → ~200–245.
- Pauses ~0.4 s between sentences, ~0.8 s between beats. Voice begins at 0.0–0.2 s.

### 4. Music & ambience
- Bed = scene ambience (water, wind, insects) + optional soft slow score (no drums, no vocals).
- Licensing for a brand account: Meta Sound Collection; Epidemic Sound / Artlist; ElevenLabs Music
  or Suno Pro/Premier (paid tiers only). Instagram's main catalogue is personal/non-commercial —
  avoid. Store the licence proof in `production_pack.md`.

### 5. Mix & loudness (what `assemble_reel.py` does)
- Voice: high-pass 80 Hz, 2.5:1 compression, de-ess. Bed ~20 dB under, sidechain-ducked.
- Master: −14 LUFS integrated, true peak ≤ −1 dBTP, 48 kHz AAC 192 kbps.

### 6. Optional captions
Squint uses none. If wanted, get word timings from ElevenLabs timestamps / Forced Alignment and
burn 1–3 words at a time, small, lower-third; or upload captions to Instagram instead.

---

## [references/publishing-and-growth.md] Publishing & growth

### 1. What Instagram ranks
- Mosseri's top three Reels signals: **watch time** (% and raw seconds), **likes per reach**,
  **sends per reach**. Sends matter more for reaching *non-followers*.
- So: hook stops the scroll in 1–3 s (watch the 3-s skip rate); novelty every 5–7 s; the fact must
  be *sendable*.
- Loops: no published proof they boost ranking, but they raise seconds watched. Keep and test.

### 2. Length
Buffer 2026 (2.7M reels): 90–179 s best on reach; under 90 s length barely matters; ≥180 s loses
~half its reach. Defaults: 60 s single fact, 90–120 s full cycle.

### 3. Caption, title, hashtags
```
<Title-Case Hook> <one fitting emoji>

<Full narration script, digits for numbers, 3–5 short paragraphs>

Sources: <short list>

#tag1 #tag2 #tag3 #tag4 #tag5
```
- **Max 5 hashtags** (Instagram limit since Dec 2025): 2–3 broad + 1–2 specific (+ #theearnalism).
- Bengali version: Bengali title + script, posted as its own reel.
- No engagement bait ("comment YES", "send this to a friend").

### 4. Cover
First frame = hook picture = cover; subject centred in the middle 4:5. No text by default; test a
3–5 word on-screen hook variant via Trial Reels.

### 5. Originality rules
Instagram de-recommends other apps' watermarks, reposts, clickbait / exaggerated claims, and
accounts posting 10+ non-original pieces in 30 days. Export clean masters; never reuse others'
footage or scripts.

### 6. YouTube Shorts
Same master, ≤179 s, "Altered or synthetic content" on. Shorts >60 s with a Content ID claim get
blocked — clean-licence music only. Title = hook; description = script + sources.

### 7. Testing & learning loop
- Trial Reels (1,000+ followers): A/B two hooks or first frames for 24 h, publish the winner.
- Keep `performance_log.csv`: date, topic, hook, length, 3-s skip rate, avg watch time, views,
  likes, sends, saves, comments, follows. Every 10 reels, review which hook patterns/topics win
  and update the hook bank.
- 3–5 reels/week, each with a real fact sheet; no near-duplicates.

---

# Part C — Helper scripts (write these to disk on first use)

## scripts/new_reel.py
```python
#!/usr/bin/env python3
"""Scaffold a production folder for one Earnalism reel.

Usage: python new_reel.py "makhana seed" [--duration 60] [--lang en,bn] [--root reels]
"""
import argparse
import datetime
import os
import re

BRIEF = """# Brief — {topic}
- Duration: {duration} s   ·   Languages: {langs}
- The surprising truth (one sentence):
- Loop moment (open AND close on this image):
- Cycle / journey stages:
  1.
- Human / Bengal tie-in:
- Hook candidates (≤8 words each, pick the truest + most visual):
  1.
  2.
  3.
  4.
  5.
- World bible (reused in every visual prompt): subject, place, season, light, lens, palette
"""

FACTS = """# Fact sheet — {topic}
Every number, superlative and causal claim needs 2 independent sources.

| # | Script sentence | Atomic claim | Source 1 | Source 2 | Confidence (H/M/L) | Phrasing used |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
"""

SHOTS = ("shot,start_s,dur_s,script_sentence,shot_type,keyframe_prompt,motion_prompt,negative,model,take_chosen,qc_notes\n"
         "EXAMPLE-delete-me,0.0,5.5,\"This flower drowns itself on purpose.\",split-level waterline 24mm locked-off,"
         "\"Water hyacinth stalk bending its wilted purple flowers under the surface, feathery roots below, "
         "Amazon backwater, early morning, split-level half-underwater, photoreal nature documentary, 9:16\","
         "\"stalk slowly bends, flowers sink below the waterline, particles drift\","
         "\"text, people, cuts, morphing, flicker\",Kling 4.0,,\"petal count; roots attached; no text\"\n")

CAPTION = """## English
<Title-Case Hook> <emoji>

<full script with digits>

Sources: <short list>

#tag1 #tag2 #tag3 #tag4 #tag5

## বাংলা (only if a Bengali version is made — posted as its own reel)
<বাংলা হুক> <emoji>

<বাংলা স্ক্রিপ্ট>

#tag1 #tag2 #tag3 #tag4 #tag5
"""

PACK = """# Production pack — {topic}

## Owner decisions
-

## Voice direction
- Engine / voice ID (EN):
- Engine / voice ID (BN):
- Style prompt: Calm, warm, intimate nature-documentary narrator. Quiet wonder. Unhurried.
- Speed: 0.9–1.0 · Tags used:
- Per-shot timing notes:

## Checklist
- [ ] brief.md complete, hook chosen
- [ ] fact_sheet.md: all claims High/Medium confidence
- [ ] script passes `check_script.py`
- [ ] music/ambience licence (source + plan + proof link):
- [ ] keyframes + clips generated (model, cost):
- [ ] contact sheet QC done (anatomy, text artefacts, loop match)
- [ ] assembled master: reel_{slug}.mp4 (−14 LUFS, 1080x1920)
- [ ] caption.md, cover = frame 1, ≤5 hashtags
- [ ] AI label toggled on upload (Instagram + YouTube)
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--duration", type=int, default=60)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--root", default="reels")
    a = ap.parse_args()
    slug = re.sub(r"[^a-z0-9]+", "-", a.topic.lower()).strip("-")[:40] or "reel"
    d = os.path.join(a.root, f"{datetime.date.today():%Y%m%d}_{slug}")
    for sub in ("shots", "keyframes", "audio"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    langs = [l.strip() for l in a.lang.split(",") if l.strip()]
    files = {
        "brief.md": BRIEF.format(topic=a.topic, duration=a.duration, langs=", ".join(langs)),
        "fact_sheet.md": FACTS.format(topic=a.topic),
        "shotlist.csv": SHOTS,
        "caption.md": CAPTION,
        "production_pack.md": PACK.format(topic=a.topic, slug=slug),
    }
    for l in langs:
        files[f"script_{l}.txt"] = "HOOK LINE\n\nexplanation\n\ncycle\n\ntie-in\n\nLOOP CLOSE\n"
    for name, body in files.items():
        p = os.path.join(d, name)
        if not os.path.exists(p):
            with open(p, "w", encoding="utf-8") as f:
                f.write(body)
    print(d)


if __name__ == "__main__":
    main()
```

## scripts/check_script.py
```python
#!/usr/bin/env python3
"""Lint an Earnalism reel narration script against the Squint-style rules.

Usage: python check_script.py script.txt --duration 60 [--wpm 120] [--lang en|bn]
First non-empty line = hook, last = loop close. Exit 1 if any hard rule fails.
"""
import argparse
import re
import sys

FILLER = ["basically", "actually", "interestingly", "in this video", "let's", "let us",
          "did you know", "follow for more", "like and subscribe", "comment below",
          "send this to", "smash", "you won't believe", "mind-blowing", "shocking"]
STOP = set("""a an the this that these those it its is are was were be been of in on at to for
and or but with by from as into onto over under each every one ones again then when how why what
not no doesn't don't can't cannot can will just only all their they them his her he she you your
""".split())
BN_DANDA = "।"


def words(text):
    return [w for w in re.split(r"\s+", text.strip()) if w]


def sentences(text):
    parts = re.split(r"(?<=[.!?" + BN_DANDA + r"])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def content_words(text):
    out = set()
    for t in re.findall(r"[\w'\-]+", text.lower()):
        if t in STOP or len(t) < 3:
            continue
        out.add(t)
        out.add(re.sub(r"(ing|ed|es|s)$", "", t))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--duration", type=float, default=60)
    ap.add_argument("--wpm", type=float, default=None, help="default 120 en, 108 bn")
    ap.add_argument("--lang", default="en", choices=["en", "bn"])
    a = ap.parse_args()

    lines = [l.strip() for l in open(a.script, encoding="utf-8").read().splitlines() if l.strip()]
    if not lines:
        sys.exit("empty script")
    wpm = a.wpm or (120 if a.lang == "en" else 108)
    body = " ".join(lines)
    n_words = len(words(body))
    target = wpm * a.duration / 60
    lo, hi = target * 0.83, target * 1.03
    hook = sentences(lines[0])[0]
    close = sentences(lines[-1])[-1]
    sents = sentences(body)
    fails, warns, oks = [], [], []

    msg = f"{n_words} words ≈ {n_words / wpm * 60:.0f}s at {wpm:.0f} wpm (budget {lo:.0f}–{hi:.0f} words for {a.duration:.0f}s)"
    if n_words > hi * 1.1 or n_words < lo * 0.8:
        fails.append("Length: " + msg)
    elif not (lo <= n_words <= hi):
        warns.append("Length: " + msg)
    else:
        oks.append("Length: " + msg)

    hw = len(words(hook))
    (fails if hw > 8 else oks).append(f"Hook {hw} words (max 8): '{hook}'")
    if hook.endswith("?"):
        warns.append("Hook is a question — Squint hooks are flat declarative claims.")
    if a.duration >= 180:
        fails.append("Duration ≥180 s: reach drops sharply; not recommended to non-followers.")

    bad = [f for f in FILLER if f in body.lower()]
    if bad:
        fails.append("Filler/CTA/bait phrases found: " + ", ".join(bad))
    else:
        oks.append("No filler, CTA or bait phrases.")

    for s in sents:
        if len(words(s)) > 24:
            warns.append(f"Long sentence ({len(words(s))} words) — split for the ear: '{s[:70]}…'")
        if len(re.findall(r"\d+(?:[.,]\d+)?", s)) > 1:
            warns.append(f"Several numbers in one sentence — keep one: '{s[:70]}…'")
    if any(re.search(r"\d", s) for s in sents):
        warns.append("Digits present — for the TTS version write numbers as words.")

    if a.lang == "en":
        shared = content_words(hook) & content_words(close)
        if shared:
            oks.append(f"Loop close echoes the hook via: {', '.join(sorted(shared)[:4])}")
        else:
            warns.append("Loop close shares no key word with the hook — add a verbal callback, or "
                         "make sure the final shot visually returns to frame 1.")
    else:
        oks.append("Bengali: check the loop callback by ear.")

    rng = (9, 13) if a.duration <= 75 else (13, 18) if a.duration <= 100 else (16, 24)
    note = f"{len(sents)} sentences → ~{len(sents)} shots (typical {rng[0]}–{rng[1]})"
    (oks if rng[0] - 3 <= len(sents) <= rng[1] + 3 else warns).append(note)

    print("=== Earnalism script check ===")
    for tag, items in (("OK  ", oks), ("WARN", warns), ("FAIL", fails)):
        for i in items:
            print(f"  {tag}  {i}")
    print(f"Result: {'FAIL' if fails else 'PASS'} ({len(warns)} warnings)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
```

## scripts/assemble_reel.py
```python
#!/usr/bin/env python3
"""Assemble an Earnalism reel: ordered clips + voiceover (+ optional bed)
-> 1080x1920 30fps H.264 master at -14 LUFS / -1 dBTP with soft crossfades.

Usage:
  python assemble_reel.py --clips shots/ --vo vo.wav --out reel.mp4
         [--bed bed.mp3] [--duration 60] [--xfade 0.35] [--lead 0.1] [--tail 1.2]
         [--bed-db -20] [--grade] [--ai-label "AI-generated visuals"] [--keep-tmp]
Clips: a directory (sorted by name) or a list. Generator audio is dropped; timeline fitted to
voice length + lead + tail (trim evenly, or slow ≤1.3x, then hold last frame).
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

W, H, FPS = 1080, 1920, 30
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")


def run(cmd, capture=False):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(" ".join(cmd) + "\n" + r.stderr[-3000:] + "\n")
        raise SystemExit("ffmpeg step failed")
    return r.stderr if capture else None


def probe_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json",
                        path], capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def find_font():
    for cmd in (["fc-match", "-f", "%{file}", "sans:bold"], ["fc-match", "-f", "%{file}", "sans"]):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
            if p and os.path.exists(p):
                return p
        except FileNotFoundError:
            pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", nargs="+", required=True)
    ap.add_argument("--vo", required=True)
    ap.add_argument("--bed")
    ap.add_argument("--out", required=True)
    ap.add_argument("--duration", type=float)
    ap.add_argument("--xfade", type=float, default=0.35)
    ap.add_argument("--lead", type=float, default=0.1)
    ap.add_argument("--tail", type=float, default=1.2)
    ap.add_argument("--bed-db", type=float, default=-20.0)
    ap.add_argument("--grade", action="store_true")
    ap.add_argument("--ai-label", default=None)
    ap.add_argument("--keep-tmp", action="store_true")
    a = ap.parse_args()

    clips = []
    for c in a.clips:
        if os.path.isdir(c):
            clips += sorted(p for p in glob.glob(os.path.join(c, "*")) if p.lower().endswith(VIDEO_EXT))
        else:
            clips.append(c)
    if not clips:
        sys.exit("no clips found")
    vo_d = probe_dur(a.vo)
    T = a.duration or round(a.lead + vo_d + a.tail, 2)
    if T >= 180:
        print("WARNING: ≥180 s reels lose about half their reach; aim for ≤179 s.")
    if vo_d + a.lead > T:
        print(f"WARNING: voiceover ({vo_d:.1f}s) is longer than the target {T:.1f}s — it will be cut.")

    tmp = tempfile.mkdtemp(prefix="reel_")
    x = a.xfade
    durs = [probe_dur(c) for c in clips]
    n = len(clips)
    k = (T + (n - 1) * x) / sum(durs)
    slow = min(max(k, 1.0), 1.3)
    trim = min(k, 1.0)
    print(f"{n} clips, {sum(durs):.1f}s raw, target {T:.1f}s (voice {vo_d:.1f}s)")

    norm, nd = [], []
    for i, (c, d) in enumerate(zip(clips, durs)):
        out = os.path.join(tmp, f"n{i:03d}.mp4")
        vf = (f"trim=0:{d * trim:.3f},setpts=(PTS-STARTPTS)*{slow:.4f},"
              f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H},fps={FPS},setsar=1,format=yuv420p")
        run(["ffmpeg", "-y", "-v", "error", "-i", c, "-an", "-vf", vf,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", out])
        norm.append(out)
        nd.append(probe_dur(out))

    total = sum(nd) - (n - 1) * x
    hold = max(0.0, T - total)
    inputs, fc, prev, offset = [], [], "[0:v]", 0.0
    for p in norm:
        inputs += ["-i", p]
    for i in range(1, n):
        offset += nd[i - 1] - x
        fc.append(f"{prev}[{i}:v]xfade=transition=fade:duration={x}:offset={offset:.3f}[v{i}]")
        prev = f"[v{i}]"
    post = []
    if hold > 0.01:
        post.append(f"tpad=stop_mode=clone:stop_duration={hold:.3f}")
        print(f"holding last frame {hold:.1f}s (generate more/longer clips to avoid this)")
    if a.grade:
        post.append("eq=contrast=1.03:saturation=1.06:gamma=0.99,vignette=angle=PI/7")
    if a.ai_label:
        font = find_font()
        if font:
            txt = a.ai_label.replace("'", "’").replace(":", "\\:")
            post.append(f"drawtext=fontfile='{font}':text='{txt}':x=w-tw-36:y=150:fontsize=30:"
                        "fontcolor=white@0.85:shadowcolor=black@0.6:shadowx=2:shadowy=2:enable='lt(t,3)'")
        else:
            print("WARNING: no font found; AI label skipped — rely on the platform AI toggle.")
    post.append(f"trim=0:{T:.3f},setpts=PTS-STARTPTS,format=yuv420p")
    if n == 1:
        fc = [f"[0:v]{','.join(post)}[vout]"]
    else:
        fc.append(f"{prev}{','.join(post)}[vout]")
    video = os.path.join(tmp, "video.mp4")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(FPS), video])

    lead_ms = int(a.lead * 1000)
    voice = (f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=80,"
             f"deesser=i=0.4,acompressor=threshold=0.125:ratio=2.5:attack=15:release=120:makeup=1.5,"
             f"adelay={lead_ms}|{lead_ms},apad,atrim=0:{T:.3f}")
    a_in = ["-i", a.vo]
    if a.bed:
        a_in += ["-stream_loop", "-1", "-i", a.bed]
        afc = (voice + ",asplit=2[vo][sc];"
               f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{T:.3f},"
               f"volume={a.bed_db}dB,afade=t=in:d=0.15,afade=t=out:st={max(0, T - 0.15):.3f}:d=0.15[bed];"
               "[bed][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=400[duck];"
               "[vo][duck]amix=inputs=2:duration=first:normalize=0[mix]")
    else:
        afc = voice + "[mix]"
    mix = os.path.join(tmp, "mix.wav")
    run(["ffmpeg", "-y", "-v", "error", *a_in, "-filter_complex", afc, "-map", "[mix]",
         "-t", f"{T:.3f}", "-ar", "48000", mix])
    log = run(["ffmpeg", "-y", "-hide_banner", "-i", mix, "-af",
               "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture=True)
    m = json.loads(log[log.rfind("{"):log.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true,alimiter=limit=0.89")
    master_a = os.path.join(tmp, "master.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", mix, "-af", ln, "-ar", "48000", master_a])

    run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", master_a, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{T:.3f}",
         "-movflags", "+faststart", a.out])

    chk = run(["ffmpeg", "-hide_banner", "-i", a.out, "-af",
               "loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-"], capture=True)
    v = json.loads(chk[chk.rfind("{"):chk.rfind("}") + 1])
    print(f"DONE {a.out}: {probe_dur(a.out):.2f}s, {W}x{H}@{FPS}, "
          f"{float(v['input_i']):.1f} LUFS, TP {float(v['input_tp']):.1f} dBTP")
    if not a.keep_tmp:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
```

## scripts/contact_sheet.py
```python
#!/usr/bin/env python3
"""Timestamped contact sheet (grid of frames) for visual QC.

Usage: python contact_sheet.py video.mp4 [--frames 24] [--cols 8] [-o sheet.jpg]
Open the JPG and inspect anatomy, morphing, stray text, colour jumps, first/last-frame loop match.
"""
import argparse
import json
import subprocess


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "json", path], capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("-o", "--out", default=None)
    a = ap.parse_args()
    d = duration(a.video)
    rows = -(-a.frames // a.cols)
    fps = a.frames / d
    out = a.out or a.video.rsplit(".", 1)[0] + "_sheet.jpg"
    vf = (f"fps={fps:.6f},scale=180:-2,"
          "drawtext=text='%{pts\\:hms}':x=4:y=h-18:fontsize=13:fontcolor=yellow:box=1:boxcolor=black@0.6,"
          f"tile={a.cols}x{rows}:padding=4:color=black")
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf", vf, "-frames:v", "1",
                        "-q:v", "3", out], check=True)
    except subprocess.CalledProcessError:
        vf2 = f"fps={fps:.6f},scale=180:-2,tile={a.cols}x{rows}:padding=4:color=black"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf", vf2,
                        "-frames:v", "1", "-q:v", "3", out], check=True)
    print(f"{out}  ({a.frames} frames over {d:.1f}s, one every {d / a.frames:.1f}s)")


if __name__ == "__main__":
    main()
```