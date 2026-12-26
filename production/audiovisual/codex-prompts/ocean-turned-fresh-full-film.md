# Codex: finish the whole Ocean film. Director's order

First merge `claude/wonderful-bardeen-s9k90x` into `codex/ocean-film`. Your 60-second proof qualified on samples. Now
deliver the complete film, ready to publish, without asking me to steer or review. Keep the frozen script, the recorded
narration takes, claims and contract v2, changed only as section 0 says (any other new version may only be stricter).

## 0. Length: 5:00 at most, end sequence included (my rule, section DO; do this first)
Cut the script to about 4:30 of story (550 to 600 words) by removing whole sentences, keeping the question, the thread
and the act 4 picture. Reuse the recorded takes: no new recording unless a join cannot be made cleanly. Keep the full
narration and animatic. Then re-check the remaining claims still stand on their own, freeze the new script, retime
captions and freeze contract v3 with the duration row at 300 s or less and no other row weakened.

## 1. Director's findings from your records (fix these first)
- **No music is registered.** A sea bed is not a score. Compose one to this cut and register it.
- **One fish clip and one ship clip cannot carry a film.** Build the source library before building shots.
- The proof took seven versions. In the full film, a shot that fails twice gets a new source or method, not a third tweak.
- The proof excerpt dropped words. The film drops no word of the new frozen script.

## 2. Source library (gate A: complete before shots)
- At least 20 different real clips: open sea and swell, storm waves, harbour and hull waterline, sea ice forming and
  from above, river meeting sea, rain on water, underwater light shafts, seabed, kelp or reef.
- Living sea: at least four different subjects, including a large shoal close up, a fish with a clear eye and gill
  profile, plankton or jellyfish, and a bigger animal. Public domain first, then CC BY with credit.
- No clip in more than two shots. Source at 1080p or better, never upscaled. Licence, credit and sha256 recorded before
  use. Confirm each Commons uploader is the author. What cannot be filmed is photoreal 3D or agency data.

## 3. Shape of the film
1. **Cold open, first 15 s:** the most arresting real image, the question, a score hit. No logo, no preamble.
2. Title, then the frozen acts. A lift in picture and music at every act turn. Act 4 opens on the committed glimpse still.
3. **Closing hook:** return to the first image, changed by what the viewer now knows; hold 2 s.
4. Credits card (serif, every required credit), moving sea behind it.
5. **Next glimpse, 6 s:** "Coming next: Why the Days Are Getting Longer", over real Earth or Moon footage or a render the
   next film will really use, registered for it.
6. **Logo video, 3 s:** `skills/earnalism-video/software/assets/standard-intro/v1/landscape.mp4`, unchanged
   (sha256 `443be73b41cbcef6ae533dc16f843ba701cf9ef44240d33c6ea0e0a912cb421a`).
7. **Like and Subscribe, 8 s**, exactly as Earth: last logo frame held, same button, pill and pointer animation.
Reuse Earth's tooling for steps 4 to 7 and the join (`earth-stops/master-v24/join_end.py`, the end and glimpse scripts
under `earth-stops/master-v15/composite/`, `bookends.md`). Small emblem watermark throughout, never over text.

## 4. Sound and score
Cue sheet with time, scene, mood and hit points; hook within 15 s, at least one lift per act, one true silence at the
biggest moment, a resolving theme into the end sequence with no gap (`score.md`). Use Earth's music route and licence
rows, or a free local generator whose licence you record; nothing paid. Waves, underwater sound and effects follow the
picture, shot by shot. Music at least 12 LU under speech; -14 LUFS ±1; true peak ≤ -1 dBTP; measured on the final file.

## 5. Work in parallel, one writer per file set
Lanes: (A) footage and licences, (B) score and sound, (C) 3D and data renders, (D) fish and water shots, (E) edit,
text, captions and colour, (F) release pack. Split a lane across more sub-agents wherever files do not overlap.
Reviewers are separate agents that made none of it. Strongest model for direction, hard shots and review; cheaper ones
for search, conforming and measurements. Use whatever installed, authorised tool does a job best (ffmpeg, Blender,
Python renders, `eav`); no new paid service or credits.

## 6. Gates, in order, no pause between them
A. Library complete. B. Full shot plan passes `software/direction_check.py` (now also checks the score and clip reuse)
and the text lint. C. Full rough cut with real footage and real score, no placeholders. D. Fresh reviewers check all
shots in order and the whole sound; fix everything in one batch; retest what changed. E. Master; check every frame's
timing, watermark against text, loudness, captions. F. Whole-film review and Gemini requests inside the standing limits.
G. Release pack: title, three thumbnails, description with required credits only, tags, chapters, `.srt`, playlist
"What If? Earth Explained", not made for kids, synthetic-content answer, pinned comment, then a written PUBLISH or DO NOT
PUBLISH naming what nobody checked. H. On PUBLISH: Private upload and read Checks. Never make it Public.

## 7. Do not stop
A blocked item stops only itself. Ask me only for money, a sign-in, a rights fact only I know, or publication, all in
one list. Push at every gate with `CONTINUATION.md` current. Final report: one table with the playable file, verdict,
what was not checked, spend and my next action.

## 8. Reviews: FV-1 and Gemini, as for Earth (required; my words, section DM)
"Get it reviewed by Gemini reviewers and FV-1 review as we did for the Earth video."

**Cycle:** private rough cut → independent FV-1 review → corrections → independent retest → complete private master →
full-master FV-1 review → corrections and retest → final independent acceptance → release readiness → verdict.
A held or failed cut is never expanded or released.

**FV-1 reviewer:** a fresh agent or session that made and assembled nothing. Write the Ocean brief from
`docs/media-studio/direction/earth/fv1-full-master-review-brief-20261222.md`. Phase 1 is a cold first view of the whole
film at phone size and full size, before any script or note; then every contract v2 row and the scorecard. Do not tell
the reviewer the pass mark, the hoped score or your own notes. The verdict binds to the file's sha256; a new master
needs a retest. Every finding is FIXED, OPEN, REGRESSED or UNTESTED. Pass: the contract's score and floors, every
mandatory row and hard gate, no open high defect.

**Gemini:** use `eav gemini-review plan`, then `run`, then `check`, with hash-bound packets as in
`skills/earnalism-audiovisual/references/gemini-review.md`. At least one picture request on the rough cut, and one
picture and one sound request on the final master (purpose `release`), plus a check of any correction the release waits
for. Sound: words against the script, voice, music against speech, joins, sync. Picture: factual and labelling errors,
continuity, readability, anything that looks like animation or a slide. Check every Gemini finding against the file
before acting. It is advisory, not acceptance or rights clearance.
- Only a model and modality whose capability controls have passed; anything else is written as judged by nobody.
- One shared ledger, `docs/media-studio/spend/provider-ledger.jsonl`, taken from `main`: you are its only writer for
  this film's requests. US$8 soft, US$10 hard for the month, US$2 kept for the final master. No top-up, no retry of an
  unknown outcome, no second request for an unchanged file.
- Use the key already configured. If it is missing, ask me to set it in a secure environment; never in chat.

**Report:** both reviews' verdicts, scores, open findings, what nobody watched or heard, and the logged Gemini cost.
Never claim a review, viewing or listening that did not happen.
