# Install from the browser: make the web app easy to find and install

Drafted 22 December 2026. Status: **draft for the owner's decision**. Nothing here is approved, built or spent.

## Why

The owner asked how readers can install Earnalism from the browser, without the time and cost of joining the Play Store and the App Store, and asked for it to be part of the execution plan.

The answer is an installable web app. The site already is one: Task 7 of [the 3 December plan](2026-12-03-pipeline-scale-and-behaviour.md) shipped the web manifest, the service worker, the "Install the app" button and the iPhone hint. The gap is that almost nobody will find it. The button sits in the footer and only appears after the browser offers an install. This plan makes installing visible, checks it on real devices and measures it.

## What a reader gets, and what they do not

| | Installed from the browser | Store app |
|---|---|---|
| Icon on the home screen, opens full screen | Yes | Yes |
| Updates | By itself, with the site | Through the store |
| Android (Chrome) | One tap on Install, one confirmation | Store listing |
| iPhone and iPad (Safari) | Share, then Add to Home Screen. Apple offers no one-tap install | Store listing |
| Laptop and desktop (Chrome, Edge) | Install icon in the address bar, or our button | Not applicable |
| Found by searching the store | No | Yes |
| Cost to us | None beyond the site | Developer accounts and review |

A store listing stays possible later. On Android the same web app can be wrapped and listed without rebuilding it. Apple expects a native app. Both carry developer account fees, so both stay with the owner's spending authority and are outside this plan.

## Tasks

Each task is small and independent. Task 4 changes what readers see, so it needs the owner's approval of the design first (see "Decisions for the owner").

1. **Check installing on real devices.** An Android phone with Chrome, an iPhone and an iPad with Safari, a Windows or Mac laptop with Chrome or Edge. Record for each: does the install offer appear, does the installed app open full screen at the home page, does it keep the reader signed in, does it reopen offline to the offline page. This has never been checked on a real device.
2. **Fix what the check finds in the manifest.** One suspected fault to confirm or rule out: the manifest is served from the static-assets host while its start address and scope are written as site-relative paths. Browsers resolve those against the manifest's own address, so they may be ignored, which loses the intended start page and the install tag used for counting. If confirmed, serve the manifest from the site's own address. Add a maskable icon (Android crops icons to a circle), install screenshots (Android then shows a richer install sheet), a description and shortcuts to Library and Continue reading. Extend `web/test_install_manifest.py` to cover each addition.
3. **New app icon. Done on the owner's instruction, 22 December 2026.** The owner chose "Emblem and name": the emblem above the Earnalism wordmark with the red L, on ivory. The files are built from the official logo files by cropping and scaling only, nothing redrawn. In `static/maison/icons/`: `app-icon-192.png`, `app-icon-512.png`, `app-icon-maskable-512.png` (all artwork inside the centred 80% circle, for Android's round crop) and a new `apple-touch-icon.png`. The manifest lists the three app icons. The browser-tab icons (`favicon.ico`, `icon-192.png`, `icon-512.png`) stay the emblem alone, because a name is unreadable at that size. Tests: `web/test_install_manifest.py` (icon set, opaque paper background, safe zone) and `web/test_site_quality.py`. Readers see it after the next release; a phone that already installed the app may keep the old icon until it reinstalls or the browser refreshes it.
4. **Make install easy to find.** A header button on every page, an install section on the home page that shows the five screen types (phone, tablet, notebook, laptop, desktop), and a first-visit sheet on phones that can be dismissed and stays dismissed. On iPhone and iPad the button opens the two-step instruction, because there is nothing to tap through. Keep the footer button. Extend `client/install.ts` and its tests; no new dependency.
5. **Count installs.** Count the browser's "installed" event and visits that start from the installed app (the start address already carries a tag for this). Report both next to the existing funnel counters, so the owner can see whether the install prompts earn their place.
6. **Later, only if the numbers justify it.** An Android store listing that wraps the same web app. Needs the owner's spending approval and a developer account. Not scheduled.

Order: 1, then 2. Task 3 is done. Tasks 4 and 5 follow the owner's design decision. Each task ends with the full test suite and a browser check on the pages it touches.

## Decisions for the owner

1. Approve the combined "Thread and Tongues" direction (row 6 of the design canvas), or name what to change. Task 4 follows that design. Until it is approved, the approved Maison design stands and only tasks 1, 2 and 5 can start.
2. ~~Pick the app icon.~~ Decided 22 December 2026: Emblem and name.
3. Confirm that store listings stay out of scope for now.

## Limits of this plan

- Installing on a real phone has not been tested by anyone yet. Task 1 is that test and needs someone with the devices.
- The manifest fault in task 2 is a reading of the browser rules, not an observed failure.
- An installed web app on iPhone has less reach than a store app: no store search, and Apple decides which features it allows.
