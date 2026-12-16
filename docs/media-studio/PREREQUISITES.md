# Prerequisites register — Earnalism Autonomous Media Studio

Checked 16 December 2026, about 09:20 UTC, from the cloud session and the owner's Mac.
No key, token or account id is written here. "Verified" means a live call answered today.

Status words: AVAILABLE AND VERIFIED · AVAILABLE — CONFIGURATION REQUIRED · MISSING — MANDATORY ·
MISSING — OPTIONAL · DEFERRED UNTIL REQUIRED · NOT REQUIRED

| # | Requirement | Status | Evidence (16 Dec) | Cost now | Owner action | Blocks |
|---|---|---|---|---|---|---|
| 1 | Consolidated master mandate text | AVAILABLE AND VERIFIED | Received 16 Dec, stored in `MASTER_MANDATE.md` | none | none | — |
| 2 | Source documents A, B and C (text) | MISSING — OPTIONAL | Named in the mandate, not supplied | none | Send the three documents | Only the proof of literal source coverage |
| 3 | Claude Code cloud session, principal model at high effort | AVAILABLE AND VERIFIED | Session reports configured and last-served model, effort high | subscription | none | — |
| 4 | Weekly allowance, general and principal-model | AVAILABLE AND VERIFIED (limit), remaining share UNKNOWN | Limit type seven-day, status allowed, no overage in use, resets 23 Dec 2026 07:00 UTC. Remaining percentage, a separate principal-model allowance and any five-hour limit are not reported to the session | subscription | Read Settings → Usage when a figure is needed | — |
| 5 | Sub-agents on cheaper models (three tiers) | AVAILABLE AND VERIFIED (capability) | The agent tool accepts a model and an effort per agent. The model actually served is confirmed on the first delegated package | subscription (shared allowance) | none | — |
| 6 | Claude Platform API credits | DEFERRED UNTIL REQUIRED | No API key in the environment; balance cannot be read from here | unknown | Only if a metered workload is approved: create a key in the Console and add it as environment variable `ANTHROPIC_API_KEY` (readable by every session on the environment) | Metered API jobs only |
| 7 | GitHub repository, work branch | AVAILABLE AND VERIFIED | Push and remote check today | none | none | — |
| 8 | Cloud environment, limited network | AVAILABLE AND VERIFIED | Environment "reo-earnalism-maison", personal, 29 allowed hosts | none | Approve host additions when proposed | — |
| 9 | Google Colab Pro+ | AVAILABLE AND VERIFIED | Balance read (figure not kept in the repository). Reached through the CLI on the owner's Mac. Large-memory cards refused all morning (HTTP 503); another session holds a G4 at 12.35 units an hour | subscription; units already bought | Keep the Mac awake while a queue runs | Large-memory GPU jobs wait for a card |
| 10 | Owner's Mac attached to the session | AVAILABLE AND VERIFIED | Commands ran there today | none | none | Colab only |
| 11 | Modal | DEFERRED UNTIL REQUIRED | Credential present. Owner said on 15 Dec "wait on colab" | US$10 a title, US$100 code ceiling | Say so to switch a job to Modal | — |
| 12 | Cloudflare R2 private bucket | AVAILABLE AND VERIFIED | Job exchange used it today | existing plan | none | — |
| 13 | Render (signed links) | AVAILABLE AND VERIFIED | One-off signing jobs ran today | existing plan | none | — |
| 14 | Cloudinary | AVAILABLE AND VERIFIED | Usage call answered HTTP 200 | existing plan | none | — |
| 15 | ElevenLabs (speech, sound, music, image, video through the connector) | AVAILABLE AND VERIFIED | Account reports tier "creator", annual, active; credits remain (figure not kept in the repository); resets 2 Jan 2027. The owner named the plan "Starter": the account says otherwise | subscription | none | Long narration is limited by the credits left |
| 16 | Runway Developer API | AVAILABLE AND VERIFIED | 16 Dec: key stored by the owner as a network secret; the organisation call answers HTTP 200; balance read (figure not kept in the repository); it covers the pilot cap; no generation run today; 3 concurrent generations per model; price documentation host allowed | credits already bought; pilot cap US$50 stands even though the balance may be worth more (credit price being read first-hand) | none | Runway generation only |
| 17 | vidIQ (research, titles, thumbnails, analytics) | AVAILABLE AND VERIFIED | some add-on credits remain and the plan credits are used up (figure not kept in the repository) until 6 Jan 2027 | subscription | none | Credit-priced calls until 6 Jan |
| 18 | YouTube channel linked for analytics | AVAILABLE — CONFIGURATION REQUIRED | vidIQ reports no channel connected | none | See "Owner actions" 2 | Channel analytics and MEASURE mode |
| 19 | YouTube upload / publication integration | DEFERRED UNTIL REQUIRED | Publishing needs the owner's approval each time; no upload path is configured | none | Decided when the first film is accepted | Publication only |
| 20 | Hugging Face | AVAILABLE AND VERIFIED | Signed in, free tier, model download, jobs and inference scopes | none | none | — |
| 21 | Google Drive, Gmail, Calendar connectors | AVAILABLE AND VERIFIED (Drive), others DEFERRED UNTIL REQUIRED | Drive used earlier this session | none | none | — |
| 22 | Canva, Adobe, Figma connectors | DEFERRED UNTIL REQUIRED | Listed, not exercised | existing plans | none | — |
| 23 | Media tools in the container (ffmpeg, Python toolkit, headless browser) | AVAILABLE AND VERIFIED | ffmpeg present; `eav` toolkit tests run here | none | none | — |
| 24 | Scheduled continuation (cloud scheduled tasks) | AVAILABLE — CONFIGURATION REQUIRED | The tool is offered; a one-off reminder failed earlier in this session, so it is not yet validated | subscription allowance per run | none until the mandate is decomposed | Unattended continuation |
| 25 | Instagram and other social accounts | DEFERRED UNTIL REQUIRED | Not connected; account settings stay with the owner | none | none | — |
| 26 | Neon database | NOT REQUIRED | Website database, outside the media studio | — | none | — |
| 27 | About 43 plug-in connectors that fail to connect | NOT REQUIRED | Refused by the network policy at start-up | token overhead every step | Optional: remove unused plug-ins to cut usage | — |
| 28 | Gemini Developer API (a reviewer that can watch and hear a whole film) | AVAILABLE — CONFIGURATION REQUIRED (partially provisioned) | Supervisor handoff of 16 Dec: the existing Google project `earnalism` and two existing keys are to be reused; the console shows prepay is required; API enablement and key restrictions not verified. Here: no secret for the host and no `GEMINI_API_KEY`; unauthenticated `models.list` answers 403. No authenticated call and no smoke test has been run from any runtime. Live Gemini use is blocked by the readiness gate of the provider ledger | US$8 soft and US$10 a month hard, enforced by the provider ledger; any prepay is the owner's own purchase | See "Owner actions" 5 | Whole-film review with sound; fact checks by a second model |
| 29 | YouTube Data API and YouTube Analytics API with the channel's consent | MISSING — MANDATORY | No project, client or consent exists here | none (quota is free) | See "Owner actions" 6 | Upload, scheduling, analytics, revenue reading |
| 30 | Instagram publishing and insights API | DEFERRED UNTIL REQUIRED | Not connected. Needs a professional account, a linked Page, a Meta app and its review | none | After the YouTube loop works | Instagram publication only |
| 31 | Unattended GPU runtime: Runpod | AVAILABLE — CONFIGURATION REQUIRED | Owner, 16 Dec 2026: "Yes, unattended GPU jobs may use runpod." and later "Runpod credits have now been topped up." Not verified here: this environment holds no Runpod secret and no `RUNPOD_API_KEY`, and the API returns no account without one, so the balance and GPU availability could not be read | up to US$15 of the pilot envelope, enforced by the provider ledger | See "Owner actions" 7 | Unattended GPU jobs only; Colab and Modal routes unaffected |
| 32 | Railway and MongoDB | DEFERRED UNTIL REQUIRED | Not connected to this environment; they serve the existing platform, which stays untouched | — | none | — |
| 33 | Authorisation of the pilot envelope (Runway US$50, Gemini US$10, GPU US$15, US$75 in all) | AVAILABLE AND VERIFIED (authorisation); balances not yet read | Owner, 16 Dec 2026: "Yes, authorized." Each part is used only after that provider's funded balance has been read | up to US$75 | none for the envelope; the runtime question in "Owner actions" 7 is still open | — |
| 34 | Standing publication authorisation | MISSING — MANDATORY | To be drafted in Phase F and approved by the owner | none | Approve the draft when it is ready | Any automated publication |
| 35 | The visual references for the four pillars and the planetary flagship | MISSING — MANDATORY | "Previously supplied" in the mandate; not in this session or the repository | none | See "Owner actions" 8 | Reference-superiority comparisons |
| 36 | Blender and Manim in the container | AVAILABLE — CONFIGURATION REQUIRED | Open source; installable from the allowed package sources; not yet installed | none | none | Deterministic rendering packages |

## Owner actions (the whole list today)

1. **Runway API key — DONE on 16 Dec** (stored and verified; kept below for the record).
   - Where: the Runway developer portal (dev.runwayml.com) → API Keys → create a key for this organisation. No purchase; the credits are already bought. Do not enable automatic recharge.
   - Store it: session title bar → cloud environment menu → Edit → Network secrets → host `api.dev.runwayml.com`, header `Authorization`, value `Bearer ` followed by the key. If that section is not offered, add environment variable `RUNWAYML_API_SECRET` instead.
   - Also approve the prompt that adds `api.dev.runwayml.com` to the allowed hosts.
   - Check: a new session calls the organisation endpoint and reports the credit balance; the key is never shown.
2. **Link the YouTube channel to vidIQ** — blocks analytics only. Where: app.vidiq.com, signed in with the account vidIQ already uses → connect channel → Google consent. Check: the channel list call returns the channel.
3. **Send source documents A, B and C** if you want literal coverage proved (row 2). Optional.
4. **Read the usage page once** (Settings → Usage) and tell the session the two remaining percentages, so routing can keep its reserve (row 4).
5. **Gemini — four steps, in order** (reuse project `earnalism`; create no project and no key; change neither existing key). (a) Complete Google's "Verify it's you" prompt for the business account in the Cloud console. (b) Check that the Generative Language API is enabled on project `earnalism` and look at the restrictions on the key you choose. (c) Prepay is your own decision and purchase (the documentation gives a minimum of US$5); leave auto-reload off. (d) Store the chosen existing key: environment menu → Edit → Network secrets → host `generativelanguage.googleapis.com`, header `x-goog-api-key`, value the key alone. Then a new or resumed session runs `models.list` and one small text test and records them; until that record exists Gemini stays blocked. Earlier wording, kept for the record: blocks whole-film review with sound.
   - Where: Google AI Studio (aistudio.google.com) → API keys → create a key in a project used only for the media studio. Start on the free tier; turn on billing only when the session reports the free tier is not enough, and then with a budget alert at US$10.
   - Store it: cloud environment → Edit → Network secrets → host `generativelanguage.googleapis.com`, header `x-goog-api-key`, value the key. Fallback: environment variable `GEMINI_API_KEY`.
   - Check: a new session lists the models the key can use; the key is never shown.
6. **YouTube API access** — blocks upload, analytics and revenue reading. Not needed until the publishing adapter exists (Phase F); the exact steps and a one-time consent script will be given then. Expect: a Google Cloud project used only for the media studio, the two APIs enabled, an OAuth client, and one consent with the channel's own account for upload, read, analytics and revenue-report scopes. The stack evidence (16 Dec, from a search excerpt of the API's revision history, not yet read first-hand) says uploads from an unaudited project are no longer forced to private and the default allowance is 100 uploads a day, so no audit should be needed to start. Also from that evidence: the Partner Programme thresholds for new applicants rise on 1 February 2027.
7. **Runpod key in this environment** — the credits are topped up (your message of 16 Dec) but cannot be read from here. Store the key: environment menu → Edit → Network secrets → host `api.runpod.io`, header `Authorization`, value `Bearer ` followed by the key. Keep auto top-up off. The balance is then read and the US$15 cap enforced before any job.
   - Where: the Runpod console (runpod.io) → Billing: add no more than US$15 of credit and leave automatic top-up off. Then Settings → API Keys: create a key limited to what jobs need (pods and serverless; no billing or team permissions).
   - Store it: cloud environment → Edit → Network secrets, header `Authorization`, value `Bearer ` followed by the key, for host `api.runpod.io` (the host the repository's existing Runpod code already calls). Running pods answer on per-pod addresses under `proxy.runpod.net`; whether those need allowing is decided when the adapter is built, since jobs exchange files through the private bucket. Fallback: environment variable `RUNPOD_API_KEY`.
   - Check: a new session reads the account balance and lists available GPU types; the key is never shown. No job is started until the balance has been read and the per-job cap is written down.
   - Also on 16 Dec: The Runway and Gemini hosts were allowed on 16 Dec and both answer; they refuse without a key, as expected.
8. **Say where the visual references are** (a Drive folder name is enough) (row 35).
9. **Approve the proposed Thakurda reference sheets by name** — `production/audiovisual/thakurda/review/freeze-proposal-20261216.md`.
10. **Answered, 16 December 2026: "Full films on YouTube".** Full films are published on YouTube for all four pillars; this replaces the 24 November rule. `publishing.md` and `AGENTS.md` carry the decision. Each film still needs complete rights and clearance, a met acceptance contract, and your word or an approved standing publication authorisation before it goes out. Nothing further is needed from you on this item.

## Not recommended to buy now

Nothing. Speech, sound and music are covered by ElevenLabs; GPU by Colab units already held; storage and signing by the existing Cloudflare and Render plans; research by vidIQ; motion by the Runway credits once the key is stored.
