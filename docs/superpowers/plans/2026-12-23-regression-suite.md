# Reader-journey regression suite

> Executed with superpowers:subagent-driven-development.

**Goal:** a change that breaks what a reader sees or does fails CI before it can be merged.

**Why:** on 23 December 2026 three faults were live while 1,021 tests passed: covers blank in WebKit, an app manifest the security policy refused, a strip condition that misread the audio page. CI ran Chromium only, and with static files on the site's own origin.

## Global constraints

- Django's test runner and the existing browser helpers (`integration_tests/browser.py`); no new framework or service. CI is `.github/workflows/checks.yml`.
- No existing test is skipped, loosened or removed. A test that finds a real fault stays red until the fault is fixed; report it.
- Browser engines come from `MAISON_BROWSER_ENGINES` (default `chromium`; CI sets `chromium,firefox,webkit`).
- Signed-in journeys use local fixtures only: no production data, account or paid call. Separate `MAISON_TEST_DB_NAME`.
- Say what is covered and what is not; no claim of "every path".

## Task 1: production-like browser harness and page health

Static files served from a second origin with the production Content-Security-Policy. For each public page (the route list in `web/test_tt_site.py` is the source; a new route without an entry fails), in each engine, at 390x844 and 1440x900: status 200, one h1, no console or policy violation, no sideways scroll, every `img` loaded and, for book covers, actually painted (pixels vary), manifest readable from the page's origin.

## Task 2: journeys, happy and refused

First list what the current tests already cover, then write only what is missing, in one matrix file: browse → book → sample; menu, tabs, strip, footer by pointer and keyboard; sign-up, sign-in, sign-out, password reset (valid, wrong password, unverified, missing consent, rate limit, CSRF missing); member pages signed out (redirect) and signed in; unknown ids, unknown locale, wrong method (404/405, never 500); closed region; offline page.

## Task 3: CI and after-deploy check

CI installs the three engines and runs the suite in its own job. A read-only smoke script (`e2e/live_smoke.py <base-url>`) checks the live site after a deploy (GET only, no forms) and exits non-zero on a fault; a `workflow_dispatch` workflow runs it.
