# PROJECT_STATE (compact source of truth; resume from here)

Updated 2 Dec 2026. Mandate: Reo Enterprise x Earnalism, INR 9,00,000/month sustainable NET profit (after tax) from 2027, as early as
realistic. Never confuse revenue, contribution, cash and net profit. No spend, post, charge or publish without the owner's word.
Resource order: Reuse > Repair > Optimize > Integrate > Extend > Build > Purchase.

## 1. Verified (read or measured this session)
- Platform live: theearnalism.com (Render, Neon, Cloudflare R2). Access is deliberately FREE (`MAISON_FREE_ACCESS`); Pass INR 99/mo,
  INR 999/yr shown struck through as planned only. Nothing charged, no film published, no podcast items. Revenue today: INR 0. Traffic and
  conversion data: none (docs/FREE_ACCESS_ROLLOUT.md, docs/evidence/release-20261125-revenue-phases-5-9.md).
- Revenue strategy exists: `docs/superpowers/specs/2026-11-24-earnalism-revenue-strategy-design.md` (S1 content flywheel, S2 bilingual Pass,
  S3 classroom licences) with a Monte Carlo (`2026-11-24-revenue-model.py`), phases 5-9 built and released (ledger, institution invoices,
  sponsor tracks, translation field, podcast feeds). Year-1 P50 all three: INR 12.9 L TOTAL FOR THE YEAR (P10 8.7, P90 19.2). S2 year-2
  run-rate P50 INR 45 L/yr (P90 98). All inputs are assumptions; the model says it is replaced by real data within about 90 days.
- Content engine: `earnalism-audiovisual` (stage CLI + `orchestrate`, ElevenLabs narration, FLUX stills, Wan clips, ACE-Step score, episodic
  films in build, `eav make` design approved: docs/superpowers/specs/2026-12-02-eav-make-design.md). Compute: Colab 100 CU/month, Modal
  US$42.50/month, ElevenLabs Creator 441,650 credits/month. First film (ঠাকুর্দ্দা) not yet produced.
- Callable here: ElevenLabs (speech, image, video, transcription), Canva, Figma, Adobe, Hugging Face, Neon, Render and Cloudflare via API.
  NOT connectable this session (proxy 403): ai-video-editor, runway, animatedwebs, hyperfx. Remotion, kling, luma, veo-3, social-media and
  small-business skills are procedural guidance, not callable video engines.

## 2. The gap (computed: `python3 docs/revenue/target_math.py`, output `docs/revenue/REVENUE_MODEL.csv`)
INR 9 L/month NET after tax needs about INR 12.6 L/month contribution at 25% tax (INR 9.6 L at 0%; entity type unknown).
At INR 72 contribution per paying member (INR 99/999 plan mix, 18% GST, fees, refunds, infra; assumptions, low-medium confidence):
13,300 to 18,600 paying members. At 2-3% free-to-paid that is 440,000 to 930,000 monthly active users. LTV about INR 900; payback-safe CAC under INR 430.
Verdict: NOT supported by current evidence for 2027 on the INR 99 B2C Pass alone. The year-1 model total (INR 12.9 L for the year) is about
1/9 of ONE month of the target. It becomes plausible only if ARPU rises (higher tiers, diaspora USD, B2B/CSR, licensing) AND audience compounds.
Highest-leverage hypotheses (all unvalidated): (a) diaspora USD tier at about US$4.99 needs about 3,500 members for the target, not 17,000 (ARPU about 5x);
(b) one catalogue licence deal (Storytel/Kuku/Pocket FM) is unmodelled upside; (c) classroom/CSR seats at INR 200/yr need about 90,000 seats.

## 3. Critical path (fastest credible)
1. Produce and publish the first cleared film (Bengali then English) and 2-4 Shorts per title (audiovisual lane; owner gates). Gate: views at day 30.
2. Measure: film views, click-through to title page, free-to-paid intent. Keep Pass free until the 90-day gate; do not tune pages before traffic.
3. In parallel, zero-cost validation: classroom pilot (free), one licensing conversation, diaspora-tier willingness test (needs owner decision).
4. Scale only the stream whose measured contribution per rupee is best; stop streams that miss their gate. Reforecast monthly from real data.
Go/no-go: published film under 2,000 views/month after 3 months, or Pass conversion under 1% of MAU, invalidates the base case.

## 4. Decisions pending (owner)
Entity/tax treatment for the target; Pass stays free until the 90-day data gate; diaspora USD tier as a validation experiment; which marketing
skills may run (none cost money; paid ads and ad-manager need spend authority).

## 5. Done this session
Fixes live: Google sign-in link (#95), dark-theme home (#96), Explore cards and gold Read button (#97). `eav make` design approved. ঠाকুর्দ्दा
narration waits on the lane's tooling and ElevenLabs availability. Cost ledger: no new spend this session (ElevenLabs/Modal/Colab ledgers
stay in production/audiovisual/*ledger*.json; this mandate adds none).

## 6. Next actions
(1) Owner answers section 4. (2) Write CONTENT_MULTIPLICATION_MATRIX.md and SKILL_CAPABILITY_MATRIX.md from the existing recipe and the
capability check above, no new research. (3) Freeze the baseline strategy for approval. (4) Continue `eav make` P1 plan via the lane.
