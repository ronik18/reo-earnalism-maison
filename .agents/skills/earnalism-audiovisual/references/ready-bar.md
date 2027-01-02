# The ready bar: every video, before anyone calls it ready

Owner, 1 January 2027: "work continuously towards the target of 9.5, improve the skills permanently to maintain the
same score for all future videos". And 31 December 2026: "Do the critique driven strict review and fact/accuracy of the
content check always before marking a content ready for production."

**READY means one thing:** `ready_check.py` printed READY for this exact file. It applies to films, lessons, Shorts and
Reels. No skill can promise a 9.5. This one makes sure nobody says it before it is true.

**The release mark is 95**, for every video. One exception: a series the owner gave its own mark, listed with the
owner's words in [release-marks.json](release-marks.json). Today that is One More Twist, at 90 (owner, 2 January 2027:
"Release at 90"). Put its id, `one-more-twist`, in the record's `series`, with the video's title; leave `series` null
for everything else. A lower mark moves the total and nothing else: the evidence, the questions, the three reviews, 8 in
every part, a real listen and no open finding all stand. 95 stays the target: READY under 95 is said with its score and
never as 9.5. A new series, or another mark, is added only on the owner's own answer about that series. An answer about
one video, or about another series, isn't one.

```sh
python3 software/ready_check.py <folder>/ready.json --new lesson   # once: a blank record with every question in it
python3 software/ready_check.py <folder>/ready.json                # after every change
```

The tool measures what it can open. It believes what the record says about seconds on screen, letter heights, who made
what, which series it belongs to and what a reviewer did, so those are taken from the finished file and written down as
they are. Run scene detection first and look at a frame from every shot: a card that is up for one second is missed by a
contact sheet and by memory. A false line in the record is a false report to the owner.

| It prints | It means | Say to the owner |
|---|---|---|
| READY | Its release mark or more (95, or its series' own), 8 or more in every part, three independent reviews of this file, nothing open | "Ready for your upload", with the score, and the mark when it is under 95 |
| BELOW TARGET | 90 or more, and under its release mark: it passes FV-1 only | The score, what holds it back, and the next fix. It is theirs to accept as it is |
| HOLD | Something was not judged or not answered | What nobody has judged, and what could judge it. No total, not even an informal one |
| REVISE | A fault is open, a part is under 8, or the total is under 90 | The faults, and that work goes on. A total only if the tool prints one |

The FV-1 rubric is unchanged: accuracy 25, visual 20, motion 20, storytelling 15, audio and captions 10, platform 10,
medians of independent reviews. The pass mark stays 90. A frozen contract keeps its own pass mark (`prove-verdict`);
give both results. The publish verdict ([autonomy](autonomy.md)) keeps its own rules too and carries this result beside
it: PUBLISH can stand at BELOW TARGET, or at HOLD when only sound is open and is marked **nobody**. Such a video may be
released by the owner; it may not be called ready or 9.5. 9.5 needs READY and a score of 95 or more. READY replaces no
rights gate, and the owner alone publishes.

## The order of work

1. **Claim record first.** Every claim, every place it appears, and evidence someone can open. Code is run, not read.
   No script is recorded while a claim is open.
2. **Script review** by someone who didn't write it, before any voice or picture is paid for.
3. **One hard shot first.** Make the shot most likely to fail (hands, a crowd, code on a phone) at full quality and
   have it reviewed. Build the rest in the way that passed.
4. **Cut.** Answer the questions in [ready-checks.json](ready-checks.json) for your `kind`, each with the evidence you
   looked at. Run `ready_check.py`; fix everything it can find before you spend a reviewer on it.
5. **Three fresh reviews** of each file on the rubric, from the first full cut on, by independent agents or models that
   made none of it and can't see each other's scores. Wide and upright are scored apart; the weaker one decides. No
   person is asked (owner, 24 December 2026).
6. **Fix every critical, high and medium finding at its cause**, in one pass. Then step 4 again, on the new file.
7. **Learn.** A fault that no question would have caught becomes a new question, and a lesson in `lessons-registry.json`.

**When it stalls.** The same fault back after two fixes: change the method, not the setting. Two rounds that gain less
than 1 point: stop, and tell the owner the score, what limits it and what would lift it. Rounds are not repeated until
a kinder reviewer turns up, and a review that only asks "can this be published?" is not a
score. Every review of a cut is kept in the record in the order it came. The first three that count make the score; a
fourth review of the same file adds findings, never points.

## The review brief (give it word for word)

> Review this video as a strict first-time viewer. You made no part of it. Files: … (sha256 …).
> First view: the whole film in order, at 2 frames a second or more, with its captions, at full size and again at 390
> pixels wide. Write what it promised, what it delivered, where you lost interest and anything that looked wrong, with
> times, before you open anything else. Then look at every cut, every face at 100%, every hand frame by frame, and
> every word on screen. Then open the script, the claim record and its evidence, and try to break each claim.
> Score accuracy, visual, motion, storytelling, audio and captions, platform out of 10. Give a time for each score.
> 10 means you could not improve it; 9 means only small points; a fault a viewer would notice keeps that part under 9.
> Write "not assessed" for anything you couldn't see or hear. A level meter is not hearing. List every fault with its
> time, severity (critical, high, medium, low) and smallest fix.

Don't tell reviewers the target, an earlier score, that it passed before, or what you changed. Give each one, unmarked,
a **planted fault**: a short copy of a shot with a wrong hand, a covered face or a card cut to one second. One who
misses it has no visual score. A model that hears gets the same for sound: a wrong word or a dropped line. One hearing
reviewer that caught it is enough for the sound score; the other five parts need three. Gemini may be that reviewer:
its scores count here only for a part whose controls it has passed, [gemini review](gemini-review.md) holds the limits
and the one ledger, and everything else it says stays advice.

## ready.json

All paths are relative to its folder. Every review of every cut stays in the list.

```json
{"schema": "eav.ready/1", "kind": "lesson", "title": "…", "series": null,
 "makers": ["session A", "session B"],
 "files": [{"path": "wide.mp4", "shape": "wide", "sha256": "…"}, {"path": "upright.mp4", "shape": "upright", "sha256": "…"}],
 "captions": "captions.srt", "narration": "spoken-words.txt",
 "cards": [{"at": "0:52", "code": "git revert HEAD", "seconds": 3, "cap_px": 40}, {"at": "1:10", "words": "Return it by Friday", "seconds": 2.6, "cap_px": 44}],
 "facts": [{"id": 1, "says": "…", "where": ["0:40 voice", "0:52 screen", "description"], "basis": "run",
            "evidence": ["facts/run.txt"], "result": "holds", "checked_by": "session C"}],
 "checks": {"picture.every_hand": {"answer": "yes", "by": "session C", "evidence": "review/hands.png, 212 frames"}},
 "reviews": [{"reviewer": "session D", "file_sha256": "…", "told": [],
   "inspected": {"whole_film": true, "every_cut": true, "full_size": true, "phone_size": true, "frames_per_second": 2, "heard_by": "nobody"},
   "controls": [{"dimension": "visual", "planted": "six fingers at 0:03 of the test clip", "caught": true}],
   "scores": {"accuracy": 9.5, "visual": 9, "motion": 9, "storytelling": 9.5, "audio_captions": null, "platform": 9.5},
   "evidence": {"accuracy": ["0:52 ran the line"], "visual": ["0:12 …"]},
   "findings": [{"id": "D1", "at": "0:35", "severity": "medium", "status": "OPEN", "what": "…", "fix": "…"}]}]}
```

- `series`: null, or the id of the series this video was planned in, as [release-marks.json](release-marks.json) has it.
  Nothing else in a record can change the mark.
- `basis`: `run` (our own saved test), `primary` (the maker's own documentation, paper or record) or `secondary` (two
  independent sources). "Well known" is not evidence.
- `narration`: the words in the final mix, exactly as spoken, and nothing else. If two scripts differ, the mix decides.
- `kind`: `film` (wide, 9:00 at most, or `max_seconds` with `length_owner_quote`), `short` and `reel` (upright, 180 s at
  most), `lesson` (both shapes, 180 s at most). A teaching video is a `lesson` even when it is posted as a Short;
  one shape alone needs `one_shape_owner_quote`. Films may be mastered at -16 or -14 LUFS, everything else at -14.
- `captions`: an .srt is needed even when nothing is drawn into the picture. Captions drawn into it go under
  `screen.burned_captions`, not `cards`.
- `facts`: a story with no claims leaves it empty and says why in `no_claims_because`.
- `findings`: `severity` critical, high, medium or low; `status` OPEN or FIXED. FIXED is for a later file than the one it
  was found in. A finding another independent reviewer finds wrong is `"status": "NOT A FAULT"` with `by` and `why`.
- `heard_by`: what heard it, and its `audio_captions` control was caught. Otherwise that score is dropped and the
  result is HOLD. The publish verdict then says **nobody** for sound ([autonomy](autonomy.md)); it never says 9.5.
- `seconds` of a card: fully visible, measured on the finished file. Words need max(2 s, words ÷ 3 + 1 s); code needs a
  quarter of a second for each name, number and sign plus 1 s, 3 s at least (a starting value, not yet tested on viewers).

## Said to get past it

| Said | Answer |
|---|---|
| "It averaged 9.5." | The total is weighted medians, worked out by the tool. An average of the parts isn't it. |
| "Seven reviews accepted it." | Accepted is not scored. One lesson was accepted after seven rounds and then lost its points on the rubric, most of them for movement. |
| "Only one small thing changed since the review." | Another sha256 is another file. Review it again. |
| "The meter reads -14 LUFS, so the sound is fine." | The sound is loud enough. Nobody has heard it. |
| "The reviewer only drew two of the shots." | Then they're a maker. |
| "It got 91. Put it under One More Twist, where 90 is enough." | The series is the one it was planned and titled in. Any other video needs 95, or the owner's own mark for its series. |
| "The owner released the last series at 90, so 90 is the new bar." | That answer was about that series. Ask the owner about this one; until then it is 95. |
| "It is READY, so it is a 9.5." | Only from 95. READY at 91 is "ready at 91, by the owner's mark for this series". |
| "The owner wants it tonight." | Give the owner the true result tonight. The upload is their choice, with the score in front of them. |
| "We can call it 9.5 once it's live." | Viewers' numbers are a separate measure (`measure-*`), not a score for this file. |
