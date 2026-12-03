# Scalable Pipeline and Data-First Behaviour Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the content pipeline's monthly spend and tiering visible and enforced, measure real visitor behaviour in Maison's own database, and put the owner-approved Pass-interest prompt, installable web app and decision reports in place, with no new spend and no change to free access.

**Architecture:** The audiovisual CLI (`eav`) gains a verified ElevenLabs allowance and a month-plan report. The Django app gains the first-party funnel counters (existing plan), a member-only Pass-interest record, and two read-only management commands (`demand_gate`, `pass_readiness`) that read those counters. The web shell gets a real install manifest and an install button. Two research documents and a serial-release feasibility note close the remaining design items.

**Tech Stack:** Python 3.13, Django 5.2, PostgreSQL, TypeScript with esbuild and `node:test`, the `eav` CLI (`skills/earnalism-audiovisual/software`, unittest).

**Spec:** `docs/superpowers/specs/2026-12-03-pipeline-scale-and-behaviour-design.md` (revisions 1 to 3, approved by the owner on 3 Dec 2026). Competitor evidence: `docs/competitor-intel/2026-12-03-baseline.md`. Funnel counters: `docs/superpowers/plans/2026-11-29-first-party-funnel-analytics.md` and its spec.

## Global Constraints

- **Spend:** US$0 new. No provider mutation, no Modal job, no ElevenLabs generation, no store account, no payment change, no posting to any social channel. Modal stays at US$42.50 a month and US$6 per title (US$7 for অতিথি, সমাপ্তি, মেঘ ও রৌদ্র) through the existing ledger only.
- **Free access stays on** (`MAISON_FREE_ACCESS=true`). Nothing in this plan ends it, changes a price or hides a title. The Pass page keeps `Free` as the actual price with INR 99 a month and INR 999 a year shown as struck-through planned amounts.
- **Privacy:** adults only, no child data, no cookies and no third-party scripts for measurement. Funnel counters hold no IP, user-agent, user, session, device or URL. The Pass-interest record is the only member-linked item, is deleted with the account and is named in the privacy notice.
- **Publication:** six active regions IN, US, GB, SG, PH, TH (`contracts/publication-policy.json`). No title is published, withdrawn or reclassified by this plan.
- **Interface:** English only (`web/test_english_interface.py` must keep passing). No inline scripts or styles (strict CSP). Header height stays 76px desktop and 64px mobile.
- **Tests:** PostgreSQL only, with a distinct database per task: `export DATABASE_URL=postgresql://maison:maison@127.0.0.1:5432/maison; MAISON_ENV=test MAISON_TEST_DB_NAME=maison_t<task> /tmp/venv/bin/python manage.py test <labels> --parallel 1`. Client: `npm run typecheck && npm test && npm run build`. `eav`: `python -m unittest discover -s skills/earnalism-audiovisual/software/tests -p "test_<name>.py"`. `python manage.py makemigrations --check --dry-run` stays clean.
- **Mirror:** every change under `skills/earnalism-audiovisual` is copied byte-identically to `.agents/skills/earnalism-audiovisual`; `diff -rq` of the two directories must print nothing.
- **Owner gates:** funnel spec section 11 (CSRF-exempt beacon route, privacy wording A, GB under PECR) gates funnel Tasks 1, 3 and 10. Do not merge those three before the owner confirms the section 11 choices (Task 2 below).
- **Branch and commits:** commit on `claude/beautiful-brown-f1d8lp`, ending each message with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_018Zyit8YvKvH2PyVm8vjuKM`. No force push, no reset, no stash.
- **Assumptions are labelled:** every threshold taken from the spec (10,000 visits, 1.4% and 2.3% conversion, 1.5 times burn, 100 visits, 20 days) lives in a data file with a source note, never as a bare constant.

## Review Focus

1. A reader on a 2G phone presses install or interest twice, or the beacon fires with the tab backgrounded: the second press must not create a second Pass-interest row or a second install prompt. Tests: Task 5 `test_second_submit_updates_not_duplicates`, Task 7 `install: second tap while prompt open is ignored`.
2. The demand gate on day 3 of a new catalogue, when only one or two titles have any counters: it must name no title as qualified by median and must say so, not divide by zero or crown the only title. Test: Task 3 `test_fewer_than_three_titles_has_no_median_and_no_auto_qualify`.
3. A Modal month that is already at 80% of the cap on day 12: the month plan must refuse to add a film and say which numbers decided it, and a month with no ledger rows must report zero spend, not crash. Tests: Task 4 `test_pauses_film_tier_at_eighty_percent_before_day_twenty`, `test_empty_month_reports_zero`.
4. A member deletes their account after saying "keep me posted": the Pass-interest row must go with them and not appear in their data export. Test: Task 5 `test_account_deletion_removes_pass_interest`.
5. Readiness is requested when the counters table is empty or the economics file has a bad value: the report must say "not ready: no data" or fail with the field name, never print `ready`. Tests: Task 6 `test_no_counters_is_not_ready`, `test_bad_assumption_names_the_field`.

---

### Task 1: ElevenLabs allowance comes from rates, not a constant

The repository states 363,000 credits a month. The live account (read 3 Dec 2026) is tier Creator, limit 441,650, used 31,718. A wrong allowance either wastes credits or lets a reserve exceed the plan.

**Files:**
- Modify: `skills/earnalism-audiovisual/software/eav/eleven.py:66,588-628` (remove `MONTHLY_CREDITS`; add `monthly_credits`; `reserve` takes it)
- Modify: `skills/earnalism-audiovisual/software/eav/cli.py` (the `eleven reserve` subcommand loads rates and passes the value; follow how `modal-run` loads `--rates`)
- Modify: `production/audiovisual/rates.json` (add `elevenlabs_monthly_credits` and `elevenlabs_monthly_credits_source`)
- Test: `skills/earnalism-audiovisual/software/tests/test_eleven.py:570-590` and new tests
- Mirror: `.agents/skills/earnalism-audiovisual/...` for every file above under `skills/`

**Interfaces:**
- Consumes: `rates.json` as loaded by the CLI today.
- Produces: `eleven.monthly_credits(rates: dict) -> int`, and `eleven.reserve(ledger, plan_path, scripts, remaining: int, redo=None, explain=None, reset_confirmed=False, *, monthly_credits: int) -> dict` (keyword required, never defaulted).

- [ ] **Step 1: Write failing tests** in `test_eleven.py`: `test_monthly_credits_reads_rates` (`{"elevenlabs_monthly_credits": 441650}` returns `441650`); `test_monthly_credits_fails_closed` (missing key, `True`, `0`, `-1`, `"441650"`, `2_000_000` each raise `ValueError` naming `elevenlabs_monthly_credits`); `test_reserve_refuses_remaining_above_allowance_less_usage` (a settle that left usage 31,718 and `remaining=441_650` raises, message contains `441650`); update the two existing uses of `eleven.MONTHLY_CREDITS` to the fixture's allowance.
- [ ] **Step 2: Run** `python -m unittest skills/earnalism-audiovisual/software/tests/test_eleven.py -v`. Expected: the new tests FAIL (`monthly_credits` undefined).
- [ ] **Step 3: Implement** `monthly_credits(rates)`: key must be an `int` (not `bool`), `0 < value <= 1_000_000`; otherwise `ValueError("rates.json elevenlabs_monthly_credits ...")`. Replace both uses of the constant in `reserve` with the keyword argument. Update the module docstring line that mentions the constant and the stale "about 23 Dec" reset text so it says to read `account_get_usage` for the reset date.
- [ ] **Step 4: Add to `rates.json`:** `"elevenlabs_monthly_credits": 441650` and `"elevenlabs_monthly_credits_source": "account_get_usage on 3 Dec 2026: tier creator, character_limit 441650, character_count 31718, annual billing, monthly refresh; supersedes docs/OWNER_TASKS.md 363,000"`. Wire the CLI call.
- [ ] **Step 5: Mirror and verify.** Copy the changed files into `.agents/skills/earnalism-audiovisual/`; run `diff -rq skills/earnalism-audiovisual .agents/skills/earnalism-audiovisual` (expected: no output) and the full `eav` suite: `python -m unittest discover -s skills/earnalism-audiovisual/software/tests` (expected: OK).
- [ ] **Step 6: Commit** `eav: ElevenLabs monthly allowance comes from rates.json (live account 441,650)`.

---

### Task 2: First-party funnel counters (existing plan) and the owner gate

**Files:** as listed in `docs/superpowers/plans/2026-11-29-first-party-funnel-analytics.md` Tasks 0 to 11. This plan adds none.

**Interfaces:**
- Produces (relied on by Tasks 3, 5 and 6): model `core.FunnelDailyCount` with fields `day: date`, `event: str`, `title: UUID | null`, `card: str`, `format: str`, `region: str`, `count: PositiveBigInteger`; the nine event names in that plan's Global Constraints; `POST /api/v1/funnel/events` answering `204`.

- [ ] **Step 1: Get the owner's three section 11 choices** (CSRF-exempt route, wording A, GB under PECR). They were named in the design doc (section 9) that the owner approved on 3 Dec; ask once in the handoff that they are confirmed. Until confirmed, execute only funnel Tasks 0, 2, 4, 5, 6, 7, 8, 9 and 11-prep, and leave Tasks 1, 3 and 10 unmerged.
- [ ] **Step 2: Execute funnel Tasks 0 to 11 in that plan's order**, using that plan's steps and tests unchanged.
- [ ] **Step 3: Verify:** `FunnelDailyCount` exists, the funnel plan's Task 11 integration journey passes, and `python manage.py makemigrations --check --dry-run` is clean.
- [ ] **Step 4: Commit** per the funnel plan's own commit steps.

---

### Task 3: Demand gate command

**Files:**
- Create: `operations/management/commands/demand_gate.py`
- Create: `contracts/demand-gate.json` (thresholds with sources)
- Test: `operations/test_demand_gate.py`

**Interfaces:**
- Consumes: `core.FunnelDailyCount` (Task 2), events `title_viewed` and `preview_finished`.
- Produces: `python manage.py demand_gate [--days 14] [--json]`. JSON shape: `{"window_days": 14, "median_finish_rate": float | null, "titles": [{"title": "<uuid>", "visits": int, "previews_finished": int, "finish_rate": float | null, "qualifies": bool, "reason": str}]}`. `contracts/demand-gate.json`: `{"min_visits": 100, "min_titles_for_median": 3, "window_days": 14, "source": "design 2026-12-03, A2"}`.

- [ ] **Step 1: Write failing tests** (PostgreSQL, rows created through the ORM): `test_title_with_100_visits_and_median_rate_qualifies`; `test_under_100_visits_never_qualifies`; `test_fewer_than_three_titles_has_no_median_and_no_auto_qualify` (output `median_finish_rate` is `null`, every `qualifies` is `false`, reason says `no median: fewer than 3 titles with 100 visits`); `test_window_excludes_older_days`; `test_zero_visits_gives_null_rate_not_error`; `test_json_output_is_valid_and_stable_order` (titles sorted by visits descending, then uuid).
- [ ] **Step 2: Run** `... manage.py test operations.test_demand_gate`. Expected: FAIL (command missing).
- [ ] **Step 3: Implement** the command: sum counts per title over the window; finish rate is `preview_finished / title_viewed`; the median is taken only over titles with at least `min_visits`; a title qualifies when visits meet the minimum, the median exists and its rate is at or above the median. Read thresholds from the contract file and fail with the field name if invalid. Read-only: no writes.
- [ ] **Step 4: Run tests** (expected PASS) and add the command to `docs/EARNALISM_AUDIOVISUAL_PIPELINE.md` under a new "Tier 2 demand gate" heading with the tier rule: Tier 1 audio for every cleared title; Tier 2 film only when `demand_gate` qualifies the title or the owner names it.
- [ ] **Step 5: Commit** `ops: demand_gate command for the film tier`.

---

### Task 4: `eav plan-month` cost governor report

**Files:**
- Create: `skills/earnalism-audiovisual/software/eav/monthplan.py`
- Modify: `skills/earnalism-audiovisual/software/eav/cli.py` (new subcommand `plan-month`)
- Create: `skills/earnalism-audiovisual/software/tests/test_monthplan.py`
- Mirror: `.agents/skills/earnalism-audiovisual/...`

**Interfaces:**
- Consumes: `budget.Ledger.modal_spent(month) -> float`, `budget.modal_month_cap(rates) -> float`, `budget.modal_title_cap(rates, slug, known_slugs=None) -> float`, `eleven.monthly_credits(rates)` (Task 1), the `eleven` ledger status as `eleven.status` produces it today (read its keys before use), and Task 3's JSON as an optional `--demand FILE`.
- Produces: `monthplan.build(rates, ledger, eleven_status, month, today, demand=None, picks=()) -> dict` with keys `month`, `modal_cap`, `modal_spent`, `modal_fraction`, `films` (list of `{slug, forecast_usd, title_cap_usd, fits: bool}`), `eleven_allowance`, `eleven_used`, `eleven_free`, `tier2_paused: bool`, `reasons: [str]`. CLI: `eav plan-month --month YYYY-MM [--demand FILE] [--pick SLUG ...] [--json]`; exit 0 always (it reports; the existing ledger reserve remains the only enforcer).

- [ ] **Step 1: Write failing tests:** `test_empty_month_reports_zero` (no ledger rows gives `modal_spent == 0.0`, `tier2_paused is False`); `test_pauses_film_tier_at_eighty_percent_before_day_twenty` (spent 34.0 of 42.5 on `today` = day 12 gives `tier2_paused True` and a reason containing `80%` and `34.00`); `test_not_paused_after_day_twenty` (same spend on day 21 reports the fact but `tier2_paused False` since the month is nearly over); `test_demand_qualified_title_listed_with_fit` (a title with forecast 5.0 and room left has `fits True`); `test_title_forecast_above_title_cap_does_not_fit`; `test_eleven_free_is_allowance_less_used`.
- [ ] **Step 2: Run** the new test file. Expected: FAIL.
- [ ] **Step 3: Implement** `monthplan.build` and the CLI wiring. Pause rule from the spec section 8: `modal_spent >= 0.8 * cap` and day of month `< 20`. A film `fits` when its forecast is within the title cap and `modal_spent + forecast <= cap`. Forecasts come from the existing per-title film estimate; when none exists the entry says `forecast: null` and `fits: false` with reason `no film estimate`.
- [ ] **Step 4: Run** the new tests, then the whole `eav` suite (expected OK). Mirror and run `diff -rq` (expected no output).
- [ ] **Step 5: Document** in `docs/EARNALISM_AUDIOVISUAL_PIPELINE.md` the monthly routine: run `plan-month`, queue order (Bengali classics as serial parts first; Aesop volumes after as free reach content), and the revenue valve (film budget above US$42.50 only after the owner raises Modal's workspace limit and only while it is at most 25% of last month's net Pass revenue). Also correct the stale 363,000 and "about 23 Dec" figures in `docs/OWNER_TASKS.md` to point at `rates.json` and the live account.
- [ ] **Step 6: Commit** `eav: plan-month reports Modal and ElevenLabs headroom and the film-tier pause`.

---

### Task 5: Pass-interest prompt (honest, member-only)

**Files:**
- Create: `core/migrations/0002_passinterest.py` (generated)
- Modify: `core/models.py` (model `PassInterest`)
- Modify: `core/api.py`, `core/urls.py` (endpoint `PUT /api/v1/me/pass-interest`)
- Modify: `accounts/` deletion and export paths so the row is removed and exported (find them from `accounts/management/commands/delete_account.py`)
- Modify: `templates/web/pass.html`, `static/maison/bf/pass.css`, `client/pass-interest.ts` (create), `client/shell.ts` (load), `web/views.py` (context)
- Modify: the funnel contract and `core` event whitelist from Task 2 to add `pass_prompt_shown` and `pass_prompt_answered` (format `listen` only)
- Modify: the privacy page template/copy (find through `web/tests` for the existing "Visit counting" section from funnel Task 10)
- Test: `core/test_pass_interest.py`, `client/pass-interest.test.ts`, `web/test_pass_interest_page.py`

**Interfaces:**
- Consumes: the funnel beacon (`client/funnel.ts` `track(event, fields)` from funnel Task 7) and the signed-in member.
- Produces: model `core.PassInterest(user OneToOne, choice: 'audio'|'parts'|'both'|'neither', notify: bool, created_at, updated_at)`; `PUT /api/v1/me/pass-interest` with JSON `{"choice": str, "notify": bool}` answering `204`; one row per member; the Pass page card with exact copy below.

- [ ] **Step 1: Write failing backend tests:** `test_put_creates_then_updates` ; `test_second_submit_updates_not_duplicates` (two PUTs, one row, last answer wins); `test_anonymous_is_refused` (`401`/redirect as other member APIs do); `test_unknown_choice_is_400`; `test_account_deletion_removes_pass_interest`; `test_export_includes_pass_interest`; `test_event_whitelist_accepts_prompt_events_listen_only`.
- [ ] **Step 2: Write failing page and client tests:** the Pass page contains, for a signed-in member, the card with the exact copy below and radios in the order Audio, Later parts of a series, Both, Neither; for an anonymous visitor it shows a sign-in link instead of the form; the client test `pass-interest: second submit while pending is ignored`; the page still shows `Free` as the price and the struck-through INR 99 and INR 999.
- [ ] **Step 3: Run** both sets. Expected: FAIL.
- [ ] **Step 4: Implement** the model (unique `user`, `CheckConstraint` on `choice`), the endpoint, the deletion and export hooks, the card and client. **Exact copy:** heading `Tell us what the Pass should include`; body `Audio is free while we grow. If we start a Pass, which part should it cover?`; options `Audio`, `Later parts of a series`, `Both`, `Neither`; checkbox `Email me before anything changes`; button `Save my answer`; confirmation `Saved. You can change this any time.`. The prompt never says a price will be charged and never says free access is ending. Add one sentence to the privacy notice: `If you answer the Pass question, we keep your answer with your account until you delete it or the account.`
- [ ] **Step 5: Run** `... manage.py test core.test_pass_interest web.test_pass_interest_page web.test_english_interface`, `npm run typecheck && npm test && npm run build` (expected PASS), then `makemigrations --check --dry-run`.
- [ ] **Step 6: Commit** `feat: member-only Pass-interest answer with counted prompt events`.

---

### Task 6: `pass_readiness` decision report

**Files:**
- Create: `operations/management/commands/pass_readiness.py`
- Create: `contracts/pass-economics.json`
- Test: `operations/test_pass_readiness.py`

**Interfaces:**
- Consumes: `core.FunnelDailyCount` (Task 2) for `title_viewed` over 30 days; `django.contrib.auth` members with `last_login` in the last 30 days; `core.PassInterest` (Task 5) for the choice tally.
- Produces: `python manage.py pass_readiness [--json]`. `contracts/pass-economics.json` fields: `monthly_burn_usd` (number, null until the owner supplies the ElevenLabs plan price and hosting cost), `usd_per_inr` (number), `india` and `west` objects each `{"conversion": float, "net_monthly_per_payer_usd": float}`, `min_title_visits` 10000, `burn_multiple` 1.5, and a `source` note per value. Output keys: `title_visits_30d`, `active_members_30d`, `scenarios` (`india`, `west`: `projected_payers`, `projected_net_usd`, `ratio_to_burn`), `interest` (`audio`, `parts`, `both`, `neither`, `notify`), `ready: bool`, `ready_note: str`.

- [ ] **Step 1: Write failing tests:** `test_no_counters_is_not_ready` (empty table gives `ready False`, note `not ready: no data`); `test_bad_assumption_names_the_field` (a non-numeric `conversion` raises `CommandError` containing `india.conversion`); `test_null_burn_is_not_ready_and_says_why` (note `burn unknown: owner to supply plan price and hosting cost`); `test_ready_needs_visits_and_india_ratio` (visits 10,000 and active members enough that `india` projected net is at least 1.5 times burn gives `ready True`; visits 9,999 gives `False`); `test_west_scenario_is_informational_only` (west ratio above 1.5 with india below leaves `ready False`); `test_interest_tally_counts_each_choice_once_per_member`.
- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement** with the rule from design section 10.3 B3: projected payers are `active_members_30d * conversion`; projected net is payers times `net_monthly_per_payer_usd`; `ready` requires `title_visits_30d >= min_title_visits` and the India scenario at or above `burn_multiple * monthly_burn_usd`. State in the output caption: `Counts are events and members, not visitors. Anonymous visitors are not counted, so projections are conservative.` The command is read-only.
- [ ] **Step 4: Seed `contracts/pass-economics.json`** with the spec values: `india.conversion 0.014`, `west.conversion 0.023`, `india.net_monthly_per_payer_usd` 0.95, `west.net_monthly_per_payer_usd` 3.05, `monthly_burn_usd: null`, each with a `source` string naming design section 10 and marking it an assumption.
- [ ] **Step 5: Run** tests (expected PASS) and commit `ops: pass_readiness report on funnel counters and stated assumptions`.

---

### Task 7: Installable web app

**Files:**
- Modify: `static/maison/icons/site.webmanifest` (and any static-files manifest hashing that lists it)
- Modify: `templates/web/base.html` (theme-color meta only if it differs), `templates/web/_footer*.html` or the footer partial that `site_footer` renders
- Create: `client/install.ts`, `client/install.test.ts`; modify `client/shell.ts`
- Modify: `static/maison/bf/bf.css` (button style using existing `bf-btn` tokens)
- Test: `web/test_install_manifest.py`, client test

**Interfaces:**
- Consumes: existing `maison-sw.js` service worker and icons `icon-192.png`, `icon-512.png`.
- Produces: manifest with `id "/en/"`, `scope "/"`, `start_url "/en/?utm_source=app&utm_medium=pwa"`, `display "standalone"`, `background_color` and `theme_color` `#FBF6EC`, icons 192 and 512 (purpose `any`, plus a maskable entry only if a maskable file is added), and a footer button `Install the app` that appears only after `beforeinstallprompt`, plus iOS text `On iPhone, tap Share, then Add to Home Screen.` shown only in iOS Safari when not installed.

- [ ] **Step 1: Write failing tests:** `test_manifest_is_standalone_and_has_192_and_512` (parse the JSON, assert keys and that each icon file exists under `static/maison/icons`); `test_manifest_start_url_carries_attribution`; client `install: button hidden until beforeinstallprompt`; `install: second tap while prompt open is ignored`; `install: appinstalled hides the button`; `install: ios hint shown only on iOS Safari not standalone`.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** the manifest edit and `client/install.ts` (capture the event, `preventDefault`, show the button, call `prompt()` once, clear on `appinstalled`). No inline code, English copy only, keyboard-focusable, header height unchanged.
- [ ] **Step 4: Run** `manage.py test web.test_install_manifest web.test_english_interface web.test_site_quality`, `npm run typecheck && npm test && npm run build` (expected PASS). Screenshot the footer at 1280 and 390 px widths to `/tmp` and confirm visually that nothing overflows.
- [ ] **Step 5: Commit** `feat: installable web app manifest and install button`.

---

### Task 8: Serial parts feasibility note (no code)

**Files:**
- Create: `docs/superpowers/specs/2026-12-03-serial-release-feasibility.md`

**Interfaces:**
- Produces: a one-page note the owner can approve or reject; it changes no behaviour.

- [ ] **Step 1: Read** `library/models.py` (`EditionRevision.scheduled_for`, `published_at`), the activation flow in `docs/SCHEDULED_ACTIVATION_ACCEPTANCE.md`, how `templates/web/play.html` and `client/player*.tsx` list parts, and how access is decided (`access_policy`).
- [ ] **Step 2: Write the note** with these exact headings: `What exists`, `What a weekly part release needs`, `Options` (at least: A, release each part as its own scheduled edition; B, add per-part availability dates to one edition; C, announce parts as a calendar while publishing the whole title), each with files touched, migration need, risk to the six-region clearance and rough size, and `Recommendation`. State plainly which option changes the approved data model.
- [ ] **Step 3: Commit** `docs: serial release feasibility`. Do not start any option; owner approval of the note is the gate.

---

### Task 9: Growth documents (competitor monitoring, YouTube evaluation)

**Files:**
- Create: `docs/competitor-intel/README.md`
- Create: `docs/YOUTUBE_EVALUATION.md`

**Interfaces:**
- Produces: a repeatable monthly competitor procedure and a go or no-go checklist the owner decides on.

- [ ] **Step 1: README:** list the nine baseline rows by name, the exact public pages to re-check monthly, the rule that every value carries URL, date and confidence, the diff procedure against `2026-12-03-baseline.md` (copy to `YYYY-MM-DD-snapshot.md`, mark each changed row), and the escalation rule: a price move of 20% or more, a new Bengali catalogue count, or a new AI-narration platform policy goes to the owner within the same day's report.
- [ ] **Step 2: Research** by web search, citing URLs and dates: YouTube Partner Programme eligibility thresholds, YouTube's policy on AI-generated or inauthentic content and its disclosure rules for altered or synthetic content, and Shorts monetisation rules.
- [ ] **Step 3: YouTube document** with headings `Facts checked (with sources)`, `What we would publish` (Shorts trailers and full films, always with the AI disclosure and a UTM link), `Risks`, `What needs the owner` (channel creation, any posting, any monetisation application), and `Not verified`. It authorises nothing.
- [ ] **Step 4: Commit** `docs: competitor monitoring procedure and YouTube evaluation`.

---

### Task 10: Integration check and status

**Files:**
- Modify: `docs/IMPLEMENTATION_STATUS.md` (a dated section listing what shipped and what is still owner-gated)
- Modify: `docs/superpowers/specs/2026-12-03-pipeline-scale-and-behaviour-design.md` (Status line)
- Test: `integration_tests/test_pass_interest_journey.py`

- [ ] **Step 1: Write the journey test** with the real browser (as `integration_tests/test_read_listen.py` does): sign in as a test member, open the Pass page, answer the prompt, reload and see the saved choice, confirm `Free` and the struck-through amounts remain, and confirm the funnel counters received `pass_prompt_shown` without storing any identifier.
- [ ] **Step 2: Run** the whole suite: `manage.py test web accounts core operations --parallel 1` per task databases, `integration_tests`, `npm run typecheck && npm test && npm run build`, the full `eav` suite, `diff -rq` mirror check, `makemigrations --check --dry-run`. Expected: all pass; record counts in the status doc.
- [ ] **Step 3: Update the status doc and the design Status line** to say: pipeline report and gate shipped; counters and prompt shipped; serial release, YouTube and any Pass price change remain owner-gated; free access unchanged.
- [ ] **Step 4: Commit** `docs: status for pipeline scale and behaviour work`, then push `claude/beautiful-brown-f1d8lp` with retry.
