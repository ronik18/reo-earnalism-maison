# Execution contract (read this first, then stop reading until a task needs more)

@AGENTS.md

1. Standing owner rules are in `AGENTS.md` (imported above so they always load). They are
   binding and win over everything here.
2. The Earnalism Autonomous Media Studio programme keeps its state in `docs/media-studio/`.
   Start every session at `docs/media-studio/RESUME.md`, then `CHECKPOINT.json`, then take the
   next eligible package from `TASK_LEDGER.json`. Do not restart finished work.
3. Do not load `MASTER_REQUIREMENTS.md` whole for a narrow task. Find the requirement id in
   `REQUIREMENTS_TRACEABILITY.csv` and read only that section.
4. Model routing is in `MODEL_ALLOCATION.yaml`. The principal model plans, decides and accepts;
   routine work goes to the cheaper model named there, or to a script.
5. At every package transition update `TASK_LEDGER.json`, `CHECKPOINT.json`, `LIVE_STATUS.md`
   and append one line to `EXECUTION_EVENTS.jsonl`. A package is done only when its acceptance
   test has evidence in `VALIDATION_EVIDENCE.md`.
6. Prerequisites and owner actions are in `PREREQUISITES.md`. Never ask for a key in chat and
   never print one.
7. Audiovisual work follows `skills/earnalism-audiovisual/SKILL.md`; each title logs its
   decisions in its own `decisions.jsonl`.
8. Work branch: `claude/wonderful-bardeen-s9k90x`. No merge, publish, upload, deploy, purchase
   or lowered threshold without the owner's own words.

Owner answer, 23 December 2026 (RunPod budget): saved word for word in `docs/media-studio/OWNER_AMENDMENTS_20261223.md` (section BP). Told that Colab had no 80 GB card for the Kabuliwala masked-fix pilot and that its RunPod reservation did not fit the US$15 RunPod limit, the owner answered "Raise RunPod budget to US$17.10 and run it." The RunPod hard limit is US$17.10 (total) and the pilot envelope US$77.10; it covers that one job, run once on RunPod after Colab's attempt was stopped, and lifts section AY's zero-spend rule for that job only. Balance read first and never written, worst case reserved in the one ledger, no purchase or recharge.
