# Stage 3: configuration interaction audit (report)

## Flagged for immediate attention

These are possible exposures in deployed software. Treat the details as sensitive; any reporting or disclosure is yours to do.

- **F304, config/settings.py:23 (with Dockerfile:12-29).** If the container starts without `MAISON_ENV`, and the shipped image sets none, the app silently runs its local profile. That turns off staff MFA, the edge-secret check and the territory gate, and turns on DEBUG, with no error or warning. Only the maintenance blueprint sets `MAISON_ENV=production`; the web service's own environment is not in the repository.
- **F303, config/settings.py:403-404 and billing/services.py:191-193.** If Razorpay is enabled on the production profile and left in its default test mode, any verified member in India can buy an approved test-only offer with a Razorpay test payment and get the same entitlement as a real purchase. `Offer.test_only` defaults to true (billing/models.py:23). This may be a deliberate qualification hatch, so it is unproven and waits on your answer.

## Questions for you

1. **F303:** Is Razorpay test mode on the production deployment meant to let every verified member in India buy approved test-only offers with test payment methods, and receive the same entitlement as a real purchase?
   - If yes, the combination is known and nothing follows.
   - If no, it is a configuration-interaction finding. The fix would be to limit test-mode checkout in production to named qualifiers (the plan's `MAISON_SANDBOX_QUALIFIERS`, which no code implements yet), or to refuse `RAZORPAY_MODE=test` with `MAISON_ENV=production` at load.
2. **F304:** Does the production web service set `MAISON_ENV=production` in its own environment?
   - If yes, nothing is exposed.
   - If no, the deployed site runs the local profile.
3. **F301:** Will the maintenance cron be created from deployment/maintenance.render.yaml as shipped, or will it share the web service's environment?
   - If it shares it, the split in F301 does not arise.
   - If it is created from the blueprint, turning `MAISON_EMAIL_LINK` on for the web service alone breaks email-link sign-in silently.

## Target, pin and scope

- **Target:** /home/user/reo-earnalism-maison (Earnalism Maison, a Django application).
- **Pin:** 2a765823a394. Every claim is relative to it.
- **Scope:** runtime configuration only, meaning environment variables, the optional dotenv file and CLI flags.
  - It covers the Django web and maintenance processes (config/settings.py and the modules that read settings).
  - It covers the separate backup and log-archive jobs and the operator tools' environment variables.
  - It covers the CLI arguments of all management commands and module entry points, plus the fixed gunicorn flags and deployment commands.
- **Not examined:**
  - The skills/ and .agents/ audiovisual tooling trees.
  - Compile-time and client build configuration.
  - Package code the project imports (Django, allauth, django-otp, gunicorn's own environment handling).
  - Anything outside the repository: the web service's environment, Render and Cloudflare settings.
- **Nothing of the target was built, installed, run or probed.** All work was reading with grep, sed, head and similar text tools. No network access occurred and nothing was published or sent.

## Independent check

No independent check could be started. This session offered no tool that launches the verifier agent; the stage-2 handoff records the same limitation for stage 2.

Following the stage rules, every item meant for the check is recorded as **unresolved**: F301, F302 and F304. No item was confirmed and none was refuted. The wait helper was not used, because no agent was launched.

## Use of the stage-2 handoff

The handoff's pin (2a765823a394) matches this stage's pin, so it was used as a source of leads. Its authentication boundaries and enforcement points seeded this stage's enforcement-point inventory, and each one used was re-checked against the code.

- **Lead 1 (`MAISON_ENV` unset in the image):** re-derived from the code. It needs only one option, so it falls outside the stage's two-option classes; it is recorded as the flagged byproduct F304.
- **Lead 2 (`MAISON_FREE_ACCESS`):** this is a single option. It is recorded as enforcement point EP22 and screened candidate S11. Stage 2's F202 is not re-flagged here.

## Measurements

| Measure | Value |
| --- | --- |
| Environment options inventoried | 99 (80 read by the Django processes, 19 by jobs and tools), mapping onto 97 internal variables |
| Security-relevant environment options, by read site | 73 (26 excluded, each with a reason) |
| CLI arguments | 159 in 33 parsers, 24 security-relevant |
| Fixed gunicorn flags | 8 |
| Repository files read at runtime | 5 |
| Enforcement points | 47 found and 47 analyzed; 38 have option terms in their guard |
| Interaction-map connections | 59 |
| Pairs analyzed | 97 |
| Triples analyzed | 10 (each escalated only because a third term was in the same guard) |
| Known combinations covered | 35 multi-option (rejected at load, refused at use, or documented), plus 12 single-option validations |
| Doc-vs-code mismatches | 12 |
| Screened candidates | 15 (none of them is a finding) |
| Confirmed findings | 0 (class 1: 0; class 2: 0) |
| Unresolved | 3: F301 (class 2, feature unusable, minimal set size 2); F302 (class 1, check runs vacuously, size 2); F304 (flagged byproduct, size 1) |
| Unproven | 1: F303 (size 3) |
| Refuted | 0 |

Every list behind these counts is in /home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage3-config-interaction-audit/inventory.md. That file holds:
- the option inventory with defaults, validation and read sites;
- the resolution order and the 22 normalization writes;
- the mismatches;
- the enforcement points;
- the classification and its exclusions;
- the interaction map, with the connecting code for each connection;
- the truth tables;
- the declared-vs-required comparison;
- the known combinations;
- the screened candidates;
- the residue not covered.

Ranking by how exposed the affected mechanism is, and by distance from the default configuration:
1. F301: a production sign-in feature, 1 change from default.
2. F302: the local/test profile only, 1 change from default.

## Confirmed findings

None.

## Unresolved items (no independent check could be started)

- **F301: email-link sign-in enabled on the web service is silently discarded by a maintenance worker configured from the shipped blueprint.** Class 2: an enabled feature is made unusable while its code stays reachable.
  - The web side checks its own flag at accounts/services.py:151, creates the token and queues the job (:95-96), and tells the member "delivery pending".
  - deployment/maintenance.render.yaml:24-84 sets no `MAISON_EMAIL_LINK`, so the worker's check at accounts/email_delivery.py:49 returns `disabled_without_send`, and core/jobs.py:84 marks the job done. No email is sent and nothing reports an error.
  - No document names the variable.
  - Minimal set: 2 (web flag on, worker flag unset). Distance from default: 1 change.
  - Evidence: findings/F301.md and F301.json.
- **F302: in the local and test profiles, an explicitly empty `HEALTH_PROBE_SECRET` makes the readiness check pass with no secret.** Class 1: the check runs vacuously.
  - config/settings.py:275-277 accepts the empty value outside production.
  - operations/views.py:24 then compares an absent `X-Health-Probe` header (`''`) with `''`, so `/api/v1/health/ready` runs its database and migration checks for any caller.
  - Neither option alone does this: production rejects the empty value, and the local default is the secret key.
  - What is reached is readiness status only; no flaw in that code is claimed.
  - The recorded chain F304 -> F302 is in F302.json.
  - Evidence: findings/F302.md and F302.json.
- **F304 (flagged byproduct): with `MAISON_ENV` unset, settings silently select the local profile.** That turns off staff MFA (config/settings.py:37), the edge-secret check (operations/middleware.py:159) and the territory gate (config/settings.py:29, operations/middleware.py:172), and turns on DEBUG (:38) and local fixtures (:27).
  - The settings docstring (config/settings.py:1) promises "never local fallbacks".
  - The local profile's fixed ALLOWED_HOSTS (config/settings.py:52) makes a public deployment partly fail visibly. That point rests on knowledge of Django.
  - No patch bears this id.
  - Evidence: findings/F304.md and F304.json.

## Unproven items

- **F303: Razorpay test mode on the production profile grants real entitlements for test-mode payments.** It is kept out of the findings and was not sent to the independent check, because it hangs on your answer to question 1.
  - The trace is complete: config/settings.py:403-423 accepts the setting; billing/checkout.py:27 sells test-only offers in test mode; billing/services.py:132-146 and :191-193 grant the entitlement; nothing in billing/services.py:29-42 tells the two modes apart.
  - That Razorpay test payments move no money rests on provider knowledge.
  - Evidence: findings/F303.md and F303.json.

## Refuted items

None.

## Recorded along the way (in the inventory, not flagged)

- **Twelve doc-vs-code mismatches.** The one most relevant to security is M1: contracts/runtime-config.json lists `EMAIL_ACTION_HASH_KEY` as required, but settings.py never reads it. accounts/services.py:33 always uses `DJANGO_SECRET_KEY` for email-action signing, token digests, device-binding digests and rate-limit keys. Others:
  - Backup and SMS variable names that differ or are unused (M2, M3).
  - Eight feature switches accepted and never read (M7).
  - Nine undocumented variables, including `SECURITY_EVENT_LOGGING` (M8).
  - `privileged_mfa_required: true` in the contract against a production-only rule in code (M9).
- **The web/worker split also exists for `MAISON_FREE_ACCESS` (S7) and the Razorpay settings (S8).** As shipped, both fail closed or fail visibly, so they are screened rather than claimed.

## Fix patches (unverified: checked by reading and with `git apply --check`, nothing run)

- **/home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage3-config-interaction-audit/fixes/unresolved-F301-maintenance-email-link.patch**
  - Adds `MAISON_EMAIL_LINK` (`sync: false`, with a comment) to the maintenance blueprint, so the worker's value must be supplied to match the web service's.
  - No application code changes.
  - It rests on knowledge of how Render handles `sync: false` values. An empty value would be rejected at startup by `bool_setting`.
- **/home/user/reo-earnalism-maison/CLAUDE-SECURITY-20261128-190626/stage3-config-interaction-audit/fixes/unresolved-F302-probe-secret-not-empty.patch**
  - Rejects an empty `HEALTH_PROBE_SECRET` at load in every profile.
  - Production behaviour is unchanged.
  - **This is a compatibility break** for local or test setups that set the variable to the empty string: they now fail at startup.

Both patches carry the `unresolved-` prefix and are counted nowhere. No patch was written for F303, because the right fix depends on your answer.

## Refusals recorded

- One Bash call was refused by the plugin's hook ("Claude Security plugin's agents may not run an interpreter"), because I had piped a documentation-count loop into `awk` by mistake. Nothing in that call ran. Following the ways the refusal names, I re-ran the same count with grep and wc only.
- No other call was refused.

<!-- message -->
Stage 3 (configuration interaction audit) found no confirmed finding. No independent check could be started in this session, so none of the items below was confirmed by one.

- F304 (flagged, unresolved): with MAISON_ENV unset, as the container image leaves it, the app runs its local profile: staff MFA, the edge-secret check and the territory gate off, DEBUG on.
- F303 (unproven): Razorpay test mode on production grants real entitlements for test payments to any verified member in India.
- F301 (unresolved): email-link sign-in turned on for the web service is silently dropped by a maintenance worker built from the shipped blueprint.
- F302 (unresolved): in the local or test profile, an empty HEALTH_PROBE_SECRET opens the readiness probe without a secret.

Chain: F304 -> F302: a container started without MAISON_ENV runs the local profile publicly; with an empty HEALTH_PROBE_SECRET too, the open probe is reachable from the internet. Both are unresolved.
<!-- end message -->
