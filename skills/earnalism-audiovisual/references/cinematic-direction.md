# Cinematic direction: the director's standing brief

For any agent or tool making an Earnalism film. Learned from the owner's own follow-ups on the Earth and Ocean films
(December 2026). Aim: the finished film in one pass, with nothing for the owner to steer, review or repeat.

## 1. What the owner wants
- **A real world, not slides.** "A simple 2D low transition animation" was rejected. Wanted: the finish of the first
  Earth film: real imagery, depth, motion, real creatures and places, real sound, a score that follows the content.
- **One pass.** Fix every known fault at once; no drip of versions, no back-and-forth prompting.
- **Autonomy.** Decide, review and retest without asking. Stop only for money, a sign-in, a rights fact only the owner
  knows, or publication.
- **No waste.** Reuse paid narration and accepted assets; never regenerate unchanged work; keep reports short.
- **Clean rights.** Every file public domain or licensed for commercial use, proved before use.
- **Only required wording** in films and descriptions.
- **Ready to publish.** Every YouTube field given as a paste-ready value.
These set direction. Standing rules in `AGENTS.md`, contracts, spending caps and release gates still bind.

**Length (owner, 26 December 2026): 9:00 at most, end sequence included.** Plan the story for about 8:30, roughly
1,050 to 1,150 spoken words, one question, four acts at most. The Ocean film alone keeps its plan (section DQ). The Thakurda full-story film
alone runs about 30 minutes (sections DS and DT; `"length_exemption": "DT"`).

## 2. Method, in order
1. **Intake.** Find what already exists, in the repository and outside it (earlier cuts, takes, paid history), and
   decide reuse or replace before writing anything. Name the benchmark film.
2. **Direction sheet:** the viewer's question, the one thread they follow, five images worth stopping for, the
   feeling and the sound of each act, the last picture.
3. **Script and facts** (claim ids, opened sources, independent check), then freeze the contract.
4. **Source plan:** for every shot, its picture (section 3), its sound and its licence. Do this before rendering.
5. **Cue sheet:** time, scene, mood, hit points for the score and the sound bed.
6. **60-second look-and-sound proof**, judged by a fresh reviewer against the benchmark on realism, depth, motion,
   finish and sound. Each COMPARABLE or EXCEEDS, else change method. Send it to the owner; do not wait.
7. **Animatic** for timing and text only. Say it is placeholder art; it never stands for the look.
8. **Shots** in parallel lanes, maker never approving own work; all clips in film order; master; whole-film review;
   release pack; Private upload and Checks.
Run `python3 software/direction_check.py <shot-plan.json>` before the build and again on the final plan.

## 3. Picture ladder (take the highest that is true and licensed)
real moving footage → real photograph with parallax and camera motion → photoreal 3D from real data → agency data
visualisation → diagram, over a real or dimensional plate. Films about a filmable world: at least 70% footage, photo
or 3D; flat 2D at most 15%. Nothing generated or drawn is presented as real; real footage of today is tagged so.

## 4. Camera and edit
Every move has a reason (approach, reveal, follow, scale). Cut and dissolve on narration beats. One grade. Show scale
with something known. Match size across a continuing cut. Rest on the big images. Nothing unchanged for over 6 s; no
split or text layout on more than 3 shots in a row.

## 5. Sound
Real recorded ambience of the place (hydrophone under water), synced to what is on screen; effects on visible events;
a score composed to this cut with a hook in 15 s and a lift at each turn, always behind the voice (`score.md`).
Silence is a choice, used once, for the biggest moment. -14 LUFS ±1, true peak ≤ -1 dBTP.

Register the score like any asset; an ambience bed is not a score. Build the source library before the shots: no
footage or photograph in more than two shots, and more than one subject for every living thing the film is about.

## 6. Words on screen
Cap height ≥ 30 px (40 where there is room) at 1080p; each line up for max(2 s, words ÷ 3 + 1 s); boxes arrive full;
every arrow and colour keyed; small emblem watermark never over text (`bookends.md`).

## 7. Rights order
Public domain or CC0 (NOAA, NASA, USFWS, NPS, USGS, each file's own credit checked) → CC BY → free stock licences that
allow commercial use and editing, saved per file. Never NC, ND, SA, unclear uploaders, identifiable people, brands or
Content ID risk. Record source, licence, credit, date and sha256 before editing with a file (`rights-first.md`).

## 8. Crew and tools
Strongest model: direction, script, hard faults, independent review. Cheaper models: routine checks. Scripts: anything
measurable. As many makers as there are separate file sets, one writer each. Use what is installed and authorised (ffmpeg, Blender or Python renders, `eav`,
included narration credits, `youtube-upload.md` for publishing); never a new paid service.

## 9. Talking to the owner
One table: what exists, verdict, not checked, spend, their next action. Never claim you watched or heard what you did
not. A blocked item stops only itself; ask everything owner-only in one list with the exact action.
