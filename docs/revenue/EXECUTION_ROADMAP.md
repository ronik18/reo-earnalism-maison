# EXECUTION_ROADMAP (2 Dec 2026): critical path from today

Who: Root (integration, release, provider changes, docs), the audiovisual lane (content engine), Frontend/Backend/Media lanes (product).
Gates marked OWNER need the owner's own action; nothing publishes, posts or charges without it.

| # | Task | Owner of work | Depends on | Acceptance | Cost |
|---|---|---|---|---|---|
| 1 | Free access off (done 2 Dec) and verified live; Pass page honest | Root | owner instruction | `/en/pass/` says reading stays free, Pass not on sale | 0 |
| 2 | Finish ঠাকুর্দ্দা Bengali narration: re-import, redo flagged takes, score at 80+, score bed, review mix | Root + lane | ElevenLabs tools | Narration score 80+, owner listens (OWNER) | within credits |
| 3 | Episodic film tooling Tasks 6, 8, 17 (lane in progress) | Lane | Tasks 1-5, 7 landed | Suite green, docs | 0 |
| 4 | Film stage for ঠাকুর্দ্দা: owner approves the film cost figure, runs Colab/Modal | Lane + owner | #2, #3 | Film scores pass; owner watches the package (OWNER) | about US$31.66 / 31.33 CU incl. reserve |
| 5 | Publish bn audio then film, 3 Shorts, quote cards; set UTM links | Root + owner | #4, clearance evidence | Live, UTM verified (OWNER publishes) | 0 |
| 6 | `eav make` P1 (skeleton, quote, dry-run harness) then P2, P3 | Lane | owner decisions (done) | Selfish Giant dry run in CI | 0 |
| 7 | Sandbox Razorpay and Paddle purchases; offers created but not on sale | Root | merchant test keys | Sandbox receipt, refund and cancel paths pass | 0 |
| 8 | Accountant: GST threshold, proprietorship tax, invoice format | Owner | none | Written answer filed in docs | fee (owner) |
| 9 | English film + second title through `eav make` | Lane + owner | #6 | As #4 | credits/CU within caps |
| 10 | 90-day gate: measure, decide live pricing, request live merchant approval | Root + owner | #5, #7 | Decision recorded in PROJECT_STATE (OWNER) | 0 |

Critical path: #2, #3 to #4 to #5 to #10 (data). #6 and #7, #8 run in parallel and do not delay it.
Resume instructions and current status live in `docs/PROJECT_STATE.md`.
