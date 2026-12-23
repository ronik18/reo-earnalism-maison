# Device checks for the Thread and Tongues design

Runs the same checks on an Android phone, an iPhone, or (as a self-test) a local Chromium, against a throwaway copy of the
site with the seeded test accounts and synthetic audio of `e2e/local`. The site is served on 127.0.0.1 only.

**State: no physical device has been tested.** Only the self-test, the pass/fail rules and tests against a pretend device
have run. The Android driver has
never run against a phone. The iOS driver is **unvalidated**: it has never run against safaridriver.

## Checks

Sideways scroll; safe areas; fixed and sticky bars (they fit, leave half the window free, and no control or last line of a
page stays under them; the header, tab bar, reader bar and mini player are there where they belong); touch targets (24px WCAG minimum, 44px aim); names, alt text, headings, `lang`, pinch zoom; fonts
loaded and, on Chromium, the font that actually drew English and Bengali text; console errors, failed requests and policy
violations; the on-screen keyboard opening and closing with the field still in view; sign-in, search and account forms; the
reader's next chapter and back; the player's scrubber, back 15, forward 30 and a change of part, each moving the audio;
audio that keeps advancing with the header menu open, across pages and through a turn of the device; the mini player;
portrait and landscape.

A check passes only when what it checks happened. Every page must be the one asked for, answered without an error and in
the new design, or nothing on it is checked. An orientation the device would not take fails the run. Safe areas are
reported "skip" where the page can read no insets (today every screen: the pages do not set `viewport-fit=cover`), and what
needs the keyboard is not reported as passed when the keyboard did not open.

## Run

```
node e2e/device/preflight.mjs android     # says what is missing and how to fix it; changes nothing
node e2e/device/run.mjs android           # or: ios, self-test
```

Both need `npm ci`, a Python environment (`.venv`, or `PY=`), ffmpeg and PostgreSQL on 127.0.0.1 (`TT_PAGES_PG=`, default
port 55433; the preflight prints the `docker run` line). Each run creates and drops the database `maison_tt_device`.
Options: `--out DIR` (a new or empty folder), `--port N` (8796), `--device N` (with several Android devices: 0 is the first
`adb devices` lists; the preflight takes it too), `--driver-port N` (iOS, 4444), `--sizes 360,390,430` (self-test; about 5
minutes for all three).

Evidence goes to `~/maison-device-evidence/<time>-<platform>/` (never inside the repository; readable by you only):
`evidence.json` and numbered screenshots. Serial numbers, UDIDs, device names and home folder paths are taken out of the
JSON and of error messages, and credentials, queries and fragments out of addresses. `site` is the address tested, without query or fragment.
`revision` is this checkout's when the run serves the site itself; of a site you supply it is `unknown` unless you pass
`--revision` (a commit hash, or `unknown`). The exit code is 1 if anything failed.

A run is titled a physical device run (`"physical": true`) only when every part is proven. Android: a cabled device (not
one reached over the network) that says what it is, shows no sign of an emulator, and whose own Chrome is the browser
behind the run's `adb` forward. iPhone: safaridriver says it is no simulator and the browser says iPhone. An emulator, a
simulator or a headless browser is titled EMULATED; anything unproven, an iPad included, is titled UNCONFIRMED. Neither is
evidence from a physical device.

**Look at the screenshots before sharing them.** They show the page only, except those named `...-keyboard` from an Android
run: these are of the whole screen, to show the keyboard, and **can show names, addresses and passwords the keyboard or
autofill has saved, and your notifications**. Text in a picture is not removed.

## Android, once

`brew install --cask android-platform-tools`. On the phone: Settings > About phone, tap Build number seven times; Settings >
System > Developer options, turn on USB debugging; plug it in and tap **Allow**. For each run keep the screen unlocked and
Chrome open.

The run opens a new Chrome tab, removes afterwards its own cookies and storage for `127.0.0.1:8796`, and removes its `adb`
forwardings. The only settings it changes are the two rotation settings, read first and put back, also after Ctrl-C (wait
for it to finish; a second Ctrl-C does not hurry it). If it was killed outright or the cable was pulled, turn auto-rotate
back on by hand. Decline Chrome's offer to save the test password.

## iPhone, once

Settings > Apps > Safari > Advanced: turn on Web Inspector and Remote Automation. On the Mac: `sudo safaridriver --enable`.

- `node e2e/device/run.mjs ios --url URL --seed FILE`: an iPhone cannot reach the Mac's loopback address, so you supply a
  seeded site it can reach and its seed file (`TT_PAGES_SEED_OUT`). Serving it beyond 127.0.0.1 needs the owner's approval;
  nothing here does it. Serve it with `e2e.device.settings`, or the request limits will refuse a run. Add `--revision SHA`,
  the revision that site runs.
- `node e2e/device/run.mjs ios --simulator`: serves the site itself; the result is EMULATED. Untested, also with
  `xcode-select` pointing at the Command Line Tools, which the runner does not change.

You are asked to turn the device when it has to be turned. A tap sent by WebDriver may not open the keyboard (reported as
manual), the console cannot be read (a quiet page is "skip", not "pass"), and screenshots show the page only.

## Always by hand

Listed in every `evidence.json`: the installed (home screen) app's appearance; notch, corners and home indicator by eye;
the keyboard's Next/Done/Go and autofill; audio with the screen locked, after a call and on headphones; Bengali shaping read
by a reader of Bengali; VoiceOver and TalkBack.
