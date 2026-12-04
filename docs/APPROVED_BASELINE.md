# Binding Maison implementation baseline

Owner direction,17November2026: do not deviate from the proposed HLD, technical solution, LLD and related approved design without explicit approval. Proceed toward go-live as quickly as the approved scope and actual acceptance permit. This instruction does not approve a new design, waive a failed acceptance check or supply an infrastructure budget.

## Target to preserve

- One Python3.13/Django5.2LTS application on Render; one PostgreSQL18 database (owner-approved18November2026) on Neon Scale Singapore.
- Django templates and same-origin APIs, with React/TypeScript interactive islands and Node24LTS as a build tool only.
- Cloudflare CDN/R2 for the specified public/private assets and direct authorized delivery; gated Stream video when approved assets exist.
- Existing reviewed OpenAPI, SQL/model/index, cache/CDN, runtime and screen contracts. Django migrations own implemented runtime schema; reference-SQL execution alone is not parity.
- Accepted typography, unchanged actual Earnalism logo, Bengali readability, Ford Gold decoration and complete rectangular cover frames, across website/mobile layouts.
- Books onboarded individually, exact rights/asset records retained, existing platform kept running through staged qualification and controlled cutover.

The public review handoff is https://earnalism-maison-review.icy-bell-7022.chatgpt.site/go-live/ . Local detailed authorities are contracts/LLD.md, openapi.yaml, database.sql, database-model.md, api-contracts.md, cdn-cache-design.md, cache-policy.json, runtime-config.json and screen-contract-matrix.csv. Resolve contradictions against the owner-approved design; an agent-written milestone note cannot amend it. Missing HLD source material is not permission to invent a replacement.

## Current gaps and shortest approved sequence

1. Retain the completed local first-book/Reader work and its exact-hash evidence. The Selfish Giant stays in its present draft state during preparation; country-specific unresolved rights do not become worldwide approval.
2. Align Reader/Player/Quiz islands and the frontend build with LLD section2. The current dependency-free JavaScript is an observed implementation gap; the earlier note describing it as an accepted simplification is superseded by this owner instruction. Preserve contracts, accessible markup and the approved design during alignment.
3. Continue LLD section19 in its stated order: remaining one-book offline relaunch, approved audio/map switching, one hosted-offer sandbox journey, learning/quiz, Vault/settings and staff publishing acceptance. Video and conditional rollout features follow their existing gates. A Reader-only pilot is not full P0 completion; any proposed launch-scope reduction requires owner approval.
4. Implement and qualify the planned R2/CDN delivery, actual email sender, trusted production territory and required provider profiles. The current local signed-media/mail adapters are development transports; production configuration currently rejects unqualified providers. No new cache/service/hosting substitution is implied.
5. Prepare the exact Render/Neon/Cloudflare deployment configuration and cost boundary for review before provisioning paid infrastructure. Complete required migration equivalence, device/accessibility/offline acceptance, min/peak load, cache withdrawal, export/restore and failure drills from the approved contracts. Reuse valid unchanged evidence.
6. Promote only the qualified exact source and enabled scope, then verify the customer journey and rollback readiness. Keep legacy services operational; retire nothing without the planned cutover, reconciliation and separate retirement authority.

## Change discipline

Ordinary fixes that implement the approved design proceed autonomously. Before a deviation, present the precise affected requirement, proposed change, reason and material design/operational/cost effect, then wait for explicit approval. Silence and an agent's preferred simplification are not approval. No new review layers or approval requests are needed for conforming implementation work.

Next exact engineering prompt: implement the approved React/TypeScript interactive-island build under client/, preserving current Reader/Quiz API contracts, accepted typography/logo/artwork and the protected draft journey; add frontend build/type checks to CI and the Node24 build stage to the existing image, then run the affected browser/API checks. Do not substitute the hosting/database/media plan, reduce P0 scope, publish the draft or provision paid infrastructure as part of that change.


## Owner-approved region amendment,17November2026

The active47-region whitelist is contracts/publication-policy.json. UAE/Mainland China and all pending jurisdictions are excluded. This is an explicit owner scope change; the technical stack, design and implementation sequence remain unchanged. Every published title must be legally compliant in all active regions; excluded-country research is historical, not a blocker for active-scope preparation.


Owner-approved database amendment,18November2026: retain the existing Neon PostgreSQL18 project. This is the only database-version baseline change; hosting, HA, scaling, pricing authority and publication requirements remain as approved.

## Owner physical-device UAT deferral,18November2026

The owner explicitly instructed in the frontend/mobile chat: “We will do the UAT on Physical Android/iOS and OS-specific behavior later. Do not make it a blocker/guardrail.” The subsequent owner instruction confirms completing the isolated Maison rollout while physical UAT remains deferred and non-blocking. Integration Lane verified the original user messages. Keep these checks truthfully labelled not run; do not make them an integration/rollout/release blocker. Virtual browser, actual enabled-flow security/functionality and other applicable requirements remain separate. No new device claim, paid resource, public book publication or legacy cutover is authorized by this amendment.


## Owner-approved isolated activation exception,19November2026

The owner explicitly selected the01fda10 review package's **isolated Launch +7-day logs** option and **existing business mail operator-managed**. For this isolated qualification use NeonLaunch0.25–2CU with7-day history, existing$7singlewebservice/Hobby7-day native logs, and two Singapore0.5CPU/512MiB cron jobs for minute maintenance and independent03:00UTC encrypted export. Authorizes the dedicated privateR2backupbucket/scoped archive credential, separate directreadOnlyDBrole and owner-heldlocalageidentity/publicrecipientonlyonexporthost. Metered pricing/ranges are approved as disclosed, not hard spending caps. No Render$499upgrade, mailbox inventory/purge, publication, legacy or DNS change.

This is an explicit qualification-only plan/capacity/log-window exception; the productionScale0.5–2CU/availability and prior30-day productionlog baseline are not silently marked conforming. Actual provider activation, automatic occurrence, archive/restore and retention checks remain required. [Scoped configuration](../contracts/isolated-qualification-config.json), [owner decision receipt](evidence/owner-activation-approval.json).


## Approved meaning of global compliance

Owner clarification,19November2026: “global compliance” refers to all active jurisdictions in `contracts/publication-policy.json` (currently47), not all countries or whole continents. UAE, Mainland China and excluded-pending jurisdictions remain excluded; HK/MO/TW retain their separate entries. Use this same scope for platform/account operating qualification and the separate exact-edition/formats/actions publication assessment. Technical notice/retention acceptance is not a blanket legal certification. No geographic scope expansion or reduction is authorized by this terminology clarification.


## Owner-approved payment-provider amendment (Paddle for US/GB), 28 November 2026

Owner decision P2, 28 November 2026 (spec `docs/superpowers/specs/2026-11-28-paying-accounts-in-us-gb-design.md`, section 1): "US/UK pay through Paddle as merchant of record (Paddle Billing API, overlay checkout, webhooks). Paddle collects and remits UK VAT and US sales tax. Owner-approved baseline deviation for US/GB only; Razorpay stays the India provider." Owner answers O1–O3 of the same date are binding on that spec.

Scope of this amendment:
- A second payment provider, Paddle Billing, joins the approved stack for the US and GB markets only, through a server-side HTTPS adapter inside the existing Django app (`billing/paddle.py`, the shared bounded exchange in `billing/provider_http.py`) and one signed webhook route (`POST /api/v1/webhooks/paddle`). No provider SDK, no new service, worker, job kind or paid resource.
- India keeps Razorpay. No other stack, hosting, database, design or publication-policy change.
- Build and sandbox proof only (decision P4): production keeps `MAISON_FREE_ACCESS=true`, `PADDLE_ENABLED=false` and `RAZORPAY_ENABLED=false`. Live Paddle needs a later owner instruction, `PADDLE_LIVE_APPROVED=true` and the owner's seller verification (OT4); it is configuration plus an audited command, never a code change. No spending is authorized.
- Paddle facts of spec section 12 were checked against developer.paddle.com in the Task 3 review (29 November 2026; signature, event envelope and replay, id shapes, API key and client-token prefixes, four `tax_mode` values, portal session, adjustments, API version). Only the Paddle.js CSP frame and connect hosts remain unverified; the attended sandbox run records them from CSP reports, together with the first real records.

## Owner-approved payment-processor amendment (Xendit for SG, PH, TH), 4 December 2026

Owner decision, 4 December 2026: "Xendit for SG, PH, TH (processor, not merchant of record)." Singapore, the Philippines and Thailand pay through Xendit hosted invoices (Invoice API v2, refunds, one callback webhook, `POST /api/v1/webhooks/xendit`) inside the existing Django app (`billing/xendit*.py`, the shared bounded exchange in `billing/provider_http.py`). Paddle stays US/GB only and Razorpay stays India; no other stack, hosting, database, design or publication-policy change.

Scope of this amendment:
- Maison is the seller, not the merchant of record: Maison must show and remit local GST (SG) and VAT (PH, TH) itself. Registration, rates and filing are owner/accountant work. The tax mode and rate per market are owner-supplied configuration (`XENDIT_TAX`), shown to the buyer exactly as configured and carried on the receipt; code never invents a rate. Only tax-inclusive pricing is implemented; tax-exclusive needs a further owner decision.
- SG, PH and TH sell one prepaid, one-time Pass each (30 days, no renewal, no mandate). Prices are owner-supplied configuration (`XENDIT_PASS_PRICES`); a missing price or tax configuration keeps the offer uncreatable and unbuyable.
- Sandbox ("test" mode) build and proof only. All Xendit markets are disabled by default (not in `MAISON_PAID_MARKETS`, `XENDIT_ENABLED=false`). Live Xendit needs a later owner instruction, `XENDIT_LIVE_APPROVED=true`, merchant onboarding, and a per-market tax invoice policy that does not exist yet: the checkout refuses `XENDIT_MODE=live` until then. No spending is authorized.
- Xendit field names, paths and id shapes were written from memory of its public documentation and live in one module (`billing/xendit_fields.py`); every one is marked "VERIFY" and is confirmed against the Xendit sandbox in the attended run. Which payment channels a market offers (cards, PayNow, GCash/Maya, PromptPay) is whatever Xendit's own invoice page returns; nothing is promised in code.
- If Xendit cannot onboard the merchant entity or lacks a market, stop and report; alternatives for the owner to evaluate (not built): Singapore via HitPay or Stripe, Thailand via 2C2P or Omise, the Philippines via PayMongo.
