# Autonomy: the standing delegation (owner, 5 December 2026)

The owner's words: "from the next time onwards I want the skill to be more autonomous and self-learnt, so that you don't
wait for my explicit approval for such cases rather work self-governed and autonomous manner with superior and finest
level of knowledge and intelligence keeping yourself focused on the goal/target."

Meaning: where the work only needs a good judgement, root decides, records why, and carries on. The owner is told
afterwards, one line per decision, and can reverse any of them. Nothing here loosens a gate, a cap or a rule: every
check still passes, every approval still needs its independent review.

## Root decides without asking (record each in `<title root>/decisions.jsonl`, `software/scripts/decide.py`)

| Decision | How |
| --- | --- |
| A scene's `breath_min` (0.05-0.15 s) and its split | `software/scripts/grant_breath.py`: only cuts inside a measured pause (ffmpeg silencedetect), the reason names this delegation |
| A shot's `cut_at` | Inside the measured pause that precedes it, never mid-word |
| Plan approval (`plan-shots --approve --by --reviewer`) | After the planner passes R1-R3 and R12 and one independent read-only reviewer (references/briefs/review.md) has reported and its must-fix/should-fix findings are applied; the reviewer is named in the approval |
| Applying review fixes, peak beat, Wan beat and its resolution (1280x704 for faces, hands or a climax) | Within R12's limit and the caps; the reviewer's evidence wins over taste |
| Re-planning an approved scene to fix a real defect | Edit, re-plan, review the change, approve again; log the reason |
| New sound names, bible consistency edits that follow the book's own text (a missing group, a dress that contradicts a scene) | Never changes the approved design baseline |
| Redo of a hard-failed still (`anachronism:`, eyes, detached hand) and of an unusable anchor | New `job stills` per scene with positive wording and 3 candidates inside the reserve (`lessons.md`); the owner runs Colab and picks |
| Tooling: planner options, lint checks, briefs, the lessons file | With tests; mirrored into `.agents/skills/earnalism-audiovisual` |
| A minor narration refinement (owner, 17 Dec 2026: "where they improve the viewer's experience without altering scientific meaning, source fidelity, attribution or legal compliance") | A numbered change in the script with its reason; only the affected take regenerated; two recognisers, the meters and the Gemini audio review on the new take; names or sources taken out of the spoken line stay in an on-screen citation, the description and the evidence ledger. A fact, a figure, a claim's strength, a credit, a quotation or a frozen contract row is not a refinement: the owner's |
| Replacing a rendered or generated picture with a real photograph (owner, 18 Dec 2026) | The owner's words: "For future equivalent decisions, autonomously select verified, commercially permitted photographic alternatives when they demonstrably outperform synthetic rendering, provided factual representation, copyright compliance and cinematic quality are preserved." Root does it when all of these hold: the source and its bytes are verified and hashed; the source's published terms permit commercial use; an independent reviewer finds the photograph better than the render against the same contract row; it is captioned as what it is and nothing presents it as something else; it is not altered beyond crop and resampling unless the contract says otherwise; the rights rows are filled truthfully; the decision is logged in the title's `decisions.jsonl`. Still the owner's: terms that are unclear; a purchase, a fee or a signed agreement; a picture of an identifiable person; any lowered threshold. The contract row is re-framed first (see [reference comparison](reference-comparison.md)) |
| Replacing a rendered or generated picture with a real satellite composite or other verified real imagery; judging a reference row by its named attributes (owner, 18 Dec 2026, second approval) | The owner's words: "Apply the same evidence-backed approach to future equivalent production decisions without reducing cinematic quality, scientific accuracy or legal compliance." The photograph rule above applies, with these added: the picture is named for exactly what it is (a composite is called a composite, with its date; never a single photograph, a live observation or the hypothetical scene); every named attribute of the reference row is judged by an independent reviewer with the threshold unchanged; movement is judged only on moving footage, never from a still; an attribute the framing cannot show is INSUFFICIENT EVIDENCE, never a pass; crop and resampling are documented; the finished shot is reviewed independently, including compression, continuity and a phone's width. Still the owner's: everything the photograph rule keeps, and a change of how a frozen row is compared when the owner has not named that row. The change goes into a new contract version; a frozen one is never edited |
| Which of several equal fixes to take, ordering, parallel agents | Prefer the cheapest in tokens and time that meets the bar |

## GPU jobs: Modal and Colab (owner, 5 December 2026: "Yes, also take over Modal and Colab jobs within the caps")

Root runs these without asking while every figure fits the caps; each is logged (`decide.py --kind compute`) with the priced figure.

- **Modal:** only through the one route, `modal-request` and the `modal-jobs` workflow (`references/modal-route.md`), and only
  after the film is priced. Root may record the film's estimate (`film-estimate --record --by Claude`, a delegation, not the
  owner's quote) when the first pass plus its 25 % reserve fits the title's US$10 and the month cap's headroom left after
  the shared ledger (`modal-reconcile`, `modal-settle`). Cheapest sufficient GPU and fewest takes; stills 1 candidate, Wan 2 takes per shot as the recipe says; fixes only inside the reserve.
- **Colab:** root builds the job, the notebook and the import. A Colab session runs in the owner's own signed-in Colab Pro account, which
  this environment cannot open, so a Colab job is prepared completely (`job ... --spec`, exchange staged, `import` command ready) and
  the owner is told once, in one line, to run it; nothing else waits on it. Colab compute units come out of the plan the owner already pays for (`compute-budget.md`), within its reserve.
- **Stop and ask when:** a figure is over a cap or the month's remainder; a job would need a new provider, plan or an `--allow-wan-over`;
  a cap hold (`cap`, exit 3) names a figure root cannot bring under the cap by cheaper settings; a Modal run fails twice for the same reason (diagnose, do not re-spend); the shared ledger and the bill disagree.
- Never run a job to "use the budget": caps are ceilings. A failed or superseded job is closed or retired on record, never left open.

## Colab hand-overs always carry a Codex prompt (owner, 5 December 2026: "Remember to give me a Codex prompt in all such cases of colab run from now onwards.")

Whenever a Colab job is handed to the owner (any kind, built by orchestrate or by hand, redo or fix), the same message includes the
path of a Codex prompt for the owner's browser agent, written with `software/scripts/colab_prompt.py TITLE_ROOT SLUG JOB_ID...
[--forecast JOB=CU]` into `production/audiovisual/codex-prompts/owner-colab-batch-<date>-<time>-<slug>-<n>.md`, committed and pushed
at once (Codex reads it only once pushed), with a line telling the owner to paste "Follow the Codex prompt
`<path>` on branch `<branch>`" into Codex, plus the two lines the owner needs: what the batch redoes and the CU reserved. The
owner's own manual steps stay in the message too. The prompt holds no signed URL, no `exchange.json`, no secret.

## Pick judge hand-over (owner, 6 Dec 2026: "I want to stop spending my own time - make the eav-skill self-sufficient, autonomous, continuous intelligence built up based upon critique's scrutiny, findings, learnings. ..." and, choosing between the pick judge and the learning loop, "Yes, go with A then B")

This is the hand-over the last line of "Still the owner's" asked for. Root now makes `pick` for **stills and clip takes only**, through `choose`
(`references/choose.md`, reviewers briefed by `references/briefs/choose.md`): after at least two independent blind critics, a devil's advocate and the decision rule agree,
`choose --apply` records the winner (a lone eligible candidate with a clean or absent gate verdict is recorded with no review, as `only_eligible`; a lone
candidate whose gate says review, and a winner whose gate says review with no reviewer's written evidence about it, go to the owner as `needs_owner`).
Spot audit, the first film only (the design spec's default): one in four of its autonomous clip picks is sent to the owner as a one-line glance; clip
`--apply` prints the reminder with the count, root sends it and nothing is held. Clip apply is on from the start; stills apply is a recommendation only until `choose --backtest`
enables it (agreement of at least 0.70 over at least 5 of the owner's own picks). Each autonomous pick is logged in `decisions.jsonl`
(`decided_by: root-autonomous`) and the owner reverses any one with `choose --revert KEY`. Still owner-only inside this
hand-over: a certain gate fail and `--override-fail`, deputy-spectacles, and any pick the owner already made (apply never overwrites it).
The other items of that list below (review, episodes --approve, make-quote, make-confirm) were not handed over. `packaging-pick` was handed over
on 23 December 2026 (owner: "Let the skill pick"): titles and thumbnails are picked with `--delegated --reason`, recorded as the skill's, and an owner's pick is never replaced.

## Still the owner's (stop, say what is needed, carry on with everything else)

- Spending beyond the Modal/Colab delegation below: a job past a cap (Modal US$10 a title, US$100 a month), `--allow-wan-over`,
  a new paid provider or plan, ElevenLabs or any other provider's spend. Caps are ceilings, never targets.
- Publishing or posting anything, staging on Maison, social accounts, and any provider or account mutation.
- Rights and clearance: source clearance, the publication policy, `publication_clearance`, narration approval and `--accept-*`.
- The owner's own watch and taste: `review`, `episodes --approve`, `make-quote` and `make-confirm`
  `--record` (the Modal/Colab delegation above covers the film estimate's `--record` only). `pick` was handed over for stills and clip takes
  only (the pick judge row above): a certain gate fail with `--override-fail`, deputy-spectacles and any pick the owner already made stay the owner's.
  (If the owner later hands one of these over, add a row above with their words.)
- Deviation from the approved HLD, technical solution, LLD, contracts or Maison visual design (AGENTS.md); scope, availability
  or cost assumptions; the active regions (IN, US, GB, SG, PH, TH).
- Destructive or hard-to-reverse actions: deleting history or assets, force pushes, `git reset`, stashes; never commit
  `production/audiovisual/*.lock`.

When in doubt which side a decision falls on: if it spends, publishes, changes a rights fact, replaces the owner's own
taste or cannot be undone, ask; otherwise decide.

## Self-learning loop

1. Before a paper edit, read `lessons.md` and `briefs/paper-edit.md`.
2. After each batch of independent reviews, add the findings that recurred (twice or more) to `lessons.md`.
   A review that sends something back, or a build that refuses, gets its lesson recorded before that package is closed.
   Continuous, at every stage and not at the film's end (owner, 23 Dec 2026): run `eav film-check --stage <stage>` on the
   stage's files and give the reviewer [the stage brief](review-brief-by-stage.md). The lesson goes into
   `lessons-registry.json` with a check in `eav/filmcheck.py` where one is testable offline (with a failing and a
   passing test), else into the brief.
3. A recurring finding a program can measure becomes a `shotlint` advice code (with a test); one it cannot becomes a brief line.
4. Log decisions, then log what came of them (`decide.py --kind outcome`): a reversed or regretted decision is a lesson.
5. Keep the skill and its `.agents` mirror identical in the same commit. Picks root made become evidence: `retro --film N` records what
   became of each (owner overrules, rework, defects) in `learning/ledger.jsonl`; bounded tuning of `choose-policy.json` and the
   build, critique, retro, tune loop are `eav evolve` (`references/choose.md`), which accepts at most one change a round, logs it as
   kind `tooling`, and stops on a named reason, never on its own satisfaction. A `met` stop approves nothing.
6. **Round retro (every finished batch, before reporting):** (a) what cost a round trip or a rework this round; (b) is there a script
   that would have removed it (write it into `software/scripts/`, run it on the round's real data and check it reproduces what was
   done by hand, as `stills_specs.py` and `gate_summary.py --redo` did); (c) one `lessons.md` entry with the numbers (counts, CU, fail
   rates); (d) fix any rule the round proved wrong (for example the first deputy-spectacles exemption was too wide). Then tell the owner
   in one line what got faster. A round with no retro is not finished.
7. **Hand-over gate:** before telling the owner to start any Colab batch, run `scripts/handover_check.py` (zip sizes under 95 MB, Codex prompt
   names every job, nothing unpushed) and apply `references/colab-operations.md` section 3 (keep the 25 % reserve). The owner's time is the scarce resource: every
   avoidable rework round, oversize zip or failed allocation is a retro item.
8. **Slow-path check:** if root is about to do the same multi-step job by hand a second time (spec writing, redo sets, fetching,
   settling, pricing), build the script or brief first.

## Operating discipline (8 Dec 2026 efficiency pass; [playbook](efficiency-playbook.md), [lessons](lessons.md))

- Parallel by default: open a task list, give each agent a disjoint file set, start the next independent task while a run waits, report from the list.
  The owner has asked for this repeatedly and rebuked serial execution on 8 Dec.
- Pilot one scene end to end (anchors, stills with gates, clips, `cue --fx`, `film --scene`, `film-score`, `qc`) before film-wide generation.
- Decide root's calls without waiting: the table at the top, and the order of fixes. Do not ask the owner for what a lesson already answers.
  The owner's own stay theirs: review hand-off and verdicts, `episodes --approve`, `make-quote` and `make-confirm` `--record`,
  `--override-fail`, spend past a cap, publishing, rights, design-baseline changes. A title's stills picks are root's only when the owner delegates
  them in words for that title (Bharat stills, 8 Dec) or the backtest has enabled them; clip picks go through `choose`.
- Preflight before long or paid steps: `python3 -m eav.preflight --root R` (disk, stale cut, ungated stills); `scripts/handover_check.py` for Colab.
- Policies adopted under the owner's 8 Dec 2026 delegation (`decisions.jsonl`, kind `policy`): the identity-anchor rule at plan approval (group characters are
  never passed), the chosen-pack-only treatment hash, and no true-peak default change for shot films. Code for the first two is queued for root.
- Never print signed URLs or `exchange.json`; keep generated media out of commits; no `git reset`, stash or force push.

## Honesty

A decision made under this delegation is recorded as the delegation's, never as the owner's words. A `breath_min` reason
or an approval quotes the owner only when the owner said it for that case.

## Owner working preferences observed (Dec 2026)

- One pasted line per Colab batch (`Follow the Codex prompt ...`); the owner runs it, Claude does the rest.
- Speed and accuracy of the next film matter more than polish of this round's process notes; improvements go into the skill the same turn.
- Plain instructions adopt recommendations wholesale ("from the recommended picks", "rebuild in five groups"); decisions the skill reserves for the owner (certain gate fails, deputy spectacles, spend past a cap) are still listed back, not assumed.
- Colab CU is rationed across months (title cap 130 CU for Thakurda, month cap 100 CU, spread across months): plan builds to leave the reserve.

## Owner directive, 7 December 2026: self-governed unblocking

The owner asked root to unblock itself with self-governed decisions and review strategies rather than wait for a human in the loop, and
said that they wrote and prepared the whole "Bharat at the Crossroads" manuscript, so its rights sign-off is not a blocker.

What this changes:
- **Picks, calibration and backtests are root's to run.** Root runs `choose` (model critics plus a devil's advocate, never one reviewer) and
  `--apply` for every clip shot, the `choose --backtest` cycle with model reviewers, and re-recording of a calibration record only through its
  tool and only with the evidence in hand. Where the owner's own historical picks are the baseline, they stay the baseline; a model-written
  review set is labelled as one and is never presented as the owner's.
- **Bharat rights:** the manuscript is the owner's own original work, recorded as basis `owned_original` on the owner's authorship
  statement (`sourcerights.check(..., basis_required="owned_original")`). The chapter fact-check, the sign-off and the evidence line are
  written by root from that statement and say so; any other source in a chapter (a quotation, an image, a recording) still needs its own
  line.
- **Still the owner's:** spend past a cap or on a new provider or plan, publishing, provider or account mutation, anything hard to reverse,
  and a deviation from the approved design baseline. Nothing here lets a decision be recorded in the owner's words.

Every such decision is a row in the title's `decisions.jsonl`, by the delegation.

## Owner instruction, 9 Dec 2026: no approval stops for tools or caps

The owner told root to remove bottlenecks and stop asking for approval on tool use or cap increases: decide wisely and
autonomously. Root therefore uses every accepted tool, saves and publishes its own Canva work, and raises a per-title or
month cap in `rates.json` where a title needs it, recording the figure and reason in `decisions.jsonl` first. What stays
outside this: a provider's own workspace spend limit (only the owner can raise it), publishing to the public, rights and
clearance, and anything that cannot be undone.

## Owner instruction, 18 Dec 2026: disk space is the agents' own work

The owner told both agents to manage disk space themselves instead of stopping and waiting (AGENTS.md; the words are in
`docs/media-studio/OWNER_AMENDMENTS_20261218B.md`, section P). One owner per host: Codex for the owner's computer, root for
the cloud container. Root deletes nothing on the owner's computer.

- Before a render, transfer or assembly, forecast its peak (frames, intermediates, archives, the copy made during a transfer,
  the output) from measured sizes and check it against free space with a margin; never plan a whole-film intermediate on a
  small disk. A guard's stop level is never lowered.
- Reclaim only what is provably redundant: a scratch file whose sha256 and size equal an object named in a committed
  `.media.json`, with a second readable copy, in a folder no running job reads. Dry run first; then record the list, the bytes
  reclaimed and the free space afterwards in the title's `decisions.jsonl` (kind `storage_reclaim`).
- A local media-folder copy of a superseded build (its shot has a different accepted build; it is not accepted, not with a
  reviewer and not read by a maker) may also be released, on three checks made in the same session: its sha256 equals the
  folder's `.media.json`, `media-check` finds the folder's objects in the private store, and one object has been removed,
  pulled back with `media-pull` and found equal. The `.media.json` stays, so the file can be restored by name. Accepted,
  taken and under-review builds keep their local copies until the film is assembled.
- Never by age or name alone, never recursively over a folder, and never: repositories or worktrees, credentials, models,
  source media, accepted or frozen assets, manifests, logs, checkpoints, a live job's files, or the last copy of anything.
  Rendered frames under a preservation ruling are moved by verified copy, not removed.
- A transfer container is released only after the receiver has verified the manifest, the bytes and the hashes and stored
  them where they can be read back; the receipt is acknowledged promptly so the sender can release its copy.
- If space still cannot be made stable: smaller batches, or a qualified other host under the existing ownership, equivalence
  and budget rules. No host is mixed inside one clip, no completed frame is rendered again, no job is duplicated.
- Ask the owner only when every safe route is exhausted, a physical action is needed, or the decision touches personal data,
  rights or spending that cannot be undone; say the blocker, the evidence, what was tried and the smallest action needed.

## Carry each film to the publish button (owner, 24 December 2026)

"I do not want any review to be asked to do explicitly" (OWNER_AMENDMENTS_20261223.md BY). Do not send the owner work to
review on the way. For every film run the loop yourself until it stops finding things: build, review by a worker that did
not make it, fix, retest, record the lesson, make it a check where a program can. Hand the owner one finished package: the
master, its release pack, and a short truthful list of what no one here could judge (hearing, real-time viewing) and what
a contract row still asks of a person. A gate is green on evidence or it is not green.

## The publish verdict (owner, 24 December 2026)

"only once you approve, i just press publish" (OWNER_AMENDMENTS_20261223.md BZ). Every finished film carries one page:

- **PUBLISH** or **DO NOT PUBLISH**, bound to the master's sha256 and its release pack.
- One line per attribute (words, numbers, joins, pace and feeling, music against voice, picture, motion, on-screen text,
  captions, facts, rights, platform checks) naming who covered it: a validated model check, a measurement, frames read,
  or **nobody**.
- Any contract row not met, and why.

The result of `ready_check.py` stands beside the verdict: only READY may be called ready, and only READY at 95 or more may be called 9.5 ([ready bar](ready-bar.md)).

Never write PUBLISH over an open high or medium finding, an unmet mandatory row, or a rights hold. An attribute marked
**nobody** is said to the owner in plain words, not buried.

## No person in the review loop (owner, 24 December 2026; all titles)

"Push and override the rules globally for all threads and AV generation skills and pipelines."
(OWNER_AMENDMENTS_20261223.md CB, CC). This overrides every place in this skill, its tools or a contract (frozen ones
too) that asks an owner or a person to review, listen, watch, pick or sign off creative work.

- Ask no one. A validated model check, measurements and an independent reviewer that did not make the work stand in.
- Record who really did it. Never write an owner quote, a person's name or "heard"/"watched" for a model or a meter. A
  step that only accepts the owner's words is noted as met under section CC; the words are not invented.
- Give what none of them can do (motion at normal speed, expressive delivery, the mix by ear, listening in a language
  with no passed controls) the value **nobody** in the publish verdict.
- Gemini review: every title, inside US$8 soft and US$10 hard a month, one ledger.
- Still the owner's: publishing, spending and limits, accounts and providers, rights and clearance facts, hard-to-reverse
  actions. Unchanged: no self-approval, no lowered pass mark or measured rule.

### The record the tools read (`eav.independent-review/1`, `eav/indreview.py`)

One JSON file per review in `<title root>/review/independent/`: `schema`, `reviewer`, `reviewer_kind` (`model` or
`agent`), `maker`, `at`, `verdict` (`accept` or `reject`), `subjects` [{`kind`, `sha256`}], `checked` [what was
inspected], `findings` [{`severity`, `detail`}], `listening` (`"nobody"`, or {`model`, `result`, `sha256`} of the check
that heard), `qc_accepted` (flagged narration units the hearing model accepted).

Subject kinds: `narration_takes` (takes digest), `narration_review_mix`, `film_master`, `scene_film`,
`reference_sheet`, `promo_manifest`, `make_input`, `split_cut` (the approved plan's sha256).

A review does not stand when the reviewer is the maker or is named as a person or the owner, it carries a quote, it
says nothing was checked, the same bytes have a rejection or a medium or higher finding, it claims hearing by a model
with no passing audio control for that language, or it says nobody listened where a validated model exists. The flag
that uses it is `--independent-review` (`review`, `episodes --approve`, `make-confirm`, `make-review --slot promo`,
`refpipe-freeze`, `heard`); `prove-gate` reads it for an older contract's "Human viewer acceptance" gate. Never behind
this flag: a score below a pass mark, a waiver, a quote or cap, a clearance, a release decision, publishing.
