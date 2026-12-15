# eav pick judge and learning loop (design)

Date: 6 December 2026. Status: approved by the owner on 6 Dec 2026 ("Commit and push the design doc, implement"); the open decisions below were not answered and are taken as the author's defaults, which the owner may change. Skill: `skills/earnalism-audiovisual` (mirrored in `.agents/skills/earnalism-audiovisual`).

## Intent and the why

The owner, 6 Dec 2026: "I want to stop spending my own time - make the eav-skill self-sufficient, autonomous, continuous intelligence built up based upon critique's scrutiny, findings, learnings. Ensure that our eav-skill builds something, critically analyze, collect feedback, learn, improve, evolve, build again. Continue until you are self-satisfied." Asked to choose between a pick judge, a learning loop and scripting today's hand comparison, the owner answered "Yes, go with A then B" (A: pick judge, then B: learning loop).

Today every pick among stills (`pick`) and clip takes (`film/film-NN/clip-picks.json`) waits for the owner, who must open contact sheets and videos. `references/autonomy.md` reserves `pick` as "the owner's own watch and taste" and says: "If the owner later hands one of these over, add a row above with their words." This design is that handover, for stills and clip takes only, with the safeguards below.

## Goals

1. **Phase A, `eav choose`:** for every shot or still with two or more candidates, produce an evidence-backed, scored comparison and, when the evidence is strong, record the pick autonomously. Otherwise hand the owner a one-page comparison and name what is unclear.
2. **Phase B, `eav retro` and `eav evolve`:** measure how good each autonomous pick turned out (later gates, qc, film score, critique findings, the owner's overrules), write lessons, tune the judge's policy inside fixed bounds, and run a bounded build, critique, choose, learn, rebuild loop that ends on a measured stop, never on self-declared satisfaction.
3. Honest measurement: the judge is first backtested against the owner's real historical picks (`production/audiovisual/thakurda/picks/*.pick-N.json`, `clip-picks`), and its agreement is reported as measured.
4. Time saved: the owner's remaining work is the Colab runs they alone can do, plus overrules and the final film watch.

## Non-goals and anti-goals

- Not approving the film. `critique` `met` is a proposal for the owner's final watch (`review`), as the critique contract already says.
- No new spend, no publishing, no provider or account mutation, no rights or clearance decision, no design-baseline change.
- No autonomous pick of a candidate the gate marks a **certain fail** (`--override-fail` stays the owner's). A pick of a "needs review" candidate (`--override KEY=reason`) is allowed only when the reviewers resolve the review note with cited evidence.
- Anti-goal: a judge that grades its own homework. The same model marking its own output as good is the main failure to prevent (see Risks).
- Not a taste replacement for `packaging-pick` (titles and thumbnails), `review`, `episodes --approve`, `make-quote`, `make-confirm`: those stay with the owner (see Open decisions).

## Constraints

- `AGENTS.md`: owner-only items stay owner-only (spend past caps, publish, provider and account mutation, rights, deviation from the approved design, destructive actions). Modal only through the `modal-jobs` workflow; caps US$10 per title, US$42.50 per month; Colab 130 CU a title, 100 CU a month. The owner runs Colab sessions.
- Skill hygiene: `SKILL.md` under 260 lines; skill folder and `.agents` mirror identical in the same commit; no title or language literal in `eav/` code (the title-literals guard); tests for every new behaviour; `references/lessons.md` and `decisions.jsonl` are the memory.
- Every autonomous decision is logged (`scripts/decide.py`, kind `pick`, new) with evidence paths, reviewer ids and the policy version, and is reversible by one line from the owner.
- Reviewers are read-only sub-agents (briefs in `references/briefs/`), blind to machine scores, to each other and to candidate order.

## Approaches considered

| | What | Trade-off |
|---|---|---|
| A. Pick judge | `eav choose`: machine evidence plus blind multi-reviewer critique, decision rule, autonomous pick when strong | The core time saver; needs calibration; risk of self-grading |
| B. Learning loop | `eav retro` and `eav evolve`: outcomes feed lessons and bounded policy changes; bounded rebuild loop | Gives the "evolve" the owner wants; useless without A's picks to learn from |
| C. Script today's comparison only | Print what root did by hand | Saves little owner time |

**Chosen (owner, 6 Dec 2026): A, then B.** Phase A is built, calibrated and used on the six open clip shots and the gap stills first; Phase B starts after A's backtest is reported.

## Phase A: `eav choose`

**Command:** `python3 -m eav.cli choose --root R (--job JOB | --film N | --shot SCENE/N) [--apply] [--revert KEY]` (module `eav/choose.py`, policy in `references/choose-policy.json`, reviewer brief in `references/briefs/choose.md`).

**Candidate sets.** Stills: the `<key>--cN` candidates of an imported stills job. Clip shots: the takes of a shot, each a `continue_from` chain whose last item names the take (`film.pick_wan_clips`); a take is judged as a whole chain, including the join between segments.

**Stage 1, machine evidence (no judgement).** For each candidate collect what the pipeline already measured: still gate (`.gate.json`), motion gate (`.motion.json`: stutter, near-duplicate runs, diff spikes), `facegate`, `identitygate` (against the bible anchor and the scene's other picks), lint advice. A candidate with a certain-fail is **ineligible**. If none is eligible the result is `no_pick: redo` with the redo recipe from `lessons.md`, and nothing is recorded.

**Stage 2, strict critique (judged).** At least two independent, read-only reviewers (different model families where available) each receive the shuffled, relabelled candidates, the shot's intent (shot plan, the narration text of the shot, the bible entries, neighbouring picked shots) and the rubric. They score each candidate on a 0 to 4 scale per dimension and must cite evidence (what, where in the frame or at what time) for every score under 3:

1. composition and visual hierarchy (design critique: focal point, balance, readability at film size);
2. anatomy: eyes, hands, limbs, no duplicated or melting objects (the "minute anomaly" list in `SKILL.md`);
3. period and world accuracy (the title's lexicon and bible; no modern objects, glows, text);
4. identity, age and costume continuity against the anchor and neighbouring shots;
5. motion naturalness for clips (glide, no stutter or freeze, the join between segments);
6. story fit (does the picture carry what the narration says at that moment).

A second pass is brainstorming-style: each reviewer lists, for the runner-up, what would have to be true for it to win, and one reviewer is asked to argue for the runner-up (devil's advocate).

**Decision rule (`choose-policy.json`, version-stamped).** A pick is recorded autonomously only when all hold: the winner is eligible; its lowest dimension is at least 2; its weighted score leads the runner-up by at least the margin; at least two reviewers independently name the same winner; every cited defect has evidence. Otherwise the result is `needs_owner` with the comparison sheet (`choose/<job or film>/sheet-*.png`) and a one-line reason. Thresholds start conservative.

**Applying.** `--apply` writes the pick through the existing commands: stills via `pick --choices` (needs-review candidates via `--override KEY=reason`, never `--override-fail`), clips into `clip-picks.json`. The pick file and decision row carry `decided_by: root-autonomous`, the policy version, the report path and the reviewers. `--revert KEY` restores the previous state and logs an `outcome` row.

**Output.** `choose/<...>/report.json` (every score, evidence, rule outcome), comparison sheets, and a one-line owner summary per decision.

## Phase B: learning loop

**`eav retro --root R --film N`.** For each autonomous pick, gather what happened afterwards: later gate, qc and `film-score` findings that name its shot, critique findings, re-renders, and every owner overrule. Append prediction versus outcome rows to `learning/ledger.jsonl` (append-only). Measure, per dimension, whether a low score predicted a later defect.

**Learning.** A pattern seen twice or more becomes a `lessons.md` line (or a `shotlint` advice code if a program can measure it, with a test). The policy may change only inside fixed bounds (margin, per-dimension weights, minimum dimension) and only when a **backtest** on all recorded owner picks does not get worse; each change is a `decide.py --kind tooling` row and a new policy version. An owner overrule counts as strong evidence and can lower the judge's confidence, never raise it above the bounds.

**`eav evolve --root R --film N` (bounded loop).** Build (within the 25% reserve and the caps), `critique`, `choose`, `retro`, rebuild the failing parts. It stops on exactly one named reason, the existing critique stops plus two: `met` (all critique expectations pass, no blocker, film score at or above its target), `round_limit` (default 3), `no_progress` (two rounds with no gain), `over_reserve_or_cap`, `needs_owner` (including any Colab job, which is prepared and handed over because the owner runs Colab) and `needs_root`. "Self-satisfied" means `met`, a measured state, and it never approves the film.

**vidIQ.** Read-only vidIQ research (outliers, keyword research, title and thumbnail winners, similar thumbnails) feeds the packaging options only. It cannot rate which take of a shot looks better, and this session has no content-gap-analysis tool. vidIQ generation tools that spend credits are out of scope.

## Measured success criteria

1. Backtest first: run the judge blind on every shot or still the owner already picked and report the agreement rate and the cases of disagreement. Report whatever it is; nothing is claimed beforehand.
2. Zero autonomous picks of a certain-fail candidate, tested.
3. Every autonomous pick has a log row, a report, and a working `--revert`.
4. After one real film the retro reports rework rate and overrule rate; Phase B tuning is accepted only if the backtest does not worsen.
5. All tests for the new modules pass, plus `test_skill_files`, the title-literals guard and the mirror test; `SKILL.md` under 260 lines.

## Risks

- **Self-grading drift:** blind, shuffled, multi-reviewer scoring; backtest against the owner's real picks; bounded policy changes; overrule weighs heavily.
- **Reviewer cost and time:** sub-agent reads are the cost; no provider spend. Each `choose` run is capped (candidates per call, reviewers per call) and logged.
- **Over-trust in "met":** it stays a proposal for the owner's watch.
- **Owner taste not captured:** the owner's overrules are the signal; a spot-audit sample (one in N autonomous picks sent to the owner as a one-line glance) is an open decision.

## First real use

The six open clip shots (f01s005/11, f01s004/11, f01s001/12, f01s002/9, f01s006/5, f01s008/7) and the gap stills (f01s017-5, f01s017-8) are the first run, after the backtest.

## Calls made by the author after the builder check (6 Dec 2026; the owner may correct any)

1. **Who runs the reviewers: a file handshake, no provider call.** `eav choose` itself calls no model and spends nothing, like `critique --judge`. Phase 1 writes `request.json`, the relabelled sheets and the rubric; root's read-only sub-agents write `choose-review-NN-<reviewer>.json`; `choose --apply` reads them, applies the decision rule and records the pick. Blindness is enforced by the request: candidates are relabelled and shuffled, and no machine score appears in it. Only Claude sub-agents exist in this environment, so "different model families" is not achievable now; independence comes from different model tiers, distinct reviewer roles (including a devil's advocate for the runner-up) and the backtest. This is weaker than true independence and the reports say so.
2. **Clip motion is judged from frames plus numbers.** Reviewers see per-segment frame strips (about 12 frames) and extra strips around each join, plus the first and last frames; the motion dimension combines those with the `.motion.json` figures, and the report labels it partly machine. The "lowest dimension at least 2" rule applies to the judged dimensions only; motion is held by the motion gate.
3. **Certain fail and needs review for clips (my mapping).** Motion gate `pass: false` is a certain fail (ineligible); `needs_review: true` is review. `facegate` and `identitygate` follow their own sheets: red is a certain fail, amber is review. Only the owner may override a certain fail; root may resolve a review note with cited evidence. A new clip-pick path writes `clip-picks.json` and applies the same rule.
4. **`--revert` and overrule detection.** Revert restores the previous pick file or `clip-picks.json` entry, logs an `outcome` row and marks the shot stale so the next assembly re-renders only that shot (the shot cache already works this way); it touches no ledger, spend or Modal record. An owner overrule is any later pick or clip-pick change that differs from a `decided_by: root-autonomous` row. Older pick files carry no author, so they are treated as "owner or unknown".
5. **`eav evolve` is a thin, resumable driver.** It calls `orchestrate` and `critique-loop` and reports the stop; its state lives in files, so it survives the owner's Colab runs. Progress is measured by open blocker and major finding counts, with the film score as the tie-break; the score target is the existing film-score gate of 80.
6. **Build is conditional on approval.** The `autonomy.md` row (with the owner's words) and the `SKILL.md` pointer are changed only after the owner approves this design. `SKILL.md` is at 259 of 260 lines, so all command documentation goes into `references/` with a one-line pointer.
7. **Defaults until answered:** `packaging-pick` is recommendation only; vidIQ is not called.

## Left to the builder

Module layout inside `eav/`, the exact JSON schemas of `report.json` and `learning/ledger.jsonl`, the rubric weights' starting values (from the backtest), reviewer brief wording, test fixtures and the sheet layout.

## Decisions taken as defaults (author's calls, owner may change)

1. `packaging-pick` (title and thumbnail): recommendation only; recording stays with the owner. `review`, `episodes --approve`, `make-quote` and `make-confirm` stay with the owner.
2. Spot audit: one in four autonomous picks of the first film is sent to the owner as a one-line glance; the rate is reviewed after that film's retro (it drops to none if the overrule rate is low).
3. vidIQ: not called until the owner allows it; when allowed, read-only research only, logged.
4. Go/no-go for autonomous `--apply`: stills only after the backtest on picks made from three or more candidates agrees with the owner's picks at 70 percent or better (otherwise the judge writes recommendations only and says so); clips have no historical truth, so the first film's clip picks are autonomous under the decision rule with the spot audit above. The backtest uses only picks from jobs with three or more candidates per key, because most owner picks were one or two candidates or root's adopted recommendations.
