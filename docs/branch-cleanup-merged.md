# Branches fully merged into main (checked 12 Dec 2026)

57 branches have no commit that main lacks (GitHub compare main...branch: ahead_by 0) and no open pull request. Deleting them loses nothing: every tip commit below is in main, so any branch can be recreated with `git push origin <sha>:refs/heads/<branch>`.

This session's GitHub proxy refuses branch deletion (HTTP 403), so the owner deletes them. From a local clone:

```bash
git push origin --delete \
  claude/adults-only-six-regions \
  claude/beautiful-brown-f1d8lp-clean \
  claude/security-analysis-20261128 \
  codex/earnalism-asr-budget-lesson-20261121 \
  codex/earnalism-av-skills-20261121 \
  codex/earnalism-final-p0-gaps-20261121 \
  codex/earnalism-grievance-publication-20261121 \
  codex/earnalism-health-log-volume-20261120 \
  codex/earnalism-india-operating-20261120 \
  codex/earnalism-log-bootstrap-recovery-20261120 \
  codex/earnalism-operating-deploy-receipt-20261121 \
  codex/earnalism-p0-qualified-receipt-20261121 \
  codex/earnalism-private-production-bridges-20261121 \
  codex/earnalism-public-legal-qualification-20261121 \
  codex/earnalism-security-final-receipt-20261120 \
  codex/earnalism-security-retention-20261120 \
  codex/earnalism-series-empty-copy-20261120 \
  codex/general-title-private-acceptance-20261121 \
  codex/guardian-rollout-receipt-20261121 \
  codex/india-final-audit-20261122 \
  codex/india-first-followup-receipt-20261121 \
  codex/india-first-free-launch-20261121 \
  codex/india-first-recovery-followup-20261121 \
  codex/india-first-release-receipt-20261121 \
  codex/india-public-launch-journey-20261122 \
  codex/legal-cost-package-20261121 \
  codex/legal-title-zero-20261122 \
  codex/maison-backend-p0-20261118 \
  codex/maison-cdn-qualification-handoff-20261118 \
  codex/maison-crossbrowser-controls-20261118 \
  codex/maison-empty-catalog-cache-20261118 \
  codex/maison-free-finance-20261119 \
  codex/maison-free-p0-followup-20261119 \
  codex/maison-free-rollout-receipt-20261119 \
  codex/maison-neon-validation-20261118 \
  codex/maison-operating-qualification-20261120 \
  codex/maison-operating-release-20261120 \
  codex/maison-unified-library-20261120 \
  codex/neon-cap-followup-20261121 \
  codex/pr31-deployment-receipt-20261121 \
  codex/protected-readback-20261121 \
  codex/provider-replies-and-child-qualification-20261121 \
  codex/qualification-next-20261121 \
  codex/remaining-validation-20261121 \
  codex/stream-qualified-handoff-20261119 \
  codex/yandex-followup-sent-20261121 \
  codex/yandex-reply-review-20261121 \
  codex/zero-cost-resilience-20261121 \
  codex/zero-followup-20261121 \
  fix/home-welcome-band \
  fix/play-credit-outside-island \
  hotfix/dark-theme-home \
  hotfix/explore-card-links \
  hotfix/google-link-on-sign-in \
  hotfix/pass-offers-command \
  release/thakurda-audio \
  release/thakurda-browser-report
```

| Branch | Tip commit (in main) |
|---|---|
| claude/adults-only-six-regions | e0cd85cfffa3376e5ff8e49e668b98a4de379f00 |
| claude/beautiful-brown-f1d8lp-clean | 5be21fc675553e518ac5ad5be7a12cb446034ce8 |
| claude/security-analysis-20261128 | 1a4c61b55232f307e6517cba4c53dd5f6eeb5ded |
| codex/earnalism-asr-budget-lesson-20261121 | d8e456d8fe5ed04454e4670204421c711aad3b5c |
| codex/earnalism-av-skills-20261121 | 0ab9f6d77dbaf2a523930c0dadf1c85617442742 |
| codex/earnalism-final-p0-gaps-20261121 | c8292ae630a6b632ac087b5fbe0f89873505c5be |
| codex/earnalism-grievance-publication-20261121 | d62c7c3e5ab8e49dca580a6eec8d218b92cd23db |
| codex/earnalism-health-log-volume-20261120 | f4a13c07547c93bb45c61893275c736b22119ecb |
| codex/earnalism-india-operating-20261120 | e9808e5aed12aba884814b886bcbe2b5da27a042 |
| codex/earnalism-log-bootstrap-recovery-20261120 | 92fcee5363830721bf300fa745d39f4c384b6a0a |
| codex/earnalism-operating-deploy-receipt-20261121 | 69c58d9d0bad5a3239dfe573a9ab1222266164f2 |
| codex/earnalism-p0-qualified-receipt-20261121 | b90439ee907745b3d41f7be02f4d94356642f421 |
| codex/earnalism-private-production-bridges-20261121 | b34f4081adee5fa3dbf042b4bb25e34bd37bebca |
| codex/earnalism-public-legal-qualification-20261121 | 137619b284f1f290d1951be131f045704371aa0f |
| codex/earnalism-security-final-receipt-20261120 | 9152ce676ea9623aac523666ee38f81a89129e53 |
| codex/earnalism-security-retention-20261120 | cd3bc1a830426d5ad34117e7997bacaf75e46977 |
| codex/earnalism-series-empty-copy-20261120 | 6a2be574957603056666b898638bb5335c9b33ab |
| codex/general-title-private-acceptance-20261121 | 48b6c2db2ece11ea69ec6226e4d8ad8b5e083181 |
| codex/guardian-rollout-receipt-20261121 | d3a784e512fb6b0e9d3b43e8b6f8cc7537c79d9a |
| codex/india-final-audit-20261122 | 2d98482e08bdf6c579f0a5a0d8cd107c2bfe1f45 |
| codex/india-first-followup-receipt-20261121 | 278e6977c7fe1c65dbff63e2d4679abafb811ec0 |
| codex/india-first-free-launch-20261121 | 7a89b236117440a3c33afdec1e59c39d6cd54e08 |
| codex/india-first-recovery-followup-20261121 | ed30f46f1248e7d356c5c7db7440e96098683f66 |
| codex/india-first-release-receipt-20261121 | e8d9d9b9001fd3e5d9bdc38144f6ebc866472c0b |
| codex/india-public-launch-journey-20261122 | 606988326f4f82f1a239b8c50eef6a975535d54c |
| codex/legal-cost-package-20261121 | 740696909db3945525cee374070f8abc43530fb8 |
| codex/legal-title-zero-20261122 | e9e072873aa4d5f9d8def7e2bab8f485d0c4d5d6 |
| codex/maison-backend-p0-20261118 | f14736f0e602b111b60d728f939478453f87c6fd |
| codex/maison-cdn-qualification-handoff-20261118 | 44322cc2325316f89f4287056ab8b1b5f2cca0ca |
| codex/maison-crossbrowser-controls-20261118 | 36b771ddede39bb20f68412141cc98e6d81c91e1 |
| codex/maison-empty-catalog-cache-20261118 | b588d4c6176acd9e74477cae9ed2ba5928060e12 |
| codex/maison-free-finance-20261119 | 8c8f144f3970158d89d2bdeaf57f996bfca69d50 |
| codex/maison-free-p0-followup-20261119 | a1d3f16b1abb7ca2bb6c9d0ff66805df77d0f553 |
| codex/maison-free-rollout-receipt-20261119 | 9e7d73b95e65044a32d0e5a274fa557d82a55a71 |
| codex/maison-neon-validation-20261118 | 5ecc5ca94a0f1d6691c1c296c29a4a2a76babf54 |
| codex/maison-operating-qualification-20261120 | 2506ccf873462da87fef2c25a596379114e13ba4 |
| codex/maison-operating-release-20261120 | c2fb9c3e17669a30b1269accfe6e3718f9920fc7 |
| codex/maison-unified-library-20261120 | 57e64028d8fe65ab51b6fd3445a9d17b6b06e958 |
| codex/neon-cap-followup-20261121 | c52649dda76248215fc41d11f3ee06ee87b3f666 |
| codex/pr31-deployment-receipt-20261121 | 2976dd6f1d8e4aeff8d09b67feb1671f0b0f9af2 |
| codex/protected-readback-20261121 | bea0f102e451800420eb729957dde4a4ff23a0d0 |
| codex/provider-replies-and-child-qualification-20261121 | 5186f55c4e95f389d2a46c6525d2f6e673e63b9d |
| codex/qualification-next-20261121 | cca55cf94d12bfad88267c2b4144ef0453206865 |
| codex/remaining-validation-20261121 | 56360d319dc49594f626e77b181d6496d7f7c98b |
| codex/stream-qualified-handoff-20261119 | cdeee077e8a40ff9660d757060e540a8300590e1 |
| codex/yandex-followup-sent-20261121 | 19183f017888cda81ffdfafee27badafbdf9d178 |
| codex/yandex-reply-review-20261121 | a683e8f96c9fa06938d45e50164f421930f39669 |
| codex/zero-cost-resilience-20261121 | 33a4f2629cf36a7bd7a88d45f4a8e2fd2d298b84 |
| codex/zero-followup-20261121 | 18a4cce34f1dd377cd01893498628d7f4ff625d1 |
| fix/home-welcome-band | fdbaff46d878f2b8fc47fd7683aea88fdc3a226b |
| fix/play-credit-outside-island | 5f20e48999e0386029b69085a2a394ceadd816fb |
| hotfix/dark-theme-home | e5b0b8366d095b638657fde27b5ba597afb27e70 |
| hotfix/explore-card-links | e9946df96d5c9a287b907a833f9479411518be2a |
| hotfix/google-link-on-sign-in | 3f1a263a146f3825e9ffe5607adcf8765c1a466c |
| hotfix/pass-offers-command | 7a479aa842a67957b20eb4247e0aec35f13fff46 |
| release/thakurda-audio | 9b798c02c2a4cb912a2ca37dfb8c09b416ccc91f |
| release/thakurda-browser-report | 182a9f7013730059c24d1cd099a7bac2dfdb09ac |

Kept: main; claude/wonderful-bardeen-s9k90x (active); open pull requests #43, #60, #124, #132, #133; modal-results/narration-7e6b3c2c-c1of2 (1 unmerged commit); and 23 branches whose pull requests merged but which still hold commits main lacks (likely squash merges or later commits), pending a per-branch check.

## Squash-merged branches (checked 12 Dec 2026)

These show commits main lacks only because their pull requests were squash-merged. For each, the branch tip equals the head of its last merged pull request (GitHub compare <PR head>...<tip>: ahead_by 0), so nothing was added after the merge.
claude/great-gates-tpoz8n is the exception in form, not in substance: it has 376 commits after its last merged pull request (#94), but every one of them is in claude/wonderful-bardeen-s9k90x (compare: ahead_by 0), which carries that work forward.

```bash
git push origin --delete \
  claude/awesome-darwin-jd49b8 \
  claude/beautiful-brown-f1d8lp \
  claude/ci-timeout \
  claude/coop-allow-popups \
  claude/film-no-native-controls \
  claude/home-learn-shelf \
  claude/latency-optimizations \
  claude/payments-owner-checklist \
  claude/payments-paddle \
  claude/payments-razorpay \
  claude/payments-worksheets \
  claude/payments-xendit \
  claude/razorpay-browser-worksheet \
  claude/razorpay-error-detail \
  claude/refund-await-balance \
  claude/watch-layout-fixes \
  claude/watch-select-colour \
  claude/xendit-qualify \
  claude/great-gates-tpoz8n
```

| Branch | Tip commit | Last merged PR |
|---|---|---|
| claude/awesome-darwin-jd49b8 | 7da385176f3409ec34d23c5f2bd0ecc8be4ec495 | #126 (2026-12-08) |
| claude/beautiful-brown-f1d8lp | 712b418eb384b0f6b06afa239291625fed4a8e91 | #110 (2026-12-04) |
| claude/ci-timeout | cd54c8ce721adc3cf9848006ba1a78f5eeea6c94 | #119 (2026-12-04) |
| claude/coop-allow-popups | 4c589b8ea2559ed190ffb309eef7815acb086d0d | #127 (2026-12-09) |
| claude/film-no-native-controls | 5c5913d0d11443f51fe3e99310a2a1f74c3b6122 | #120 (2026-12-04) |
| claude/home-learn-shelf | ad0b6ea5de1d1516e47e060dbff3a2f07378eb1d | #131 (2026-12-10) |
| claude/latency-optimizations | 4d58a7549f18ff87fe9fef422fed82fd7cfe58ea | #128 (2026-12-09) |
| claude/payments-owner-checklist | 5244a57d216207f56972436a0136d32e0a7b3158 | #115 (2026-12-04) |
| claude/payments-paddle | 1cb7e74e924f4d786ce44d41da495001f4bd42b0 | #111 (2026-12-04) |
| claude/payments-razorpay | 722de63d77391416075ee78bbf1bd11e44b57e0b | #113 (2026-12-04) |
| claude/payments-worksheets | eba799a91013aedde32cd6316327adf81a3e03ff | #118 (2026-12-04) |
| claude/payments-xendit | 481ce19b55dc572d947d09833c6881244f1c031b | #112 (2026-12-04) |
| claude/razorpay-browser-worksheet | d6cfc4850a8c82d85d664aeedae9dfec0b762400 | #123 (2026-12-07) |
| claude/razorpay-error-detail | efde8c20f8711367aa8b673bed01b8665f3ca7ec | #129 (2026-12-09) |
| claude/refund-await-balance | 1619b47c7611f971ee770117430816106f195a90 | #130 (2026-12-10) |
| claude/watch-layout-fixes | d228c4f9313d4e388620874f9524e0375d73648e | #121 (2026-12-04) |
| claude/watch-select-colour | 0c90033c4bb475ab4a0df4a4d51c0ff354b0b0b9 | #122 (2026-12-05) |
| claude/xendit-qualify | cb71f5d02900626175ee257f092e0e5d163ab668 | #114 (2026-12-04) |
| claude/great-gates-tpoz8n | 886c936ec050cd387c12aaa71d41963ff0cf6f28 | #94 (2026-12-02) |

## Keep for now (each holds something not elsewhere)

- claude/static-release: no pull request; 1 commit not in main (10 not in claude/wonderful-bardeen-s9k90x); it adds docs/performance/API_PERFORMANCE_REPORT.md, which main does not have. Open a pull request or delete it by choice.
- codex/owner-payments-prep: pull request #116 was closed unmerged. Six of its seven files are identical in main; only docs/OWNER_TASKS.md differs (main's copy is likely the newer one). Safe to delete if main's OWNER_TASKS.md is the one you want.
- modal-results/narration-7e6b3c2c-c1of2: one workflow commit (request done + ledger). Its result was already merged into claude/wonderful-bardeen-s9k90x by hand (commit 06e4769), so it is safe to delete once that branch merges to main.

