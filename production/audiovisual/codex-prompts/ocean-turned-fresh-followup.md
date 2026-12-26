# Codex follow-up: finish the Ocean film. This changes the earlier prompt where they differ.

Your report was right to say DO NOT PUBLISH. The earlier prompt let you stall: it did not say what to do with the
existing 9:25 Ocean film, or which gates you perform yourself. Here is the decision.

## 1. Start fresh. Stop recovering the old film.
- The 9:25 film is reference only. Do not search for its controller, history or source reels, and do not repair it.
- Build a new film from new sources. An input without licence evidence is not used; it is replaced, never awaited.
- Keep your narration draft, claim register and production notes. They are your starting point.

## 2. Make the rights problem disappear by design
- Default every shot to **original deterministic renders made by your own code** (2D or 3D animation, diagrams,
  drawn ship and animals, water, ice, currents), plus the public agency imagery Earth already cleared.
- Reuse Earth's cleared assets: emblem watermark, fonts, logo video, end-sequence tooling, synthesised sounds, and its
  score only if that ledger row allows use in another film; otherwise synthesise new music.
- Use a generated still or clip only if it is free and its model licence is read and recorded first.
- Do not use `ocean-first-image-v1.png`; render the opening ship yourself. Act 4 still opens on
  `ocean-glimpse-earth-render-v1.png`.
- Register each asset in the Ocean `rights/assets.json` as you make it. Placeholders drawn by your own code for the
  animatic need nothing but their row, so the animatic is not blocked.

## 3. None of these is a blocker. Do them yourself.
| You listed | What to do now |
|---|---|
| Contract freeze | Derive from Earth contract v19, have a fresh agent read it, fix, freeze. No approval from me. |
| Independent full-film FV-1 | Run it at G9 with a fresh agent or session that gets only the film and the brief. |
| Licensing evidence | Collect it from each source's published terms, or replace the asset. |
| Earth v9 reference | `private-master-v24.mp4` in my Downloads; verify its sha256. If unreadable, continue with the contract and look spec. It is a benchmark, not an input. |
| Missing production sources | Not needed (section 1). |
| ETA | Give it after the animatic passes, from your measured render speed. |

## 4. Close your four defects
- **Facts:** a fresh agent opens the source for every one of the 148 claims. Verified stays; anything else is cut or
  reworded so it claims only what the source says. Nothing stays "pending". Re-check the ship sentence: "every ship"
  needs its true scope.
- **Sections:** add the two missing required sections, then freeze the script.
- **Sound:** new mix at -14 LUFS ±1, true peak ≤ -1 dBTP; measure the final file, not the stems.
- **Frame rate:** constant 24 fps from first to last frame, logo and end sequence conformed to it (see
  `earth-stops/master-v24/join_end.py`). Check every frame duration with ffprobe.

## 5. Order, without pausing between steps
1. Push `codex/ocean-film` now (commit `518aee88`), then at every gate.
2. Claim check → script freeze → contract freeze.
3. Record narration (only after the freeze), verify with two recognisers, make captions.
4. Full-length animatic with final text boxes and timings; run the lints; fresh review; fix everything in one batch.
5. Shots in parallel lanes → fresh review per lane → all clips in film order.
6. Master → release checks → whole-film review and Gemini requests → one batch of fixes → one retest.
7. Release pack and verdict.

## 6. Do not stop
- Do not end your run to report progress. A blocked item stops only that item; continue everything else.
- Stop only for: money beyond the limits, a sign-in only I can do, a rights fact only I know, or publication. Ask all
  of them in one list, each with the exact action I must take, and only when nothing else can be done.
- If your session or allowance ends, first write `production/audiovisual/ocean-turned-fresh/CONTINUATION.md` (gate
  reached, next command, file hashes) and push, so the next run resumes without repeating work.
- Every other rule of the earlier prompt stands: the quality bar, no new spend, no self-approval, Private upload only
  after PUBLISH, never Public.
- Keep personal folder paths out of the repository; it is public.

## 7. Narration: reuse first, spend last
- Before recording anything, inventory the Ocean narration already made: local take files, then the ElevenLabs history
  (download past generations; do not generate them again).
- Reuse a take when its spoken words match the frozen script exactly, it is the series voice (Magellan), it is clean
  voice with no music under it, and its generation date and voice are recorded for the rights ledger.
- Match takes sentence by sentence. Record only new or changed sentences, one generation per take, and log each one's
  credits. Never regenerate an unchanged line. Do not lift voice out of the finished film's mix.
- A fact correction wins over reuse: a changed claim is re-recorded.
- If the old takes are in a different voice, do not re-record the whole film without telling me: give me the credit
  estimate first.
- Check reused and new takes together for level, tone and joins.
