# After-deploy run

Spec §10. Root's release procedure (`docs/RELEASE_CHECKLIST.md`, Task F1) fires the monitor's scheduled task within **15 minutes** of a deploy going live, passing `after_deploy <deploy id> <commit>` as the extra message.

## Steps

1. Confirm the deploy id and commit from the message; do not look them up by guessing. The commit must be a full 40-character SHA on `origin/main`.
2. Run:

   ```bash
   python3 skills/earnalism-security-monitor/scripts/monitor.py --trigger after_deploy \
     --deploy-id <deploy id> --commit <sha> --out docs/evidence/
   ```

   The report is `docs/evidence/security-monitor-<YYYY-MM-DD>-after-deploy-<deploy id>.json`.
3. `render.deploy` passes only when the live deploy is the stated one and its commit equals the stated SHA; `summary.flags` compares the summary's `commit` with it (`live_commit` in the report).
4. Follow `autofix.md` exactly as for a daily run (branch `security-monitor/<UTC date>`, draft PR, never merge, never deploy).
5. Give Root the score and report path for the release record (`docs/evidence/release-*.md`): `Security monitor after deploy <id>: score <n> (was <m>), report <path>`.

## Critical after a deploy

A critical finding after a deploy is the stop condition "critical finding": stop autofix and put it first under "Needs you" with the rollback option, the previous image and static release named from the previous release record. The monitor **does not roll back** and does not change any provider setting; the owner decides and Root acts.

## Not checked after a deploy

If live checks are `not_run` (probe region unavailable, credential missing), the alert says so and the release record notes that the deploy has not been certified by the monitor. Local test success never certifies R2, Cloudflare, Stream, Neon roles or live headers.
