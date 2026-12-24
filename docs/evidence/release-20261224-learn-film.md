# Release record, 24 Dec 2026: the Earth film's place on the Learn page (off until a video id is set)

- **Owner instruction:** "Merge and deploy now" (24 Dec 2026), after being told that there is no YouTube video yet and that the film's release gate is HOLD.
- **Pull request:** ronik18/reo-earnalism-maison#170, merged as `f811ea25a54f05038650b6971a2a58f1999e997d` after all four checks passed on its head `ca80e8fc`.

## Release

- **Database:** no migration in `f85c306b..f811ea25`.
- **Service:** `srv-dbunbd8jo6nc73akbng0`. Before: commit `f85c306b`, static release `bfb5b5789a41a5dc08caec246df804e7b940ba13cf61ee3f72e17035ccf641d5`.
- **Deploy 1 (new code, old static release):** `dep-dcmce1qvcj2c7390vtig`, live at 07:24:38 UTC. This was out of the order in `docs/PROJECT_STATE.md` section 7: the static release was not built first. No page referred to a new file, because no video id is set.
- **Static release `9f181b553527942c57623d45f5693b8cd686734c35241c7123ececa8f15f0056`:** 275 files, 12,570,640 bytes, from `git archive origin/main`, `npm ci`, `npm run build`, `manage.py prepare_public_assets`. Against the release then live, 272 files were identical; the others were `maison/tt/learn.css`, `maison/tt/film.js` and the film poster. Uploaded to `reo-earnalism-maison-public` through the Cloudflare API with `If-None-Match: *` (275 created) and verified 275/275 over `https://assets-maison.theearnalism.com` by SHA-256, length, `Content-Type` and `Cache-Control`. The `verify_release.py` named in section 7 is not in the repository; this comparison stood in for it.
- **Deploy 2 (same commit, new static release):** `dep-dcmciunlk1mc7387vt80`, live at 07:32:31 UTC.

## Checks on theearnalism.com (Chromium, signed out, 390 and 1440 px)

- `/en/`, `/en/learn/`, `/en/privacy/`, `/en/terms/`, `/en/explore/`, `/en/sign-in/`, `/en/interview/sde/` and `/en/pass/` load from release `9f181b55` with no failed request or script error.
- With no video id: no film on Learn, no YouTube host in the content security policy, no film notice on the privacy page.
- **Not checked:** playback from YouTube (there is no video), any real phone, Safari, Firefox, anything behind sign-in, audio playback.

## Rollback

Set `STATIC_RELEASE_ID` back to `bfb5b5789a41a5dc08caec246df804e7b940ba13cf61ee3f72e17035ccf641d5` and deploy `f85c306b`.

## Before the video id is added

The page's disclosure in `contracts/learn-film.json` describes V14, including its AI next-film image. Match it, and the poster, to the version actually uploaded.
