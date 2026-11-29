# Claude Security results

- Scanned: `https://github.com/ronik18/reo-earnalism-maison`
- Mode: Scan codebase
- Commit: `2a765823a394b57cc52674f8bcd98faecde6cb1f`
- Branch: `claude/security-analysis-20261128`
- Effort: `medium`
- Report written: `2026-11-29T00:42:44+00:00`
- Researchers: 94 of 94 returned
- Findings: 24 (0 CRITICAL, 0 HIGH, 9 MEDIUM, 15 LOW)
- Verification status: **verified**

## Coverage

This was a whole-repository scan at `medium` effort, with the focus on attack surface. Every stage put its effort into production code an attacker can reach. Test files, fixtures, mocks, generated code and build output were consulted only as background. A separate pass checked the tree, fixtures included, for hard-coded secrets. The scan stopped once when its container restarted and was resumed from the saved results of its finished agents.

**How the run was sized.** The target has 8,538 tracked files. About 32 components were asked for, of roughly 267 files each, and at most 48 would be kept. The inventory returned 28 components. Each one went to its own researcher, who looked for every kind of vulnerability:

- accounts-auth-session
- accounts-google-oauth
- accounts-guardian
- accounts-privacy-retention
- accounts-models-admin
- billing-checkout-webhooks
- billing-subscriptions
- billing-invoices-documents
- billing-refunds-revenue
- library-content-access-core
- library-public-and-staff-api
- library-import-handoff
- library-commands-admin-data
- reader-sync-downloads
- learning
- web-ssr-pages
- web-feeds-redirects-middleware
- platform-core-config (`core`, `config`, `contracts`)
- operations-request-path
- operations-export-backup
- operations-publication-delivery
- operations-intake-commands
- client-frontend-static
- ci-deploy-tooling
- skill-eav-audiovisual
- skill-earnalism-video
- skills-other-scripts
- the files outside the components

Further researchers then read the whole of five runs of neighbouring files where flaws were reported, and followed 60 places that earlier researchers had noted. All 94 researchers that were dispatched returned. The panel took one verification run. No candidate was lost, and none was handed on unverified.

These results include no follow-up of past security fixes, because the scan listed no earlier commit whose message reads like one. If this is a shallow clone, such as a CI checkout of depth 1, scan a clone with its full history.

**Deliberately not examined.**

- `docs`, `plans`, `AGENTS.md`, `DESIGN.md`, `design-qa.md`, `README.md` and `book_import_manifest.json`: prose, design notes, plans and evidence captures, with no executable code.
- `production/audiovisual`: generated wav, png, zip and notebook production outputs. Its request JSON was reviewed as workflow input under ci-deploy-tooling.
- `.agents`: symlinks to `skills/` plus an identical copy of `skills/earnalism-audiovisual`, which was reviewed there.
- `package-lock.json` and `requirements.lock`: generated dependency lockfiles.

**Completeness check.** The workflow checked the inventory against the 54 directories, one or two levels deep, that git tracks. Each of them was scanned at least in part or set aside on purpose. That does not mean every file in the tree was read. The inventory's first answer left `library/management` and `library/migrations` in neither group. That answer was rejected, and the answer that was used accounts for both.

**What the researchers report they did not read.** This is their own account, not a measured fact.

- **Background areas.** Researchers left these unread or read them only in part:
  - test files across `accounts`, `billing`, `reader`, `learning`, `core`, `operations`, `client` and the skills
  - generated migrations (`billing/migrations`, `reader/migrations`, `learning/migrations`, `core/migrations`), which were searched for RunPython, RunSQL or secrets rather than read line by line
  - font, image and stylesheet binaries under `billing/fonts` and `static/maison`
  - the vendored code in `skills/earnalism-video/software/vendor`
  - design documents under `contracts`
- **The django-allauth library.** Its source is not in the tree, so the Google OAuth researcher reasoned about its state and token handling from the pinned version 65.22.1 rather than reading it.
- **skill-earnalism-video.** Most composition folders (`tides*`, `rainbow`, `series_trailer`, `diwali_v5`, `wan22`, `sky_colour`, `condensation` and `thermal_touch`, apart from a few files) and most of the top-level scripts were covered only by targeted searches for subprocess, archive, network, HTML and credential patterns.
- **skill-eav-audiovisual.** `cast.py`, `expressive.py`, `retouch.py`, `text.py` and `narration_join.py` were not read. `film.py`, `mix.py`, `preview.py`, `qc.py`, `reel.py`, `scenes.py` and `voice.py` were only searched. `cli.py` was read in large parts, not whole.
- **Large shared modules.** Several were read only in the sections each component needed: `web/views.py`, `library/services.py`, `operations/middleware.py`, `operations/cache.py`, `contracts/openapi.yaml` and `accounts/services.py`.
- **`library/intake`.** Per-title source, manifest and cover data. Only a sample was opened.

Checked against the tracked files inside the components, the accounts cover 1,097 files:

- 402 were read to a conclusion.
- 461 lie under a path that a researcher declared not reached.
- No researcher accounted for 234 at all.

Most of the 234 are documentation, reference and asset files under `skills/earnalism-video` (its SKILL.md, CHANGELOG.md, references/*.md and assets) and empty package markers. The first of them are:

- `billing/management/__init__.py`
- `billing/management/commands/__init__.py`
- `learning/management/__init__.py`
- `learning/management/commands/__init__.py`
- `skills/earnalism-audiovisual/software/eav/__init__.py`
- `skills/earnalism-video/ACTION_ITEMS.md`
- `skills/earnalism-video/CHANGELOG.md`
- `skills/earnalism-video/COVERAGE.md`
- `skills/earnalism-video/SKILL.md`
- `skills/earnalism-video/assets/social-profile-icon.jpg`
- `skills/earnalism-video/references/AUDIENCE_AND_DISTRIBUTION.md`
- `skills/earnalism-video/references/AUDIOBOOK_VISUALS.md`

The remaining 7,441 files lie outside every component. They are the deliberately skipped areas named above, plus root files that no component claims.

From the scan's records:

- No follow-up researcher was sent to 31 of the places that researchers noted as possible flaws. The scan follows up at most 60, the gravest first, and nothing that its last research stage notes. Where, the gravest first: accounts/services.py:245, operations/security_log_archive.py:151, skills/earnalism-audiovisual/software/eav/modal_run.py:396, skills/earnalism-audiovisual/software/eav/modal_run.py:402, skills/earnalism-audiovisual/software/eav/cli.py:2152, skills/earnalism-audiovisual/software/eav/modal_requests.py:168, skills/earnalism-video/software/studio.py:312, skills/earnalism-video/software/studio.py:419, skills/earnalism-video/software/studio.py:433, skills/earnalism-audiobook-go-live/references/open-window-handoff.md:4, skills/earnalism-audiobook-score/references/audiobook_background_score.md:51, skills/earnalism-audiobook-go-live/references/voice-qualification-20261121.md:5, skills/earnalism-covers/scripts/prepare_pair.py:29, accounts/enrollment.py:69, accounts/guardian.py:128, accounts/services.py:192, accounts/google.py:119, accounts/views.py:324, web/views.py:241, web/views.py:615, and 11 more. For a closer look, run a new scan of that code alone.
- No reader for the whole run was sent to 2 of the runs of neighbouring files at which a flaw of MEDIUM or higher was reported. The scan takes up at most 40 such runs in each of its two later research stages, those with the most such flaws first, and none that only its last stage's reports point to. Where each starts, the most flaws first: client/queue.ts, contracts/payload-examples.json.

## Findings

### F1 — Django admin login authenticates passwords without any rate limit, bypassing the login throttles (MEDIUM, confidence high)

**Impact.** Unbounded online guessing of staff passwords leads to a staff session. That gives member-level access to the staff account, access to staff routes not covered by MFA, and full admin for staff who have not enrolled MFA.

**Where.** `accounts/admin_forms.py:20` in `PasswordPurposeAdminAuthenticationForm.clean` — CWE-307

**What.** An anonymous internet user POSTs email and password to /admin/login/. That path is exempt from StaffMFAMiddleware (accounts/middleware.py:51). AdminAuthenticationForm.clean calls authenticate() with no check_rate. MemberRateLimitMiddleware only throttles contract paths under /api/v1 and the SSR aliases /(en\|bn)/(sign-in\|...)/ (core/rate_limits.py:23, 30). The per-email login throttle exists only in accounts.services.login_member, which the admin form never calls. I searched the repository for another throttle on admin/login and found none. Rate limiting at the edge (Cloudflare) cannot be seen from the code.

**Exploit scenario.** An attacker fetches /admin/login/ for a CSRF token, then sends unlimited POSTs with a known staff email and a list of leaked or likely passwords. A staff account's correct password logs in (a non-staff account gets the same error as a wrong password). The resulting staff session works on routes outside the MFA gate. It can also enroll a TOTP device for any staff account that has none yet (mfa.enroll only needs the fresh login timestamp).

**Preconditions.**

- Attacker knows or guesses a staff email address
- The staff password is in a guessable or leaked set (validators enforce 12+ characters and reject common passwords)

**Fix (not verified).** Apply the same per-identifier and per-IP check_rate buckets used by login_member inside the admin authentication form before calling authenticate(), or add /admin/login/ POST to the public authentication rate policy.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F2 — Global per-email login bucket lets an anonymous attacker lock any member out of password sign-in (MEDIUM, confidence high)

**Impact.** A chosen member, staff included, cannot sign in for as long as the attacker keeps sending 5 requests every 15 minutes. With more IPs the attacker can lock out many accounts.

**Where.** `accounts/services.py:244` in `login_member` — CWE-645

**What.** Source: the email field of an anonymous POST to /api/v1/auth/login (or the SSR form /en/sign-in/). Sink: check_rate('login',email,5,900), keyed only on the victim's normalized email and incremented before the password is checked. The 6th attempt in a 900-second window returns 429 whoever sends it. The middleware in core/rate_limits.py limits per email+IP (5/900s) and per IP (30/hour), so one attacker IP can send 5 attempts each window (20/hour), which stays under both limits and fills the victim's global bucket. The victim's correct password is then refused. Email-link and Google sign-in are off by default (FEATURES flags default False in config/settings.py:351-355), so password login is the only sign-in path left. Password reset does not clear the bucket.

**Exploit scenario.** The attacker knows `victim@example.com`. At the start of each 15-minute window they fetch a CSRF token from GET /api/v1/session and POST five wrong passwords for that email to /api/v1/auth/login. Every sign-in attempt by the victim in that window gets 429 rate_limited.

**Preconditions.**

- Attacker knows the victim's email address
- Request comes through the edge from a service territory (IN by default)

**Fix (not verified).** Do not key a hard lockout on the email alone. Key the global bucket on email plus client network, add progressive delays or a CAPTCHA instead of a hard block, and do not count successful logins. Alternatively, let a verified email action clear the bucket.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F3 — Anonymous support contact form has no IP throttle, so it can flood the shared outbox and SMTP sender (MEDIUM, confidence high)

**Impact.** Password-reset, verification and sign-in emails, and payment and refund reconciliation jobs, are delayed past their token lifetimes or blocked for all users. The support mailbox is also flooded with spam.

**Where.** `accounts/views.py:325` in `contact` — CWE-770

**Also reached at.** Each finding below can have a fix and preconditions of its own, and nothing has checked them against this finding's. The flaw can affect you if the preconditions of any one of them fit you.

- F25 — `accounts/views.py:327` — CWE-770, MEDIUM: Anonymous support form enqueues unlimited outbox mail jobs; rate limit keyed only on the attacker-chosen email
    - Fix (not verified): Enforce the contract's contact policy in code: rate-limit by the trusted client IP (request.trusted_client_ip) plus a normalized-email HMAC, and add a global cap. Validate order_id as a short string or UUID. Consider a separate queue, or a lower priority, for contact_support jobs so they cannot starve security and payment jobs.
    - Preconditions: SUPPORT_EMAIL is configured (production intake returns 503 without it); No edge rate limit outside the repository blocks the request volume

**What.** Source: anonymous JSON POST to /api/v1/contact. Sink: each accepted request creates a contact_support OutboxJob, which sends an SMTP message to SUPPORT_EMAIL through the shared sender (accounts/services.py:331-336, accounts/email_delivery.py submit_message). The only limit is 5/hour per submitted email, and the attacker picks that value. The contract's IP-scoped 'contact' policy is never applied, because MemberRateLimitMiddleware.\_operations (core/rate_limits.py:23) builds rules only for member policies and for /auth/ public-auth policies. The worker drains at most 25 jobs per minute from one FIFO queue (core/jobs.py:25; deployment/maintenance.render.yaml runs --batch-size 25 every minute). A flood therefore pushes back email_action jobs (password reset links live 30 minutes, magic links 10 minutes) and payment reconciliation for every user, and it can use up the mailbox's daily sending quota. Edge rate limiting at Cloudflare is not visible in the repository, and I could not confirm the provider quota without running anything.

**Exploit scenario.** A script gets a CSRF cookie from GET /api/v1/session, then sends thousands of POSTs to /api/v1/contact, each with a fresh `random@domain` email and a 10-character message. Each one queues an outbox job. The per-minute worker falls hours behind, and real users' password-reset emails arrive after their links expire.

**Preconditions.**

- SUPPORT_EMAIL configured in production (listed in deployment/maintenance.render.yaml)
- Request comes through the edge from a service territory (IN by default)

**Fix (not verified).** Apply an IP-scoped limit to /api/v1/contact, for example by adding 'contact' (and other public policies) to the middleware rule set. Cap the queued contact_support backlog. Process security email jobs in their own queue or with priority, so bulk jobs cannot starve them.

**Verification.** 2 of 2 verifiers confirmed the flaw. F3: confidence raised from medium to high, the confidence of F25, listed under it.

### F4 — Staff MFA gate skips the server-rendered staff review route, so a password-only staff session can approve or reject review items (MEDIUM, confidence high)

**Impact.** The second factor is bypassed for a privileged integrity action. Someone holding only a staff password can approve rights clearances and content for publication, or reject legitimate items. They can also view queued review covers.

**Where.** `accounts/middleware.py:50` in `StaffMFAMiddleware.__call__` — CWE-288

**Also reached at.** Each finding below can have a fix and preconditions of its own, and nothing has checked them against this finding's. The flaw can affect you if the preconditions of any one of them fit you.

- F26 — `web/views.py:672` — CWE-308, MEDIUM: SSR staff review page approves rights clearances and posts without the staff MFA that production requires
    - Fix (not verified): Require MFA in staff_review, staff_review_cover and operations.review.decide: when STAFF_MFA_REQUIRED is set, reject if staff_mfa_verified is false or verified_device(request) is None. Better, make StaffMFAMiddleware match every staff route, including /(en\|bn)/staff/, using an allow-list of privileged URL names instead of string prefixes.
    - Preconditions: Attacker holds the password of a staff account with operations.decide_review; Production mode (STAFF_MFA_REQUIRED true)
- F28 — `web/views.py:665` — CWE-308, MEDIUM: Staff review page approves publication and social-post items without the staff MFA that other privileged staff actions require
    - Fix (not verified): Require request.user.staff_mfa_verified in staff_review and staff_review_cover (and in review.decide) whenever STAFF_MFA_REQUIRED is set, or add '/en/staff/' to the privileged prefixes in StaffMFAMiddleware.
    - Preconditions: Production mode with STAFF_MFA_REQUIRED true; Attacker holds the password or session of a verified staff account that has operations.decide_review; Pending ReviewItems exist
- F38 — `web/views.py:641` — CWE-306, LOW: SSR staff review cover route serves unpublished draft cover images without the staff MFA that production requires
    - Fix (not verified): Require request.user.staff_mfa_verified in \_require_reviewer when STAFF_MFA_REQUIRED. A better fix is to extend StaffMFAMiddleware's privileged prefixes to cover /&lt;locale>/staff/.
    - Preconditions: Attacker holds a staff account password with operations.decide_review; Production setting STAFF_MFA_REQUIRED is on (default when not LOCAL); Item UUIDs are known (they are listed on the staff review page, which also lacks MFA)

**What.** StaffMFAMiddleware only treats /api/v1/staff/ and /admin/ as privileged. web/urls.py also routes '&lt;locale>/staff/review/' to web.views.staff_review. That view (web/views.py:672) checks is_staff, is_verified and operations.decide_review, then calls operations.review.decide (operations/review.py:196). Neither checks staff_mfa_verified or verified_device. Other staff gates do check MFA, for example library/services.py:129 and billing/subscriptions.py:166. A staff session created with a password alone (POST /api/v1/auth/login or /admin/login/) passes DeviceSessionMiddleware and StaffMFAMiddleware on /en/staff/review/. I checked web/middleware.py and operations/middleware.py: neither adds an MFA check on that path.

**Exploit scenario.** An attacker gets a reviewer's password through phishing, reuse, or guessing at the unthrottled /admin/login/, but not the TOTP device. They sign in at /en/sign-in/ and open /en/staff/review/. There they POST approval of pending rights-clearance, edition, cover or social-post items. publish_cleared_editions then accepts those approvals as owner review.

**Preconditions.**

- Production mode (STAFF_MFA_REQUIRED true)
- Attacker holds the password of a staff account with operations.decide_review, but not its TOTP

**Fix (not verified).** Enforce staff MFA by permission, not by path prefix. Require request.user.staff_mfa_verified in web.views.staff_review, staff_review_cover and operations.review.decide, or add every '/&lt;locale>/staff/' route to the privileged set in StaffMFAMiddleware.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F5 — Password-reset and verification APIs check return_path only for existing accounts, so a 422 vs 202 response reveals whether an account exists (MEDIUM, confidence high)

**Impact.** Anyone can reliably check whether an email has a member account on the platform, and whether that account is still unverified. This user enumeration helps phishing, credential stuffing and targeting of unverified accounts.

**Where.** `accounts/services.py:93` in `_create_action` — CWE-204

**What.** The JSON API passes the attacker's `return_path` straight to request_password_reset and request_email_verification. Those functions check it with safe_return_path only inside \_create_action, and \_create_action runs only when the email belongs to an active account (for verification, an active unverified one). A bad return_path such as "//x" or "/api/" therefore gets a 422 `invalid_return_path` problem when the account exists, and the generic 202 when it does not. The contract (contracts/openapi.yaml:721) promises a "Generic202 independent of account existence". request_magic_signin checks return_path before the lookup (line 153), so it does not leak this way. The SSR form at web/views.py:419 cleans the value with safe_return first, so only the JSON API leaks.

**Exploit scenario.** An attacker gets a CSRF token from GET /api/v1/session. They then POST {"email":"`target@example.com","return_path":"//x`"} to /api/v1/auth/password-resets/request. A 422 with code invalid_return_path means `target@example.com` is a registered active member; a 202 means it is not. The same request to email-verifications tells them whether the account is still unverified, which helps them pick targets for pre-registration attacks. Using several IPs, they can check lists of emails without any token or email ever being sent.

**Preconditions.**

- Anonymous network access to /api/v1/auth/password-resets/request or /api/v1/auth/email-verifications/request
- A CSRF token, which anyone can get from GET /api/v1/session
- Per-IP limit of 20 email_action requests per hour (core/rate_limits.py:67) and 3 per email per 15 minutes; one request per email is enough

**Fix (not verified).** Call safe_return_path(return_path) once in request_password_reset and request_email_verification before the rate check and user lookup, as request_magic_signin already does. That way an invalid value is rejected the same way whether or not the account exists. Or replace an invalid return_path with a fixed default instead of raising an error.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F6 — Magic-link sign-in verifies a pre-registered unverified account but keeps the registrant's password, enabling pre-account takeover (MEDIUM, confidence medium)

**Impact.** The attacker takes over the victim's account persistently: all of the victim's personal data, reading data and purchases, plus actions taken as the victim.

**Where.** `accounts/services.py:167` in `confirm_magic_signin` — CWE-287

**What.** An anonymous attacker calls POST /api/v1/auth/register with the victim's email and a password of the attacker's choosing, which creates an unverified account (register_member). Later the victim tries to sign up and silently gets the same 'delivery_pending' answer with no email, or simply uses 'email me a sign-in link'. request_magic_signin selects users by is_active only, not is_verified. confirm_magic_signin then sets is_verified=True and logs the victim in. It does not clear the existing password, bump session_epoch or require a reset. Once is_verified is true, login_member (services.py:247) accepts the attacker's original password. Google sign-in refuses to auto-link an existing email (google.py:157), which pushes such victims toward the magic link or a reset. Only a reset evicts the attacker. accounts/test_magic.py:76 confirms that magic sign-in of an unverified user is meant to mark it verified. The flow is gated on FEATURES\['email_link'] (MAISON_EMAIL_LINK, default false), and unverified accounts are eventually purged by retention.

**Exploit scenario.** The attacker registers `victim@example.com` with password P. The victim later requests a sign-in link, confirms it, and starts using the account: reading history, purchases, annotations, profile. The attacker signs in with P at any time and keeps full access. Because each login refreshes the reauthentication timestamp, the attacker can also request a privacy export.

**Preconditions.**

- Email-link sign-in enabled (MAISON_EMAIL_LINK=true)
- The victim has no account yet and later signs in by magic link before retention purges the unverified account

**Fix (not verified).** When a magic link (or email verification) first verifies an account, call set_unusable_password() (or require a password reset), bump session_epoch and revoke other devices. Alternatively, do not issue magic links for unverified accounts.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F7 — Guardian claim plus renewal reveals whether any email address already has an account (MEDIUM, confidence medium)

**Impact.** Anyone who registers can confirm whether a chosen email address has an account on the service. This defeats the uniform acknowledgements that registration, password reset, magic link and the claim itself use to hide account existence, and exposes membership of a reading service that includes minors. Probing an unregistered email also creates a guardian-managed account for that address and sends it a verification email.

**Where.** `accounts/guardian.py:276` in `request_authorization` — CWE-204

**What.** The attacker controls the email in the claim body. claim_account (guardian.py:362) passes it to register_member, which returns None when a User with that email already exists (services.py:107-110). claim_account then saves row.child=None (line 365). For an unused email it creates a new guardian_managed user and binds it. Both cases return the same 202 {'status':'delivery_pending'} (line 370), so the claim response is uniform, as the tests and docs intend. The difference shows on the next call. POST /me/guardian/authorizations with source_authorization_id set to that row reaches line 276. There, `not source.child_id` returns 403 'A bound account relation is required.' when the email was already registered. When the email was new, the check passes, line 279 passes (the new child is guardian_managed), and the call returns 201. I traced every hop by reading the code: json_body allows source_authorization_id; \_own_locked only requires the row to belong to the guardian; \_locks requires an active child, and a just-created child is active. I did not run it, so confidence is MEDIUM.

**Exploit scenario.** A registered user in India re-authenticates, then repeats a loop for each target email. (1) POST /api/v1/me/guardian/authorizations with the IN direct-parent method and declarations, which is authorized at once. (2) POST .../claim-capability to get the token. (3) POST .../claim with X-Guardian-Claim, email=&lt;target>, any valid password and the subject confirmation. (4) POST /api/v1/me/guardian/authorizations with source_authorization_id=&lt;row from step 1>. A 403 'A bound account relation is required.' means the target already has an Earnalism account. A 201 means it did not. The script runs many probes per reauth window.

**Preconditions.**

- Attacker holds any self-registered, email-verified account that is not guardian_managed
- Request comes through the edge with territory IN. The production service is IN-only and the IN direct-parent policy is enabled when not LOCAL (settings.py:262-270)
- Attacker re-authenticates with their own password, which allows a 5-minute require_fresh window

**Fix (not verified).** Make the outcome of a claim on an existing email indistinguishable afterwards. For example, return the same generic response for every source/renewal failure. Alternatively, keep the claimed slot in one 'claim submitted' state and bind the child only after the child verifies the mailbox, so the two cases look the same until then. Also run a dummy password hash on the existing-email path of register_member, so response time does not leak the same fact.

**Verification.** 2 of 3 verifiers confirmed the flaw.

### F8 — Anonymous request flooding permanently stops the security-log archive and the logs are lost once Render's 7-day retention passes (MEDIUM, confidence medium)

**Impact.** An anonymous attacker can stop the 180-day security-log archive (described in docs/SECURITY_LOG_RETENTION_DECISION.md as mandatory CERT-In retention) and make sure request and security events, including those of their own other attacks, are never archived. The loss is permanent once Render's 7-day buffer passes, and recovery needs manual operator changes to checkpoints or code. The database backup stage, which runs first, is not affected.

**Where.** `operations/security_log_archive.py:374` in `SecurityLogs._rows` — CWE-400

**What.** Source: HTTP requests from any anonymous internet user. Each one becomes a Render log line through emit_request_event, and the archive job reads those lines back. Sink: the fixed per-run line, page and byte bounds in \_rows abort the whole window with no partial checkpoint. When a normal-mode run fails inside the first two pieces (\[prev_end-24h, midnight] and the next full UTC day), no checkpoint advances. Every later run then re-reads exactly the same intervals, gets the same count and fails the same way. After 7 days line 500 makes the failure permanent, and the native Render logs for that span expire before they are archived. The repository's own evidence shows a normal 2-day overlap already holds about 36k of the 50k allowed lines (66104 records over 4 days in docs/evidence/security-retention-20261120). It also records that health-check noise alone at 28 lines/min would have exceeded the bound. So a modest flood is enough: a few tens of thousands of requests, under 1 req/s. Steps I could not settle without a run: whether Cloudflare or Render edge rate limiting throttles the flood (direct-to-origin requests rejected by OriginMiddleware are still logged), and the exact live log volume. The archive is enabled only when SECURITY_LOG_ARCHIVE_ENABLED=true. It is off by default in code, but the evidence files show it running in the live export cron.

**Exploit scenario.** The attacker scripts about 50,000 cheap requests over roughly a day, for example GET /x returning 404, or requests sent straight to the onrender.com origin that are rejected with 403. Each produces one earnalism.security.request line. At the 03:00 UTC run, pieces 1 and 2 of the overlap window exceed 50000 lines or 500 pages, so \_rows raises and no checkpoint is written. Each following daily run retries the same fixed start and fails again. After 7 days every run fails with security_log_coverage_gap, and the logs from that period, including the attacker's other probing, have expired from Render without being archived.

**Preconditions.**

- SECURITY_LOG_ARCHIVE_ENABLED=true on the export cron (shown active in the repository's deployment evidence)
- SECURITY_EVENT_LOGGING on (the default when not LOCAL)
- The attacker can send tens of thousands of HTTP requests to the web service within about a day

**Fix (not verified).** Do not let one bound abort a whole window. Commit progress at finer granularity, for example per page cursor or per hourly piece, so a later run resumes where the last one stopped instead of re-reading a fixed start. Make the line, page and byte bounds configurable, or scale them with the window. When the limit is reached, summarise or sample repeated rejected or unmatched request events rather than failing. Alert well before Render's 7-day retention expires.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F9 — Anonymous GET /api/v1/auth/google creates a 14-day database session row on every call with no rate limit (MEDIUM, confidence medium)

**Impact.** Database storage and the performance of the shared session table can be exhausted, which degrades or takes down the whole service (availability only).

**Where.** `accounts/google.py:232` in `start` — CWE-770

**What.** Any network client can call GET /api/v1/auth/google without a cookie. Each call inserts a new django_session row holding the stashed OAuth state, and that row lives for SESSION_COOKIE_AGE (14 days). No limit applies to anonymous callers. The contract tags the route 'member_read', and MemberRateLimitMiddleware enforces that policy only for authenticated users. Its public-auth branch covers only 'authentication', 'registration' and 'email_action'. The route needs FEATURES\['google_oauth'] turned on, and that flag is off by default. The repository contains no edge (Cloudflare) rate rule for this path, but I could not see the edge configuration itself.

**Exploit scenario.** An attacker scripts cookie-less GETs to `https://<host>/api/v1/auth/google` from one or more addresses. Each response is a 302 to Google, and each request leaves a new django_session row that stays for 14 days. Sustained traffic grows the session table and database storage with nothing on the app side to stop it. In time this slows session lookups and fills the database, and every other request depends on that database.

**Preconditions.**

- FEATURES\['google_oauth'] enabled (MAISON_GOOGLE_OAUTH) with a configured Google client
- Request reaches the origin through the edge (X-Maison-Origin added by Cloudflare) and, if India-first launch is enabled, from an allowed territory
- No edge rate rule on the path (none appears in the repository)

**Fix (not verified).** Give GET /auth/google a public per-IP policy (for example, add it to the public-auth handling in core/rate_limits.py keyed on trusted_client_ip). Give the pre-login OAuth session a short expiry (request.session.set_expiry(settings.GOOGLE_CHALLENGE_SECONDS), which is defined but never used). Or keep the anonymous OAuth state in a signed cookie rather than a database row.

**Verification.** 3 of 3 verifiers confirmed the flaw.

### F10 — Classroom worksheet and answer-key PDF skip the paid-entitlement, rights, territory and rollout checks that guard the same track's lessons and quizzes (LOW, confidence high)

**Impact.** A teacher with no entitlement to a paid track, or one in a territory where the linked edition's rights are not cleared, can download every lesson title, quiz question, option, correct answer and explanation of that track. With ?answers=1 this includes the full answer key, which the member quiz API never shows before submission.

**Where.** `web/views.py:728` in `worksheet` — CWE-862 (also CWE-863)

**What.** The untrusted input is the track_id in the URL. A signed-in classroom teacher (any verified, non-guardian account holding learning.teach_classroom) controls it, and the dangerous operation is learning/worksheet.render -> worksheet_content, which loads any published track. worksheet_content only rejects access=='deny' (worksheet.py:26-30). It never calls learning.services.\_track, so it skips authorize_revision for access=='paid' tracks (the entitlement, live-revision and current_right territory checks in library/services.\_check_access), \_free_rollout_gate's MAISON_PUBLICATION_TERRITORIES check, and the per-lesson unit authorize_revision in \_lesson. All of these gate lesson_detail, quiz_public and start_attempt for the same content. The handler (web/views.py:722-731) checks only require_teacher. The code states the opposite intent: learning/classroom.py says 'the licence never widens rights, territory or publication', and templates/web/track.html shows the worksheet buttons only when track.access != 'locked'. The view still serves the PDF to any teacher who requests the URL directly. I checked require_teacher/is_teacher (classroom.py:21-30), worksheet_content and the view. No other check sits on this path. Also CWE-863: Untrusted source: any account holding learning.teach_classroom supplies an arbitrary track_id in /en/tracks/&lt;uuid>/worksheet.pdf?answers=1. Sink: learning.worksheet.render calls worksheet_content (learning/worksheet.py:24-42). That function checks only published=True and access != 'deny', then emits every lesson's quiz prompts, options, correct answers and explanations. It never calls learning.services.\_track, so a paid track's authorize_revision entitlement check (learning/services.py:27-30) and the \_free_rollout_gate territory check (services.py:19) are both skipped. The view itself calls only require_teacher. track.html hides the worksheet links when access is 'locked', but the endpoint does not enforce this. The classroom module docstring says the licence 'never widens rights, territory or publication', and this path does widen it. I could not settle how teacher grants are issued in practice beyond the staff-run classroom_teacher command.

**Exploit scenario.** A pilot teacher without a pass sees a paid track listed as 'locked' at /en/tracks/&lt;id>/. They request /en/tracks/&lt;id>/worksheet.pdf?answers=1 directly and get the full quiz content and answer key as a PDF, without the entitlement that authorize_revision would demand for /api/v1/learning/quizzes/&lt;id>.

**Preconditions.**

- Attacker holds the classroom teacher role (granted by staff via classroom_teacher grant), so is verified and not guardian-managed
- A published track with access='paid', or with lessons tied to rights-restricted units, exists and has quiz questions

**Fix (not verified).** In worksheet_content (or the view), authorize the teacher exactly as a reader: call learning.services.\_track(user, track_id) without allow_locked, with request.user.request_territory set from trusted_territory(request), and apply \_lesson's unit authorization to every lesson whose questions are printed. Reject the request when any of these fails. Also CWE-863: In worksheet (or worksheet_content), call learning.services.\_track(user, track_id) with allow_locked=False after setting request_territory, so paid and territory gating applies before rendering.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F11 — Double URL-decoding of return_path lets anyone queue undeliverable reset/verification/magic-link mail that also cancels the victim's valid token (LOW, confidence medium)

**Impact.** Targeted, sustained denial of account recovery, email verification and email-link sign-in for any chosen user.

**Where.** `accounts/email_delivery.py:54` in `deliver_action` — CWE-174

**What.** safe_return_path unquotes its input and returns the decoded value (services.py:39-44). \_create_action stores that decoded value (services.py:93) after marking every unconsumed token of the same purpose as consumed (services.py:91). deliver_action decodes it a second time. An anonymous attacker sends return_path '/%250a' or '/%252F%252Fx' to POST /api/v1/auth/password-resets/request (or email-verifications/email-links) for a victim's email. It passes the first check but becomes '/&bsol;n' or '///x' on the second decode, so delivery raises invalid_return_path. The job retries up to 7 times, then goes dead (core/jobs.py:65), and no mail is sent. The per-email buckets (services.py:143 and the email-keyed middleware bucket at core/rate_limits.py:79) are shared across all callers. The attacker's 3 requests per 15-minute window therefore also make the victim's own requests return 429. I did not run this.

**Exploit scenario.** Every 15 minutes the attacker sends three poisoned password-reset requests for `victim@example.com` from one IP (12/hour, under the 20/IP/hour limit). Each one cancels any reset token the victim already has and queues an email that is never sent. The victim's own reset requests in that window get 429. The victim cannot recover the account, verify the email, or get a sign-in link for as long as the attacker keeps this up.

**Preconditions.**

- Attacker knows the victim's email address
- Attacker keeps sending about 3 requests per 15 minutes

**Fix (not verified).** Decode return_path once, then store and re-validate the canonical value with the same function, without decoding it again. Reject percent-encoded control characters, slashes and backslashes at intake. Consider not cancelling a user's prior token until the replacement message is submitted.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F12 — Registration returns early for existing emails but hashes a password for new ones, giving a timing oracle for account enumeration (LOW, confidence medium)

**Impact.** Discloses which email addresses are registered members, for example to target phishing or credential stuffing.

**Where.** `accounts/services.py:110` in `register_member` — CWE-208

**What.** POST /api/v1/auth/register (anonymous) gives the same body for existing and new emails. For an existing email it returns right after a SELECT (lines 107-110). For a new email it runs create_user, which hashes the password with Django 5.2 PBKDF2 (about 1,000,000 iterations, typically hundreds of milliseconds), then inserts preferences, consent, token, outbox and audit rows. The difference in response time shows whether an email is registered. Throttles limit the rate: 3 per IP per hour and 3 per email per hour. A probe of a new email creates an account and sends it mail. Measuring the timing would need a run, which I did not do.

**Exploit scenario.** An attacker using many IPs submits registrations for target emails and times the responses. Fast responses mark addresses that already hold an Earnalism account.

**Preconditions.**

- Attacker controls enough client IPs to work within 3 registrations per IP per hour

**Fix (not verified).** Equalize the work: for existing emails, run a dummy make_password and do comparable writes, or move account creation into the asynchronous outbox so both branches return in constant time.

**Verification.** 2 of 3 verifiers confirmed the flaw.

### F13 — Password-change endpoint checks the current password with no dedicated throttle, bypassing the 5-per-10-minute reauthentication limit (LOW, confidence medium)

**Impact.** Turns temporary session access into permanent account takeover and exposure of the password.

**Where.** `accounts/views.py:172` in `change_password` — CWE-307

**What.** reauthenticate limits password checks to 5 per 10 minutes per member (views.py:155). change_password runs check_password on current_password with no check_rate. The only limit is the generic member_write policy: 60 per minute per member+device (contracts/openapi.yaml:1871, core/rate_limits.py:92-100). Someone holding a victim's live session and device cookie can therefore guess the password about 86,000 times a day. A correct guess changes the password, revokes every other device and locks the victim out. It also reveals a password that may be reused elsewhere.

**Exploit scenario.** The attacker has a victim's browser session, for example from an unlocked shared computer. They script POST /api/v1/me/password with a fixed strong new_password and a dictionary of candidate current_password values at 60 per minute. On a hit they own the account and the victim's other sessions are revoked.

**Preconditions.**

- Attacker holds a valid session plus device cookie of the victim

**Fix (not verified).** Apply the same per-member failure throttle used by reauthenticate (check_rate('reauth', ...)) to change_password before check_password, ideally counting failures only.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F14 — Unbounded privacy-export job creation lets one member saturate the shared outbox worker and private storage (LOW, confidence medium)

**Impact.** A self-registered account can delay security emails and payment reconciliation for all users, and drive up private-storage use and cost. The impact is on availability only.

**Where.** `accounts/views.py:246` in `privacy_requests` — CWE-770

**What.** The untrusted source is a verified member's POST to /api/v1/me/privacy/requests with kind 'export'. The code does not check for an export the member already has pending or completed. Each new Idempotency-Key creates a new privacy_export job. The only throttle is the generic member_write policy: 60 requests a minute per member and device, and a member can add devices by signing in again. Each job runs create_export: about 25 queries, a full JSON build, and several R2 calls (head, multipart create/upload/complete, verify). It also leaves a 7-day object in private storage. Jobs go through the same FIFO outbox that the once-a-minute maintenance cron drains (25 jobs, about 35 seconds a run). Expired exports are cleaned only 20 a minute. I did not measure per-job runtime, so whether 60 jobs a minute outpaces the worker depends on R2 latency and the account's size. That is why confidence is MEDIUM.

**Exploit scenario.** An attacker registers, verifies their own mailbox, and reauthenticates once every 5 minutes. They then POST /me/privacy/requests with {"kind":"export","confirm":true} and a fresh UUID Idempotency-Key about 60 times a minute, from several device sessions. The outbox fills with export jobs that run ahead of other users' later password-reset, verification and payment-reconcile jobs. Thousands of export objects build up in R2 faster than cleanup removes them.

**Preconditions.**

- Attacker has a verified account (public sign-up plus their own mailbox)
- Attacker reauthenticates with their password every 5 minutes

**Fix (not verified).** Allow at most one pending or claimed export per account, and reuse a completed, unexpired export instead of creating a new one. Add a per-account daily cap on privacy requests. Process privacy jobs in their own bounded lane so they cannot starve other job kinds.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F15 — Sandbox (Razorpay test-mode) captures grant real, mode-agnostic entitlements to live editions, and they outlast the switch to live mode (LOW, confidence medium)

**Impact.** Any verified member gets access to paid reader/audio formats of real editions for the offer's whole duration without paying real money. The grant stays valid after the merchant goes live.

**Where.** `billing/services.py:191` in `apply_capture` — CWE-863

**What.** Source: any verified member can, while the server runs in Razorpay test mode, order a test-only offer (checkout.eligible lets in any active verified IN user when offer.test_only==(mode=='test'); there is no tester or staff allowlist) and pay it with Razorpay's public test credentials. reconcile_payment then builds CaptureFacts with verification_source 'razorpay_api_test', and apply_capture (line 191) creates an ordinary edition-scope 'one_time_order' entitlement for the real, rights-cleared live revision. Sink: has_entitlement/\_eligible (services.py lines 29-42), which library/services.\_check_access uses for paid formats, filters only on user, status, revocation, validity window and scope. Nothing excludes entitlements whose order is test_only, so sandbox grants open paid content now and stay valid after RAZORPAY_MODE becomes 'live'. What I could not settle: this needs RAZORPAY_ENABLED with RAZORPAY_MODE=test on the public deployment, plus an approved, active test_only offer. I checked config/settings.py (test is the default mode and production does not refuse it) and docs/OWNER_TASKS.md (it plans to set RAZORPAY_MODE=test and run a sandbox payment once free access ends). Whether the operator publishes such an offer to everyone is a deployment step that the code cannot show.

**Exploit scenario.** While the operator runs the planned sandbox payment, a member calls GET /api/v1/commerce/offers, sees the approved test-only offer for a live paid edition, POSTs /api/v1/commerce/orders, and pays in the Razorpay widget with a public test card. They then POST /api/v1/commerce/orders/&lt;id>/verify (or wait for the webhook). apply_capture grants the entitlement, and has_entitlement returns true for the paid format from then on, including after the operator switches to live mode.

**Preconditions.**

- Production runs with RAZORPAY_ENABLED=true and RAZORPAY_MODE=test
- Staff have an approved, active test_only edition_purchase offer for a live edition with real (non-test) rights
- MAISON_FREE_ACCESS is off, so paid formats need an entitlement
- The attacker has a verified account and reaches the site from a service territory

**Fix (not verified).** Make sandbox payments unable to give production access. Either do not create entitlements for test_only orders outside local fixtures, or have \_eligible/has_entitlement exclude entitlements whose order is test_only unless the user is an allowlisted tester. Also restrict test-mode offers in eligible()/offers to staff or allowlisted tester accounts, and revoke test-mode entitlements when the mode changes.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F16 — User display_name newlines inject arbitrary extra lines into merchant-issued invoice/credit-note PDFs (LOW, confidence medium)

**Impact.** A member can make the merchant's hash-bound, finance-approved invoice or credit-note PDF show text they wrote, such as a fake issuer GSTIN, an extra 'Tax (...)' or 'Total' line, or a payer statement. They can then show that document to third parties such as employers or tax authorities as genuine. The forged text is limited to 100 characters, and only the member's own documents are affected.

**Where.** `billing/documents.py:59` in `render_pdf` — CWE-93

**What.** Source: a registered member's own display_name. The only checks on it are that it is a string of at most 100 characters (accounts/views.py:110, accounts/services.py:104). It is frozen into a live invoice's recipient snapshot (billing/finance.py:52) and copied into credit notes (documents.py:126). Sink: render_pdf joins the name into the 'Recipient account' line, then splits every line on line breaks at line 59 before pdf_fonts.\_runs can reject control characters. Any '&bsol;n' or Unicode line separator in the name therefore becomes its own line, at the same x position and in the same font as the issuer, tax and total lines. I checked that the split is meant for multi-line issuer addresses (test_documents.py:65) and that no recipient field is cleaned before rendering. Not settled: I did not run the renderer. I also did not read the ReportLab 5.1.0 source (third-party, outside the repo), so I assume it escapes string operands and that this is visible-line injection only, not PDF syntax injection.

**Exploit scenario.** A member sets display_name to 'Asha&bsol;nGSTIN: 19ABCDE1234F1Z5&bsol;nTax (IGST 18%): INR 152.39' through the profile update API. They then buy a live offer. When finance staff issue the invoice PDF via POST /api/v1/staff/invoices/&lt;id>/issue, render_pdf prints those fragments as separate, normal-looking invoice lines. The member downloads the signed PDF via /commerce/invoices/&lt;id>/download and presents it as a GST invoice from the merchant.

**Preconditions.**

- MERCHANT_FINANCE_POLICY is approved, so live orders carry a recipient snapshot
- The attacker is a verified member who completes a live paid order after setting display_name
- Finance staff issue the invoice (or a refund credit note) document, which triggers render_pdf

**Fix (not verified).** Normalise recipient fields (name, email) to a single line when they are accepted and again when the snapshot is taken: reject or replace &bsol;r, &bsol;n, &bsol;v, &bsol;f, &bsol;x1c-&bsol;x1e, &bsol;x85, U+2028 and U+2029. In render_pdf, split only trusted multi-line fields (issuer address) and draw user-derived values as one wrapped paragraph without honouring line breaks.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F17 — Loopback review server accepts any Host header, so DNS rebinding lets a hostile website read private review files (LOW, confidence medium)

**Impact.** Confidentiality of unpublished material: private draft videos, narration audio, scripts and episode JSON, review and acceptance records, and anonymous viewer-study records in the served candidate folder. Integrity is not affected, because the handler only serves GET and HEAD.

**Where.** `skills/earnalism-video/software/review_server.py:8` in `ReviewHandler.send_head` — CWE-346

**What.** Source: HTTP requests that a hostile web page sends from the operator's browser. Once the page's domain is re-resolved to 127.0.0.1, the browser treats those requests as same-origin. Sink: ReviewHandler.send_head/copyfile hands back any file under the served directory, either through the 206 Range branch or through super().send_head. Nothing checks Host or Origin, and there is no token or authentication. The only defense is the bind to 127.0.0.1 at line 35, and DNS rebinding gets around it. translate_path blocks '..' traversal and list_directory is disabled, but neither limits which origin can read the files. Filenames are fixed and guessable: watch.html, landscape.mp4, portrait-captioned.mp4, episode.json, narration.wav, captions.vtt, transcript.txt, delivery-manifest.json, viewer-study.json. They are written by studio.render and participant_preview.make, and review_index.py expects watch.html at the server root (base_url path '' or '/'), so the served directory is the candidate folder itself. Not settled: a browser's own private-network or local-network-access prompt (for example in recent Chrome) may block or prompt for this request. Confirming that needs a live browser test, which I could not run. The attacker also has to find the port: the default is 8775, and OPERATING_GUIDE says to pick a free one.

**Exploit scenario.** While `review_server.py <candidate> --port 8775` is running, the operator opens an attacker's page at `http://rebind.attacker.example:8775/`. The attacker's DNS server then answers with 127.0.0.1 using a short TTL. The page's script calls fetch('/episode.json'), fetch('/transcript.txt') and fetch('/landscape.mp4'). These are now same-origin requests to the loopback server, which answers because it never checks Host. The script then sends the bytes to the attacker.

**Preconditions.**

- The operator is running review_server.py on a loopback port the attacker can guess or scan (default 8775)
- The operator visits an attacker-controlled web page while the server is up
- The browser does not block or prompt for public-to-loopback access after rebinding

**Fix (not verified).** In ReviewHandler, reject any request whose Host header is not exactly 127.0.0.1:&lt;port> or localhost:&lt;port> (return 421 or 403) before calling send_head. Optionally also require a random per-session token in the URL path or a cookie, and send Cross-Origin-Resource-Policy: same-origin.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F18 — Magic-link confirm logs any browser into the account that requested the link without naming it, so a forwarded link swaps the victim into the attacker's account (LOW, confidence medium)

**Impact.** Login CSRF. The victim works inside an account the attacker controls. The attacker learns the victim's reading activity and search filters, and can receive entitlements the victim pays for. The impact is limited to data and actions the victim puts in after the swap.

**Where.** `accounts/services.py:171` in `confirm_magic_signin` — CWE-352

**What.** An attacker can request a magic link for an account they own, at an address they control, and send its URL to a victim. confirm_magic_signin only checks that the token is valid (consume_action) and then calls login() for action.user. The link is not bound to the session or browser that requested it, and the confirm page never shows which account the click will sign into, so the victim's browser ends up signed into the attacker's account. The CSRF middleware stops a cross-site auto-submit, so the victim has to open the link and press the confirm button. This only works when the email_link feature is turned on, and it is off by default (config/settings.py:351-352).

**Exploit scenario.** The attacker sends a magic-link request for `attacker@example.com` through /en/email-sign-in/ or /api/v1/auth/email-links, gets the genuine email, copies the /auth/sign-in/?token=... URL and sends it to the victim as a 'sign in to read this book' link. The victim opens it and sees a generic 'Confirm sign in' page with no account named. When they click confirm, their browser is signed into the attacker's account (if they were already signed in, their own session is replaced). From then on, the victim's reading history, highlights, saved searches, preferences and any purchase they make are stored in the attacker's account, where the attacker can read them or benefit from them.

**Preconditions.**

- FEATURES\['email_link'] is enabled (MAISON_EMAIL_LINK, off by default)
- The attacker has any active account with a mailbox they control
- The victim opens the attacker-supplied link and presses the confirm button within the 10-minute TTL

**Fix (not verified).** Bind each magic-link request to the browser that made it: store a random nonce in the requesting session (or a cookie) and require it at confirm time, or fall back to a code typed into the requesting browser. At minimum, show the target email (masked) on the confirm page and warn when the browser is already signed into a different account before replacing that session.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F19 — Razorpay chargeback/dispute and external refund events are never applied, so a buyer who reverses payment keeps the paid edition entitlement (LOW, confidence medium)

**Impact.** The buyer gets paid content without paying, and the merchant loses the order amount plus any chargeback fees. Each abuse is limited to one edition's access window.

**Where.** `billing/webhooks.py:21` in `receive_event` — CWE-863

**What.** The untrusted source is a paying member who reverses their own payment through a bank chargeback. The provider's signed payment.dispute.\* or refund.\* webhook reaches receive_event, but only payment.captured, order.paid and token.cancelled are parsed. Every other event is stored as a blocked 'event_not_supported' job that no worker runs, so the order Entitlement stays active until valid_until. contracts/LLD.md:147 requires that 'a full refund or chargeback changes entitlement', and the code does not do that. The rating is LOW because exploitation is demanding and the impact is bounded. The attacker must hold a verified account, spend real money, and win a bank dispute that the merchant can contest. FREE_ACCESS_ENABLED must also be off. The gain is one edition's content for the offer duration plus the order amount lost to the merchant. I checked for other ways to revoke: entitlement revocation exists only in billing/refunds.py:72, which covers an in-app full refund, and in billing/services.py:281, which runs on local fixtures only. Entitlement is read-only in admin (billing/admin.py:14-17), and no management command revokes it. I did not see the provider's real event names in the code, so 'payment.dispute.\*' is assumed from Razorpay's public event set.

**Exploit scenario.** A verified member buys a time-limited edition pass through Razorpay checkout and gets the Entitlement. They then file a chargeback with their card issuer and the dispute goes their way. Razorpay sends signed dispute webhooks, which Maison stores as blocked 'event_not_supported' jobs. The local Payment stays 'captured' and the Entitlement keeps revoked_at=None, so the member keeps reading and downloading the edition until valid_until without having paid.

**Preconditions.**

- FREE_ACCESS_ENABLED is false and Razorpay checkout is configured, so edition purchases are possible
- Attacker has a verified member account and makes a real captured purchase
- Attacker files a bank chargeback and the dispute is decided in their favour (the merchant does not contest it, or loses)

**Fix (not verified).** Handle Razorpay dispute events (created, lost, closed) and refund.processed in receive_event and process_payment_event. Map them to the local Payment and Order, record the dispute or refund status, and apply the disclosed entitlement policy: suspend access while a dispute is open, and on a lost dispute or a full refund revoke the order's Entitlement and its DownloadLicenses, the same way billing/refunds.py:71-73 does. Until that exists, surface blocked 'event_not_supported' payment jobs to operators, and give staff an audited way to revoke an entitlement.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F20 — Staff with only change_revision can rewrite validation_evidence on ready and live revisions, which is meant to be publisher-only (LOW, confidence medium)

**Impact.** Staff without publish rights can change the integrity of publication and legal-clearance evidence on frozen, published revisions, and can affect the availability of a live title's audio, preview, offline and podcast features. They can also corrupt other users' saved reading positions and annotations when a correction is published. Content bytes, text, access policy and rights rows are not reachable through this path.

**Where.** `library/admin.py:57` in `RevisionAdmin.get_readonly_fields` — CWE-863

**What.** Source: the Django admin change form for a Revision. Any staff user with library.change_revision can open it. The non-draft read-only list leaves out validation_evidence, so that JSON stays writable on ready and live revisions. Revision.clean (models.py:84) and the PostgreSQL guard trigger (0002_revision_integrity.py:12-16) also leave it out of their frozen fields. Sink: the runtime gates that read that JSON on published revisions: cover selection, audio-preview, podcast and store-export clearance, prepared audio, offline audio pieces, and the reader-state remap at publish. Every code path that writes the evidence requires library.publish_revision and a draft revision (stream.py:230-271, verify_media_asset.py:25/46, publish_cleared_editions.py:398). contracts/LLD.md:69 separates the roles: editors edit drafts, rights reviewers record clearance, publishers release. The admin skips all of this. Open point 3: no code shows that a production staff account holds change_revision without publish_revision. Superusers hold both. The custom permission and the LLD role model mean such an editor role is expected. Point 4 is bounded. Assets, text and access_policy are frozen, so forged evidence cannot expose a full chapter or a new asset. Proofs for preview clips and audio must still match the frozen asset's sha256 and duration, and offline manifests must point at verified objects under revisions/&lt;id>/offline-pieces/. What an editor gains: rewriting the legal and browser evidence record of published titles; switching the public front cover to another ready cover of the same revision; turning off audio, preview, podcast enclosures, offline audio and store export for a live title; restoring lapsed clearance (for example after the territory whitelist changes) without a rights reviewer; and, on a ready revision, planting a source_revision anchor_map that move_reader_state applies at publish to every reader's progress and annotations. The same field is also writable on drafts. There an editor can write a passing publication_clearance or browser record, and the publisher's mark-ready gate accepts it (services.py:943-948, 979-981).

**Exploit scenario.** A staff editor who holds library.change_revision but not library.publish_revision opens /admin/library/revision/&lt;live id>/change/. They edit validation_evidence: they change publication_clearance.evidence_ref and recorded_by, swap cover_pair.front.asset_id to the back cover, or delete audio_preview and media_assets to take a title's audio offline. Or they re-add a new whitelisted territory to publication_clearance.territories so clearance-gated previews, podcast items and store export resume without a rights reviewer. On a ready revision that replaces the live one, they add source_revision.anchor_map entries that point every old anchor at the first paragraph. When the publisher publishes, every reader's saved position and highlight is moved there, or the publish aborts if a target anchor does not exist.

**Preconditions.**

- Staff account with library.change_revision and without library.publish_revision (the editor role in contracts/LLD.md:69)
- Staff MFA satisfied
- Target revision in ready or live state (drafts are already editable)

**Fix (not verified).** Add validation_evidence to the read-only fields for non-draft revisions. Better, make it read-only in the admin for every user without library.publish_revision, and remove it from the admin form entirely. Write evidence only through permission-checked service functions. Add validation_evidence to the frozen tuple in Revision.clean and to maison_revision_guard for non-draft rows. Where a later write is legitimate, give it a dedicated permission-checked service path that records an audit entry.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F21 — Staff-review 'switch account' sign-out form skips the client purge, leaving the prior member's offline books and identity in IndexedDB (LOW, confidence medium)

**Impact.** The previous member's licensed book content and personal offline library (titles, license metadata) are exposed to the next user of the same browser. Licenses the server revoked at sign-out can still be read locally until their local valid_until, which is up to 24 hours.

**Where.** `templates/web/staff_review.html:2` in `staff_review.html (review_denied block, rendered by web.views.staff_review)` — CWE-226

**What.** The only thing that wipes the IndexedDB store 'maison-private-v1' (books, plaintext asset bytes, identity) at sign-out is the submit handler in client/shell.ts:37-43, and it only runs for forms marked \[data-sign-out]. The 'switch account' form that staff_review.html shows to any signed-in member without the review permission lacks that attribute. So the server logs the member out and revokes the licenses (accounts/services.py:255-262), but the browser keeps the member's identity record and downloaded books, still marked status 'active'. The offline downloads island trusts that local identity with no session check, so the next person on the same browser can list and open the books while offline. Open points: exploitation needs physical or shared use of the same browser profile, and the next person must be offline, because the reader works only from local state there. When online, the downloads island (downloads.tsx:80-90) and the shell's 'online' listener purge. The shell's page-load validate() is skipped once data-member is 'false' (shell.ts:33), so the data stays stored until one of those online paths runs, whether the member signed out here or the session expired. The local reader gate lasts until valid_until, at most 24h (reader/download_services.py:138-140). The raw bytes stay in IndexedDB beyond that.

**Exploit scenario.** A member on a shared or library computer downloads books for offline reading. Later they visit the staff review URL, get the 'not authorized' page, and click 'switch account' to sign out. The next person to use that browser while it is offline (or once the network drops) is sent by the service worker to /en/offline/. That page lists the previous member's downloaded titles and opens their text and audio, which the second person has no entitlement to. The second person can also read the raw book bytes and library metadata straight from IndexedDB with DevTools.

**Preconditions.**

- Offline downloads feature (FEATURES\['offline_text_audio']) enabled
- Victim downloaded books for offline use on a shared browser profile
- Victim signed out through the staff-review 'switch account' form rather than the Settings form
- Attacker has later physical use of the same browser profile while it is offline

**Fix (not verified).** Add data-sign-out to every sign-out form (including staff_review.html), or better, perform the purge server-driven: send 'Clear-Site-Data: "storage"' on the sign-out response, and have shell.ts purge the private IndexedDB store whenever a page renders with data-member="false" (not only when data-member is 'true'). Consider binding the offline reader to a per-session secret that is lost on sign-out.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F22 — Public cover rendition decodes staff-uploaded images with no pixel or format bound, so anyone can repeatedly trigger a memory-exhausting decode (LOW, confidence low)

**Impact.** Service unavailability for all users: each anonymous request to the rendition URL of such a cover can OOM-kill or stall a gunicorn worker, and an attacker can keep resending it.

**Where.** `library/cover_renditions.py:68` in `_derive` — CWE-409

**What.** Source: cover bytes uploaded by a content-publisher staff user. The upload and complete_upload views check only the byte count (2 MiB), the declared MIME type and the SHA-256. Nothing checks the image's dimensions or its real format, and publication validation checks only that a ready cover exists. Sink: any anonymous request to /api/v1/content/covers/&lt;id>/&lt;sha>/w160.jpg runs Image.open and a full-frame convert() on those bytes. The only bound is Pillow's default MAX_IMAGE_PIXELS, which warns at about 89M pixels and refuses only above about 179M. A highly compressed 2 MiB PNG of 100-170M pixels (palette or RGBA) therefore decodes into several hundred MB to more than 1.5 GB: the decode buffer, then the RGBA copy, then the RGB flat image. That runs inside a gunicorn worker (2 workers x 2 threads, Dockerfile). A MemoryError is caught and becomes a 503, which is neither memoized nor edge-cached, and an OOM kill caches nothing either, so every new request redoes the decode. Steps I could not settle: (1) the memory figures are estimates from Pillow's per-mode buffer sizes; I did not run anything. (2) The cover must belong to a live revision. That needs a publisher to upload it and the operator-written publication_clearance (asset_sha256 over all ready assets) to include it. I did not check whether the operator commands inspect cover dimensions. (3) Instance RAM depends on the deployment.

**Exploit scenario.** A malicious or compromised content-publisher account uploads a 12000x12000 single-colour palette PNG of about 300 KB as the cover of a draft. The draft goes through the normal clearance and publish flow and goes live. An anonymous attacker then sends a loop of GET /api/v1/content/covers/&lt;asset>/&lt;sha256>/w160.jpg (also w320 and w480). Each miss decodes the full frame and converts it to RGBA and then RGB, pushing memory past 1 GB. The two workers keep being killed or erroring, and other users get 502s or 503s.

**Preconditions.**

- A staff user with library.publish_revision uploads an oversized-dimension cover
- The revision containing that cover passes operator clearance and is published
- The production instance has less RAM than the decode peak (roughly 0.5-1.7 GB)

**Fix (not verified).** Restrict Image.open to formats=('PNG','JPEG','WEBP'). Check image.width\*image.height against a tight cap (for example 800x1200 or a few megapixels) before any convert() or load(), or set Image.MAX_IMAGE_PIXELS low for this path. Validate cover dimensions and the real format when the cover upload completes. Memoize failures (negative cache) so a bad cover cannot be re-decoded on every request.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F23 — Admin publish, withdraw and mark-ready actions change live catalog state with no audit record and a canned reason (LOW, confidence low)

**Impact.** Repudiation. Publication and withdrawal of live editions through the admin cannot be traced to an actor or a real reason, which weakens the audit trail the project relies on for publication evidence. Nothing is gained beyond the publisher role.

**Where.** `library/admin.py:63` in `RevisionAdmin._transition` — CWE-778

**What.** The admin changelist actions at /admin/library/revision/ (mounted in production, config/urls.py:5) call services.transition_revision, which writes no AuditEvent itself (library/services.py:987-1091). Every other caller audits right after the call: the staff API (library/views.py:324 content.&lt;action>), the scheduled worker (operations/publication.py:66 content.publish) and the server job (publish_cleared_editions.py:678 revision.&lt;action>). The admin also passes the fixed string 'Explicit local admin '+action, which satisfies the reason_required gate (services.py:1047) without a human-entered reason. Revision has no published_by/actor column (library/models.py:52-73), and custom Django admin actions write no LogEntry. So a publish or withdraw done through the admin leaves no record of who did it or why. Open point (3/4): only an active, MFA-verified staff user with library.publish_revision can reach this (accounts/middleware.py:50-56, services.py:988). That user already has the power to publish and withdraw. What is lost is accountability: an insider, or someone who has taken over a publisher's session, can take live titles down or swap the live revision and leave no AuditEvent. Nothing in the code grants new data access.

**Exploit scenario.** A publisher whose account or session has been taken over (or a rogue staff publisher) opens the Django admin, selects every live revision and runs 'Withdraw selected live revisions'. Every title leaves the catalog. The AuditEvent table has no content.withdraw rows naming the actor, and the only reason stored is the canned 'Explicit local admin withdraw'. Incident response cannot tell who did it or when, except from indirect fields such as updated_at.

**Preconditions.**

- Attacker holds, or has taken over, an active staff account with library.publish_revision
- Staff MFA verified for the session (production default)

**Fix (not verified).** In RevisionAdmin.\_transition, call core.services.audit(request.user,'content.'+action,revision,{'reason':...,'sha256':revision.content_sha256,'channel':'admin'}) in the same transaction as transition_revision. Better, move the audit into \_transition_revision so no caller can skip it. Require a reason typed by the operator (an intermediate action form) instead of the fixed 'Explicit local admin' string, or turn these actions off outside LOCAL.

**Verification.** 2 of 2 verifiers confirmed the flaw.

### F24 — Publishing a correction re-runs the quadratic diff for every reader row while holding the edition FOR UPDATE, and readers can add rows without limit (LOW, confidence low)

**Impact.** Readers of one edition cannot save progress or annotations while the publish runs, and publication of a text correction is delayed or blocked. Availability only, limited to one edition and to publish time.

**Where.** `operations/revision_remap.py:83` in `remap_reader_state` — CWE-770

**What.** Reader-created Annotation rows, which members can create without a per-user cap, are each re-diffed with map_offset (twice for a non-collapsed range). This happens inside the publish transaction, which holds FOR UPDATE on the edition and on every reader row, and nothing is cached per anchor pair. Open: the cost depends on how many rows sit on the corrected paragraphs and how long those paragraphs are. An attacker does not know ahead of time which paragraphs will be corrected, so the attack needs many planted rows. The impact is a delayed or failed correction publish and a temporary write outage for readers of that one edition. I found no annotation count limit in reader/services.py:245-280.

**Exploit scenario.** A member uses the sync endpoint to create tens of thousands of highlights spread over a book's longer paragraphs. When staff publish a correction to some of those paragraphs, the publish transaction re-diffs each paragraph once per highlight while holding the edition lock. Every reader's progress and annotation write on that book fails with a lock timeout until the publish finishes, and the publish may run for minutes or abort.

**Preconditions.**

- Attacker has a member account with read access to the edition
- Attacker plants many annotations on paragraphs that a later correction changes
- Staff later publish a text correction of that edition

**Fix (not verified).** Memoise map_offset results (or the opcode lists) per (old anchor, new anchor) inside remap_reader_state, so each changed paragraph is diffed once per publish. Add a per-user, per-revision cap on annotations. Consider doing the bulk remap in batches outside the edition-wide FOR UPDATE window.

**Verification.** 2 of 2 verifiers confirmed the flaw.

## What was verified

**From the scan's records:** Reports that the researchers handed in: 60. Candidates (several reports can make one candidate): 50. Candidates confirmed by at least 2 verifiers: 28 (reported on their own: 24; listed under or merged into another finding: 4). Candidates left out since fewer than 2 verifiers voted to report them: 22. Candidates decided on two verifiers' votes, because those two settled the result: 41. If other text in this report gives a different count, use this one.

Researchers read the code and raise candidate findings. Independent verifiers then try to disprove each one from the code, one each on reachability, impact and defenses. Where two of them settle the result, a third vote is not needed, so 2 of 2 is a complete panel. The scan's agents are told to read the repository's code, and never to build, test or execute it. Take each finding as derived from reading, not as demonstrated.

The lens verifiers' votes do not confirm the text under Impact, Exploit scenario, Preconditions or Fix.
