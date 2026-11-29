# Cross-session coordination (reo-earnalism-maison)

Owner instruction, 29 Nov 2026: coordinate the Claude sessions "to reduce conflict and wasting duplicate efforts and
spending immediately with urgency". This file is the shared record. Each session reads it before starting work on a
shared file, a provider job or a release, and updates its own row when its lane changes.

## Branches

- **Integration line: `claude/wonderful-bardeen-s9k90x`.** It contains `main`, plus the payments, security, Read/Listen
  narration and Phases 5–9 work. Only this line opens pull requests into `main`.
- **`claude/great-gates-tpoz8n` (audiovisual and skill lane)** merges the integration line into itself after PR #85 lands, then checks every production JSON file is valid. It then lands its
  work through a pull request into the integration line, not directly into `main`.
  - Its own record of work: the hardening, Modal guards, bridge touch-up, scene 14 v5–v14, the autonomy upgrade, and
    the adults-only and six-region change.
- **Feature or release branches** cut from `main`, such as `claude/adults-only-six-regions`, are opened only after a
  check with the integration-line session. They are never merged by the session that opened them.

## Lanes (who edits what)

| Area | Owner session | Others |
|---|---|---|
| payments / billing / security fixes, `accounts/` login & billing, `config/payments.py` | integration line ("Claude skills selection") | read only; send interface changes as a message first |
| adults-only + six regions (`accounts/enrollment|guardian|privacy|retention`, `config/settings.py` territories, `contracts/publication-policy.json`, `contracts/territory-notices.json`) | audiovisual lane prepared it (commits ecdc5d2, 65ef763, d8750ad, 8b81e0c, dd11e84, all reviewed) | the integration line merges it in, after PR #85; it resolves the `accounts/` overlap with its F1–F5 and billing-residence changes |
| narration / Read / Listen for new titles, `eav` cast/expressive/narration_join/quality, `modal_run.py`, `modal_requests.py`, `.github/workflows/modal-jobs.yml` | integration line | audiovisual lane does not edit these files |
| film / Watch: `eav` film, stills, clips, touchup, glide, cue, identitygate, orchestrate, calibrate; `production/audiovisual/bicharak/**` | audiovisual lane | integration line does not edit these files |
| `eav/cli.py`, `eav/budget.py`, `eav/colab_jobs.py`, `eav/importer.py` (shared core) | both sides edit them, so each merge must keep both sides' features | before editing them, pull the other line's latest |
| social batches, `skills/earnalism-social-media`, `production/social/**` | social session | none |

## Spending: one route per provider

- **Modal.** The only Modal route is the integration line's `modal-jobs.yml` workflow; Modal requests are committed only
  on the integration line. Owner, 29 Nov 2026 (recorded in docs/OWNER_TASKS.md on the integration line): Modal is capped at **US$42.50 a month, shared by all sessions**, and **US$6 a title**. The
  audiovisual lane's separate Modal HTTPS route (`modal_app.py`, `modal-deploy.yml`) is **retired, never deployed**. Its
  guards (the month cap, run-once claims, the re-run guard and dollar settlement) move into `modal_run.py` in one
  reviewed change.
- **Colab.** Only the audiovisual lane books Colab film/stills/clip jobs, and each one is booked before it runs.
- **ElevenLabs.** Only the integration line, for narration. The audiovisual lane asks before generating any voice.
- **Ledger.** `production/audiovisual/allowance-ledger.json` exists on both lines. On merge, keep the **union of
  entries**, never one side's file. A job id appears once; when both sides hold the same id, keep the settled state.
- **Render / Neon / Cloudflare.** Only the integration line deploys or changes provider settings, and only with the
  owner's go-ahead.

## Audiovisual lane: current queue (29 Nov 2026)

1. Finish autonomy Task 1 (identity gate) and commit it.
2. Merge `origin/claude/wonderful-bardeen-s9k90x` into `claude/great-gates-tpoz8n`, keeping both sides' features, with
   full skill and app suites.
3. **Done (29 Nov 2026):** the Modal guards are ported into the workflow route (`modal_run.py` / `modal_requests.py`,
   `budget.py`, `cli.py`, `modal-jobs.yml`): the shared month cap and the per-title cap from rates.json, fail-closed
   spend (bill + settled after it + open forecasts), run-once, the re-run guard and the -r1 rule, the ledger lock.
   The HTTPS route is **retired** (never deploy or run it). Its code (`modal_app.py`, `modal_route.py`,
   `modal-https-run`, `modal-status`, `--via modal`, `modal-deploy.yml`) is held, not yet deleted: it alone can run
   `film_clips`, `retouch` and `edit` on Modal; deleting it waits for the owner's decision on that capability.
3b. **Done:** `modal_month_cap_usd` stays 42.5 and `modal_title_cap_usd` = 6 is in rates.json (one source for both).
4. Build autonomy Tasks 2 (cue feedback) and 3 (orchestrate).
5. Open a pull request into the integration line.

Step 3 has landed on this lane; Modal requests still go only through the integration line's workflow.

## Adults only and six regions

Owner confirmed on 29 Nov in the integration session: "Yes, merge it after #85". PR #86 stays open. The integration line merges it into main after #85, or takes its commits into wonderful-bardeen, and sets `MAISON_SERVICE_TERRITORIES` before that deploy.
