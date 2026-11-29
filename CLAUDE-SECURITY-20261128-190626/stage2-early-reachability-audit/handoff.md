# Stage 2 handoff to stage 3

## Target

- Earnalism Maison (Django 5.2.19, one gunicorn web process, PostgreSQL), checkout /home/user/reo-earnalism-maison.
- Pin: 2a765823a394 (the stage-1 handoff carried the same pin and was used as leads).
- Nothing was built or run. No independent check could be started in stage 2 (no tool to launch the verifier agent), so every stage-2 finding is unresolved.

## Entry points

- Listener: gunicorn 0.0.0.0:8000, 2 workers x 2 threads (Dockerfile:29); dispatch config/urls.py:4-13; 188 route patterns plus the admin site.
- Pre-authentication (80): accounts/urls.py:4 (session, register, login), :5 (account-capacity), :6 (<purpose>/request, /confirm), :7 (email-links/consume), :8 (google, callback), :9 (phone stubs), :15 (contact); library/urls.py:8-12 (home, catalog, search, collections x2, works, editions, units, audio-previews, previews, covers, rendition); billing/urls.py:6 (plans stub, webhooks/razorpay); learning/urls.py:3 (tracks); operations/urls.py:3 (health live, ready); web/urls.py:7-30, 32, 34-39, 45-47, 49-52, 56-58, 60-66, 69; config/urls.py:5 (admin login, logout).
- Member (91): accounts/urls.py:10-15, 18, 22-27, 31-34; library/urls.py:12-15; billing/urls.py (21); learning/urls.py:3-7 (8); reader/urls.py:3-11; web/urls.py:31, 33, 40-44, 48, 53-55, 59.
- Staff (19 plus admin): library/urls.py:4-7, 15-20; billing/urls.py:5, 9-11, 26-27; accounts/urls.py:28.
- Background: run_maintenance every minute (deployment/maintenance.render.yaml:22-23) -> core/jobs.py:20-87 processes pre-auth-created jobs (email_action, contact_support, payment_event_reconcile); daily export (deployment/export.render.yaml:14-15).

## Authentication boundary locations (one per mechanism)

- Password sign-in: accounts/services.py:245 (authenticate) -> :249 (login) -> accounts/signals.py:8 (bind_device, accounts/services.py:222-240).
- Django admin sign-in: accounts/admin_forms.py:20 -> Django login -> accounts/signals.py:8.
- Email sign-in link (MAISON_EMAIL_LINK=true): accounts/services.py:177, 184 -> :171.
- Google OIDC (MAISON_GOOGLE_OAUTH=true): accounts/google.py:196, 199 -> allauth login -> accounts/signals.py:8.
- Per-request session: accounts/models.py:45-46 (auth hash with session_epoch) and accounts/middleware.py:16 (device binding); failure logout :25.
- Staff second factor: accounts/mfa.py:51, 114 -> crossing :88, 102, 118 (django_otp.login); consulted accounts/middleware.py:48.
- Member reauthentication: accounts/views.py:159 -> :161; Google reauth accounts/google.py:144-146.
- Password check without sign-in: accounts/enrollment.py:70, 79.
- Capability tokens: accounts/services.py:177, 184.
- Peer secrets: operations/middleware.py:162 (edge), operations/views.py:24 (probe), billing/services.py:262 (webhook), :252 (checkout callback).
- Staff MFA boundary is configuration-created: STAFF_MFA_REQUIRED = not LOCAL (config/settings.py:37).

## Implemented state machine (summary)

- No enum; state lives in session keys, user fields and rows.
- Session keys: Django auth keys (login at accounts/services.py:171, 249; logout :262, accounts/middleware.py:25); device_id, session_epoch, reauthenticated_at, staff_last_seen (accounts/services.py:237; accounts/middleware.py:24; accounts/views.py:161, 179; accounts/google.py:146; accounts/admin_site.py:27); otp_device_id (accounts/mfa.py:88, 102, 118); allauth OAuth state (accounts/google.py:248, 216). Rotation: Django login; accounts/services.py:200 only.
- Cookies: device binding (accounts/middleware.py:33-35), CSRF (accounts/services.py:274, 200).
- User fields: is_verified (accounts/services.py:167, 192; accounts/signals.py:24, 28), session_epoch (accounts/views.py:173; accounts/services.py:211; accounts/admin_site.py:23), guardian_managed (accounts/enrollment.py:87).
- Dispatch: one URL resolver; json_endpoint (core/api.py:93-111: method, auth, verified); SSR require_* + domain_view (web/views.py:97-114) + member_required (:127-133); staff by middleware prefix plus in-handler checks.

## Security enforcement points recorded

- Profile switch: config/settings.py:23-38 (MAISON_ENV unset = local: DEBUG on, no staff MFA, no edge check, India-first off).
- Edge secret: operations/middleware.py:159-165 (all paths but /api/v1/health/live; production only).
- Territory gate: operations/middleware.py:172-186 (India-first; health and legal pages exempt).
- /bn/ redirect runs before the edge check: web/middleware.py:5-15.
- Device binding and staff idle: accounts/middleware.py:13-30.
- Staff MFA by prefix (/api/v1/staff/, /admin/ except login/logout): accounts/middleware.py:44-57.
- In-handler staff MFA: library/services.py:129; billing/subscriptions.py:166; accounts/guardian.py:77, 147.
- Review permission without MFA: web/views.py:593, 672; operations/review.py:196 (F201).
- JSON auth and verified email: core/api.py:100, 102. SSR member guard: web/views.py:127-133 (not on learning track/lesson/question pages, F202).
- Freshness (5 min): accounts/views.py:34-38; accounts/mfa.py:25-28.
- Middleware rate limits: core/rate_limits.py:10-11, 83-111 (member policies when signed in; authentication/registration/email_action for /auth/ contract paths and 5 SSR form aliases). Contract policies public_read, search, contact, phone_challenge, health, provider_webhook are not applied by it; /admin/login/ not covered (F204).
- In-code rate limits: accounts/services.py:103, 134, 143, 153, 244; accounts/enrollment.py:69; accounts/views.py:155, 325 (contact keyed by submitted email, 5/3600); accounts/mfa.py:63, 75, 94, 108.
- Free-access learning gate: learning/services.py:15-19 (sign-in only when MAISON_FREE_ACCESS=true). Free-purchase guard: billing/checkout.py:17-19.
- Signatures: billing/services.py:247-263 (HMAC before parse/reconcile). Probe: operations/views.py:23-25.
- OAuth intent binding: accounts/google.py:65-79, 208-223.
- Feature validation: config/settings.py:349-386 (phone_otp, recurring_billing, international_checkout rejected in production at :385-386).
- Body limits: config/settings.py:215-218; core/api.py:31-32.
- Draft review gate: library/services.py:126-129. Public cache ledger: operations/cache.py:26-49, 142-167.

## Counts

- Inventory items: 26 (24 before authentication, 2 before the staff MFA transition; all 0-click).
- Intended-early: 24. Unintended-early confirmed: 0; recorded unresolved: 2 (E22/F202, E26/F201). Unknown: 0.

## Summary numbers

- Core: 24,468 lines (non-test, non-migration Python in the nine packages, management commands included).
- Reachable before authentication: 4,391 lines, 336 units, 48 files = 17.9% of core (any accepted configuration); about 4,029 lines = 16.5% with optional features at defaults in production.
- Reachable before the staff MFA transition (staff-only code): 528 lines = 2.2% (126 MFA verification, 402 Monday review path).
- Pre-auth dispatchable routes: 80 of 189 route groups.
- Confirmed findings: 0. Unresolved: F201, F202, F203, F204.

## Open items

- F201 (unresolved): Monday review page and cover route run for a password-only staff session; review.decide approves publication-gating items without MFA.
- F202 (unresolved): with MAISON_FREE_ACCESS off, SSR learning pages show lesson text and interview model answers/rubrics to visitors; the API requires sign-in.
- F203 (unresolved): MFA step-up does not rotate session key, CSRF token or device binding.
- F204 (unresolved, flagged): /admin/login/ password check has no attempt limit; chain F204 -> F201.
- U1-U3 unproven: allauth AccountMiddleware; Django admin internals; allauth OAuth callback order.
- Question: is the Monday review page meant to require the staff authenticator? (F201)
- Question: with free access off, are free tracks' lesson text and model answers meant to be public? (F202)
- Question: is the MFA step-up a "privilege change" under contracts/database-model.md:13? (F203)
- Question: does the Cloudflare edge rate-limit POST /admin/login/? (F204)
- Lead for stage 3: MAISON_ENV unset in the container image (Dockerfile sets none) selects the local profile, which removes the edge check, staff MFA and India-first gate together.
- Lead for stage 3: MAISON_FREE_ACCESS toggles learning sign-in (learning/services.py:15-19) and purchases (billing/checkout.py:17-19) at once; F202 exists only with it off.
