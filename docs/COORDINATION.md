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
  on the integration line. Owner, 29 Nov 2026 (recorded in docs/OWNER_TASKS.md on the integration line): Modal is capped at **US$42.50 a month, shared by all sessions**, and **US$6 a title** (US$10 from 5 Dec 2026, owner). The
  audiovisual lane's separate Modal HTTPS route (`modal_app.py`, `modal-deploy.yml`) is **retired, never deployed, and deleted**. Its
  guards (the month cap, run-once claims, the re-run guard and dollar settlement) move into `modal_run.py` in one
  reviewed change.
- **Colab.** Only the audiovisual lane books Colab film/stills/clip jobs, and each one is booked before it runs.
  Colab bookings through orchestrate happen in one checkout at a time (ruling, 29 Nov 2026; the ledger lock holds
  within one checkout only). Pull the ledger (git pull of the branch holding
  `production/audiovisual/allowance-ledger.json`) before `orchestrate --run`, and commit and push the ledger right
  after; `orchestrate --run` prints this reminder whenever it reserved Colab CU.
- **ElevenLabs.** Only the integration line, for narration. The audiovisual lane asks before generating any voice.
  `make` only writes the order file `make/narration/order-NNN.json` (schema `eav.narration-order/1`) with its
  `order-NNN.sha256` sidecar and waits; the integration line alone runs `eleven reserve --order <file>`, issue,
  generate, settle and `import-take`, never past the order's `max_credits`; `make` never reserves, issues, settles or
  imports. `eleven reserve --order` refuses on any mismatch with the sidecar, plan, title, edition, language, take, round
  or redo reason, and every row it writes carries `order_sha256`. A sidecar with no order file is an unreadable order:
  `make` waits for root to remove it.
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
   The HTTPS route is **retired and deleted** (29 Nov, round 2): its only unique capability, `film_clips`, `retouch`
   and `edit` on Modal (A100 first, L4 fallback, the same time limits), was ported into `modal_run.py` first.
   Interface changes for the integration line: `references/modal-route.md`, last section.
3b. **Done:** `modal_month_cap_usd` stays 42.5 and `modal_title_cap_usd` = 6 is in rates.json (one source for both). `modal_title_cap_usd_overrides` raises it per title only on the owner's word (29 Nov 2026: 7 for atithi, samapti, megh-o-roudra); invalid overrides refuse every request.
4. Build autonomy Tasks 2 (cue feedback) and 3 (orchestrate).
5. Open a pull request into the integration line.

Step 3 has landed on this lane; Modal requests still go only through the integration line's workflow.

## Adults only and six regions

Owner confirmed on 29 Nov in the integration session: "Yes, merge it after #85". PR #86 stays open. The integration line merges it into main after #85, or takes its commits into wonderful-bardeen, and sets `MAISON_SERVICE_TERRITORIES` before that deploy.

## Film budget (owner, 29 Nov 2026: "Go with C plus B")

- **C: cheaper films.** Films are mostly slow camera glides over stills, with only a few animated (Wan) clips for key
  beats. Target cost is about US$1–2 a scene, or about US$20–40 a film.
- **B: Modal plus free Colab.** Modal is used within its caps: US$42.50 a month shared, and US$10 a title (owner, 5 Dec 2026). Everything
  beyond those caps is finished on Colab's free monthly allowance, through one batched Codex prompt at a time. `eav
  orchestrate` routes jobs this way.
- **Owner gates are unchanged.** No title goes over its US$10 Modal cap without the owner's approval.

## Film route for the live titles (owner, 30 Nov 2026: "C: Full films, approved Parler voice")

- The live titles' films use the cinematic route (`eav orchestrate`: scene-timing, plan-shots, stills, one Wan clip per
  scene, cue, `film --shots`, qc) on the **owner-approved Parler narration** already made for Listen. No new
  ElevenLabs narration and no ElevenLabs credits for these films.
- This amends the cinematic film spec's narration rule ("Eleven v4", 26 Nov) for these titles. The audiovisual lane
  builds the tool that cuts an approved narration job into scene voice (`film/film-NN/voice/<scene>.wav`), bound to
  the approved take set, and lets scene-timing and plan-shots place cuts on measured breaths so R1 holds at Parler's
  slower pace (more stills per scene, still one Wan clip).
- Until that tool lands, the integration line holds Phase 1 for the other titles (thakurda pilot specs stay as they are).
- Owner, 30 Nov: shots may run under 4 s where R1 needs a new picture; 1 candidate per shot; keep the Modal caps and finish the rest on Colab (live titles first, no new money).
- **Superseded (owner, 30 Nov 2026, recorded on the integration line, f8c15944 / d959f6d1):** the playback voice is
  ElevenLabs (Subhajit for Bengali, Sakshi a little faster for English; Subhajit plus auditioned character voices;
  within the monthly allowance only). Agreed with the integration line (30 Nov): ONE ElevenLabs narration per
  title serves Listen and the film; `eav scene-voice` cuts the film scene voices from it (made engine-neutral in the
  narration plan's Tasks 2-4), so films need no second generation. The Eleven v4 passage route (`import-take`)
  stays for titles that use it. The film-estimate hold, 1 candidate per shot, shorter shots and the R1 minimum
  apply to every film.

## Episodic films (owner, 30 Nov 2026: "Go with 'Episode markers on one film per title'")

Recorded 1 Dec 2026 (episodic films design §9, `docs/superpowers/specs/2026-11-30-episodic-films-design.md`; plan
`docs/superpowers/plans/2026-12-01-episodic-films.md`).
- **Paid film runs are paused.** Owner answer 2, "Switch now" (recorded: "paid film runs under the 29 Nov films plan
  pause, and anything that fits is reused."). No paid film stage runs under
  `docs/superpowers/plans/2026-11-29-films-for-live-titles.md`, and no title starts its paid stages under the episodic
  plan, until the episodic pilot (plan Task 21) is owner-approved. Reuse at 0 CU (`eav adopt`) is allowed where an
  approved shot plan matches.
- **Adherence review records: root writes, the audiovisual lane reads.** Owner answer 4, "Yes, count it" (recorded: "a
  Claude review of each image against the story text counts in the shot score."). `orchestrate` (audiovisual lane)
  writes the contact sheets and `quality/shots/review-request-<job>-<k>.json`; only the root session writes
  `quality/shots/review-<job>-<k>.json`; the audiovisual lane only reads them (design §7.2.4). Files travel by the
  branches' normal merge, and root tells the audiovisual lane when a review has landed.
- **The episode cue list contract** is `contracts/film-episodes.schema.json` (`earnalism.audiovisual-film-episodes.v1`)
  with its golden example and cases beside it. Root owns it; eav writes to it, library validates it, the player reads it.

## Audiovisual make P5 hand-offs (owner requests R15, R16)

- **Rubric report and promo drafts: the audiovisual lane's.** `make/review/rubric-<film>.json` and `make/promo/<lang>/draft-NNN/` are written by `eav make`; the lane edits `eav/rubric.py`, `eav/promo.py` and `eav/makereview.py`. The rubric is a proposal: the owner sees its items (R16) before it binds a real title.
- **Waiver: owner only.** `eav make-review --slot rubric` records `make/rubric_waived` for a waivable item of exactly one report sha256; `make` never runs it or writes its events. A `label.*` item is never waivable.
- **Promo review: per language.** `eav make-review --slot promo --lang L` records `make/promo_reviewed` bound to that draft manifest; one owner review per language blocks G6 and is not inherited.
- **Drafts stay local.** Contract: `contracts/promo-draft.md` (R14). One draft set per film, named by film index: a single-film title's set stays at the top of `draft-NNN/`, a title of several films has `draft-NNN/film-NN/` per film under one manifest and one owner review per language. Any upload, staging or post of a draft is root's provider step after G6.
