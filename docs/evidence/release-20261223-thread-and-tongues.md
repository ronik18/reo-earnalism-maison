# Release record, 23 Dec 2026: the Thread and Tongues design, switched on

- **Owner instructions:** "Once all the code changes related to the new UI is merged into main, deploy in production." then "Merge and switch on" (23 Dec 2026). The owner had been told that no real phone had been tested and that on a landscape phone with the mini player open little of the page is left.
- **Pull request:** ronik18/reo-earnalism-maison#140, merged as `4ac74e84cd608b7aab9cba8ce77a93ca8c7fb712` after all four checks passed on its head `90b8ed04`. The merged tree is the reviewed tree.

## Release

- **Database:** no migration in `419dd766..4ac74e84`; nothing was written to the database.
- **Static release `121aeb50d511c17f5796152a124279f1c59e29531672df4ef982e17e89d7402e`:** built by the rule in `docs/PROJECT_STATE.md` section 7 from `git archive origin/main`, `npm ci`, `npm run build`, `manage.py prepare_public_assets`. 273 files, 12,261,853 bytes. Uploaded to `reo-earnalism-maison-public` through the Cloudflare API with `If-None-Match: *` (273 created, none overwritten) and verified 273/273 over `https://assets-maison.theearnalism.com` by SHA-256, length, `Content-Type` and `Cache-Control`.
- **Service:** `srv-dbunbd8jo6nc73akbng0`. Before: `dep-dcl3v1rncjis73eo3c20`, commit `419dd766`, release `88ddcc480a4121ded97a588fb923cd88b4ed4ef16dffe831d0f73580d11fde41`.
- **Deploy 1 (new code and release, design `bf`):** `dep-dclnlbu1egvs73cl1jug`, commit `4ac74e84`, live at 07:45:28 UTC.
- **Deploy 2 (`MAISON_DESIGN=tt`):** `dep-dclnp8lbedkc7386pbig`, same commit, live at 07:52:26 UTC.

## Checks on theearnalism.com (Chromium, signed out, 390 and 1440 px)

- Before, after deploy 1 and after deploy 2: every public page, with no failed request, script error, missing stylesheet, broken image or horizontal overflow. The only 404 is the address requested to see the not-found page. 72 visits before and after deploy 1 (all `bf`), 74 after deploy 2 (all `tt`).
- Home page: each of its eight sections is fully visible once scrolled to, at both widths; the six follow links carry the confirmed addresses and open in a new tab. A whole-page capture taken without scrolling shows blank bands, because the sections fade in as they are scrolled into view.
- **Not checked:** any real phone, Safari, Firefox, anything behind sign-in, audio playback on the live site, and `/api/v1/health/ready` (not probed).

## Rollback

- **Design only:** set `MAISON_DESIGN` to `bf` on the service and redeploy `4ac74e84`.
- **Everything:** also set `STATIC_RELEASE_ID` back to `88ddcc480a4121ded97a588fb923cd88b4ed4ef16dffe831d0f73580d11fde41` and deploy `419dd766`.

## Later the same day: the follow strip on a sideways phone (#157)

- **Owner instructions:** "Hide the strip there", then "Merge and deploy".
- **Pull request:** ronik18/reo-earnalism-maison#157, merged as `764472f44f1b9b09990f85b39101d7d6d866b5c3` after all four checks passed on its head `0bb4b5a5`. No migration.
- **Static release `6d2bc351c91a429392b005993d687c9337b301ee41a8f05a96644d9e300b5207`:** 273 files, built and uploaded as above (273 created), verified 273/273.
- **Deploy:** `dep-dclpd9ek1f9s738kp3j0`, live.
- **Checks on theearnalism.com:** 74 visits with no fault but the deliberate not-found page. The strip is hidden on `/en/` and `/en/explore/` at 740x360, 844x390 and 932x430 with touch, and shown at 390x844; no sideways scrolling. Playback was not tried on the live site, and no real phone.
- **Rollback of this change only:** set `STATIC_RELEASE_ID` back to `121aeb50d511c17f5796152a124279f1c59e29531672df4ef982e17e89d7402e` and deploy `4ac74e84`. The rollbacks above name the releases as they stood before it.

## Later the same day: the follow strip beside the same links (#159)

- **Owner instructions:** on a screenshot of the strip above the follow section, "Doesn't it look redundant? Could you fix and take the smartest action", then "Merge and deploy".
- **Pull request:** ronik18/reo-earnalism-maison#159, merged as `8bf1f03c3ae826dad8ac5cef5e65e27a39edddb9` after all four checks passed on its head `b1ae02a8`. No migration.
- **Static release `8743e33709c7423ec011b8c24ca6ecd47c49322e57bb53bc8f7914b7dc8a1c75`:** 273 files, built and uploaded as above (273 created), verified 273/273.
- **Deploy:** `dep-dclrgjqfngtc73djrr8g`, live.
- **Checks on theearnalism.com:** 74 visits with no fault but the deliberate not-found page. At 1440x900 and 390x844 the strip hides at the home page's follow section and at the footer of `/en/` and `/en/explore/`, and shows at the top and above the section. At 844x390 with touch it stays hidden, as before. The player was not tried on the live site, and no real phone.
- **Rollback of this change only:** set `STATIC_RELEASE_ID` back to `6d2bc351c91a429392b005993d687c9337b301ee41a8f05a96644d9e300b5207` and deploy `764472f4`. The rollbacks above name the releases as they stood before it.

## Later the same day: Safari covers, install manifest, audio-page strip (#162)

- **Owner instructions:** "Fix and deploy" on the three faults found by the Codex device run; then "show me the live site once PR 162 is deployed."
- **Pull request:** ronik18/reo-earnalism-maison#162, merged as `acc925ffb069c76eb50117d65887de5ddb03ce23` after all four checks passed on its head `513b82bd`. No migration.
- **Static release `d96dee4fdeff0cb75c0ae75538168e35aa8c3cf26bfd4543fcf01c1242575038`:** 273 files, built from `git archive origin/main` with `npm ci`, `npm run build` and `manage.py prepare_public_assets`; uploaded create-only (273 created) and verified 273/273 over the asset host.
- **Deploy:** `dep-dcm1k7t9fdbs73fruh30`, live at 19:06:42 UTC.
- **Checks on theearnalism.com:** 74 visits (390 and 1440 px, signed out) with no fault but the deliberate not-found page, all on release `d96dee4f`. In WebKit on the owner's Mac, the standing book covers on the home page and one book page are painted at both widths. Chromium reads `/site.webmanifest` with no manifest or installability errors. The follow strip steps aside at the footer links of the audio preview page (Chromium 390 and 1440, WebKit 390). **Not checked:** any real phone, installing the app, the mini player, anything behind sign-in.
- **Rollback of this change only:** set `STATIC_RELEASE_ID` back to `8743e33709c7423ec011b8c24ca6ecd47c49322e57bb53bc8f7914b7dc8a1c75` and deploy `8bf1f03c`.
