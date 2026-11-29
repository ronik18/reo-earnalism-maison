# Stage 3 inventory: configuration interaction audit

Target: /home/user/reo-earnalism-maison (Earnalism Maison, Django). Pin: 2a765823a394. Every line reference is to that pin. Nothing was built or run.

Sections:
1. Runtime option inventory
2. Resolution order and normalization writes
3. Doc-vs-code mismatches
4. Enforcement points
5. Security-relevant classification and exclusions
6. Interaction map
7. Guards and truth tables per enforcement point
8. Declared vs required constraints
9. Known combinations
10. Candidates: findings, unproven, screened
11. Measurements
12. Residue not covered

## 1. Runtime option inventory

Sources of runtime configuration found by reading the parsers:
- Environment variables: config/settings.py (one module, evaluated once per process start), plus direct `os.getenv` reads in job and tool modules.
- The optional dotenv file named by `MAISON_ENV_FILE`.
- CLI arguments of 30 management commands and 3 module entry points.
- Fixed gunicorn flags in the image (Dockerfile:29).
- Repository files read at runtime (listed at the end of 1.3).

### 1.1 Environment options read by the Django web and maintenance processes (80)

Columns: user-facing name | internal variable | type | default | validation at load | read sites.
In the defaults, "L/P" means local/test profile vs production profile.

| # | Name | Internal | Type | Default | Validation | Read sites |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | MAISON_ENV_FILE | (dotenv load) | path | unset | none | config/settings.py:13-15 |
| 2 | MAISON_ENV | ENVIRONMENT, LOCAL and derived | enum local/test/production | local | settings.py:24-25 | settings.py:23-38, :40, :52, :55, :126, :139, :142, :146, :181, :184, :202-211, :237, :249, :251, :253-256, :262, :270, :272, :275-276, :279-280, :316, :381, :385, :388. The LOCAL read sites are listed in 7 and include operations/middleware.py:132, :159; core/rate_limits.py:56; accounts/middleware.py:43; library/services.py:42, :129; billing/subscriptions.py:166; library/storage.py:24 |
| 3 | MAISON_SERVICE_TERRITORIES | MAISON_SERVICE_TERRITORIES | CSV of ISO codes | IN | config/territories.py:7-18 (whitelist), :24-29 (account mode), :32-39 (notice) | operations/middleware.py:175; web/legal.py:40, :66, :68 |
| 4 | DJANGO_SECRET_KEY | SECRET_KEY | string | L: .local/django.secret, P: none | P: length 40 or more (settings.py:49-50); ignored in L | Django sessions and signing; accounts/services.py:33-35, :86, :175; library/stream_upload.py:82; reader/download_services.py:206-207, :215; settings.py:275 |
| 5 | ALLOWED_HOSTS | ALLOWED_HOSTS | CSV | L: fixed list, env ignored | non-empty, no `*` (settings.py:53-54) | Django host validation; operations/cache.py:29 |
| 6 | CSRF_TRUSTED_ORIGINS | CSRF_TRUSTED_ORIGINS | CSV | L: two loopback origins, P: empty | none | Django CSRF |
| 7 | DATABASE_URL | selected_database_url (pooled) | URL | empty | scheme postgres; P: sslmode verify-full (settings.py:134-143) | settings.py:131-150 |
| 8 | DATABASE_DIRECT_URL | DATABASE_DIRECT_URL | URL | empty | P: required (:126-127); direct endpoint, same database (:171-185); P: verify-full | settings.py:125, :131, :171-200 |
| 9 | DATABASE_URL_UNPOOLED | DATABASE_DIRECT_URL (alias, used when 8 is unset) | URL | empty | as 8 | settings.py:125 |
| 10 | MAISON_DATABASE_ROLE | DATABASE_CONNECTION_ROLE | enum pooled/direct | pooled | :129-133 | settings.py:131, :159; operations/management/commands/configure_database_timeouts.py:12 |
| 11 | DATABASE_SSL_ROOT_CERT | OPTIONS.sslrootcert | path | platform CA or `system` | none | settings.py:156, :198 |
| 12 | MAISON_TEST_DB_NAME | DATABASES.default.TEST.NAME | string | test_maison | none | settings.py:165 |
| 13 | EMAIL_BACKEND | EMAIL_BACKEND | dotted path | L: file backend, P: empty | P: must be SMTP (:251-252, :272) | Django mail; qualify_email_transport.py:38 |
| 14 | EMAIL_HOST | EMAIL_HOST | string | empty | SMTP: required (:249) | Django SMTP; qualify_email_transport.py:41 |
| 15 | EMAIL_PORT | EMAIL_PORT | int | 465 | SMTP: 465 or 587 (:249) | Django SMTP |
| 16 | EMAIL_HOST_USER | EMAIL_HOST_USER | string | empty | P+SMTP: required (:249) | Django SMTP; qualify:43 |
| 17 | EMAIL_HOST_PASSWORD | EMAIL_HOST_PASSWORD | string | empty | as 16 | as 16 |
| 18 | EMAIL_USE_SSL | EMAIL_USE_SSL | bool | true | bool_setting; not together with TLS (:246) | Django SMTP; qualify:40 |
| 19 | EMAIL_USE_TLS | EMAIL_USE_TLS | bool | false | as 18 | as 18 |
| 20 | EMAIL_TIMEOUT | EMAIL_TIMEOUT | float | 8 | more than 0 and at most 8 (:246) | accounts/email_delivery.py:14; qualify:45 |
| 21 | PUBLIC_BASE_URL | PUBLIC_BASE_URL | URL | L: http://127.0.0.1:8008, P: empty | P: https, host, no user (:254-255) | settings.py:360; operations/cache.py:28, :231; operations/providers.py:28; accounts/email_delivery.py:16, :51; accounts/google.py:57; library/r2_qualification.py:74; library/services.py:294; library/catalog_query.py:144; reader/download_services.py:84, :210; web/views.py:752 |
| 22 | EMAIL_FROM_ADDRESS | DEFAULT_FROM_EMAIL | string | L: maison@localhost.test | P: required (:272) | accounts/email_delivery.py:30 |
| 23 | SUPPORT_EMAIL | SUPPORT_EMAIL | string | empty | none | accounts/views.py:322; accounts/services.py:332-333; web/legal.py:77; web/views.py:544 |
| 24 | EARNALISM_PUBLIC_GRIEVANCE_OFFICER_NAME | same | string | empty | strip | web/legal.py:77 |
| 25 | ORIGIN_SHARED_SECRET | ORIGIN_SHARED_SECRET | string | empty | P: length 32 or more (:276-277) | operations/middleware.py:161-162 |
| 26 | HEALTH_PROBE_SECRET | HEALTH_PROBE_SECRET | string | L: SECRET_KEY, P: empty | P: length 32 or more (:276-277); none in L | operations/views.py:24 |
| 27 | MEDIA_STORAGE_BACKEND | MEDIA_STORAGE_BACKEND | enum local/r2 | L: local, P: r2 | P: must be r2 (:280-281) | library/storage.py:23-26; operations/middleware.py:99 |
| 28 | R2_ACCOUNT_ID | R2_ACCOUNT_ID | 32 hex | empty | r2: format (:294) | settings.py:283; operations/static_assets.py:79 |
| 29 | R2_ENDPOINT_URL | R2_ENDPOINT_URL | URL | derived from 28 (:283) | r2: exact account endpoint (:294-296) | library/storage.py:42-45; operations/middleware.py:99-100; library/r2_qualification.py:20; operations/static_assets.py:79 |
| 30 | R2_PRIVATE_BUCKET | R2_PRIVATE_BUCKET | string | empty | r2: required (:297) | library/storage.py:48, :55; operations/static_assets.py:83 |
| 31 | R2_PUBLIC_BUCKET | R2_PUBLIC_BUCKET | string | empty | at use (operations/static_assets.py:81-84) | static_assets.py:80, :119 |
| 32 | R2_PUBLIC_UPLOAD_KEY_ID | same | string | empty | at use (:83-84) | static_assets.py:80 |
| 33 | R2_PUBLIC_UPLOAD_SECRET | same | string | empty | at use | static_assets.py:80 |
| 34 | R2_PUBLIC_ASSET_HOST | R2_PUBLIC_ASSET_HOST | URL | empty | :299-307; P: required (:316-317) | settings.py:318-319; operations/middleware.py:97 |
| 35 | R2_APPLICATION_KEY_ID | same | string | empty | r2: required (:297) | library/storage.py:46-47; static_assets.py:84 |
| 36 | R2_APPLICATION_SECRET | same | string | empty | r2: required | library/storage.py:47 |
| 37 | R2_UPLOAD_KEY_ID | same | string | empty | r2: required | library/storage.py:46-47; static_assets.py:84 |
| 38 | R2_UPLOAD_SECRET | same | string | empty | r2: required | library/storage.py:47 |
| 39 | STATIC_RELEASE_ID | STATIC_RELEASE_ID | 64 hex | empty | :312-315; P: required (:316) | settings.py:318-319 |
| 40 | MAISON_REINVEST_SHARE_PERCENT | same | int 0-100 | 30 | :322-332 | billing revenue reporting |
| 41 | MAISON_REVIEW_STANDING_FROM | same | aware datetime | None | :335-342 | operations/review.py:47-55 |
| 42 | MAISON_SOCIAL_JOURNAL_DIR | same | path | .local/social-journal | none | operations/management/commands/post_approved.py:63 |
| 43 | MAISON_FREE_ACCESS | FREE_ACCESS_ENABLED | bool | false | bool_setting | learning/services.py:16, :55; billing/checkout.py:18; billing/services.py:31, :89; library/services.py:105, :600; library/catalog_query.py:111; web/legal.py:46; web/views.py:71 |
| 44 | MAISON_AUDIO | FEATURES['audio'] | bool | false | P: needs r2 (:381-382) | library/audio_preview.py:35; library/services.py:776, :1158; library/timing.py:42, :63; library/views.py:226; reader/download_services.py:52, :98; web/views.py:165, :243, :248, :277, :852, :907, :953, :977 |
| 45 | MAISON_VIDEO | FEATURES['video'] | bool | false | needs the Stream profile (:375-380) | library/stream.py:189; library/views.py:226; operations/middleware.py:107; web/views.py:248, :869 |
| 46 | MAISON_OFFLINE_TEXT_AUDIO | FEATURES['offline_text_audio'] | bool | false | P: needs r2 (:381-382) | reader/download_services.py:20; web/views.py:72, :242 |
| 47 | MAISON_EMAIL_LINK | FEATURES['email_link'] | bool | false | bool_setting | accounts/services.py:151, :162, :275; accounts/email_delivery.py:49; web/views.py:58, :429, :486 |
| 48 | MAISON_GOOGLE_OAUTH | FEATURES['google_oauth'] | bool | false | needs a client (:368-369) | accounts/google.py:55; web/views.py:59, :538 |
| 49 | MAISON_PHONE_OTP | FEATURES['phone_otp'] | bool | false | P: rejected (:385-386) | accounts/services.py:275 (shown to the client only) |
| 50 | MAISON_RECURRING_BILLING | FEATURES['recurring_billing'] | bool | false | P: rejected | accounts/services.py:275 (shown to the client only) |
| 51 | MAISON_INTERNATIONAL_CHECKOUT | FEATURES['international_checkout'] | bool | false | P: rejected | none beyond settings.py:385 |
| 52 | MAISON_GIFT | FEATURES['gift'] | bool | false | bool_setting | never read |
| 53 | MAISON_FAMILY | FEATURES['family'] | bool | false | bool_setting | never read |
| 54 | MAISON_MINOR_PROFILES | FEATURES['minor_profiles'] | bool | false | bool_setting | never read |
| 55 | MAISON_TIMED_RECORDED_PRACTICE | FEATURES['timed_recorded_practice'] | bool | false | bool_setting | never read |
| 56 | MAISON_CLIPS | FEATURES['clips'] | bool | false | bool_setting | never read (accounts/services.py:275 hard-codes `'clips':False`) |
| 57 | MAISON_WORD_READ_ALONG | FEATURES['word_read_along'] | bool | false | bool_setting | accounts/services.py:275 (shown to the client only) |
| 58 | MAISON_DICTIONARY | FEATURES['dictionary'] | bool | false | bool_setting | never read |
| 59 | MAISON_VIDEO_TRINITY | FEATURES['video_trinity'] | bool | false | bool_setting | never read |
| 60 | MAISON_VIDEO_DOWNLOAD | FEATURES['video_download'] | bool | false | bool_setting | never read |
| 61 | GOOGLE_CLIENT_ID | GOOGLE_CLIENT_ID, SOCIALACCOUNT_PROVIDERS | string | empty | google_oauth: suffix (:368) | accounts/google.py:58; allauth |
| 62 | GOOGLE_CLIENT_SECRET | same | string | empty | google_oauth: required | accounts/google.py:58; allauth |
| 63 | STREAM_ACCOUNT_ID | same | 32 hex | empty | video: required (:377) | library/stream.py:50 |
| 64 | STREAM_API_TOKEN | same | string | empty | video: required | library/stream.py:51 |
| 65 | STREAM_SIGNING_KEY_ID | same | string | empty | video: required | library/stream.py:83 |
| 66 | STREAM_SIGNING_PRIVATE_KEY | same | PEM | empty | video: required | library/stream.py:86, :205 |
| 67 | STREAM_CUSTOMER_HOST | same | host | empty | video: pattern (:378) | library/stream.py:43; operations/middleware.py:106-108 |
| 68 | SECURITY_EVENT_LOGGING | same | bool | L: false, P: true | bool_setting | operations/middleware.py:142 |
| 69 | CLOUDFLARE_ZONE_ID | same | 32 hex | empty | at use (operations/providers.py:31) | providers.py:26 |
| 70 | CLOUDFLARE_CACHE_PURGE_TOKEN | same | string | empty | at use | providers.py:27 |
| 71 | RAZORPAY_ENABLED | same | bool | false | :419-423 | billing/razorpay.py:14; operations/middleware.py:102 |
| 72 | RAZORPAY_MODE | same | enum test/live | test | :417-418 | billing/razorpay.py:18; billing/webhooks.py:30; billing/subscriptions.py:37 |
| 73 | RAZORPAY_KEY_ID | same | string | empty | enabled: prefix `rzp_<mode>_` (:420) | razorpay.py:18-19 |
| 74 | RAZORPAY_KEY_SECRET | same | string | empty | enabled: required | razorpay.py:18-19; billing/views.py:103-106 |
| 75 | RAZORPAY_WEBHOOK_SECRET | RAZORPAY_WEBHOOK_SECRETS[0] | string | empty | enabled: tuple non-empty (:420) | billing/views.py:89 |
| 76 | RAZORPAY_PREVIOUS_WEBHOOK_SECRET | RAZORPAY_WEBHOOK_SECRETS[1] | string | empty | none | billing/views.py:89 |
| 77 | MERCHANT_ENTITY_CONFIG_VERSION | same | string | empty | enabled: required | razorpay.py:20 |
| 78 | RAZORPAY_LIVE_APPROVED | same | bool | false | live: required (:422-423) | razorpay.py:22 |
| 79 | MERCHANT_FINANCE_POLICY | same | JSON object | {} | object (:411-416) | billing/finance.py:12; billing/institution.py:33 |
| 80 | DJANGO_SETTINGS_MODULE | (Django) | module | config.settings (setdefault) | none | manage.py:6; config/wsgi.py:2 |

### 1.2 Environment options read by separate jobs and operator tools (19)

| # | Name | Read site | Type and default | Validation |
| --- | --- | --- | --- | --- |
| 81 | MAISON_BACKUP_DATABASE_URL | operations/scheduled_export.py:30; operations/management/commands/export_database.py:21 | URL, empty | operations/database_export.py:105-118 (direct host, verify-full except local loopback) |
| 82 | BACKUP_AGE_RECIPIENT | same files | age key, empty | database_export.py:157-158 |
| 83 | BACKUP_R2_ENDPOINT | operations/scheduled_export.py:21 | URL, empty | ArchiveConfig.validate (operations/database_archive.py) |
| 84 | BACKUP_R2_BUCKET | :21 | string, empty | as 83 |
| 85 | BACKUP_R2_KEY_ID | :22 | string, empty | as 83 |
| 86 | BACKUP_R2_SECRET | :22 | string, empty | as 83 |
| 87 | BACKUP_HELD_PREFIXES | :23 | JSON list, [] | JSON parse |
| 88 | SECURITY_LOG_ARCHIVE_ENABLED | operations/security_log_archive.py:512 | string, false | lower-case compare only |
| 89 | SECURITY_LOG_HELD_PREFIXES | :514 | JSON list, [] | list check |
| 90 | RENDER_LOG_READ_TOKEN | :518 | string, empty | LogConfig |
| 91 | SECURITY_LOG_INCEPTION_UTC | :518 | datetime, empty | LogConfig |
| 92 | SECURITY_LOG_AGE_RECIPIENT | :519 | age key, empty | SecurityLogs |
| 93 | RENDER_GIT_COMMIT | operations/scheduled_runs.py:47 | string, empty | none |
| 94 | QUALIFICATION_TARGET_DATABASE_URL | operations/qualification/restore_scheduled_archive.py:148 | URL, empty | tool |
| 95 | MAISON_ORIGIN | operations/production_delivery.py:22-25 | URL | library/production_handoff.py:97-101 (https or loopback) |
| 96 | MAISON_SESSION_COOKIE | same | cookie | no CR/LF (:102-103) |
| 97 | MAISON_CSRF_TOKEN | same | token | no CR/LF |
| 98 | EARNALISM_<PLATFORM>_ACCESS_TOKEN (YOUTUBE, INSTAGRAM, FACEBOOK, X) | operations/production_delivery.py:82; operations/management/commands/post_approved.py:48, :111 | bearer token | present |
| 99 | EARNALISM_META_GRAPH_VERSION | operations/production_delivery.py:95 | string | none |

Internal variables: the 99 names map onto 97 internal variables. `DATABASE_URL_UNPOOLED` is an alias of `DATABASE_DIRECT_URL`, and the two webhook-secret names form one tuple. Seventeen of the 97 are keys of `FEATURES`.

### 1.3 CLI arguments (159 in 33 parsers)

The 159 `add_argument` calls are spread over:
- 30 of the 32 management commands. `seed_local_pilot` and `configure_database_timeouts` take none.
- 3 module entry points: operations/scheduled_export.py, operations/production_delivery.py and operations/build_production_notebook.py.

The full list is the output of `grep -rn "add_argument(" */management/commands/ operations/*.py` at the pin. The security-relevant subset is in 5.2.

Fixed CLI: Dockerfile:29 runs gunicorn with `--bind 0.0.0.0:8000 --workers 2 --worker-class gthread --threads 2 --timeout 30 --graceful-timeout 30 --max-requests 2000 --max-requests-jitter 200`. The blueprints run fixed commands:
- deployment/maintenance.render.yaml:23: `run_maintenance --apply-retention --run-source scheduled --max-seconds 45 --batch-size 25`
- deployment/export.render.yaml:15: `python -m operations.scheduled_export --apply-retention`

Repository files read at runtime, which are not operator options:
- contracts/publication-policy.json (whitelist, validated at settings.py:16-21)
- contracts/territory-notices.json (settings.py:36)
- contracts/openapi.yaml (rate-limit policies, core/rate_limits.py:14-25)
- .local/database.json (local database, settings.py:146-148)
- .local/django.secret (local key, settings.py:42-46)

## 2. Resolution order and normalization writes

Precedence, highest first:
1. The process environment.
2. The file named by `MAISON_ENV_FILE`, loaded with `override=False` (settings.py:13-15). It fills only names that are absent from the process environment.
3. Code defaults in settings.py, many of them chosen by profile.

There are no includes, no conditional blocks other than the profile, and no reload path: settings are evaluated once per process.

Each deployed process has its own environment:
- The web service's environment is not in the repository.
- The maintenance cron's is deployment/maintenance.render.yaml:24-84.
- The export cron's is deployment/export.render.yaml:16-30. That process does not load Django (operations/scheduled_export.py:1-13).

`DJANGO_SETTINGS_MODULE` is set only with `setdefault`, so the environment wins (manage.py:6, config/wsgi.py:2).

Normalization writes, where one value rewrites or defaults another:

| # | Code | Write |
| --- | --- | --- |
| N1 | settings.py:26 | LOCAL = MAISON_ENV != production (so `test` behaves as `local`) |
| N2 | settings.py:27, :29, :37, :38, :262, :270 | MAISON_LOCAL_FIXTURES, INDIA_FIRST_LAUNCH_ENABLED, STAFF_MFA_REQUIRED, DEBUG, GUARDIAN_AUTHORIZATION_ENABLED, GUARDIAN_AUTHORIZATION_POLICIES from LOCAL |
| N3 | settings.py:40-50 | SECRET_KEY from .local/django.secret in L (DJANGO_SECRET_KEY ignored) |
| N4 | settings.py:52 | ALLOWED_HOSTS fixed in L (env ignored) |
| N5 | settings.py:55 | CSRF_TRUSTED_ORIGINS default by profile |
| N6 | settings.py:125 | DATABASE_DIRECT_URL from DATABASE_URL_UNPOOLED |
| N7 | settings.py:131 | database URL chosen by MAISON_DATABASE_ROLE |
| N8 | settings.py:139-141, :181-183 | sslmode default by profile; forced to verify-full for *.neon.tech hosts (a strengthening) |
| N9 | settings.py:154-156, :196-198 | sslrootcert from DATABASE_SSL_ROOT_CERT or the platform CA |
| N10 | settings.py:159-160 | statement and lock timeouts omitted for a pooled `-pooler.` host |
| N11 | settings.py:202-211 | cookie names, Secure flags, SSL redirect and HSTS by profile |
| N12 | settings.py:237, :253, :256 | EMAIL_BACKEND, PUBLIC_BASE_URL and DEFAULT_FROM_EMAIL defaults by profile |
| N13 | settings.py:275 | HEALTH_PROBE_SECRET defaults to SECRET_KEY in L |
| N14 | settings.py:279 | MEDIA_STORAGE_BACKEND default by profile |
| N15 | settings.py:283 | R2_ENDPOINT_URL from R2_ACCOUNT_ID |
| N16 | settings.py:318-319 | STATIC_URL from R2_PUBLIC_ASSET_HOST and STATIC_RELEASE_ID |
| N17 | settings.py:360 | GOOGLE_REDIRECT_URI from PUBLIC_BASE_URL |
| N18 | settings.py:388 | SECURITY_EVENT_LOGGING default by profile |
| N19 | settings.py:407 | RAZORPAY_WEBHOOK_SECRETS from two names |
| N20 | operations/middleware.py:132, :168-171 | request territory defaults by profile, and is replaced by X-Maison-Country and CF-Connecting-IP only after the origin secret matches |
| N21 | accounts/services.py:33 | EMAIL_ACTION_HASH_KEY looked up on settings and never defined, so SECRET_KEY is always used |
| N22 | operations/management/commands/post_approved.py:63 | settings value first, env fallback (the fallback is dead, because settings always defines it) |

Paths by which a security-relevant setting is silently overridden:
- N3, N4, N13 and N18 under the local profile (see F304).
- Precedence 1 over 2 for any name set in both.
- N21 (see mismatch M1).

## 3. Doc-vs-code mismatches (12)

| # | Mismatch |
| --- | --- |
| M1 | contracts/runtime-config.json `required_environment_names` lists `EMAIL_ACTION_HASH_KEY`. settings.py never reads it, and accounts/services.py:33 falls back to DJANGO_SECRET_KEY for email-action signing, token digests, device-binding digests and rate-limit keys. |
| M2 | runtime-config.json lists `BACKUP_BUCKET`, `BACKUP_KEY_ID`, `BACKUP_SECRET`, `BACKUP_ENCRYPTION_RECIPIENT`. The code reads `BACKUP_R2_BUCKET`, `BACKUP_R2_KEY_ID`, `BACKUP_R2_SECRET`, `BACKUP_AGE_RECIPIENT` (and `BACKUP_R2_ENDPOINT`, `MAISON_BACKUP_DATABASE_URL`). |
| M3 | runtime-config.json lists `SMS_PROVIDER_CONFIG` and `SMS_APPROVED_MONTHLY_SPEND_LIMIT`; no code reads them. |
| M4 | runtime-config.json gives the export command as `manage.py export_database --encrypted --manifest`; deployment/export.render.yaml:15 runs `python -m operations.scheduled_export --apply-retention`. |
| M5 | runtime-config.json gives the maintenance command without `--apply-retention --run-source scheduled`, which deployment/maintenance.render.yaml:23 passes. |
| M6 | The environment names `MAISON_<FEATURE>` appear in no document except `MAISON_AUDIO` (3 files). runtime-config.json lists the feature keys but not the variable names. |
| M7 | Eight feature switches are accepted and never read: MAISON_GIFT, MAISON_FAMILY, MAISON_MINOR_PROFILES, MAISON_TIMED_RECORDED_PRACTICE, MAISON_CLIPS, MAISON_DICTIONARY, MAISON_VIDEO_TRINITY, MAISON_VIDEO_DOWNLOAD. Four more are read only for display or production rejection: MAISON_WORD_READ_ALONG, MAISON_PHONE_OTP, MAISON_RECURRING_BILLING, MAISON_INTERNATIONAL_CHECKOUT. |
| M8 | Named in no document: SECURITY_EVENT_LOGGING, STREAM_CUSTOMER_HOST, RAZORPAY_PREVIOUS_WEBHOOK_SECRET, SECURITY_LOG_ARCHIVE_ENABLED, RENDER_LOG_READ_TOKEN, SECURITY_LOG_INCEPTION_UTC, SECURITY_LOG_AGE_RECIPIENT, QUALIFICATION_TARGET_DATABASE_URL, EARNALISM_META_GRAPH_VERSION. |
| M9 | runtime-config.json `"privileged_mfa_required": true`; the code requires it only in production (settings.py:37). |
| M10 | post_approved.py:63's environment fallback for MAISON_SOCIAL_JOURNAL_DIR is dead (settings.py:344 always defines it). |
| M11 | The settings.py:1 docstring says "never local fallbacks", but an unset MAISON_ENV silently selects the local profile (F304). |
| M12 | SECURITY_LOG_ARCHIVE_ENABLED treats every value but `true` as disabled (security_log_archive.py:512). bool_setting would reject such values (settings.py:233-234). |

The documentation search was a whole-word grep of every .md, .json, .yaml and .yml file, leaving out skills/, .agents/, node_modules and this plugin's output directories.

## 4. Enforcement points (47)

Mechanism, enforcement point, protected handlers or resources, and the option terms in its guard.

Authentication

| EP | Location | Protects | Option terms |
| --- | --- | --- | --- |
| EP1 | password sign-in accounts/services.py:243-251 | member and staff sessions | none |
| EP2 | admin sign-in accounts/admin_forms.py:15-22 plus Django | /admin/ | none |
| EP3 | email-link sign-in accounts/services.py:150-171; web/views.py:426-435, :482-495; worker accounts/email_delivery.py:49 | magic sign-in | MAISON_EMAIL_LINK (web and worker) |
| EP4 | Google OIDC accounts/google.py:54-62, :65-79 | Google sign-in, link, reauth | MAISON_GOOGLE_OAUTH, GOOGLE_*, PUBLIC_BASE_URL, MAISON_ENV |
| EP5 | session and device binding accounts/middleware.py:13-30; accounts/services.py:222-240 | every authenticated request | MAISON_ENV (cookie name and Secure), DJANGO_SECRET_KEY (digest) |
| EP6 | staff MFA by prefix accounts/middleware.py:43-57 | /admin/, /api/v1/staff/ | MAISON_ENV |
| EP7 | in-handler staff MFA library/services.py:126-129; billing/subscriptions.py:166 | draft review, mandate identities | MAISON_ENV |
| EP8 | guardian review MFA accounts/guardian.py:72-78, :140-148 | guardian decisions | none |
| EP9 | reauthentication freshness accounts/views.py:34-38; accounts/mfa.py:25-28 | sensitive account actions | none |
| EP10 | edge origin secret operations/middleware.py:159-165 | every path but /api/v1/health/live | MAISON_ENV, ORIGIN_SHARED_SECRET |
| EP11 | readiness probe secret operations/views.py:23-25 | /api/v1/health/ready | MAISON_ENV, HEALTH_PROBE_SECRET (DJANGO_SECRET_KEY default) |
| EP12 | webhook HMAC billing/views.py:88-89; billing/services.py:256-263 | /api/v1/webhooks/razorpay | RAZORPAY_ENABLED, keys, mode, webhook secrets |
| EP13 | checkout callback HMAC billing/views.py:103-106; billing/services.py:247-253 | payment verification | RAZORPAY_KEY_SECRET |
| EP14 | email-action capability tokens accounts/services.py:83-86, :174-185 | verify, reset, magic links | DJANGO_SECRET_KEY |

Authorization

| EP | Location | Protects | Option terms |
| --- | --- | --- | --- |
| EP15 | JSON auth and verified email core/api.py:100-103 | member APIs | none |
| EP16 | SSR member guard web/views.py:127-133 | member pages | none |
| EP17 | content access library/services.py:159-181 | reader/audio/video content | MAISON_FREE_ACCESS (price only), MAISON_ENV (draft MFA) |
| EP18 | rights selection library/services.py:79-96; library/catalog_query.py:26-45 | rights windows and territories | MAISON_ENV (test-only rights) |
| EP19 | entitlement eligibility billing/services.py:29-47 | paid formats | MAISON_FREE_ACCESS |
| EP20 | capture to entitlement billing/services.py:127-205 | paid grants | MAISON_ENV (synthetic), RAZORPAY_ENABLED, RAZORPAY_MODE, RAZORPAY_LIVE_APPROVED |
| EP21 | purchase eligibility billing/checkout.py:17-34, :72-84 | new orders | MAISON_FREE_ACCESS, RAZORPAY_MODE |
| EP22 | learning free-rollout gate learning/services.py:15-19, :55 | learning tracks | MAISON_FREE_ACCESS |
| EP23 | media grants library/services.py:770-777; library/stream.py:188-206; library/audio_preview.py:33-61 | online media | MAISON_AUDIO, MAISON_VIDEO, STREAM_* |
| EP24 | offline licences reader/download_services.py:19-21, :48-61, :87-110 | downloads | MAISON_OFFLINE_TEXT_AUDIO, MAISON_AUDIO |
| EP25 | local-only delivery routes library/views.py:234, :384; reader/download_services.py:204, :213; billing/documents.py:218; billing/invoices.py:159; accounts/views.py:298, :308; accounts/guardian_views.py:106 | local file transports | MAISON_ENV, MEDIA_STORAGE_BACKEND |
| EP26 | review standing permission operations/review.py:47-84 | automatic approval of post items | MAISON_REVIEW_STANDING_FROM |
| EP27 | guardian authority accounts/guardian.py:50-62, :203-216, :471-473 | guardian-managed accounts | MAISON_ENV |

Transport security and cryptographic parameters

| EP | Location | Protects | Option terms |
| --- | --- | --- | --- |
| EP28 | database TLS settings.py:134-160, :171-199 | database link | MAISON_ENV, DATABASE_URL, DATABASE_DIRECT_URL/UNPOOLED, DATABASE_SSL_ROOT_CERT, MAISON_DATABASE_ROLE |
| EP29 | SMTP TLS and auth settings.py:243-252; qualify_email_transport.py:38-60 | email link | EMAIL_*, MAISON_ENV |
| EP30 | private storage settings.py:279-298; library/storage.py:22-52 | private media | MEDIA_STORAGE_BACKEND, R2_*, MAISON_ENV |
| EP31 | public-asset separation operations/static_assets.py:78-84 | public bucket upload | R2_PUBLIC_*, R2_PRIVATE_BUCKET, R2 keys |
| EP32 | cookie security settings.py:202-209; accounts/middleware.py:34 | session, CSRF and device cookies | MAISON_ENV |
| EP33 | HTTPS redirect, HSTS, proxy header settings.py:210-212 | transport | MAISON_ENV |
| EP34 | host validation and CSRF settings.py:52-55 plus Django | unsafe methods, host | MAISON_ENV, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS |
| EP35 | CSP operations/middleware.py:95-120, :140 | browser script and frame sources | R2_PUBLIC_ASSET_HOST, MEDIA_STORAGE_BACKEND, R2_ENDPOINT_URL, RAZORPAY_ENABLED, MAISON_VIDEO, STREAM_CUSTOMER_HOST |
| EP36 | Stream signing library/stream.py:43-86, :188-206 | video tokens | STREAM_*, MAISON_VIDEO |
| EP37 | backup TLS and encryption operations/database_export.py:105-124, :155-160 | backups | MAISON_BACKUP_DATABASE_URL, BACKUP_AGE_RECIPIENT, MAISON_ENV (command only) |
| EP38 | operator staff-session transport library/production_handoff.py:97-103 | staff cookie | MAISON_ORIGIN |

Input validation, resource and rate limits

| EP | Location | Protects | Option terms |
| --- | --- | --- | --- |
| EP39 | body limits settings.py:215-218; core/api.py:31-32; core/rate_limits.py:73 | request bodies | none |
| EP40 | middleware rate limits core/rate_limits.py:46-111 | auth and member APIs | MAISON_ENV (REMOTE_ADDR fallback), trusted IP from EP10 |
| EP41 | in-code rate limits accounts/services.py:61-72 and callers | sign-in, reset, magic link, registration, contact | none |
| EP42 | territory gate operations/middleware.py:172-186 | all but health and legal pages | MAISON_ENV, MAISON_SERVICE_TERRITORIES |
| EP43 | database statement and lock timeouts settings.py:159-160, :199 | the database | MAISON_DATABASE_ROLE, DATABASE_URL host |
| EP44 | public cache admission and withdrawal purge operations/cache.py:26-49, :142-167, :243-259; operations/providers.py:25-35 | the edge cache | PUBLIC_BASE_URL, CLOUDFLARE_*, ALLOWED_HOSTS |

Audit logging

| EP | Location | Protects | Option terms |
| --- | --- | --- | --- |
| EP45 | security request events operations/middleware.py:141-144 | request log | SECURITY_EVENT_LOGGING |
| EP46 | security-log archive operations/security_log_archive.py:511-519 | log retention | SECURITY_LOG_* |
| EP47 | audit rows core/services.audit (call sites throughout) | business audit | none |

Sandboxing and privilege dropping: the image runs as uid 10001 (Dockerfile:26-27). No runtime option touches it.

Summary: 38 of the 47 points have option terms in their guard; 9 have none (EP1, EP2, EP8, EP9, EP15, EP16, EP39, EP41, EP47).

## 5. Security-relevant classification (by read site)

### 5.1 Environment options: 73 of 99 security-relevant

Relevant (each name is followed by the points it reaches):
- MAISON_ENV_FILE (precedence source for all); MAISON_ENV (EP4-7, 10-11, 18, 20, 25, 27-30, 32-34, 37, 40, 42, 45); MAISON_SERVICE_TERRITORIES (EP42); DJANGO_SECRET_KEY (EP5, 11, 14, sessions); ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS (EP34, 44).
- DATABASE_URL, DATABASE_DIRECT_URL, DATABASE_URL_UNPOOLED, MAISON_DATABASE_ROLE, DATABASE_SSL_ROOT_CERT (EP28, 43).
- The eight EMAIL_* transport options (EP29; they deliver the EP14 tokens); PUBLIC_BASE_URL (EP4, 44; link targets); ORIGIN_SHARED_SECRET (EP10); HEALTH_PROBE_SECRET (EP11).
- MEDIA_STORAGE_BACKEND and the ten R2_* storage options (EP25, 30, 31, 35).
- MAISON_REVIEW_STANDING_FROM (EP26); MAISON_FREE_ACCESS (EP17, 19, 21, 22); MAISON_AUDIO, MAISON_VIDEO, MAISON_OFFLINE_TEXT_AUDIO (EP23, 24, 35); MAISON_EMAIL_LINK, MAISON_GOOGLE_OAUTH, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET (EP3, 4).
- The five STREAM_* options (EP23, 35, 36); SECURITY_EVENT_LOGGING (EP45); CLOUDFLARE_ZONE_ID, CLOUDFLARE_CACHE_PURGE_TOKEN (EP44).
- The eight Razorpay/merchant options (EP12, 13, 20, 21, 35); DJANGO_SETTINGS_MODULE (selects the settings module).
- Jobs and tools: MAISON_BACKUP_DATABASE_URL, BACKUP_AGE_RECIPIENT (EP37); BACKUP_R2_ENDPOINT, BACKUP_R2_BUCKET, BACKUP_R2_KEY_ID, BACKUP_R2_SECRET (archive endpoint and credential validation); SECURITY_LOG_ARCHIVE_ENABLED, RENDER_LOG_READ_TOKEN, SECURITY_LOG_INCEPTION_UTC, SECURITY_LOG_AGE_RECIPIENT (EP46); MAISON_ORIGIN, MAISON_SESSION_COOKIE, MAISON_CSRF_TOKEN (EP38).

Excluded (26), with the reason:
- MAISON_TEST_DB_NAME: test runner only.
- EMAIL_FROM_ADDRESS: sender identity, no enforcement read.
- SUPPORT_EMAIL: support delivery only.
- EARNALISM_PUBLIC_GRIEVANCE_OFFICER_NAME: legal page text.
- STATIC_RELEASE_ID: path composition only; the CSP allows the whole asset host.
- MAISON_REINVEST_SHARE_PERCENT: finance reporting.
- MAISON_SOCIAL_JOURNAL_DIR: tool journal path.
- MERCHANT_FINANCE_POLICY: finance terms; the live checks fail closed.
- Twelve feature switches never read or read only for display or production rejection (M7).
- BACKUP_HELD_PREFIXES, SECURITY_LOG_HELD_PREFIXES: retention holds.
- RENDER_GIT_COMMIT: label.
- QUALIFICATION_TARGET_DATABASE_URL: restore qualification tool.
- EARNALISM_<PLATFORM>_ACCESS_TOKEN: outbound provider credential, no enforcement in the target.
- EARNALISM_META_GRAPH_VERSION: API version string.

### 5.2 CLI arguments: 24 of 159 security-relevant

Each of these names the acting identity for an authorization check, or toggles a transport, encryption or verification requirement:

| Command | Arguments |
| --- | --- |
| export_database | --encrypted, --manifest |
| qualify_email_transport | --connect, --authenticate, --send, --allow-test-email, --to |
| qualify_r2_private | --origin, --execute |
| publish_cleared_editions | --publisher |
| attach_audiovisual_audio | --publisher |
| resolve_support_case | --operator |
| attach_production_handoff | --actor-email |
| verify_media_asset | --actor-email |
| classroom_teacher | --by |
| founding_pass | --by |
| institution_invoice | --by |
| revenue_report | --approved-by |
| production_delivery | --execute, --platform, --account |
| post_approved | --provider, --execute |

All 33 parsers run on the operator's host with database credentials already in hand. Their identity checks are integrity aids, not an attacker boundary. The other 135 arguments select data, paths, limits or report formats.

## 6. Interaction map (59 connections)

The 97 internal variables are normalized for pairing into 54 option terms (T). Credentials that one guard tests together count as one term. The terms are:

| Term | Option(s) |
| --- | --- |
| T1 | MAISON_ENV |
| T2 | MAISON_ENV_FILE |
| T3 | MAISON_SERVICE_TERRITORIES |
| T4 | DJANGO_SECRET_KEY |
| T5 | ALLOWED_HOSTS |
| T6 | CSRF_TRUSTED_ORIGINS |
| T7 | DATABASE_URL |
| T8 | DATABASE_DIRECT_URL / UNPOOLED |
| T9 | MAISON_DATABASE_ROLE |
| T10 | DATABASE_SSL_ROOT_CERT |
| T11 | EMAIL_BACKEND |
| T12 | EMAIL_HOST |
| T13 | EMAIL user and password |
| T14 | EMAIL_PORT |
| T15 | EMAIL_USE_SSL |
| T16 | EMAIL_USE_TLS |
| T17 | EMAIL_TIMEOUT |
| T18 | PUBLIC_BASE_URL |
| T19 | ORIGIN_SHARED_SECRET |
| T20 | HEALTH_PROBE_SECRET |
| T21 | MEDIA_STORAGE_BACKEND |
| T22 | R2_ACCOUNT_ID |
| T23 | R2_ENDPOINT_URL |
| T24 | R2_PRIVATE_BUCKET |
| T25 | R2 private credentials (4) |
| T26 | R2_PUBLIC_BUCKET |
| T27 | R2 public upload credentials (2) |
| T28 | R2_PUBLIC_ASSET_HOST |
| T29 | STATIC_RELEASE_ID |
| T30 | MAISON_FREE_ACCESS (web) |
| T31 | MAISON_AUDIO |
| T32 | MAISON_VIDEO |
| T33 | MAISON_OFFLINE_TEXT_AUDIO |
| T34 | MAISON_EMAIL_LINK (web) |
| T35 | MAISON_GOOGLE_OAUTH |
| T36 | Google credentials |
| T37 | Stream credentials (4) |
| T38 | STREAM_CUSTOMER_HOST |
| T39 | MAISON_PHONE_OTP / RECURRING_BILLING / INTERNATIONAL_CHECKOUT |
| T40 | SECURITY_EVENT_LOGGING |
| T41 | Cloudflare purge (2) |
| T42 | RAZORPAY_ENABLED |
| T43 | RAZORPAY_MODE |
| T44 | Razorpay keys |
| T45 | webhook secrets |
| T46 | MERCHANT_ENTITY_CONFIG_VERSION |
| T47 | RAZORPAY_LIVE_APPROVED |
| T48 | MERCHANT_FINANCE_POLICY |
| T49 | SUPPORT_EMAIL |
| T50 | MAISON_REVIEW_STANDING_FROM |
| T51 | MAISON_EMAIL_LINK (maintenance process) |
| T52 | MAISON_FREE_ACCESS (maintenance process) |
| T53 | Razorpay settings (maintenance process) |
| T54 | backup URL and recipient |

| C | Connecting code | Terms connected | Pairs counted |
| --- | --- | --- | --- |
| C1 | settings.py:26-38, :202-211, :262, :270 (profile fan-out, normalization) | T1 to derived flags | 0 (single option) |
| C2 | settings.py:276; operations/middleware.py:159-162 | T1, T19 | 1 |
| C3 | settings.py:275-277; operations/views.py:24 | T1, T20, T4 | 3 (triple escalated) |
| C4 | operations/middleware.py:168-175 | T1, T3, T19 | 2 |
| C5 | settings.py:52 | T1, T5 | 1 |
| C6 | settings.py:55 | T1, T6 | 1 |
| C7 | settings.py:40-50 | T1, T4 | 0 (pair counted in C3) |
| C8 | settings.py:138-143 | T1, T7 | 1 |
| C9 | settings.py:171-185 | T7, T8, T1 | 2 |
| C10 | settings.py:125 (alias) | T8 | 0 |
| C11 | settings.py:128-133, :159-160 | T9, T7, T8 | 2 |
| C12 | settings.py:154-156, :197-198 | T10, T7, T8 | 2 |
| C13 | settings.py:246 | T15, T16, T17 | 3 |
| C14 | settings.py:248-252, :272 | T1, T11-T16 | 9 (triples escalated: T1/T11/T13 and T14/T15/T16) |
| C15 | settings.py:253-255 | T1, T18 | 1 |
| C16 | settings.py:279-281; library/storage.py:24 | T1, T21 | 1 |
| C17 | settings.py:291-298 | T21-T25 | 5 (triple T21/T22/T23) |
| C18 | settings.py:283 | T22, T23 | 0 (counted in C17) |
| C19 | settings.py:312-319 | T1, T28, T29 | 3 (triple) |
| C20 | settings.py:368 | T35, T36 | 1 |
| C21 | settings.py:360; accounts/google.py:56-62 | T18, T35, T1 | 2 |
| C22 | settings.py:375-380 | T32, T37, T38 | 3 (triple) |
| C23 | settings.py:381-382 | T1, T31, T33, T21 | 4 (triple T1/T21/T31) |
| C24 | settings.py:385-386 | T1, T39 | 1 |
| C25 | settings.py:388 | T1, T40 | 1 |
| C26 | settings.py:417-423; billing/razorpay.py:17-24 | T42-T47 | 7 (triple T42/T43/T47) |
| C27 | settings.py:407 | T45 | 0 |
| C28 | billing/checkout.py:27; billing/services.py:132-146, :191 | T1, T42, T43 | 2 (triple escalated: F303) |
| C29 | billing/checkout.py:17-19, :46; billing/services.py:89 | T30, T42 | 1 |
| C30 | learning/services.py:15-19, :55; operations/middleware.py:172-175 | T30, T3, T1 | 2 |
| C31 | billing/services.py:31-34 | T30 (data) | 0 |
| C32 | library/services.py:41-42, :90; library/catalog_query.py:26-45; library/audio_preview.py:47-56 | T1 (data) | 0 |
| C33 | library/services.py:126-129 | T1 | 0 |
| C34 | reader/download_services.py:19-21, :50-53, :92-93 | T33, T31 | 1 |
| C35 | library/views.py:226 | T31, T32 | 1 |
| C36 | reader/download_services.py:204, :213 | T1, T21 | 0 (counted in C16) |
| C37 | operations/middleware.py:95-112 | T28, T21, T23, T42, T32, T38 | 6 |
| C38 | operations/cache.py:28-30 | T18, T5 | 1 |
| C39 | operations/providers.py:25-35 | T41, T18 | 1 |
| C40 | operations/static_assets.py:78-84 | T26, T27, T24, T25, T22, T23 | 4 |
| C41 | library/r2_qualification.py:65-76 | T1, T18, --origin | 2 (CLI) |
| C42 | core/rate_limits.py:52-58 | T1, T19 (trusted IP) | 0 (counted in C2) |
| C43 | accounts/views.py:322; accounts/services.py:332-333 | T1, T49 | 1 |
| C44 | billing/institution.py:33-35 | T1, T48 | 1 |
| C45 | settings.py:13-15 | T2, every option | 1 |
| C46 | manage.py:6; config/wsgi.py:2 | DJANGO_SETTINGS_MODULE | 0 |
| C47 | accounts/services.py:151 (web) and accounts/email_delivery.py:49 (worker); deployment/maintenance.render.yaml:24-84 | T34, T51 | 1 (F301) |
| C48 | billing/checkout.py:46 (web) and :78 (worker) | T30, T52 | 1 |
| C49 | billing/checkout.py:46-53 (web) and :79, :147 (worker) | T42, T53 | 1 (triple T30/T52/T53 escalated: S7) |
| C50 | accounts/views.py:322 (web) and accounts/services.py:332-333 (worker) | T49 in both processes | 1 |
| C51 | accounts/services.py:86 (worker signs) and :175 (web verifies) | T4 in both processes | 1 |
| C52 | export_database.py:19-20 | --encrypted, --manifest | 1 |
| C53 | qualify_email_transport.py:26-33 | five flags | 5 |
| C54 | export_database.py:25; database_export.py:116-118 | T1, T54 | 1 |
| C55 | publish_cleared_editions.py:400-403 | stage, --book, --all | 3 |
| C56 | revenue_report.py:36-37 | --update-set-aside, --record-set-aside | 1 |
| C57 | library/production_handoff.py:97-101 | MAISON_ORIGIN | 0 |
| C58 | security_log_archive.py:511-519 | SECURITY_LOG_* | 1 |
| C59 | operations/review.py:47-84 | T50 (data) | 0 |

Totals: 59 connections, 97 pairs, and 10 triples, each escalated because a third term appeared in the same guard. The triples are:
1. T1/T20/T4 (C3)
2. T1/T11/T13 (C14)
3. T14/T15/T16 (C14)
4. T21/T22/T23 (C17)
5. T1/T28/T29 (C19)
6. T32/T37/T38 (C22)
7. T1/T21/T31 (C23)
8. T42/T43/T47 (C26)
9. T1/T42/T43 (C28)
10. T30/T52/T53 (C49)

## 7. Guards and truth tables per enforcement point

Each line shows the guard expressed over operator-set values, the value classes evaluated, and the result.

- EP3 email link. Web runs if T34; worker sends if T51. Table T34 x T51: (F,*) feature off, self-describing; (T,T) works; (T,F) web accepts and worker discards, silently: F301.
- EP4 Google. Runs if T35 and T36 and the callback equals PUBLIC_BASE_URL+path and https (or local loopback http). Every failing assignment is refused at load or at use (K17). No disabling assignment.
- EP5 device binding. No option disables it. In local the cookie is not Secure (profile; part of F304).
- EP6/EP7 staff MFA. Runs if T1=production. Size-1 set (F304). No pair.
- EP10 edge secret. Runs if T1=production. Vacuous only if T19 is empty, which production rejects (K1). Local is size 1 (F304).
- EP11 probe. Table in findings/F302.md. (local, "") is vacuous: F302.
- EP12 webhook. Runs only if qualified_mode (T42, T44, T46, mode prefix); secrets must be non-empty (billing/services.py:260-261). T45 with only the previous secret is still authenticated (S5).
- EP13 callback HMAC. The secret is T44's key secret, required when enabled.
- EP14 tokens. Keyed by T4; production needs length 40 or more.
- EP17-EP19 content and entitlement. T30 changes price only. Test-only rights need T1=local. No assignment of two or more options skips rights, publication or verification.
- EP20 capture. Table over T1 x T42 x T43:
  - synthetic facts: only in local (K31);
  - razorpay_api_live: needs T47 (K22);
  - razorpay_api_test in production with T42=true: grants entitlements for test_only orders (F303, unproven).
- EP21 purchase. Blocked if T30 (web) or T52 (worker); see C48 and S7.
- EP22 learning gate. Runs if T30. Off is size 1 (stage 2's F202).
- EP23/EP24 media and offline. Need T31/T32/T33. Audio downloads need both T33 and T31 (K28). Production needs r2 (K19).
- EP25 local routes. Need T1=local; refused otherwise (K29). The local piece manifest also needs T21=local.
- EP26 standing permission. Single option plus data checks.
- EP28 database TLS. Table over T1 x sslmode x host x T9:
  - production with anything but verify-full: rejected (K7);
  - Neon host: forced to verify-full (N8);
  - local defaults to disable (profile).
  No production assignment of two or more options yields a weaker mode.
- EP29 SMTP. Production requires SMTP, auth, port 465/587 and one TLS mode (K9-K11). The port and mode cross-pairings (465 with STARTTLS, 587 with implicit TLS) are accepted and fail at connection (S1).
- EP30/EP31 storage. Validated at load (K13, K14) and at use (K23).
- EP32-EP34 cookies, HTTPS, host and CSRF. Profile only. CSRF_TRUSTED_ORIGINS is unvalidated (single option).
- EP35 CSP. Built from validated hosts. No option widens it beyond a validated host.
- EP36 Stream. Validated (K18).
- EP37 backups. sslmode disable is allowed only with T1=local and a loopback host (K36).
- EP40 rate limits. The client IP comes from EP10 in production; REMOTE_ADDR in local. There is no option-gated alternate path without a limit; stage 2's F204 is not option-gated.
- EP42 territory. Runs if T1=production. T3 is limited to whitelisted codes that have account modes and notices (K38).
- EP43 timeouts. Omitted for a pooled `-pooler.` host and documented (K25).
- EP44 cache and purge. Purge refused unless T41 and an exact-origin T18 (K24). The exposure is documented.
- EP45/EP46 logging. Self-describing switches (S6).

Alternate paths to the same protected resources:
- Staff resources: the prefix middleware, the in-handler checks, and stage 2's F201 SSR review path. None is option-gated.
- Content: API and SSR both call `authorize_revision`.
- Learning: SSR vs API (stage 2's F202; single option).
- Email-link sign-in: both the API and the SSR request paths check the web flag.
- Payment grants: verify_payment (web) and webhook jobs (worker) both go through apply_capture.
- Edge: /api/v1/health/live is exempt, and the /bn/ redirect runs first (web/middleware.py:5-15). No handler runs before the check.

## 8. Declared vs required constraints

Declared: everything in section 9. Documented dependencies:
- README.md:56-65 (MAISON_ENV_FILE, role defaults, sslrootcert)
- contracts/runtime-config.json `conditional_environment_names`
- docs/FREE_ACCESS_ROLLOUT.md
- docs/SCHEDULED_ACTIVATION_ACCEPTANCE.md:15-24
- contracts/cdn-cache-design.md:171

Required by code, and how each compares:

| R | Required | Declared? | Classification |
| --- | --- | --- | --- |
| R1 | Web MAISON_EMAIL_LINK=true requires the worker's to be true (email_delivery.py:49) | no | gap, F301 (feature made unusable, silent) |
| R2 | Web MAISON_FREE_ACCESS=true requires the worker's to be true for untouched provider-create jobs (checkout.py:78) | effect documented, setting absent from the blueprint | gap with no reachable effect as shipped, S7 |
| R3 | Web RAZORPAY_ENABLED=true requires Razorpay settings in the worker (checkout.py:79, :147) | no | gap that fails visibly (jobs blocked with provider_not_enabled, core/jobs.py:64), S8 |
| R4 | HEALTH_PROBE_SECRET must be non-empty for EP11 | only in production | gap in local/test, F302 |
| R5 | A deployed service needs MAISON_ENV=production | settings.py:1 says so, nothing enforces it | single option, F304 |
| R6 | Test-mode payments in production need a qualifier restriction (planned) | intent unclear | F303, unproven |
| R7 | EMAIL_PORT 465 goes with SSL and 587 with STARTTLS | protocol, not code | S1 |
| R8 | Pooled host needs the role defaults provisioned | documented | known, K25 |
| R9 | Purge needs an exact https origin on 443 | declared at use | known, K24 |
| R10 | Web and worker must share DJANGO_SECRET_KEY, PUBLIC_BASE_URL, SUPPORT_EMAIL | documented and in the blueprint | known |
| R11 | Public and private buckets and keys must be distinct | declared at use | known, K23 |
| R12 | Service territories must be whitelisted with account modes and notices | declared at load | known, K38 |

## 9. Known combinations recorded as covered

Multi-option (35). Each is rejected at load, refused at use, warned, or documented:

| K | Combination | Where covered |
| --- | --- | --- |
| K1 | production x ORIGIN_SHARED_SECRET shorter than 32 | settings.py:276-277 |
| K2 | production x HEALTH_PROBE_SECRET shorter than 32 | same |
| K3 | production x DJANGO_SECRET_KEY shorter than 40 | :49-50 |
| K5 | production x no direct database URL | :126-127 |
| K6 | role direct x no direct URL | :132-133 |
| K7 | production x sslmode other than verify-full (pooled and direct) | :142-143, :184-185 |
| K8 | direct URL on a pooler host or another endpoint | :174-180 |
| K9 | EMAIL_USE_SSL and EMAIL_USE_TLS together | :246-247 |
| K10 | SMTP x missing host, auth (production), port or TLS | :248-250 |
| K11 | production x non-SMTP backend or no sender | :251-252, :272-273 |
| K12 | production x non-https PUBLIC_BASE_URL | :254-255 |
| K13 | production x MEDIA_STORAGE_BACKEND other than r2 | :280-281 |
| K14 | r2 x wrong endpoint, bucket or credentials | :291-298 |
| K16 | production x no asset host or release ID | :316-317 |
| K17 | google_oauth x client missing (:368-369) or callback mismatch | accounts/google.py:56-62 |
| K18 | video x incomplete Stream profile | :375-380 |
| K19 | production x audio/offline x non-r2 | :381-382 |
| K20 | production x phone_otp, recurring_billing or international_checkout | :385-386 |
| K21 | RAZORPAY_ENABLED x key prefix not matching the mode, missing secrets or missing config version | :419-421 |
| K22 | live x not approved | :422-423; billing/razorpay.py:22-23 |
| K23 | public bucket equal to the private one, or shared keys | operations/static_assets.py:81-84 |
| K24 | purge x unconfigured, or PUBLIC_BASE_URL with a port or path | operations/providers.py:31-34; exposure documented in contracts/cdn-cache-design.md:171 |
| K25 | pooled host x no startup timeouts | README.md:58-65; settings.py:157-158 |
| K26 | MAISON_FREE_ACCESS turned off x durable free grants | billing/services.py:31-34; docs/FREE_ACCESS_ROLLOUT.md |
| K27 | MAISON_FREE_ACCESS x Razorpay: purchases blocked, history kept | docs/FREE_ACCESS_ROLLOUT.md:9 |
| K28 | offline x audio off | reader/download_services.py:52-53, :92-93 |
| K29 | local routes x production | library/views.py:234, :384 and the other EP25 sites |
| K30 | test-only rights x production | library/services.py:90; library/catalog_query.py:44-45 |
| K31 | synthetic payments x production | billing/services.py:104, :138, :267 |
| K32 | export_database without both --encrypted and --manifest | export_database.py:19-20 |
| K33 | qualify_email_transport flag dependencies | :26-33 |
| K34 | qualify_r2_private --origin http outside local, or not equal to PUBLIC_BASE_URL | library/r2_qualification.py:65-76 |
| K35 | publish_cleared_editions evidence/publish without --book or --all | :400-403 |
| K36 | backup URL with sslmode other than verify-full, except local loopback | operations/database_export.py:116-118 |
| K38 | service territories outside the whitelist, or without an account mode or notice | config/territories.py:12-15, :26-28, :35-38 |

Single-option validations (12):

| K | Validation | Where |
| --- | --- | --- |
| K4 | ALLOWED_HOSTS empty or `*` | settings.py:53-54 |
| K15 | malformed asset host | :299-307 |
| K37 | MaisonHTTP origin neither https nor loopback | library/production_handoff.py:97-101 |
| K39 | MAISON_ENV value | :24-25 |
| K40 | bool values other than true/false | :233-234 |
| K41 | reinvest percent | :327-328 |
| K42 | standing-from offset | :339-340 |
| K43 | finance policy type | :413-416 |
| K44 | Razorpay mode | :417-418 |
| K45 | release ID | :313-315 |
| K46 | email timeout | :246-247 |
| K47 | database role | :129-130 |

## 10. Candidates

Recorded with ids (evidence and results records in findings/):
- F301: class 2, consequence "an enabled feature made unusable while its code stays reachable", minimal set size 2. Outcome: unresolved (no independent check could be started).
- F302: class 1, the check runs vacuously, minimal set size 2. Outcome: unresolved.
- F303: class 1 if intended otherwise, minimal set size 3. Outcome: unproven; waits on the user's answer.
- F304: flagged byproduct, an undocumented single-option disable. Outcome: unresolved.

Screened, not findings (15):

| S | Candidate | Why screened |
| --- | --- | --- |
| S1 | EMAIL_PORT x EMAIL_USE_SSL/TLS cross-pairings accepted (settings.py:249) | fail at connection and end as dead jobs after retries; rests on SMTP server behaviour; `qualify_email_transport --connect` detects them |
| S2 | PUBLIC_BASE_URL with a path or a non-443 port x Google, purge, cache or links | single option; cache admission refuses a path (operations/cache.py:30); purge refused (K24); fails visibly |
| S3 | local/test profile x DATABASE_URL to the cloud database (mode crossover: local fixtures, file email backend) | documented use for migrations (README.md:56-63; settings.py:12); operator host only, no attacker path |
| S4 | MAISON_ENV_FILE precedence (the process environment wins) | explicit `override=False`; overrides only a name the operator also set in the environment |
| S5 | RAZORPAY_PREVIOUS_WEBHOOK_SECRET without RAZORPAY_WEBHOOK_SECRET | accepted (settings.py:407, :420), but webhooks stay authenticated by a configured secret |
| S6 | SECURITY_EVENT_LOGGING=false, alone or with SECURITY_LOG_ARCHIVE_ENABLED=true | self-describing disable switch |
| S7 | worker MAISON_FREE_ACCESS split (triple T30/T52/T53) | no reachable effect with the blueprint as shipped; the web blocks new orders; production preflight recorded zero pending orders (docs/FREE_ACCESS_ROLLOUT.md:21) |
| S8 | worker Razorpay split | fails visibly as blocked jobs; the blueprint header says new provider credentials need owner approval |
| S9 | local probe secret defaulting to DJANGO_SECRET_KEY (settings.py:275) | a configured local prober would carry the signing key in a header; local only, no attacker path |
| S10 | MAISON_EMAIL_LINK=true x staff accounts | staff MFA still applies in production; password reset already gives the same mailbox-based access |
| S11 | MAISON_FREE_ACCESS=false x SSR learning pages | single option; it is stage 2's F202, not re-flagged |
| S12 | purge unconfigured x public edge caching in production | documented exposure bound (contracts/cdn-cache-design.md:171) |
| S13 | revenue_report --update-set-aside without --record-set-aside | silently ignored (revenue_report.py:36-37); finance reporting |
| S14 | MAISON_ENV unset x ORIGIN_SHARED_SECRET / MAISON_SERVICE_TERRITORIES set (master-switch shadowing) | the minimal set is size 1; flagged as F304 |
| S15 | intake_* --root with --write | operator tool; queueing refuses paths outside the repository (operations/review.py:110-116) |

## 11. Measurements

| Measure | Value |
| --- | --- |
| Environment options inventoried | 99 (80 Django-process, 19 job/tool), mapping onto 97 internal variables |
| Security-relevant environment options | 73; 26 excluded |
| CLI arguments inventoried | 159 in 33 parsers; 24 security-relevant |
| Fixed gunicorn flags | 8 (Dockerfile:29) |
| Runtime-read repository files | 5 |
| Enforcement points | 47 found and 47 analyzed; 38 have option terms |
| Interaction-map connections | 59 |
| Pairs analyzed | 97 |
| Triples analyzed | 10 |
| Known combinations covered | 35 multi-option, plus 12 single-option validations |
| Doc-vs-code mismatches | 12 |
| Confirmed findings | 0 |
| Unresolved | 3: F301 (class 2, feature unusable, size 2, 1 change from default); F302 (class 1, vacuous check, size 2, 1 change); F304 (byproduct, size 1, 0 changes from the code default) |
| Unproven | 1: F303 (size 3; in production, 1 change plus credentials) |
| Screened candidates | 15 |

Ranking by exposure and by distance from the default:
1. F301: a production authentication feature, 1 change.
2. F302: local/test profile only, 1 change.

F304 and F303 are listed apart (byproduct, and unproven).

## 12. Residue not covered

- Interactions mediated purely through data, with no shared predicate: for example, rights rows, offers created by staff (Offer.test_only defaults to true, billing/models.py:23), and publication-policy file contents. They are caught here only where they reach an enforcement point (F303 does).
- The web service's own environment, Render and Cloudflare dashboard settings, and the Cloudflare transform rules that the edge-secret design relies on (operations/middleware.py:166-167): not in the repository.
- gunicorn's own environment-based configuration (for example GUNICORN_CMD_ARGS) and the Django, allauth and django-otp internals: package code outside the target, not read.
- The skills/ and .agents/ tooling trees (separate audiovisual tools with their own CLIs and environment variables, outside the web application): not examined.
- Compile-time and build configuration (package.json, tsconfig.json, client build): out of scope.
