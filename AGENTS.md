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


Owner amendment, 8 December 2026 (month cap): the US$42.50 Modal month cap is lifted in the repository ("Ignore the US$42.50 month cap permanently from all places and get the Thakurda audiovisual fully ready"); rates.json `modal_month_cap_usd` is the code ceiling of US$100. Per-title caps (US$10, and the title overrides in rates.json) stand. Modal's own workspace spend limit is a provider setting outside the repository; only the owner can raise it. Every job still goes through the modal-jobs workflow and is logged in the title's decisions.jsonl.

Owner amendment, 22 December 2026 (every title in both languages): "Ensure that every new Bengali book should be translated to English in the best possible manner keeping the overall story/content meaning and context in tact and vice versa. It should remain followed for the lifetime." Standing rule: every new Bengali title gets an English edition and every new English title gets a Bengali edition, translated whole and faithfully to docs/TRANSLATION_STANDARD.md. No gate changes: each translation is its own exact edition with its own clearance across every active region and the owner's approval, the "AI translation" label, an unaltered original and the existing spending caps. A title whose rights do not allow a translation is held and reported. Only the owner amends this rule.

Owner amendment, 23 December 2026 (no Monday page for books): "There should not be any concept of "MONDAY PAGE" in the new design. I want the books to be available for the readers as soon as the original and translated manuscripts are Literature & Art Critique reviewed and approved with a 100 score." A book no longer waits for a person's approval: it publishes once the critic has scored both the original and the translated manuscript 100, recorded in the translation packet's `critic_approval.json` and bound to both texts and both review files. The original is scored for faithfulness to its cited printed edition, the translation against docs/TRANSLATION_STANDARD.md. The other publication checks stand: a clearance record covering every active region, the exact cover pair, the "AI translation" label, browser acceptance and an unaltered source. A title whose rights are in doubt is held. This supersedes the owner's per-book approval in the earlier amendments; social posts, films, spending and provider changes are not changed by it.

Owner amendment, 23 December 2026 (no Monday page at all): "Remove it for those too". The Monday review page is removed for films and social posts as well as books. Audio and film clearance records publish on their automatic checks alone; a social post that passes every automatic check is uploaded privately without approval, and making it public stays a manual step in YouTube Studio. Sponsored posts and posts that make claims are held. Spending, provider or account changes and production picks are not changed by this.

Owner decision, 24 December 2026 (the Earth film plays from YouTube): put "What Would Happen If Earth Stopped Rotating?" under the Learn tab; the owner uploads it in YouTube Studio and the site plays it from that video, storing no copy. This replaces the 24 November 2026 private-R2 film hosting for this film only. The video id lives in contracts/learn-film.json; until it is set the site shows no film and allows no YouTube frame. Free to all visitors, loaded from youtube-nocookie.com only after Play, with the privacy notice saying so. Uploading and publishing stay with the owner.

Owner instruction, 24 December 2026 (no person in the review loop, all audiovisual work; binding on every thread and lane): "Push and override the rules globally for all threads and AV generation skills and pipelines.", following "Yes, consider no human in the loop." No person is asked to review, listen, watch, pick or sign off creative audiovisual work, for any title. A rule, contract clause (frozen ones too), gate or tool step that asks for it is met by a validated model check, measurements and an independent reviewer that did not make the work, recorded as who really did it, never as the owner; this overrides any person-review wording elsewhere in this file or the audiovisual skill. Gemini review is allowed for every title inside the existing US$8 soft and US$10 hard month limits and the one ledger. What no reviewer was tested on is stated in the publish verdict as judged by nobody, including listening in a language whose known-answer controls have not passed. Unchanged: the owner alone publishes; spending, accounts, rights and clearance, hard-to-reverse actions, independent review, pass marks and measured rules. Books and the website are not covered.
