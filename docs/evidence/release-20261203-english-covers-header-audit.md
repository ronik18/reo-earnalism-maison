# Release record: December English packets, header icons and the B+F pixel audit (3 Dec 2026)

## #106: readiness fixes, AI-translation card notes, five December English packets (drafts)

- **Merge:** ronik18/reo-earnalism-maison#106, squash commit `d2665c78`, merged after CI passed.
- **Owner instructions:** "approve the covers.", "merge it when CI is green.", "deploy it to production." (3 Dec 2026). The five English covers (The Judge, Grandfather, Punishment, The Elder Sister, The Nuisance) are recorded as `OWNER_APPROVED_DESIGN` in each packet's `cover_provenance.json`. Nothing was uploaded to Cloudinary, and no clearance was approved.
- **Database restore point (before migrations):** Neon project `quiet-cloud-63128335`, branch `br-nameless-rain-aok6bsea`, `2026-12-03T18:50:05Z`, WAL LSN `0/9A1D898`, 98 applied migrations.
- **Migrations:** applied by a temporary Render pre-deploy command (`env MAISON_DATABASE_ROLE=direct python manage.py migrate --noinput`); 100 applied migrations afterwards. The command was cleared the same day through the service's top-level `preDeployCommand` field; clearing it under `envSpecificDetails` did not take effect.
- **Render deploys:** `dep-dc8s4sei0phs73c88l50` was cancelled at build start because the first pre-deploy command was set at the wrong path. `dep-dc8s4v9ksfps73ad3ps0` (commit `d2665c78`) carried the migrations. `dep-dc8si9afngtc73ffis50` redeployed after the static release was switched.
- **Gap found and fixed:** the live site loaded unstyled for the new files (`bf.css`, `bf.js`, `pass.css` and two client chunks returned 404). The deploy had gone out before a matching static release existed. A release was built from the merged commit, uploaded to R2 and verified, and `STATIC_RELEASE_ID` was switched.
  - **Static release `0cb3f6d6e99662b990326c9be4cfd709ea0e4a2f44181862d243addf997f58d2`:** 244 files, verified 244/244 over public HTTPS (SHA-256, length, `Content-Type`, immutable `Cache-Control`).
  - **Rollback:** set `STATIC_RELEASE_ID` back to `2867a376461a8964a25bc1181682e8fab912c41f6e613d31df54882798e18961` and redeploy.
  - **Lesson for the checklist:** switch `STATIC_RELEASE_ID` before or with the first deploy whenever a PR touches `static/` or `client/`; a deploy without it serves 404s for every new file.
- **Not done:** the five packets are not queued on the Monday page, and nothing is published.

## #107: header icons, Pass card margin, and the pixel audit fixes

- **Merge:** ronik18/reo-earnalism-maison#107, squash commit `f7ad4154`, merged after all four CI runs passed on head `43b86b68`. One earlier run failed on a real test: an attribution test still expected title-page sign-up to return to Explore; it was updated, not skipped.
- **Owner instructions:** "commit it and deploy the header and card fix", "merge it when CI is green.", "deploy it once merged.", then "Critically re-review pixel by pixel for all the pages…", "Autonomously and skillfully decide the smartest approach… Commit, push, merge, deploy." (3 Dec 2026).
- **What changed:**
  - header Read/Listen/Watch links carry their own line icons (mask-based, gold);
  - the Pass guest card keeps its inner padding;
  - the title cover is no longer cropped (legacy `.title-art` caps overridden), and the facts list stacks on phones;
  - the Pass eyebrow keeps its gold colour, and the closed-market notice sits in the bookcloth panel;
  - the mini-player clears the iOS home indicator, reserves page space, and its controls reach 44 px;
  - library selects keep their chevron, the count row wraps at large text sizes, the empty state and "more filters" drop the legacy boxed look;
  - home hero paragraph margins, the two "ways" links, and Explore "Clear filters" are corrected;
  - reader book pages use the covers' 2:3 ratio (no cover crop);
  - search finds English author spellings of Bengali creators (`CREATOR_ALIASES`, reviewed spellings only), shows "Coming soon" for houses with no titles, and hints at three letters;
  - "Start reading free" on title, reader and Pass pages returns to that page.
- **Database:** no migrations.
- **Static release `cb5e3f0321e00d5cb21bded70cb0a87fa86fd32582ab49cf0082c8bf8992d43a`:** 244 files, verified 244/244 over public HTTPS (one transient connection error retried clean). Rollback: set `STATIC_RELEASE_ID` back to `0cb3f6d6e99662b990326c9be4cfd709ea0e4a2f44181862d243addf997f58d2` and redeploy.
- **Render deploy:** `dep-dc8unkc0916s738fqh4g` (commit `f7ad4154`) live at 22:36:18Z.
- **Live checks (theearnalism.com, Chromium at 390 and 1280 px, signed out):**
  - `/en/`, `/en/explore/`, `/en/pass/`, search pages: no horizontal overflow and no failed or 4xx requests;
  - title page cover 440×660 at 1280 and 338×507 at 390 (ratio 1.50); facts list one column at 390, two at 1280;
  - Pass eyebrow rgb(122, 90, 30); header icons 17 px; select padding 42 px;
  - `/en/search/?q=tagore` returns 15 titles; `/en/search/?q=zq` shows the three-letter hint; four house links read "Coming soon".
- **Not certified here:** signed-in Listen and Watch players, the member view of Pass, and real-device iOS behaviour. No production test account exists, and signing in was not attempted.
- **Decisions of record** (made on the owner's instruction to decide; the owner may overturn them) are written in `design-review/prototypes/concept-bf/NOTES.md`.

## #108 — reader redesign pass (2026-12-04)

- Merge: squash `ef27a204f7899ef09bd05836a7cc81e3f8c23f88` (head 4e2986cd; CI `eav-skill-tests` and `postgres-acceptance` green; the earlier head df5126b3 failed one stale 1280 px browser assertion on the comfort sheet, fixed to the top-right popover).
- Static release: `99b1a8c64875e86fb74568937211dcc7d1a7b1474f9b91352fc34a14b6eaff7f` (244 files uploaded, each verified over the CDN by sha256 and immutable cache header).
- Deploy: `dep-dc93j4mq1p3s73cctjm0`, live; no migrations.
- Live check (theearnalism.com, 1280 px): reader eyebrow present; comfort panel opens at left 896, right 1256, top 84, width 360.
- Rollback: set `STATIC_RELEASE_ID` to `cb5e3f0321e00d5cb21bded70cb0a87fa86fd32582ab49cf0082c8bf8992d43a` and redeploy.
