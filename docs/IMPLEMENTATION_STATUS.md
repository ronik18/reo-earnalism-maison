# Maison implementation milestone

**Latest validation,18November2026:** five migrations applied to dedicated Neon (43total/0pending); actual draft-book/R2/browser journey passes after fixing private staff Finished projection. Approved current54-file release is uploaded/verified. See the [central checklist](PENDING_VALIDATIONS.md) for evidence and remaining card/HTTPS/CDN/DNS/device/provider dependencies. Book draft and legacy state are preserved.

**Remaining P0 backend update,18November2026:** Series persistence/admin, bounded territory-aware cursor pagination, existing-agreement pending cancellation/revocation and owned immutable invoice artifacts are implemented. See the [consolidated validation register](PENDING_VALIDATIONS.md) for the exact source scope, five local migrations, provider gates and deployment dependencies. Main promotion requires exact-head qualification CI; source completion does not establish production/provider acceptance.

**P0 frontend integration,18November2026:** root integrated the owner-authorized frontend lane against3fdd742, including onboarding/member Home, collections/Series, gated Video, owned Checkout, preview/format dialogs, recovery states and premium gold artwork. Desktop/mobile-width Chromium evidence is retained in [frontend browser validation](evidence/frontend-browser-validation.json).The initial185 combined backend tests and26 frontend tests/typecheck/build pass; final source CI will additionally cover the database-outage regression. a separate failed-database regression validates the database-independent500page. Physical devices/Safari, real media/payment/Series data and backend pagination remain pending in the central register. Updated static release54files/7,258,380bytes is prepared locally only; the previously uploaded45-file release remains unchanged.

**Pending acceptance checks:** use the [central pending validation register](PENDING_VALIDATIONS.md) for provider, CDN HIT/MISS/purge, email, device and final release dependencies. Earlier milestone gaps below are historical; close items only with actual evidence.


**Latest update,18November2026:** [Neon validation and parallel handoff](NEON_VALIDATION_HANDOFF.md) supersedes the implementation-status paragraphs below where noted. React/TypeScript islands and provider adapter source now exist; the actual protected Selfish Giant journey passes against migrated Neon PostgreSQL18.7. Public release/provider/device qualifications remain open. The17November register below is retained as historical milestone evidence.

17 November 2026. All21 audit findings have a specific resolution. This closes the original proposed-contract/code gaps for the local first slice; it does not certify external providers or the full P0 product.

Four lanes ran in parallel; root Integration owns final contracts, combined tests and commits. The existing platform remains unchanged. No paid resources, customer migration, commercial publication or cutover occurred.

| Lane | Implemented local scope |
| --- | --- |
| A | Accounts, reset/device revocation, durable receipts/outbox, Reader state, Saved/Lists/Finished |
| B | Bilingual SSR discovery/auth/Reader/Vault/learning, fonts/logo/art, real browser mutations |
| C | Original EN/BN packets, rights/revision/package guards, upload adapter, learning and local billing state machines |
| D | PostgreSQL/runtime integration, contracts, concurrency/journey tests, backup/restore, packaging and evidence |

**73 tests pass on real PostgreSQL17 in both Python3.12 and the pinned Python3.13 container.** A local backup/restore compared all49 tables successfully.

The first technical journey passes: bounded guest preview -> signup -> queued local verification delivery -> explicit confirmation -> sign-in -> full Reader -> signed package/hash verification -> first progress v0/v1 -> replay/conflict -> annotation -> independent completion -> Vault -> resume -> logout denial. Original test-only editions are used; no commercial-launch-title clearance is inferred.

The full reference SQL executes in a separate audit database; its table count is taken from the SQL itself and recorded in `docs/evidence/contract-postgresql.json`. Actual application migrations own a different set of database tables, including framework tables. The two describe different scopes; they are not a claim of full ORM parity.

The target remains one Django application, PostgreSQL and direct object delivery. The local first slice currently uses dependency-free JavaScript. This is a known gap against the approved React/TypeScript islands, not an approved substitution; see APPROVED_BASELINE.md. Real R2/CDN/Stream, email/merchant adapters, trusted production territory, offline devices, production restore/failover/load and commercial launch content remain pending. Mobile emulation did not produce reliable acceptance evidence; physical/mobile and assistive-technology checks stay open.

## Finding resolution register

| ID | Resolution | Local evidence | Remaining qualification |
| --- | --- | --- | --- |
| C01 | Explicit default-deny per-format access/download policy; independent rights/member/territory checks; exact-revision free authorization. | `library/tests.py; billing/tests.py` | R2/offline licensing and real cleared launch rights remain unqualified. |
| C02 | Persisted aggregate versions and CAS/receipt transitions; frozen revisions and financial snapshots reject bypasses. | `library/tests.py; reader/tests.py; billing/tests.py` | Full later-module ORM/API parity remains part of implementation. |
| C03 | UI/API/SQL use gold, mint, rose and lavender; unsupported colors rejected. | `reader/tests.py; contracts/openapi.yaml` | Separate release acceptance. |
| C04 | Explicit input-to-asset mapping, private nondeliverable raw sources and staff-only upload lifecycle; narrowly scoped PUT CORS. | `library/tests.py; library/fixtures/r2_cors_policies.json` | Real R2 CORS/PUT/multipart acceptance remains pending. |
| C05 | Refund proposal may reduce once at requested-to-approved, then freezes; payment lock and aggregate capture ceiling enforced by PostgreSQL. | `billing/tests.py; docs/evidence/contract-postgresql.json` | Real merchant refund submission/reconciliation remains disabled. |
| C06 | Actor-scoped input-hash receipts plus durable financial/outbox keys; unchanged concurrent/replayed mutations converge. | `reader/tests.py; library/tests.py; billing/tests.py` | Provider-side and offline-license adapters still require acceptance. |
| C07 | Verified late capture records captured money, refund_pending and one durable reconciliation obligation; no entitlement is granted. | `billing/tests.py` | Synthetic local provider facts only; real payments remain disabled. |
| C08 | Password reset revokes all prior sessions/devices and unused action tokens; fresh sign-in required. | `accounts/tests.py` | Configured external sender acceptance remains pending. |
| C09 | Executable flags are booleans with separate activation metadata; optional providers disabled and bad settings rejected. | `operations/tests.py; config/settings.py; contracts/runtime-config.json` | Enabled provider profiles are not qualified. |
| C10 | Completion is independently persisted/versioned; seek does not finish; explicit finish/unfinish and Vault.finished projection. | `reader/tests.py; web/tests.py; integration_tests/test_first_journey.py` | Separate release acceptance. |
| C11 | Absent v0 writes create final v1 atomically; actual concurrent PostgreSQL writes yield one write and one conflict/replay. | `reader/tests.py:ProgressConcurrencyTests` | Separate release acceptance. |
| C12 | Interrupted sync returns whole-batch503; stable IDs replay committed receipts without duplicating effects. | `reader/tests.py` | Real offline-device synchronization remains disabled/unqualified. |
| C13 | Revision-scoped verified copies retain distinct locators, byte accounting and fresh text-package identities. | `library/tests.py` | R2 server-side copy/retention cost measurements pending. |
| C14 | Known rights expiry caps public freshness and private grant expiry; no stale extension past clearance. | `library/tests.py; contracts/cache-policy.json` | Actual CDN cache/purge/clock behavior remains pending. |
| C15 | Gunicorn gthread timeout explicitly means worker heartbeat; provider/query/body/handler budgets are separately specified. | `Dockerfile; contracts/runtime-config.json; contracts/LLD.md` | Saturation, real adapter timeouts and resilience/load qualification remain pending. |
| U01 | P0 S18 includes real SDE question/model answer/rubric and semantic server-graded quiz; deferred S19 does not hide its destination. | `learning/tests.py; web/tests.py` | Editorial acceptance of actual launch learning content pending. |
| U02 | Saved, Lists and Finished are distinct actual server-backed Vault destinations; unavailable downloads are labeled truthfully. | `web/tests.py; reader/tests.py` | Offline downloads remain disabled. |
| U03 | Complete EN/BN first-slice UI catalogue; interface locale preserves edition UUID, script/fonts and reading state. | `web/tests.py; docs/evidence/bengali-reader-desktop.jpg` | Native Bengali editorial, physical device and complete P0 review pending. |
| U04 | Real password/register/confirmation/recovery routes preserve safe content return paths; GET does not consume action links. | `accounts/tests.py; web/tests.py; integration_tests/test_first_journey.py` | External sender delivery qualification pending. |
| U05 | Reader font/size/leading/margins/alignment/theme/layout and search/saved-filter preferences persist; six accepted Houses align across UI/API. | `web/tests.py; accounts/tests.py; contracts/openapi.yaml` | Full cross-device typography/device acceptance pending. |
| U06 | Semantic native quiz radios, fieldset labels, keyboard/focus controls, reduced-motion preference and nonfake results. | `web/tests.py; templates/web/quiz.html; static/maison/style.css` | Physical iOS/Android, screen-reader and full accessibility acceptance remain pending. |

## 3 December 2026: pipeline scale and data-first behaviour

Shipped on branch `claude/beautiful-brown-f1d8lp`: the ElevenLabs allowance read from `rates.json` (441,650 credits), first-party daily funnel counters (no cookie, no personal data) with a staff report, the `demand_gate` and `pass_readiness` commands, `eav plan-month`, the member-only Pass-interest question with counted prompt events, and the installable web app. Still owner-gated: serial release, YouTube posting and any Pass price change. Free access is unchanged; no spending, publication or cutover was done.

Local evidence (PostgreSQL 16 container): `web accounts core` 794 tests OK (51 skipped); `integration_tests` 20 OK; client typecheck, 177 tests and build OK; `makemigrations --check` clean; eav `test_monthplan`, `test_eleven`, `test_budget` OK (the full eav suite and `test_cli` exceed 15 minutes here and were not completed). `operations library billing learning reader` ran 1,454 tests with 3 environment-only failures: two assert PostgreSQL 17 or 18 (this container has 16) and one needs the superuser right to set `session_replication_role`. Not run: real-browser and device checks of the beacon, install prompt and iOS hint; Bengali copy for the Pass question is a draft that needs native review.

## 22 December 2026: Thread and Tongues, built beside the present design

Built on branch `claude/hopeful-dijkstra-v18fjf`: the Thread and Tongues design (`docs/superpowers/specs/2026-12-22-thread-and-tongues-design.md`) for every reader-facing page family: home, library, book, reader, play page, Pass, Learn, sign-in, vault and account, contact and the legal pages, offline, the error pages and the page for closed regions. Checkout, the staff review page and a few smaller pages keep the present layout inside the new header and footer. Its templates are in `templates/web/tt/` and its stylesheets in `static/maison/tt/`.

**Approval.** The owner approved the home page on a desktop screen and its hero, and on 22 December 2026 the twelve inner pages and the phone layouts of every page ("Approve all pages"), after a PDF of 19 pages of the built site (desktop beside phone, test books, motion off). This is approval of the look, not of the switch.

**Production serves this design since 23 December 2026 (`MAISON_DESIGN=tt`), on the owner's instruction** (`docs/evidence/release-20261223-thread-and-tongues.md`). `bf` is still the code's default and remains in place: setting it back and redeploying restores the present design. Under `tt` the service worker also keeps the offline page's look without a network.

Checked locally: `web/test_tt_*.py`, with the design-independent suites run again under the new design (`web/test_tt_rerun.py`), and `e2e/local/run-tt-pages.sh`, a Chromium pass over every page at 1440, 390 and 320 pixels: no sideways scrolling, console errors or policy reports, no axe violations at WCAG 2.2 AA, 120-character titles, narration that plays on from page to page, and the offline page with the network cut. The full suite (PostgreSQL 16 container) ran 3,092 tests with 55 skipped and 3 environment-only failures: two assert PostgreSQL 17 or 18, and one needs the Python Playwright package, which is not installed here. The skips include the Python browser tests, for the same reason. That full run was made on the work committed at `4e84e1aa`, before the fix commits `9dd1c2ba` and `0066bb18` and the merge of main; it has not been repeated since. On the merged head `ce588d30` the `web` suite ran 936 tests, OK.

**Not verified:** real phones, Safari, Firefox, a screen with a safe-area inset (a notch or a home bar), and the running pages as the owner would see them (the approval was given on screenshots). A runner for physical-device checks now exists in `e2e/device/` (only its self-test in an emulated phone window and its pass/fail rules have run); no physical device has been tested.

**Done since, on 22 December 2026:** Chromium tests of the home page's shelf and feature pages and of the header menu (`integration_tests/test_tt_scripts.py`); queued and offline notes and offer names and terms now carry the language of their own script (`integration_tests/test_drawn_language.py`); `static/maison/app.js` marks an author line by the server's majority-script rule (`client/app.test.mjs`). The browser tests run in CI's full `manage.py test`; these client changes apply to both designs.

**Social accounts confirmed and filled (22 December 2026).** The owner confirmed the six addresses as recorded in `skills/earnalism-video/references/SOCIAL_BRAND.json` at commit `f116d0cd`; they are in `contracts/social-links.json` with that record. `SOCIAL_BRAND.md` and the profile kit agree with it, so no address is held back. The site shows an address only when the contract's confirmation is complete, has nothing added to it and is not dated in the future and the address is exactly the confirmed account for that network (the six are written in `web/social.py`); the tests also hold the contract to `SOCIAL_BRAND.json`. Each link tells a screen reader that it opens a new tab, with no visible change; the interface is served in English only, so the Bengali wording is kept but not shown. Chromium tests at 1440 and 390 pixels (`integration_tests/test_tt_social.py`) find all six in the follow strip, the home page section and the footer, reachable by keyboard, each at least 44 by 44 pixels. The `bf` design shows none. Destinations, read through vidIQ on 23 December 2026: the YouTube handle resolves to the channel ID the project records as confirmed by the owner on 26 November 2026 (`docs/OWNER_TASKS.md`), and the Instagram profile links to theearnalism.com. Facebook, X, LinkedIn and Threads were not opened. No social account was changed.

**Open after the switch** (the owner switched with these undone):

- A check on a real phone of the on-screen keyboard with a focused field, and of a safe-area inset.
- **Decided, 23 December (owner: "Hide the strip there"):** on a phone held sideways (touch, landscape, at most 500px high) the sticky follow strip is left out, which gives the page its 60px back while audio plays; the six links stay in the home page's follow section and in every footer. Before this, 120px of a 360px window were left for the page. The boards draw no sideways phone; this is the owner's addition to the design.
- **Three faults found on the live site, 23 December (Codex test at the owner's request, Chromium, WebKit and Firefox on a Mac), fixed:** standing book covers were blank oblongs in WebKit, Safari's engine, because the back board was painted over the picture; the app manifest was linked from the asset host, which the security policy refuses and whose origin voids the start page, so no browser offered to install the site (it is now served at `/site.webmanifest`); and the follow strip did not step aside on the audio page. The earlier browser checks were Chromium only, and CI still is: WebKit is checked by hand. No real phone has been used.
- **Decided, 23 December (owner: the strip beside the follow section "look[s] redundant"):** the strip slides away while all six of its links can be seen further down, in the home page's follow section or in any page's footer, clear of the tab bar and mini player; it comes back as soon as one of them is cut off. It stays at the top of a page and while the keyboard is in it.

## Next integration action

The Selfish Giant is now imported in draft with retained cover/browser evidence and named-country rights; see SELFISH_GIANT_HANDOFF.md. Continue the approved LLD sequence and close the baseline/provider/device gaps before production activation. Retain the existing platform throughout qualification and cutover.
