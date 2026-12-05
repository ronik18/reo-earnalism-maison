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
| Tooling: planner options, lint checks, briefs, the lessons file | With tests; mirrored into `.agents/skills/earnalism-audiovisual` |
| Which of several equal fixes to take, ordering, parallel agents | Prefer the cheapest in tokens and time that meets the bar |

## Still the owner's (stop, say what is needed, carry on with everything else)

- Spending: any new spend, `film-estimate --record`, a job past a cap (Modal US$10 a title, US$42.50 a month), `--allow-wan-over`,
  a new paid provider or plan. Caps are ceilings, never targets.
- Publishing or posting anything, staging on Maison, social accounts, and any provider or account mutation.
- Rights and clearance: source clearance, the publication policy, `publication_clearance`, narration approval and `--accept-*`.
- The owner's own watch and taste: `pick`, `packaging-pick`, `review`, `episodes --approve`, `make-quote` and `make-confirm`
  `--record`. (If the owner later hands one of these over, add a row above with their words.)
- Deviation from the approved HLD, technical solution, LLD, contracts or Maison visual design (AGENTS.md); scope, availability
  or cost assumptions; the active regions (IN, US, GB, SG, PH, TH).
- Destructive or hard-to-reverse actions: deleting history or assets, force pushes, `git reset`, stashes; never commit
  `production/audiovisual/*.lock`.

When in doubt which side a decision falls on: if it spends, publishes, changes a rights fact, replaces the owner's own
taste or cannot be undone, ask; otherwise decide.

## Self-learning loop

1. Before a paper edit, read `lessons.md` and `briefs/paper-edit.md`.
2. After each batch of independent reviews, add the findings that recurred (twice or more) to `lessons.md`.
3. A recurring finding a program can measure becomes a `shotlint` advice code (with a test); one it cannot becomes a brief line.
4. Log decisions, then log what came of them (`decide.py --kind outcome`): a reversed or regretted decision is a lesson.
5. Keep the skill and its `.agents` mirror identical in the same commit.

## Honesty

A decision made under this delegation is recorded as the delegation's, never as the owner's words. A `breath_min` reason
or an approval quotes the owner only when the owner said it for that case.
