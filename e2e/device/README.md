# Real phone runner

`run.mjs` drives the Thread and Tongues design on an iPhone (Safari, through `safaridriver`) or an Android phone (Chrome, through `adb` and its debugging port). **No run on a physical phone has been made yet**: only the Chromium self-test, which is emulation and says so.

```
node e2e/device/run.mjs --platform ios|android|emulation --base URL [--seed seed.json] [--out dir] [--revision sha] [--serial id]
```

- `--base` is a site that serves the new design (`MAISON_DESIGN=tt`). The staff preview cookie is not set by the runner.
- `--seed` is the file written by `e2e/local/seed_tt_pages.py` (`TT_PAGES_SEED_OUT`). It gives the reader and player addresses and the test account; without it those checks are `unverified`. `DEVICE_EMAIL` and `DEVICE_PASSWORD` override the account. Use test accounts only.
- `--revision` is the revision the site under test runs; without it the report says `unknown`.

## One-time action on the phone

- **iPhone:** turn on Settings → Apps → Safari → Advanced → **Web Automation**, plug the phone into the Mac and tap **Trust**. On the Mac: `sudo safaridriver --enable` once, then `safaridriver -p 4444` while the run lasts. The phone cannot reach the Mac's loopback address, so `--base` has to be an HTTPS site the phone can open; this repository has no such preview yet.
- **Android:** turn on Developer options → **USB debugging**, plug the phone in and tap **Allow**. On the Mac: install `android-platform-tools`, open Chrome on the phone. The runner opens its own forward to the one attached phone (`--serial` where there are several). For a local replica, `adb reverse tcp:8795 tcp:8795` and `--base http://127.0.0.1:8795`.

A local replica is the server of `e2e/local/run-tt-pages.sh`, left running: the same environment, `migrate`, the seed script, then `manage.py runserver 127.0.0.1:8795 --insecure`.

## Evidence

Written outside the repository (default `~/earnalism-device-evidence/<time>/`): `report.json` (run kind, device model, OS, browser, revision, each check's outcome and geometry) and screenshots. No serial number or password is written. Screenshots can show the test account and, on Android, the status bar: keep the folder private and turn on Do Not Disturb.

A report's `kind` is `physical-device` only when every part is proven: for Android, a cabled phone with no emulator sign or missing property, and its own Chrome behind the runner's forward; for iPhone, the driver saying it is no simulator and the browser saying iPhone. A headless browser or an emulator is `emulation`; anything unproven is `unconfirmed`. Neither of those is device evidence.

## What a person still has to check

Outcomes `manual` and `unverified` are not passes. Always by hand: Bengali conjuncts and line breaks in the screenshots; anything under a notch or home bar; the installed app (add to home screen); audio with the screen locked or after a call; swiping in the reader. On iPhone a person turns the phone when asked, and the screenshot shows the web page only, without the keyboard. The pages set no `viewport-fit=cover`, so the safe-area insets read 0 in a browser tab. A keyboard check is `unverified` when no keyboard is seen to open.
