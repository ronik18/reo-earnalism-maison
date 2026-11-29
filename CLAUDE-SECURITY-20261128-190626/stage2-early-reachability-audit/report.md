# Stage 2: Early reachability audit (report)

## Flag immediately (treat the details as sensitive; any reporting or disclosure is yours to do)

- **web/views.py:686** (routes web/urls.py:56-57; guards web/views.py:593, 672 and operations/review.py:196): **F201.** The Monday review page and its cover route work for a staff session that signed in with a password but never passed the staff authenticator (MFA), and its POST approves or rejects the review items that publication relies on.
- **accounts/admin_forms.py:20** (route config/urls.py:5; rate limiter core/rate_limits.py:23, 28-32, 87): **F204.** `/admin/login/` checks staff passwords on every POST, and no code in the checkout limits how many attempts are allowed.
- **web/views.py:938** (also :769 and :587): **F202.** When free access is off, signed-out visitors can read lesson text and interview model answers and rubrics. The JSON API and the screen contract keep that content for signed-in members.
- **accounts/mfa.py:102** (also :88 and :118): **F203.** Passing the staff authenticator marks the existing session as verified, but the session key, CSRF token and device binding stay the same. contracts/database-model.md:13 requires rotation on privilege change.

No independent check confirmed any of these. This session has no tool that can start the independent verifier agent, so all four are **unresolved** and counted nowhere.

## Questions for you

1. **F201:** Should the Monday review page (`/en/staff/review/` and its cover route) require the staff authenticator, as `/admin/` and `/api/v1/staff/` do?
   - If yes, it is missing a state guard.
   - If the exemption is deliberate, the page is intended-early, and contracts/api-contracts.md:25 should record the exemption.
2. **F202:** With `MAISON_FREE_ACCESS` off, should free tracks' lesson text and interview model answers and rubrics be public to signed-out visitors?
   - If yes, this is intended, and the screen contract (S16-S18) and the API's sign-in rule are stricter than meant.
   - If no, the server-rendered question, lesson and track routes need the member guard.
3. **F203:** Is the staff MFA step-up a "privilege change" in the sense of contracts/database-model.md:13?
   - If yes, the session should rotate when the authenticator is verified.
   - If the sentence means role grants only, this is not a defect.
4. **F204:** Does the Cloudflare edge rate-limit `POST /admin/login/`?
   - If yes, guessing there is limited by that edge rule.
   - If no, the application does not limit it at all.

## Target, pin and scope

- **Target:** Earnalism Maison, checkout /home/user/reo-earnalism-maison. Django 5.2.19, one gunicorn web process, PostgreSQL.
- **Pin:** 2a765823a394. Every claim is relative to it.
- **Scope:** the code paths reachable before authentication, without any action by a victim, or before the protocol state transition that should gate them, under any configuration the program accepts. Gated branches were treated as takeable, and the options each path needs are recorded.
- **Boundaries:** I recovered the authentication boundary and the implemented state machine from the code, compared the implemented message ordering with the required one, and ranked the early-reachable inventory.
- **Stage-1 handoff:** its pin matches mine. I used its contents as leads only and re-derived every entry point from the code.

## What was done, and what was not

- **Nothing was built, installed or run.** No tests, no target code, no probes. No network access. Evidence was read with text tools only.
- **Not examined:**
  - the browser client (client/*.ts) and the offline worker script (static/maison/offline-worker.js);
  - third-party code (Django, django-allauth, django-otp, Pillow, PyJWT, requests, boto3, jsonschema): it is not inside the checkout and was not looked for elsewhere;
  - the 32 management commands, apart from where an approval is consumed (operations/management/commands/publish_cleared_editions.py:81);
  - the skills/ and .agents/ tooling and the templates' markup beyond the fields a finding cites.
- **Refusal:** one shell call was refused by the plugin's hook because it gave `sed` a script holding a shell variable. I did not retry it in another form; the same counts were made with `head`/`tail` as the hook advised.
- **Independent check:** could not be started, because this session has no agent-launch tool. Every finding is unresolved.

## Boundaries recovered (full lists are in inventory.md)

**Authentication mechanisms (decision, then where the crossing is recorded):**
- Password sign-in: accounts/services.py:245, then :249 and accounts/signals.py:8.
- Django admin sign-in: accounts/admin_forms.py:20.
- Email sign-in link: accounts/services.py:177 and :184, then :171.
- Google OIDC: accounts/google.py:196 and :199.
- Per-request session: accounts/models.py:45-46 and accounts/middleware.py:16.
- Staff second factor: accounts/mfa.py:51 and :114; crossing at :88, :102 and :118.
- Member reauthentication: accounts/views.py:159, then :161.
- Password check without sign-in: accounts/enrollment.py:70 and :79.
- Capability tokens: accounts/services.py:177 and :184.
- Peer secrets: operations/middleware.py:162, operations/views.py:24, billing/services.py:252 and :262.

**Configuration-created boundary:** staff MFA exists only when `MAISON_ENV=production` (config/settings.py:37). With `MAISON_ENV` unset or set to `test`, there is no staff second factor.

**State machine:** there is no state enum. State is held in session keys, user fields and rows:
- session keys `device_id`, `session_epoch`, `reauthenticated_at`, `staff_last_seen` and `otp_device_id`;
- user fields `is_verified`, `session_epoch` and `guardian_managed`;
- device rows and the token, review, guardian, order and outbox lifecycles.

Requests are dispatched by one URL resolver plus `json_endpoint` (core/api.py:93-111), the server-rendered page decorators, and a staff-MFA prefix list (accounts/middleware.py:50).

**Required orderings:** 15 message classes were compared.
- Labels: spec-verified against contracts/*.md, contracts/openapi.yaml, contracts/screen-contract-matrix.csv and docs/FREE_ACCESS_ROLLOUT.md; spec-recalled for OAuth (RFC 6749, OIDC Core); code-reconstructed for the webhook and callback signatures and the edge gate; unconstrained for public content.
- Gaps found: the staff MFA guard (F201), the learning content guard (F202) and MFA rotation (F203).
- No gap found for:
  - member resources;
  - email tokens;
  - the OAuth state check;
  - the webhook and checkout signatures;
  - freshness-gated actions;
  - the readiness probe;
  - repeated or out-of-order transitions (OAuth one-use state, webhook event id plus body hash, pending-only review decisions, MFA confirm and enrolment states).

## Measurements

- **Core:** 24,468 lines of non-test, non-migration Python in the nine Django packages, management commands included. Without the commands: 21,283 lines.
- **How lines were counted:** whole project functions or classes that an execution before the boundary enters, from the `def` or `class` line to the next top-level statement. Third-party code is not counted.
- **Entry points:**
  - 1 listener and 189 route groups (188 patterns plus the admin site);
  - 80 routes reachable before authentication (29 JSON, 49 server-rendered, 2 admin);
  - 91 member routes and 19 staff routes plus the admin site;
  - 1 scheduled worker that processes input created before authentication.
- **Reachable before authentication, any accepted configuration:** 4,391 lines in 336 functions or classes across 48 files. That is 17.9% of core (20.6% without the commands), with 1,814 decision tokens.
- **Reachable before authentication, production with every optional feature at its default:** about 4,029 lines, 16.5% of core.
- **Reachable before the staff MFA transition (staff-only code, production):** 528 lines, 2.2% of core. Of these, 126 are MFA verification (intended) and 402 are the Monday review path, including the bundle verification that runs `ffprobe`.
  - In the local or test profile this boundary does not exist, and staff code runs after the password alone. That total was not measured.
- **Victim action:** every remote path runs without any action by a victim; all 26 inventory items are of this kind.
- **Items per boundary:** 24 before authentication, 2 before the staff MFA transition.
- **Items per intent class:**
  - intended-early: 24;
  - unknown: 0;
  - unintended-early, confirmed: 0;
  - unintended-early, recorded but unresolved and excluded from counts: 2 (E22 for F202, E26 for F201).
- **Confirmed findings:** 0 in every category.
  - State-ordering gaps: 0 missing guard, 0 parse before check, 0 out-of-order or repeated.
  - Unintended-early and bookkeeping findings by boundary: 0.
- **Unresolved:**
  - 1 missing state guard (F201, staff MFA transition);
  - 1 unintended-early item on the authentication boundary (F202);
  - 1 bookkeeping defect (F203, staff MFA transition);
  - 1 flaw flagged along the way (F204).
- **Note on totals:** the reachability totals include the code of F201 and F202 (159 and 119 lines of their own functions). That reachability was traced either way; only its classification as unintended is unresolved.
- **How the other measures were taken:**
  - Decision tokens are the words `if elif for while except and or` counted with grep over each function (an approximate McCabe count).
  - Allocation and pointer-arithmetic sites: not applicable (Python).
  - Format nesting and field counts are recorded per item in inventory.md.

## Confirmed findings

None. No independent check could be started.

## Unresolved findings (each was meant for the independent check, which could not be started)

**F201: Monday review page approves items without the staff authenticator.** Rated MEDIUM by this stage before any check.
- Missing state guard on the staff-MFA transition.
- `StaffMFAMiddleware` treats only `/api/v1/staff/` and `/admin/` as privileged (accounts/middleware.py:50).
- `staff_review`, `_require_reviewer` and `operations.review.decide` never consult `staff_mfa_verified`. Other staff paths do: library/services.py:129, billing/subscriptions.py:166, accounts/guardian.py:77 and :147.
- The contract requires privileged MFA: contracts/api-contracts.md:25, contracts/LLD.md:55, docs/FREE_ACCESS_ROLLOUT.md:7.
- Approvals feed publish_cleared_editions (operations/management/commands/publish_cleared_editions.py:81).
- Records: /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F201.md and /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F201.json
- Smallest fix: add the staff MFA guard to the staff-review routes and to `decide`.

**F202: learning pages show member-protected content to signed-out visitors.** Rated LOW.
- Applies when `MAISON_FREE_ACCESS` is unset or false, the settings default.
- `question`, `lesson` and `track` (web/views.py:933-939, 764-771, 581-589) have no member guard.
- `_free_rollout_gate` (learning/services.py:15-19) requires sign-in only while free access is on.
- The API twins require a verified member (learning/views.py:14, 19, 35), and contracts/screen-contract-matrix.csv:17-19 lists this content as member-protected.
- Production currently runs with free access on (docs/evidence/release-20261125-revenue-phases-5-9.md:10).
- It is reachable by default and unused by default functionality, so it is a candidate for gating in a future stage-1 run.
- Records: /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F202.md and /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F202.json

**F203: the MFA step-up does not rotate the session.** Rated LOW.
- Boundary bookkeeping defect.
- `django_otp.login` at accounts/mfa.py:88, :102 and :118 adds `otp_device_id` to the existing session. Nothing rotates the session key, the CSRF token or the device binding, whereas email verification does (accounts/services.py:200).
- That django-otp does not rotate the key is recalled from knowledge, not read.
- Records: /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F203.md and /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F203.json

**F204 (flagged along the way, re-proven from a stage-1 lead): no attempt limit at `/admin/login/`.** Rated LOW.
- `MemberRateLimitMiddleware` covers only contract `/auth/` operations and five sign-in form aliases.
- `/api/v1/auth/login` and `/en/sign-in/` share the `authentication` buckets (contracts/openapi.yaml:27895-27899). `/admin/login/` gets none.
- That Django's admin login and allauth's backend add no limit of their own is recalled, not read.
- Records: /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F204.md and /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F204.json

**Chain: F204 opens the way to F201.** Unlimited online guessing at `/admin/login/` yields the password-only staff session that F201 needs. That widens who can reach F201, from holders of a staff password to anyone able to guess one. Caveat: the edge may throttle `/admin/login/` (question 4). The chain is recorded in F201.json.

## Unproven items (excluded from every claim and count)

- **U1:** allauth's `AccountMiddleware` (config/settings.py:74) runs on every request before authentication. Its code is outside the checkout, so the trace was not completed.
- **U2:** the Django admin views other than login and logout (the redirect to login), and the internals of the admin login view. Outside the checkout.
- **U3:** the order inside allauth's OAuth callback (state checked before the code exchange). Recalled, not read.

## Refuted items

None.

## Audit-attention summary (intended-early code that must stay early, ranked by exposure, then sensitivity, then size)

1. Google OIDC start and callback (`MAISON_GOOGLE_OAUTH=true`): 240 lines.
2. Razorpay webhook (`RAZORPAY_ENABLED=true`; HMAC is checked before the JSON is parsed): 72 lines.
3. Registration: 228 lines. It writes rows in 9 tables before any identity exists.
4. Email action consumption: 187 lines.
5. Password sign-in: 178 lines.
6. Independent-account password declaration: 115 lines.
7. Django admin sign-in: 88 lines.
8. Public catalog and search: 942 lines. It verifies signed cursors and runs full-text and trigram search.
9. Public covers: 318 lines. Pillow decodes the stored, hash-verified originals in the web process, and a 32 MiB in-process cache is shared by all requests.
10. Public sign-in rate limiter: 132 lines.

The full ranked table of 26 items is in inventory.md, section 6, with each item's trace, boundaries, configuration, sensitivity properties and complexity numbers.

## What happened to the stage-1 leads

- **Staff MFA enforced by path prefix:** re-proven as F201 (unresolved).
- **No attempt limit at `/admin/login/`:** re-proven as F204 (unresolved).
- **Rate limiter parses request bodies before the feature checks:**
  - Inventoried as E10 and classed intended-early, because counting has to happen before the password check.
  - No required ordering in the checkout's text puts the counting after CSRF or after feature checks, so it is not a finding.
  - It also counts the email-link routes, which are disabled by default. That makes it a candidate for gating in a future stage-1 run.
- **`/api/v1/health/live` runs every later middleware:** inventoried as E19, intended.
- **Service worker (stage 1's F101):** part of E14. Not re-examined as a finding.
- **Container started without `MAISON_ENV`:** passed to stage 3 in the handoff.

## Files written

- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/inventory.md (entry points, authentication mechanisms, state machine, ordering table, ranked inventory with traces, measurements, unproven items, enforcement points)
- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/findings/F201.md, F201.json, F202.md, F202.json, F203.md, F203.json, F204.md, F204.json
- /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage2-early-reachability-audit/handoff.md (for stage 3)

This stage designs no gates and writes no patches.

<!-- message -->
Stage 2 (early reachability audit) recorded four items. No independent check confirmed any of them, because the check could not be started in this session.
- F201 (unresolved): the Monday review page (web/views.py:665-702, approval at :686) lets a staff session that skipped the authenticator approve publication review items.
- F202 (unresolved): with free access off, learning pages show lesson text and interview model answers to signed-out visitors (web/views.py:938).
- F203 (unresolved): passing the staff authenticator does not renew the session identifier (accounts/mfa.py:102).
- F204 (unresolved, flagged): /admin/login/ checks staff passwords with no attempt limit (accounts/admin_forms.py:20).
- U1-U3 (unproven): allauth's per-request middleware, the Django admin internals and allauth's OAuth callback order are outside the checkout and were not traced.

Chain: F204 -> F201. Unlimited password guessing at /admin/login/ yields the password-only staff session that F201 needs. The edge may throttle that path.
<!-- end message -->
