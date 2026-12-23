# Device checks for the Thread and Tongues design

Runs the same checks on an Android phone, an iPhone, or (as a self-test) a local Chromium, against a throwaway copy of the
site with the seeded test accounts and synthetic audio of `e2e/local`. The site is served on 127.0.0.1 only.

**State: no physical device has been tested.** Only the self-test and the pass/fail rules have run. The Android driver has
never run against a phone. The iOS driver is **unvalidated**: it has never run against safaridriver.

## Checks

Sideways scroll; safe areas; fixed and sticky bars (they fit, leave half the window free, and no control or last line of a
page stays under them); touch targets (24px WCAG minimum, 44px aim); names, alt text, headings, `lang`, pinch zoom; fonts
loaded and, on Chromium, the font that actually drew English and Bengali text; console errors, failed requests and policy
violations; the on-screen keyboard opening and closing with the field still in view; sign-in, search and account forms; the
reader's next chapter and back; audio that keeps advancing with the header menu open, across pages and through a turn of
the device; the mini player; portrait and landscape.

## Run

```
node e2e/device/preflight.mjs android     # says what is missing and how to fix it; changes nothing
node e2e/device/run.mjs android           # or: ios, self-test
```

Both need `npm ci`, a Python environment (`.venv`, or `PY=`), ffmpeg and PostgreSQL on 127.0.0.1 (`TT_PAGES_PG=`, default
port 55433; the preflight prints the `docker run` line). Each run creates and drops the database `maison_tt_device`.
Options: `--out DIR`, `--port N` (8796), `--device N`, `--sizes 360,390,430` (self-test; about 5 minutes for all three).

Evidence goes to `~/maison-device-evidence/<time>-<platform>/` (never inside the repository): `evidence.json` and numbered
screenshots. No serial number or UDID is written. A run that is not on a physical device says `"physical": false` and is
titled EMULATED. The exit code is 1 if anything failed.

## Android, once

`brew install --cask android-platform-tools`. On the phone: Settings > About phone, tap Build number seven times; Settings >
System > Developer options, turn on USB debugging; plug it in and tap **Allow**. For each run keep the screen unlocked and
Chrome open.

The run opens a new Chrome tab, removes afterwards its own cookies and storage for `127.0.0.1:8796`, and removes its `adb`
forwardings. The only settings it changes are the two rotation settings, read first and put back. If it was killed outright,
turn auto-rotate back on by hand. Decline Chrome's offer to save the test password. Screenshots are of the whole screen,
notifications included: look before sharing them.

## iPhone, once

Settings > Apps > Safari > Advanced: turn on Web Inspector and Remote Automation. On the Mac: `sudo safaridriver --enable`.

- `node e2e/device/run.mjs ios --url URL --seed FILE`: an iPhone cannot reach the Mac's loopback address, so you supply a
  seeded site it can reach and its seed file (`TT_PAGES_SEED_OUT`). Serving it beyond 127.0.0.1 needs the owner's approval;
  nothing here does it. Serve it with `e2e.device.settings`, or the request limits will refuse a run.
- `node e2e/device/run.mjs ios --simulator`: serves the site itself; the result is EMULATED. Untested, also with
  `xcode-select` pointing at the Command Line Tools, which the runner does not change.

You are asked to turn the device when it has to be turned. A tap sent by WebDriver may not open the keyboard (reported as
manual), the console cannot be read (a quiet page is "skip", not "pass"), and screenshots show the page only.

## Always by hand

Listed in every `evidence.json`: the installed (home screen) app's appearance; notch, corners and home indicator by eye;
the keyboard's Next/Done/Go and autofill; audio with the screen locked, after a call and on headphones; Bengali shaping read
by a reader of Bengali; VoiceOver and TalkBack.
