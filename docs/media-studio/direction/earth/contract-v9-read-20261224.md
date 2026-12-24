# Earth contract v9 draft: independent read, 24 December 2026

**Verdict: FIX FIRST.**

Read: frozen v8 (file sha256 `5547d6b08aa8b105bd0d3a9913921031b3f10c4bb0691bea77c82287aff0d597`) against draft v9 (file
sha256 `f6a77afa5af8d7bc9363c9e251ce9b599453937d477e1855b1613f103ce40adc`) and section CB. I wrote neither. No paid call;
nothing sent, committed or changed but this file.

## Scope
Within the owner's answer: R-C4, R-D5, X-C5, R-E7, R-E8 and the name of gate `human` are the five items asked. Nothing
else differs but the note, version and supersedes. v8 passes `check_frozen` and v9 names its hash.
`validate_contract` and `method_problems` report nothing; the six changes are reported as relaxations, so the freeze
needs the owner's quote. X-C5 also drops "the mix is meaningful"; its new last sentence says nobody judges the mix by ear,
which is what the owner was told.

## Fixes (exact wording)
- **F1. R-D5 procedure** claims every frame of every moving shot is inspected and leans on Gemini for flicker, which no
  control tested. Replace the whole procedure with: "Judged by the independent reviewer on consecutive decoded frames at
  every cut and on a recorded sample of consecutive frames in every moving shot, with frame-to-frame difference
  measurements over every frame of the master and timestamps. The Gemini review of the whole picture is relied on only
  for its validated checks (a blank frame, heavy block corruption, a contradicting numeral), none of which is flicker,
  popping, morphing or drift. Nobody judges motion at normal playback, and the publish verdict says so. Each defect
  recorded with prove-defect."
- **F2. R-ref-R04 framing** still needs footage to be watched: "the movement record names the MV-3 files that were
  watched". The row is mandatory. Replace "names the MV-3 files that were watched" with "names the MV-3 files whose
  consecutive decoded frames were inspected". This is motion at normal playback, so inside the answer. The row still
  uses the actual MV-3 footage, never a still.
- **F3. R-E7 and R-E8** (threshold and procedure, four places) accept a shot merely for being sent. Replace "the shot
  with its sound having been sent to the Gemini reviewer" with "the shot with its sound having been sent, alone or
  within the whole film, to the validated Gemini reviewer and no finding of it on the shot left open".
- **F4. X-C5**, same gap. Replace "is sent to the Gemini reviewer, and" with "is sent to the validated Gemini reviewer,
  relied on only for its validated checks, with none of its findings left open, and".
- **F5. Note and script:** in the note, replace "R-E7 or R-E8," with "R-E7, R-E8 or the movement record of R-ref-R04,".
  In `make_contract_v9.py` add `'R-ref-R04'` to the expected changed requirements.

## Does any row still need a person?
After F2, no requirement or rejection criterion does. Two things still hold a verdict, outside the row wording:
- Gates `human` and `c7` are owner-only: `prove-gate` needs the owner's own publish words. The CB answer is not those
  words. Until the owner says publish, the verdict reads pending on these gates.
- `prove.py` adds "not inspected by any reviewer: audio" unless a scorecard says `audio_heard`. An agent cannot say so
  truthfully, and `gemini-review` returns yes/no answers, not scores. The voice, music and caption score has the same
  problem. Fix in the tool or state its basis; do not mark sound as heard by a reviewer that did not take it as input.
