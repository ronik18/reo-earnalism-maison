# Contract preparation (17 December 2026): What Would Happen If Earth Stopped Rotating?

Prepared by a worker for the principal. The contract is a draft and is NOT frozen. Script v7 is NOT approved by the owner. Nothing is rendered, reviewed as a film, accepted or published. No threshold was lowered or chosen: where the draft left one in square brackets, the contract keeps the bracket and the draft's wording.

## (a) Commands run and results

| # | Command | Result |
|---|---|---|
| 1 | `mkdir production/audiovisual/earth-stops`, wrote `README.md` | done |
| 2 | `cd skills/earnalism-audiovisual/software && python3 -m eav.cli prove-init --root ../../../production/audiovisual/earth-stops --section earth-flagship --title "What Would Happen If Earth Stopped Rotating?" --prompt "Produce an 8 to 10 minute documentary film that explains, from sourced and computed science, what would happen if Earth stopped rotating, told as three separate cases (sudden stop, gradual slowdown, already stopped), with every factual sentence supported and every globe shot rendered from data."` | exit 0; wrote `prove/contract-v1.json` seeded from the section profile (section profiles sha256 `b4f26322...97de5b`). The command did not refuse. |
| 3 | `prove-check` on the seed | `contract v1 (draft, sha256 6e789e585d08): no problem` |
| 4 | A scratch script (kept outside the repository) loaded the contract with `eav.prove.load_contract`, appended requirements and wrote it back with `eav.prove._write`; run in seven batches (A, B, C, D, E, F, G), `prove-check` after each | each batch: `no problem` |
| 5 | Same method: filled `audience`, appended one `notes` line | `prove-check`: `contract v1 (draft, sha256 b9ae2f12c216): no problem` |
| 6 | Wrote `production/audiovisual/earth-stops/decisions.jsonl` (one row) | done |
| 7 | `pytest tests/test_prove.py tests/test_sections.py -q` (skill software folder, scratchpad venv, basetemp deleted afterwards) | 145 passed, 8 subtests passed |
| 8 | `git status --short` | only `?? production/audiovisual/earth-stops/` (plus this file, and changes under `docs/media-studio/render/` that belong to another worker) |

About `--ledger`: `prove-init` has no `--ledger` option (it takes `--root`, `--title`, `--prompt`, `--section`). The `--ledger` options in the CLI belong to other commands (spend, provider and render commands). So no ledger was pinned, and none could be. The Thakurda contract carries no ledger pin either. Not run: `prove-freeze`, `prove-new-version`, `prove-version`, `prove-test`, `prove-gate`, `prove-verdict`, or anything that records an owner quote or a verdict. There is no `prove-status` command in this toolkit; `prove-check` is the contract check.

What the toolkit's schema offers: requirements (id, area, text, kind, mandatory, threshold, procedure, approved_deviations), rejection criteria (id, text), scenes, scorecard, gates (id, name, owner_only only: no criterion text), budget, notes. A gate in the schema is a named yes/no record kept by `prove-gate`; it has no wording or threshold. So the draft's A to G criteria, which have a criterion and a check each, fit as mandatory requirements (each with a threshold and a procedure), not as gates. The seeded gates (fact, rights, pixels, defects, inspected, regression, human, c1 to c7) are unchanged.

## What exists now

- `production/audiovisual/earth-stops/README.md`, `decisions.jsonl` (one row), `prove/contract-v1.json` (draft).
- Contract: 39 requirements, 38 mandatory (6 seeded reference requirements R-ref-R01 to R-ref-R06, unchanged; 33 carried from the draft); 14 rejection criteria (all seeded, unchanged); 14 gates (all seeded, unchanged); rubric 25/20/20/15/10/10, threshold 90, dimension floor 80 (unchanged); budget as seeded (iterations_max 1, all others 0); `scenes` empty; `audience` filled from the script's front matter, the draft's E4 and AGENTS.md; `promise` and `journey` empty; `frozen` is null.

## (b) Draft gate to contract map

Every carried item is a requirement in `requirements`. Threshold text keeps the draft's brackets.

| Draft id | Contract id (field `requirements[].id`) | Area / kind | Note |
|---|---|---|---|
| Principal decision of 16 Dec 2026 (classes S, D, P, M, X) | R-CLASSES | fact / objective | Carried as written; also binds A1 and A3. Count recorded for v7. |
| A1 | R-A1 | fact / objective | Wording uses the class language of the principal decision. |
| A2 | R-A2 | fact / objective | Procedure notes that `check-script-v7.py` covers the narration; on-screen text needs its own pass over the shot plan. |
| A3 | R-A3 | fact / objective | Wording uses the classes. |
| A4 | R-A4 | fact / objective | |
| A5 | R-A5 | fact / objective | Id list F-14, F-17, F-19, F-20 kept as in the draft; see decision 11. |
| A6 | R-A6 | fact / objective | Points at the section "Claims popular videos make that we could NOT support" of `sources.md`. |
| A7 | R-A7 | fact / subjective | |
| B1 | R-B1 | visual / objective | |
| B2 | R-B2 | visual / objective | |
| B3 | R-B3 | visual / objective | |
| B4 | R-B4 | visual / subjective | Shot numbers 06 and 08 are the draft's; see decision 12. |
| B5 | R-B5 | visual / objective | Applies only if a generative shot remains; the proposed shot plan has none. |
| B6 | R-B6 | visual / objective | Same condition as B5. |
| C1 | R-C1 | narration / objective | [3%] kept bracketed. |
| C2 | R-C2 | sound / objective | [-14 LUFS +/- 1], [-1 dBTP], [-18 LUFS] kept bracketed. |
| C3 | R-C3 | sound / objective | [12 LU] kept bracketed. |
| C4 | R-C4 | narration / subjective | |
| D1 | R-D1 | animation / objective | [6 s] kept bracketed; "motion threshold" is undefined in the draft. |
| D2 | R-D2 | story / objective | [15 s] kept bracketed. |
| D3 | R-D3 | platform / objective | [8:00 and 10:00] kept bracketed. |
| D4 | R-D4 | visual / objective | [+/-5 points of 55/25/20] kept bracketed; see decision 6. |
| D5 | R-D5 | animation / subjective | The draft names no tolerance ("a recorded tolerance"); see decision 9. |
| E1 | R-E1 | rights / objective | |
| E2 | R-E2 | rights / objective | |
| E3 | R-E3 | rights / subjective | Draft shot list kept in the text; see decision 10. |
| E4 | R-E4 | rights / objective, NOT mandatory | The draft calls it a publication gate, not part of production sign-off. Gate c7 and rejection criterion X-C7 already hold the release rules. |
| F1 | R-F1 | captions / objective | [200 ms] kept bracketed. |
| F2 | R-F2 | platform / subjective | |
| F3 | R-F3 | platform / objective | |
| F4 | R-F4 | platform / objective | "[or higher]" kept bracketed. |
| G, first bullet (baseline, review, corrections) | R-G1 | integrity / objective | The draft gives the G bullets no ids; I assigned G1 and G2. |
| G, second bullet (BELOW / COMPARABLE TO / EXCEEDS / INSUFFICIENT EVIDENCE) | R-G2 | integrity / objective | Same four classes as the seeded reference requirements. |
| "Open items" 1 to 5 | not carried | | They are freeze preconditions, not gates. See section (d). |

Not carried: nothing from A to G. I added no gate that is in neither the draft nor the seed.

### Changes made for script v7

- The draft's A1, A2 and the principal decision did not name a script version in their gate text; they speak of "the final narration" and "the recorded script". The contract names `script v7` in R-CLASSES and carries the v7 count: 1,370 spoken words, 74 tagged sentences, 51 factual (S 15, D 22, P 12, M 2), 20 meta, 3 unknown; checker `check-script-v7.py` (re-run now: exit 0, "problems: none").
- The words and numbers in the draft's open items (script v3, review-v3) are out of date; their current state is in section (d).
- Class M in v7 is the Deguen and Lasbleis magnetic-field calculation (two sentences), not the Esri map. The principal decision's example of M ("for example the Esri ocean map") is stale for this script. I left the decision text as written.
- v7 uses the 21 km figure and the cross-section rule of B2 as before; the shot plan (`direction-manifest-v2-proposed.md`) has no generative shot, so B5, B6, D5 and part of E3 and D4 are about lanes that plan removed.

## (c) Decisions needed from the principal before the freeze

1. R-C1, word error rate [3%]. Recommend 3%. It is the draft's own proposal and fits a scripted synthetic voice; a looser figure would let mispronounced numbers through.
2. R-C2, loudness. Recommend as drafted: integrated -14 LUFS +/- 1, true peak no higher than -1 dBTP, narration-only passages no lower than -18 LUFS short-term. These are the draft's YouTube-target values. Confirm the target against the platform's current guidance (not checked here).
3. R-C3, music and effects at least 12 LU under speech. Recommend 12 LU as drafted; it is a margin, not a measured limit, so it needs a listening check on the first mix.
4. R-D1, no static hold longer than 6 s. Recommend keeping 6 s and adding a definition of the motion threshold (the draft has none), for example a frame-difference floor measured on the first render. Without that definition the check cannot be run. Several planned shots run 12 to 17 s, so each needs a visible change inside any 6 s window.
5. R-D2, R-D3: hook within 15 s and runtime 8:00 to 10:00. Recommend as drafted. v7 reads at 9:08 at 150 words a minute; the shot plan runs 9:29 at an assumed 145 words a minute, plus title and end cards of about 30 s outside that runtime. Decide whether the 10:00 ceiling includes the cards (recommend: yes, measured on the master).
6. R-D4, lane mix. The draft's target of 55/25/20 within 5 points assumed generative lanes. The proposed plan has earth-scene 14%, manim 75%, map-data 1%, title-card 10% and no generative lane. Recommend replacing the target with a minimum seconds share for the rendered Earth plate, set after the render timings (this is already the position recorded in `decisions.jsonl`), and not before. I did not pick a number. Replacing a drafted standard is for the principal; it is not a relaxation because nothing is frozen yet.
7. R-F1, caption timing within 200 ms. Recommend 200 ms as drafted.
8. R-F4, "1080p [or higher]". Recommend removing the bracket and setting 1080p as the floor, with 16:9, H.264/AAC and faststart.
9. R-D5, the tolerance for temporal coherence. The draft says "a recorded tolerance" and records none. Recommend: no visible flicker, morphing or identity drift at normal playback, judged by the independent reviewer at timestamp level; and state that the requirement applies to the planned shots too (rendered motion), since the generative lanes are gone.
10. R-E3, disclosure. The draft's shot list (02, 05, 06, 08, 12, 14, 17, 21, 22) refers to the old manifest; the proposed plan has no generative footage, so the footage branch is empty and only the synthetic-voice branch remains. Recommend: read the current YouTube disclosure policy first (not read; no network here), then decide; if the voice is judged realistic, disclose.
11. R-A5, the list of ids that need an uncertainty marker. v7 cites F-17 (lines 88 and 89), F-19 and F-20 but no sentence cites F-14, and no sentence relies on the Esri map. Recommend replacing the list with the ids actually cited plus every sentence tagged [unknown] (three), because those are where uncertainty is voiced. I left the draft's list as written.
12. R-B4 and R-E3 name shot numbers from the old manifest. Recommend renumbering against the approved shot plan once the plan is reviewed. Not done.
13. Budget (`budget` block). The draft gives none. The seed has iterations_max 1 and zero for Colab units, Modal dollars, hosted credits and wall hours. Recommend iterations_max 3 (baseline, one correction, one spare; Thakurda used 3), colab_cu_max 0, modal_usd_max 0 and hosted_credits_max 0 while the first cut is rendered locally with Blender and Manim, and a wall_hours_max set after the render timings. A one-iteration budget would make any correction an overrun. Raising a budget in a draft is not a relaxation.
14. `promise` and `journey`. Left empty. Recommend promise: "A sourced and computed answer to what would happen if Earth stopped turning, told as three separate cases, each labelled, with what no source can tell us said plainly." Journey and `scenes` (per-shot must_show and must_not_show) should come from the shot plan after its independent review, so I did not write them.
15. Rejection criteria. The seed's 14 X- criteria are untouched. Hard prohibitions in the draft (class X sentence spoken; an end-state land-and-sea map; an A6 claim) could also be rejection criteria, which would make them reject the film outright instead of failing one requirement. Recommend adding X- criteria for a class X sentence and for an end-state map (adding needs no owner quote). Not done, because the draft does not ask for it.
16. R-E4 carried as not mandatory. Confirm.
17. G ids: confirm G1 and G2 as the labels of the draft's two G bullets.
18. Reference binding. R-ref-R01 to R-ref-R06 point at "reference R01 ... R06" of the owner's pack. The pack is private and outside the repository (referenced by hash in `docs/media-studio/P0_CRITICAL_PATH.md`). The contract does not yet name which pack image ids each reference uses. Recommend recording the pack hash and image ids in the contract's notes before the freeze (hash and ids only, no images).

## (d) What the freeze still waits for

| Item | Status | Evidence |
|---|---|---|
| Owner's approval of script v7 | OPEN | `script-v7.md` header: "reviewed, not approved". Decision row of 17 Dec 05:15 says approval is required before the freeze. |
| Earth-plate share of the shot plan, set after render timings | OPEN | `decisions.jsonl` row of 17 Dec 05:06: "set after the render timings (P0-07), before the contract is frozen". No render timings recorded. |
| Independent review of the shot plan | OPEN | Same row: "the independent review of this plan is still to come". No review file for `direction-manifest-v2-proposed.md` in the folder. |
| Bracketed thresholds settled | OPEN | Decisions 1 to 9 above. |
| Principal's choices in (c) | OPEN | |
| Draft open item 1 (rock keeps pace rests on one Wikipedia passage) | CLOSED by rewording, pending re-read | v7 sentence is now conditional ("If the spin faded slowly enough for the rock to keep pace...") and its tags add NOAA (F-10.4) and NASA (F-10.6) beside F-10.3, class P with a step in the register. `check-script-v7.py` exit 0. |
| Draft open item 2 (tides spinning Earth back up rests on one Wikipedia passage; NASA Phobos page supports only the inward spiral) | CLOSED by rewording, pending re-read | v7 line 88 is tagged F-36, A2.19, P-03, F-15.3, F-37, P-07; the claim that rested on F-22.5 alone is gone and F-37 (NASA) is cited only for "nearing Mars". F-36 and A2.19 are in the PASS 8 section of `sources.md`. |
| Draft open item 3 (independent re-review of script v3 ends without a high finding) | SUPERSEDED, partly open | `review-v7.md`: accept with fixes, 0 high, 3 medium, 6 low, corrected in `review-v7-response.md`. That review covered `script-v7-proposed.md`. The corrected `script-v7.md` has had no second independent review; the script header says so. |
| Draft open item 4 (Esri page never opened; no end-state map shown) | CLOSED | No v7 sentence cites F-11, F-12 or F-13 (only F-13.2, the NASA fact sheet). B2 still bars any end-state map. |
| Draft open item 5 (where the owner's visual references are) | CLOSED for location, OPEN for binding | `P0_CRITICAL_PATH.md`: pack received 17 Dec, private, referenced by hash and image id. See decision 18. |
| A7 factual review record of the final narration in the title's folder | OPEN | `review-v7.md` lives under `docs/media-studio/`, not in `production/audiovisual/earth-stops/`. The requirement's procedure asks for the record "in the title's folder". |
| YouTube disclosure policy read (E3, open question Q11) | OPEN | `open-questions.md` Q11: policy text not read. |
| Source and rights records (E1, E2) | OPEN | `docs/media-studio/render/assets.md` says "licence recorded, clearance pending"; nothing is a clearance. Not a freeze blocker, but the tests will wait on it. |

## (e) Toolkit check on the unfrozen contract

```text
$ python3 -m eav.cli prove-check --root ../../../production/audiovisual/earth-stops
prove-check: contract v1 (draft, sha256 b9ae2f12c216): no problem
```

Skill tests: `tests/test_prove.py` and `tests/test_sections.py`: 145 passed, 8 subtests passed. Script checker: `check-script-v7.py` exit 0.

## Principal's decisions applied (17 December 2026)

Applied to `production/audiovisual/earth-stops/prove/contract-v1.json` by a worker; nothing frozen, no git write. `prove-check`: `contract v1 (draft, sha256 e40eb5f9c92a): no problem`. `tests/test_prove.py` and `tests/test_sections.py` rerun: 145 passed, 8 subtests passed.

Before and after, one line each:

- R-C1: [3%] with brackets, no normalisation rule -> 3 per cent after normalising numbers, units and punctuation the same way on both sides; the rule is written in the measurement record.
- R-C2: bracketed figures -> -14 LUFS +/- 1, -1 dBTP, -18 LUFS short-term, worded as the production's own target, with "the platform's own loudness figure has not been read at first hand".
- R-C3: [12 LU] -> 12 LU, brackets removed.
- R-D1: objective, 6 s with a frame-difference check -> subjective: no interval over 6 s with nothing changing on screen, judged on the master by the independent reviewer with timestamps; the script is an aid, continuous visible motion counts as change.
- R-D2: [15 s] -> 15 s. R-D3: [8:00 and 10:00], cards outside -> 8:00 to 10:00 including the title and end cards.
- R-D4: 55/25/20 within 5 points -> rendered Earth plates carry at least [share to be set before the freeze from render timings, decision P0-07] of the picture seconds; no generative shot unless the contract is revised first (AD-19). This is the only bracket left; the third note names it.
- R-D5: generative shots only, no tolerance -> every shot, no visible flicker, popping, morphing or identity drift at normal playback; zero open high defects of this kind.
- R-F1: [200 ms] -> 200 ms. R-F4: "1080p [or higher]" -> 1920x1080 or larger, 16:9, H.264/AAC, faststart.
- R-E3: old-manifest shot list -> the owner decides and logs it; shots are those of the approved shot plan.
- R-A5: ids F-14, F-17, F-19, F-20 and "the Esri map" -> the topics magnetic field, how hot and how cold, and the weather picture, with the ids script v7 cites there plus the three [unknown] sentences. Line numbers in `script-v7.md`: weather 88 and 89 (F-17.4; F-17.2, F-17.3, P-04); magnetic field 95 to 100 (F-18.5, F-18.3, F-18.4, F-34, F-19.2, F-19.3, F-20.2, F-20.5); [unknown] sentences 52, 79 and 101. Line 79 is "how hot and how cold" and is itself an [unknown] sentence; the sentence beside it, line 80, is class D (Moon range).
- R-B4, R-E3: old shot numbers -> "shot numbers are those of the approved shot plan (direction-manifest-v2-proposed.md until it is approved)"; not renumbered.
- Budget: iterations_max 1 -> 3; colab_cu_max and modal_usd_max stay 0; hosted_credits_max and wall_hours_max stay 0 as placeholders (note says both are set before the freeze).
- promise: empty -> "The film answers what would happen if Earth stopped rotating as three separate cases, says what is known, what is computed and what nobody has modelled, and makes no forecast." journey and scenes stay empty until the shot plan is independently reviewed (stated in the notes).
- Rejection criteria: X-FS-1 (a class X sentence is spoken) and X-FS-2 (any shot shows a final land-and-sea arrangement for a stopped Earth as a map) added after the seeded 14, which are untouched.
- Notes: third note rewritten (only the R-D4 bracket is open); added notes on the budget, journey and scenes, the private reference pack (ZIP sha256 `877ccace...86e6`, references R01 to R06 by id only), the historical Esri example in R-CLASSES and R-A3, and R-E4 and G1/G2. R-CLASSES, R-A3, R-E4 and the G labels are unchanged.

Zero budget fields (`eav/prove.py`): a zero does not block validation or the freeze (`validate_contract` accepts any number that is not negative; only `iterations_max` must be at least 1). It matters afterwards: `_budget_reasons` holds a recorded spend against the figure, so any recorded hosted credits or wall hours above 0 would read "over the budget" and hold the verdict; and a later contract version that raises a figure is a relaxation that needs the owner's words. So both placeholders must be set to their real figures before the freeze, as the notes say.

Still open before the freeze:
1. The owner's approval of script v7.
2. The R-D4 share (render timings, P0-07).
3. The independent review of the shot plan, then `scenes` and `journey`.
4. `hosted_credits_max` and `wall_hours_max` (voice audition estimate; render timings).
5. A second independent review of the corrected `script-v7.md`, and the A7 factual-review record in the title folder.
6. The owner's YouTube disclosure decision (policy not read), and reading the platform's loudness figure at first hand if the production target is to be tied to it.
7. Rights clearance (E1, E2), and the normalisation rule and measurement record for R-C1.
8. Whether line numbers in R-A5 are kept or replaced by sentence ids once the script is approved.
