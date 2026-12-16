# Maison local implementation

This is a new independent Git project. Do not edit or run the legacy application or provision cloud resources. Bind local services to loopback. Keep dependencies, fixtures and test storage separate. No production credentials, customer records, paid calls or public book publication.

Four lanes share this checkout with exclusive ownership:
- A Application/data: accounts/, reader/, core/ models/services/API and their tests/migrations.
- B Experience: web/, templates/, static/ and their browser-facing behavior.
- C Content/media/learning: library/, learning/, billing/ (reassigned after initial handoff), their models/migrations/tests and original local-only fixture packets.
- D Root Integration: config/, operations/, manage.py, dependencies/containers/CI, contracts/, integration tests, status/evidence and final commits.

Only root integrates shared contracts, configuration and final commits. Send interface changes before altering another lane's files. No git reset/stash/force push/deletion or cloud resources. Existing review assets/fonts/logo may be copied with their licenses; protect the official logo pixels.

Use the reviewed OpenAPI shapes; root reconciles its 21 findings. SQL/ORM constraints and receipts must enforce the actual behavior, not constant version numbers or fake payment success. Use PostgreSQL for integration/locking tests. Local fixture success does not certify R2/CDN, merchant, real device, rights or production release.


## Owner instruction,17 November2026: approved design is binding

Follow the approved HLD, technical solution, LLD, API/DB/cache contracts and Maison visual design. Obtain explicit owner approval before any deviation in architecture, technology, design behavior, scope, availability or cost assumptions. An implementation shortcut or an agent-written milestone note does not amend the approved design. Fix gaps toward that baseline; do not rewrite the baseline to declare an incomplete implementation compliant. Continue the fastest qualified go-live work using the approved implementation sequence and retain the running legacy platform. New spending still requires the applicable budget authority.


Owner publication-scope amendment,17November2026: use contracts/publication-policy.json as the47-region whitelist. UAE/Mainland China are out of scope and pending jurisdictions are excluded. Publish a book only with exact-edition legal compliance across every active region and offered format/action. Keep incomplete titles draft/held; do not silently shrink or expand the whitelist. The corresponding book-production skill and BOOK_PUBLICATION_POLICY.md carry this standing rule.


## Owner-authorized parallel completion and zero-customer cutover,17November2026

The owner explicitly requests parallel sub-agents to complete Maison and GO LIVE, confirms the current production has no customers, and authorizes root to perform cutover when qualified. This supersedes the initial local-only preparation restriction for authorized staging/production and cutover work. Keep the approved architecture/design and47-region publication policy. No customer/wallet dual-write or migration bridge is needed; use a fresh Maison database, cleared content and necessary operator configuration. Root alone owns integration/release, provider mutations and cutover. Prepare the exact paid resource/cost package before requesting indispensable spending authority; no paid provisioning is implied without that authority. Preserve legacy code/data/backup for recovery; stop legacy services only after verified cutover, and do not delete historical assets or repositories.

Current active file ownership replaces the initial lane allocation for this completion run:
- Frontend agent: client/, package/build files, web/, templates/, static/.
- Backend agent: accounts/, reader/, core/.
- Media/commerce agent: library/, billing/, learning/.
- Root Integration: config/, operations/, deployment, dependencies, Docker/CI, contracts/, documentation and final commits.

Coordinate interfaces directly between lanes. Do not edit another lane's files or commit/push independently. Use separate MAISON_TEST_DB_NAME values for concurrent tests. Only actual feature rights, real adapter/device acceptance, authentication/spending facts and failing applicable checks may stop the affected release; avoid new services, wrappers and redundant approvals.


Owner database amendment,18November2026: retain the existing Neon PostgreSQL18 project and update the version baseline after compatibility verification. For the current Neon migration and first-book acceptance task, leave the existing platform unchanged; no cutover or paid provisioning is included.


Owner amendment, 29 November 2026: adults only, six active regions. Accounts are for adults (18+) in every territory and no child data is collected. The active publication regions are IN, US, GB, SG, PH and TH (contracts/publication-policy.json); BR, MY and ID are deferred, UAE and Mainland China stay out of scope. A clearance must cover every active region; extra listed codes are recorded and ignored, never treated as clearance. This supersedes the 47-region and nine-region wording above. Modal spending is capped at US$42.50 a month across all sessions and US$10 per title, through the integration line's modal-jobs workflow only.

Owner amendment, 5 December 2026: autonomous audiovisual production. Root decides and records, without waiting for approval, the judgement calls of the earnalism-audiovisual skill's paper edits and tooling (plan approvals after an independent review, a scene's breath_min and cut_at, Wan beat and resolution, peaks, review fixes, sound names, consistency edits, lint and briefs), and learns from reviews (skills/earnalism-audiovisual/references/autonomy.md and lessons.md). Spending, publishing, provider or account mutation, rights and clearance, the owner's own picks, reviews and approvals, deviation from the approved design baseline, and hard-to-reverse actions stay with the owner. Every autonomous decision is logged in the title's decisions.jsonl.

Owner amendment, 5 December 2026 (Modal and Colab): root runs the audiovisual GPU jobs on Modal (only the modal-jobs workflow) and prepares Colab jobs, and may record a film's estimate, while every figure stays within the US$10-per-title and US$42.50-per-month caps; anything past a cap, any new provider or plan, and every other spend stay with the owner. The owner runs Colab sessions in their own account. Each job is logged in the title's decisions.jsonl.


Owner mandate, 16 December 2026 (Autonomous Media Studio): the unified mandate in docs/media-studio/MASTER_MANDATE.md and the governance in docs/media-studio/MASTER_REQUIREMENTS.md direct the media-studio programme; its state and resume procedure are in docs/media-studio/ (start at RESUME.md). Pilot envelope named by the owner: Runway up to US$50, Gemini up to US$10, managed GPU testing up to US$15, US$75 in all, usable "only after verifying the funded balances and explicit authorisation"; no purchase, upgrade, recharge or budget increase is authorised. Routine automated publication to the designated Earnalism YouTube and Instagram accounts begins only after the activation gates pass and a versioned standing authorisation approved by the owner exists; until then publishing stays with the owner. Media production stays isolated from the website, authentication, payments and reading-pass systems. The owner authorised the pilot envelope on 16 December 2026 ("Yes, authorized.") and Runpod as the unattended GPU runtime ("Yes, unattended GPU jobs may use runpod."), inside the US$15 managed-GPU part of that envelope; each provider's part is used only after its funded balance has been read, and every job is logged with its cap. Owner decision, 16 December 2026: full films are published on YouTube for all four pillars ("Full films on YouTube"), replacing the 24 November rule that kept full films off social platforms; rights, clearance, acceptance and the publication authorisation above still apply to every film.

Owner amendment, 8 December 2026 (month cap): the US$42.50 Modal month cap is lifted in the repository ("Ignore the US$42.50 month cap permanently from all places and get the Thakurda audiovisual fully ready"); rates.json `modal_month_cap_usd` is the code ceiling of US$100. Per-title caps (US$10, and the title overrides in rates.json) stand. Modal's own workspace spend limit is a provider setting outside the repository; only the owner can raise it. Every job still goes through the modal-jobs workflow and is logged in the title's decisions.jsonl.

Owner instruction, 16 December 2026 (supervision): Codex is "the independent implementation supervisor, acceptance auditor and prerequisite coordinator" of the media-studio programme; the Claude session on the work branch "remain[s] the primary implementation owner". The owner keeps the canonical state files in `docs/media-studio/`, pushes cohesive validated milestones to the work branch, and writes a heartbeat (`docs/media-studio/HEARTBEAT.json`) that holds no credential, private analytics or sensitive financial information. Codex findings are reviewed, P0/P1 first, and each gets a recorded disposition in `docs/media-studio/supervision/CODEX_FINDINGS.md`: "Do not blindly accept Codex recommendations; critically evaluate their evidence and document your disposition." No overlapping ownership, duplicate spending or conflicting concurrent changes. Gemini: "Reuse the existing project `earnalism`, preserve existing credentials, implement the required financial safeguards and keep live Gemini-dependent operations blocked until secure authentication and smoke tests succeed."

Owner instruction, 16 December 2026 (figures): "Keep figures out". The repository is public: account balances of any provider and the session's usage-cost figure are not written to repository files, the heartbeat or pull-request text. Record instead that a balance was read, when, and whether it covers the cap. Caps, public prices, and each job's logged cost and cap stay as the earlier rules require.
