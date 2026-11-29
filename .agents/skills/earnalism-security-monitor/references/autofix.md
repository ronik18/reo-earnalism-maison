# Autofix policy

The monitor may fix a small, defined set of findings **on a branch only**. Everything else goes to the owner under "Needs you" (`alerts.md`). Spec §9.5.

## Where and how

- Branch `security-monitor/<UTC date YYYY-MM-DD>` from `origin/main`. One branch per run.
- Stage exact paths only (`git add <path> …`). No `git add .`/`-A`, no `git reset`, `git stash`, force push, history rewrite or file deletion outside the fix itself.
- Before pushing: the full PostgreSQL test suite passes (`MAISON_ENV=test MAISON_TEST_DB_NAME=maison_test_monitor_<date> … python manage.py test --noinput`), plus `npm run check` and `npm run build` when client files changed, plus this skill's tests.
- Push the branch and open a **draft** PR. The monitor never merges, never marks it ready, never deploys.
- The report JSON is committed on the same branch and records `autofix.branch`, `autofix.pr`, `autofix.changes` and `autofix.tests`.

## Allowed

1. **Dependency patch or minor bump** that closes a reported advisory: lock files only (`requirements.lock`, `package-lock.json`, and `requirements.in` only for the pinned version line). No major versions, no new packages.
2. **Restoring a robots, header or CSP value to the baseline** where an existing test in the repository defines the expected value. The fix makes the code match the baseline; it never changes the baseline or the test to match the code.
3. **Removing a newly committed secret from the working tree** (replace with an environment lookup or delete the line) **and** alerting the owner to rotate it now. History is never rewritten.

## Never

- Deploys, merges, rollbacks, or marking a PR ready.
- Any Render, Neon, Cloudflare, GitHub, Razorpay or Paddle setting change; any non-GET provider call.
- Creating, rotating, reading back or printing credentials.
- Editing `references/baseline.json` or any other file under `references/` (Root, reviewed PR only).
- Publication, content, entitlement or customer-data changes; data deletion; migrations.
- Widening the publication whitelist, feature flags or payment modes.
- Anything outside the files a listed fix needs. When in doubt, report instead of fixing.

If a fix's tests fail, abandon the fix (leave the branch unpushed or push it as a draft marked "tests failing") and report the finding under "Needs you".
