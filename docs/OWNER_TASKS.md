# Owner tasks

Things only the owner can do. Claude keeps this list current; tick an item by telling Claude it is done.
Last updated: 28 Nov 2026.

## Approvals
- [ ] **Recast review, batch 1** (sent 28 Nov): নিশীথে, আপদ, ঠাকুর্দ্দা in the new four-voice cast (zip with full stories and 3 flagged-line clips). For each story say "Approve" or name a line/time to redo. মানভঞ্জন and অতিথি follow after their 3 plainly cut-off lines are re-voiced (and প্রতিহিংসা's one cut line too); the other stories follow as Modal finishes them.
- [x] **Monday review page** (27 Nov, 18:54Z): you approved the ক্ষুধিত পাষাণ correction and its cover. It is live (revision 335dd363, published 19:33Z); readers' places and notes moved with it. New titles will appear on https://theearnalism.com/en/staff/review/ as they are packaged.
- [ ] **Check the new titles while signed in** (optional): open a few of the 13 titles from Explore and try the "Side by side" toggle on ক্ষুধিত পাষাণ. Every title passed the browser check before publishing; anonymous visitors see the free preview and are asked to sign in for the rest.
- Standing instruction (25 Nov): publish every title that is ready (clearance and cover approved, browser acceptance passed, deployed). Each title you approve on the Monday page follows.

## Assets
- [x] **ক্ষুধিত পাষাণ scan check** (27 Nov 2026): the 1895 print has "করিবেন না" (p. ১৭৬) and "জানি না" (p. ১৮২). Claude is preparing the corrected text; it will appear on the Monday page for your approval. The English edition already reads both correctly.
- Covers already in your Cloudinary for later titles (no action needed): কাবুলিওয়ালা, পোস্টমাস্টার, ছুটি.
- [ ] **কাবুলিওয়ালা early scan:** 27 Nov 23:50 IST: Codex's automated browser on an Indian network (ipinfo IN) timed out after 10 s, which is its own limit; the site was not shown to be down. Open https://icvtesting.nvli.in/rarebooks/galapagaucacha-1ma-khanada yourself in an ordinary browser tab and give it a minute. If that address is dead, search https://nvli.in for "কাবুলিওয়ালা" or "গল্পগুচ্ছ ১ম খণ্ড". If page images or a PDF open, save them to Drive at Earnalism/scans/kabuliwala-nvli.

- [ ] **HSTS strength (decide when convenient):** the site sends HSTS without `includeSubDomains` and `preload` (Django warnings W005, W021). Turning on includeSubDomains forces HTTPS on every theearnalism.com subdomain; preload adds the domain to browsers' built-in HTTPS list, which is slow to undo. Claude recommends includeSubDomains now and preload later, once every subdomain is confirmed HTTPS-only. Until you decide, the security monitor records both as accepted.

## Held stories
- [ ] **Five held stories (সুভা, স্ত্রীর পত্র, হৈমন্তী, একরাত্রি, খাতা; also পোস্টমাস্টার, কাবুলিওয়ালা, ছুটি re-checked):** 27 Nov: keep them held and keep the eligibility rule. Next: validate the সুভা 1894 scan (pp. 61–72), and transcribe the 1914 সবুজ পত্র pages separately; whether a magazine issue counts as an eligible printing is still your decision.

## Production runs
- [x] **Colab jobs replaced by Modal (26 Nov 2026):** Claude runs every narration/stills/music job on Modal through GitHub Actions within the $30/month and $6/title caps; no Colab runs are needed from you. বিচারক narration is done (r4); the other 13 narrations wait only for your voice approval.

## Accounts and keys
- [x] **Gmail SMTP app password rotated** (27 Nov 2026): new `earnalism-smtp-2026-11` in Render (deploy `dep-dc4gof6i0phs73a6bgag`), old one revoked; Render job `job-dc4hje49v7es73f0ntng` logged in to SMTP successfully (no email sent).
- [x] **Modal account, token and GitHub secrets** (26 Nov 2026).
- [x] **Modal payment method** added, workspace spend limit $30/month (26 Nov 2026).
- [x] **Hugging Face read token** added as GitHub secret `HF_TOKEN` (26 Nov 2026).
- [x] **YouTube Studio sign-in** for channel UCw-UnAXdRzqij8_B2TlgQjQ (owner confirmed 26 Nov 2026).
- [ ] **YouTube upload token, at the first private upload only:** once a finished film exists (after the বিচারক Colab jobs), Claude asks through the secure credential form for a short-lived OAuth access token for `www.googleapis.com` (scope `youtube.upload`, from Google's OAuth Playground signed in to this channel). The token is never pasted in chat or stored in the repo. The bridge checks it belongs to this channel before uploading, and uploads stay private.
- [x] **Razorpay test keys and webhook** (27 Nov 2026): test key, key secret and webhook secret in Render; webhook `payment.captured` + `order.paid` → /api/v1/webhooks/razorpay; Render job `job-dc4hje6q1p3s73e2mnng` authenticated against the Razorpay test API.
- [ ] **Turn purchases on** (later decision; 27 Nov: not now): checkout is disabled by design while free access is on, so Razorpay stays switched off until you end free access (G0.5 threshold). Then Claude sets `RAZORPAY_MODE=test`, the merchant configuration version and `RAZORPAY_ENABLED=true` and runs a sandbox payment; live mode needs merchant approval and your live sign-off.
- [ ] **Google Play Books partner account** (checked 28 Nov): Reo Enterprise account active (ID 279083731878610190), catalog 0 books. Before the first store export, fill in the payment profile, bank account and tax information yourself; Google runs a preliminary policy review when a book is ready to publish.
- [ ] **Finance and tax profile for schools** (real institution invoices).
- [x] **Apple Podcasts / Spotify for Creators accounts** (checked 28 Nov): Apple Podcasts Connect works for "Earnalism by Reo Enterprise", with no shows and no pending agreement ("Add a Legal Entity" left untouched). Spotify for Creators is signed in, with no shows yet. Nothing is created until the first preview episode exists; Claude will then give the submission steps.

## Decisions
- [x] **Colours and icons approved** (28 Nov IST): the gold fill #D8B25E and the new site icon and share card are live (#78).
- [x] **Site quality decisions (26 Nov 2026):** cache public covers and serve small sizes; darken gold text only (before/after screenshots first); longer free preview (first chapter, up to ~1,500 words); one Back link in the reader.
- [x] **বিচারক voice, music and film** (28 Nov IST): "Voice approved" (covers the 07:31 line), "Music approved" for বিচারক and ক্ষুধিত পাষাণ, "Film approved" for the বিচারক review film; "Preview approved" for its 1:53 public preview clip. The 12 other narrations are done on Modal (28 Nov).
- [x] **Possibly clipped narration lines** (28 Nov IST): "Redo" for all four lines in the listening set (দিদি f01s006-005 and f01s023-003, মধ্যবর্তিনী f01s015-002, মানভঞ্জন f01s022-001). Four more lines (নিশীথে f01s019-011 and f01s024-002, অতিথি f01s034-001, মেঘ ও রৌদ্র f01s042-003) were plainly cut off (under 0.5 s) and are redone without a listening check. Claude re-voices these 8 lines alone on Modal; any redone take that is still flagged comes back to you.
- [x] **Narration voices** (28 Nov IST): owner asked for 2 male + 2 female voices chosen per story, a second voice for dialogue, and narration with natural pauses, clarity and emotion themed to each story. Decisions: বিচারক keeps its approved Arnav-only audio; all 13 other stories are recast; characters never share the narrator's voice; voices picked from a six-voice audition (audition-15a5c974, $0.11): **male Arnav (main) and Arjun, female Aditi (main) and Riya** ("I would like to go with your suggestion"). Claude annotated every story (narrator gender, speaker of each spoken line, story tone, scene moods, line emotions). Style sample (style-audition-f0a29a8b নিশীথে, style-audition-f6314e5e সমাপ্তি): "Style approved" (28 Nov IST). Full re-voicing running on Modal (22 jobs for 13 stories); each recast story comes back to the owner for approval.
- [x] **বিচারক public preview** (28 Nov IST): "Preview approved" is recorded against the exact 1:53 clip (sha256 979938aa…). The site had no step to attach it (the preview page returned 404); PR #81 adds `stage-preview`; after deploy Claude stages it, runs the browser check and publishes.
- [x] **Aesop's fables in Bengali and English** (28 Nov 2026): Read, Listen and films. Sources: Vidyasagar's **কথামালা** (1856) and **Townsend's translation (1867)**, each checked against the eligibility rule before packaging; **one book per language**, each fable a chapter; English voice picked by a short audition (Claude picks, you hear the result); text, covers and narration now, short films for about 10 well-known fables from the December Modal budget, each scored at least 80 before review. Clearance and cover come to the Monday page for your approval as usual. **28 Nov:** the only eligible Bengali scan is the 1877 25th edition (Sanskrit Press, Calcutta; no 1856 first edition on Wikisource); only 21 of its 68 fables are fully proofread, so **volume 1 = 22 fables (nos. 1–16, 40–45)** (29 Nov: a closer check found fable 45 fully proofread too; owner approved 22), the other 46 held until their pages reach level 4. English: Townsend's 'Three Hundred Æsop's Fables' (Routledge printing, all story pages validated) in **three volumes, all 313 fables** (I: 1–105, II: 106–210, III: 211–313), with **Harrison Weir's 1867 engravings** beside their fables. No owner cover exists yet for either book: Claude designs them in the series style for your approval.
- [x] **Security and content protection** (28 Nov 2026): full attack-surface analysis and vulnerability scan run in a **separate cloud session on a frozen copy** (commit 2a76582; it asks you once to confirm the long run; results go to branch `claude/security-analysis-20261128`, fixes are made here task by task). Content protection: **deter and trace, no new cost** (no direct file access, short-lived per-reader signed streams, encrypted audio segments, per-reader watermark and invisible marks so leaks trace to an account, copy/print/download blocked in the reader, scraping limits). No website can block screenshots or screen recording; paid DRM was declined. **Security monitor: daily and after each deploy**, fixes safe items on a branch and alerts you to the rest. Answers 28 Nov: offline reading kept but encrypted in-app only (30-day expiry); tracing records 180 days, on only after the privacy/terms wording is live; least-privilege Neon role approved; alerts by push and email. Razorpay checked 28 Nov: test key (`rzp_test_`), mode test, purchases disabled while free access is on.
- [x] **Adults only, six regions** (29 Nov 2026, confirmed in the integration session): no child data anywhere, accounts 18+ everywhere; **BR, MY and ID deferred**, leaving **IN, US, GB, SG, PH, TH**. Prepared and reviewed in the audiovisual session (commits ecdc5d2, 65ef763, d8750ad, 8b81e0c, dd11e84). The integration line merges it after release PR #85, resolves the `accounts/` overlap, and ships it in a second release with Render `MAISON_SERVICE_TERRITORIES=IN,US,GB,SG,PH,TH`.
- [x] **Modal monthly cap US$42.50** (29 Nov 2026): raised from US$30 to the Modal Starter workspace limit, **shared by all sessions**; the per-title cap stays **US$6**. Modal requests go only through the integration line's `modal-jobs` workflow (`docs/COORDINATION.md` on the audiovisual branch).
- [x] **Recast narrations approved** (29 Nov 2026): "Approve all" for the 13 recast stories in review batches 1–3 (full stories, new 4-voice cast, expressive style, each scoring at least 80 on `eav score`): ঠাকুর্দ্দা 97.9 (narration-90d5e987), মধ্যবর্তিনী 96.1 (narration-f382d0a6), অতিথি 96.0 (narration-8ce6fba8), মেঘ ও রৌদ্র 94.1 (narration-d0eb4dd7), সমাপ্তি 93.2 (narration-4d5c214c), প্রায়শ্চিত্ত 92.9 (narration-0ef4dd52), আপদ 92.8 (narration-35c43644), মানভঞ্জন 92.6 (narration-23e7ceb3), দিদি 91.0 (narration-953c72e0), নিশীথে 87.1 (narration-0df5c98d), ক্ষুধিত পাষাণ 83.5 (narration-f3c9b58d), প্রতিহিংসা 83.3 (narration-6bbdcca8), শাস্তি 81.5 (narration-7e6b3c2c). The approval covers the takes current at review (`takes_set_sha256` prefixes: ঠাকুর্দ্দা 9a4960843607, মধ্যবর্তিনী fbec83170cc2, অতিথি 4293d7ec0832, মেঘ ও রৌদ্র 8a6325fcf7b4, সমাপ্তি 5d79848f8739, প্রায়শ্চিত্ত af1f7b6213a8, আপদ 3307627acf35, মানভঞ্জন 43779369d292, দিদি f69bceb3c42b, নিশীথে 6d75103a46b7, ক্ষুধিত পাষাণ c413d6a6eb51, প্রতিহিংসা f0d20816f747, শাস্তি 8b988b02f5dd), including the lines the check left as "listen". Next: Listen bundles and per-title audio evidence for the Monday page.
- [x] **Listen now, narration only** (29 Nov 2026): "Go with second" — the 13 approved recast narrations go on Listen without waiting for their films and without the background score (the toolkit's narration-only bundle, an owner-approved change to its film-first order). Plan: `docs/superpowers/plans/2026-11-29-narration-only-listen.md`; per-title evidence comes to the Monday page as usual.
- [x] **Films for every live Read/Listen title** (29 Nov 2026): via earnalism-audiovisual, run with subagent-driven development and orchestration. 15 titles (the 13 recast stories, The Hungry Stone and The Selfish Giant; বিচারক is done). Budget: **"Live titles first"** — November's remaining Modal allowance now, December's US$42.50 on these films, Aesop films move to January. **"Ask per title"** — a title whose film would take it past the US$6 lifetime cap comes to you with its exact figure first. Disk: "Yes, remove them" — the 36 GB of old agent worktrees were removed (branches and commits kept). Plan: `docs/superpowers/plans/2026-11-29-films-for-live-titles.md`.
- [x] **Narration-only Listen and films: owner answers** (29 Nov 2026):
  - **Audio approval:** "Monday page" — 13 items on the Monday review page, each approval bound to its record's hash.
  - **Later music:** "Add replace later" — ship narration-only now, then design a safe way to swap in a music version later, for your approval then.
  - **Long titles:** "Allow up to US$7" — the Modal lifetime cap is US$7 each for অতিথি, সমাপ্তি and মেঘ ও রৌদ্র; all other titles stay at US$6.
  - **Watch:** "Yes, on Watch" — each approved film gets its own video clearance for your approval, then goes on the title's Watch (private R2, no Stream cost).
  - **Claude's rulings, changeable on request:**
    - no public Listen samples for the 13 yet;
    - lines flagged as possibly cut off come to you to hear before their story is bundled;
    - plain chapter master, without spoken title/author frame units;
    - bundles committed as for বিচারক;
    - English voices picked from the roster, and you hear the result.
- [x] **Film route for the live titles** (30 Nov 2026): **"C: Cinematic + Parler"** — the cinematic route (scene-timed shots, stills per shot, a few Wan clips at peaks) built on the owner-approved Parler narration, not ElevenLabs v4. This changes the cinematic spec's narration engine (spec `docs/superpowers/specs/2026-11-27-earnalism-cinematic-film-design.md` named Eleven v4) and needs a new scene-voice command from the audiovisual lane. Expected cost about US$5–11 per film, so most titles come to the owner for a per-title cap figure before they pass their cap ("Ask per title").
- [x] **One "Play story" button instead of Listen and Watch** (30 Nov 2026): "Agreed". Listen is kept as a capability: full audio is the Pass paywall, the trigger for founding-member pricing, and the product for Play Books and licensing. The separate Listen and Watch buttons merge into one **▶ Play story** player with a **Film | Audio only** switch: Film when the title has an approved film, Audio only otherwise or on low-data/screen-off. The title page offers **Read** and **Play story**. This is an approved design change; spec `docs/superpowers/specs/2026-11-30-play-story-design.md` approved 30 Nov: "Film everywhere", "Film free for now" (Pass = "Play story (audio)"), "Yes, add the switch" (Low data in Settings), "Free sample, then sign-in". Build and deploy via subagent-driven development.
- [x] **Narration voices: ElevenLabs** (30 Nov 2026), owner: "I approve the below voices for playback voiceover as the owner of Earnalism: 1. bicharak-elevenlabs-v4-passages-1-4 2. selfish-giant-elevenlabs-v4-passages-1-3 but with a little more tempo. Basically, the ElevenLabs voices seem to be much more premium and natural. As audio and video are the primary component for our revenue making, my decision would be to go with these two voices."
  - **Bengali voice:** "Subhajit – Grounded Bengali Storyteller", voice id `j5PhP1QJv2DvlhRv3mEv`, model `eleven_v3`, from job `bicharak/jobs/narration-elevenlabs-0bca7520`.
  - **English voice:** "Sakshi – Warm Bedtime Storyteller", voice id `XdbTvfQSkW1sgZYKdZdF`, model `eleven_v3`, from job `the-selfish-giant/jobs/narration-elevenlabs-db5b38b5`, with a slightly faster pace.
  - The owner's sample names say "v4"; the take manifests record `eleven_v3`.
  - This supersedes the Parler narration as the playback voice, and the films' "C: Cinematic + Parler" choice for the narration engine.
  - **Owner answers, 30 Nov:**
    - "Withdraw them": the 7 Parler narration-only Listen items on the Monday page are withdrawn and not published. Each story gets ElevenLabs narration and comes to the owner once.
      - withdrawn: narration-90d5e987 (thakurda)
      - withdrawn: narration-f382d0a6 (madhyabartini)
      - withdrawn: narration-d0eb4dd7 (megh-o-roudra)
      - withdrawn: narration-4d5c214c (samapti)
      - withdrawn: narration-0ef4dd52 (prayashchitta)
      - withdrawn: narration-35c43644 (apad)
      - withdrawn: narration-23e7ceb3 (manbhanjan)
    - "Monthly allowance only": narrate within the plan's monthly credits, then continue after the reset. No overage.
    - "Subhajit plus character voices": Subhajit narrates, and dialogue uses other ElevenLabs Bengali voices, auditioned for the owner first.
  - **Owner answers on the ElevenLabs narration plan (30 Nov 2026):**
    - "Quiet bed throughout": continuous ducked score under the narration;
    - "Re-voice dialogue" for বিচারক (about 1,500 credits);
    - "Sakshi alone" for the English titles;
    - "Keep the order".

    Spec: `docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md`. Plan: `docs/superpowers/plans/2026-11-30-elevenlabs-narration.md`.
  - **Episodic films (owner, 30 Nov 2026):**
    - The owner asked for 3–5 minute episodes per book, autoplaying in sequence, with a score-driven visual loop synced to the narration.
    - On the audience question the owner delegated the call ("decide wisely"). Root decided that full episodes are for members on Earnalism, and YouTube Shorts and Instagram Reels carry only 1–2 trailer reels per title. Nothing is posted without the owner, and reels need an outside-Earnalism clearance first.
    - Build: "Go with 'Episode markers on one film per title'". Design: `docs/superpowers/specs/2026-11-30-episodic-films-design.md` (being written).
  - **Owner answers on the episodic films design (30 Nov 2026):**
    - "Add-film step": a reviewed step attaches a film to a story that already has live audio. Audio goes live first.
    - "Switch now": paid film runs under the 29 Nov films plan pause, and anything that fits is reused. বিচারক gets a new episodic film on its ElevenLabs narration later.
    - "Yes, within reserve": one film-estimate approval per title also authorises automatic remakes inside its 25% reserve. The finished film still comes to the owner.
    - "Yes, count it": a Claude review of each image against the story text counts in the shot score.
  - **Owner answers on the revised episodic films design (30 Nov 2026):**
    - "Raise their caps": the title CU caps are now সমাপ্তি 65 and মেঘ ও রৌদ্র 85 (`production/audiovisual/title-caps.json`). Every other title keeps its cap.
    - "Start again": a new published revision starts readers and listeners from the beginning. Places do not carry over, as today.
    - "Number + phrase": episodes are named "Episode N · <phrase from the text>". The names are proposed by root and approved by the owner with each title.
  - **Episodic films, recorded 1 Dec 2026 (no owner action needed now):**
    - **Paused:** paid film runs under `docs/superpowers/plans/2026-11-29-films-for-live-titles.md` (owner: "Switch now"). That plan is marked superseded for films; its reusable inputs (world bibles, look-books, anchors, peaks, music briefs, picked stills) carry over at 0 CU where they fit.
    - The pause holds until you approve the episodic films pilot (plan `docs/superpowers/plans/2026-12-01-episodic-films.md`, Task 21). No title starts paid film stages before then, and none without your `film-estimate --record` on its figure (first pass plus the 25% reserve).
    - Spend to date per title is recorded in the design (`docs/superpowers/specs/2026-11-30-episodic-films-design.md`, answer 2).
    - The episode cue list contract is in `contracts/film-episodes.schema.json`.
  - **Sakshi tempo (owner, 1 Dec 2026):** "Go with Sakshi's tempo as 1.08." English narration (The Selfish Giant, The Hungry Stone) is slowed-up by `atempo` 1.08 after recording, applied once before slicing (`en.narrator.post.atempo = 1.08`); no ElevenLabs speed setting is used.
  - **Bengali character-voice audition (1 Dec 2026):** six library voices read real dialogue (ঠাকুর্দ্দা, সমাপ্তি, শাস্তি). 593 ElevenLabs credits (account 41,401 to 41,994 used), recorded in `production/audiovisual/elevenlabs-audition-20261201/audition.json`. **Awaiting the owner's pick:** two male and two female character voices. Subhajit stays the narrator.
  - **Owner answers on the audition (2 Dec 2026):**
    - Credit order: "সমাপ্তি waits". বিচারক is narrated this cycle (full new v2 job, about 17,000 credits); সমাপ্তি moves to after the ~23 Dec reset.
    - Dr Mahmood: rejected ("Pause & Punctuation Issue"). Amaresh Kumar: rejected ("Too fast and lack naturalness").
    - Rahat (Chhidam), Israt, Girija, Indrani: "Fits their respective roles, but need to be accurately validated with the text and corresponding speech for accuracy." Accepted conditionally on a word-by-word check of speech against the text.
    - So the female voices are Israt, Girija, Indrani (young, adult, older). One male voice (Rahat) is accepted; replacement male voices (an older man for Kailash Babu, a young man for Apurba) are being auditioned.
    - **Round 2 (2 Dec):** replacement male clips (Syed, Mazed Talukdar-03, VALF, Rahat on a neutral line) and an independent word-by-word check of all clips. Rahat, Israt and Girija pass; **Indrani mispronounces "পাত্রী"** (heard as "পাতা থ্রি"). Awaiting the owner's pick: a second male voice, who voices Kailash Babu, and the Indrani fix. Total audition about 1,370 credits (593 + about 777 generation and checking).
    - **Account (2 Dec):** the owner upgraded the ElevenLabs plan: limit 441,650 credits (was 363,000); the counter reset. The credit order must be re-worked on the new allowance (the "সমাপ্তি waits" ruling was made on the old one).
  - **Voices and first title (owner, 2 Dec 2026):** "Rahat for Kailash Babu, VALF second male, fix Indrani. Start with only 1 title first - Audio + Video - complete GO LIVE ready."
    - Roster `references/voices-elevenlabs.json`: male-1 Rahat, male-2 VALF; female-1 Israt, female-2 Girija, female-3 Indrani K (pronunciation of "পাত্রী" to be fixed first).
    - First title: **ঠাকুর্দ্দা** (Kailash Babu is its main character), audio and film, every gate, owner approvals, then publish.
  - **Plan status:** ElevenLabs Creator plan, 441,650 credits a month (live account read 3 Dec 2026: 31,718 used; the allowance is `elevenlabs_monthly_credits` in `production/audiovisual/rates.json`, and the live account is the source of truth for usage and reset date). বিচারক used 14,956 credits for 21 minutes.
- [ ] **Import further approved titles as unpublished drafts** (nothing visible to readers) for their narration jobs: say so per title after you approve it on the Monday page.
- [x] **Founding member trigger for US/UK accounts** (27 Nov 2026): **10** paying Indian Pass members starts the US/UK accounts design (Phase 9, T15). **Withdrawn 28 Nov 2026** (see next item).
- [x] **Paying accounts for India, US and UK now** (28 Nov 2026): don't wait for 10 Indian members. US/UK pay through **Paddle as merchant of record** (Paddle collects and files UK VAT and US sales tax; approved design change for US/GB only; Razorpay stays for India). Prices **USD 3.99/month, USD 39/year; GBP 3.49/month, GBP 34/year** (UK VAT included). Scope: **build and prove in sandbox only**; 29 Nov: test runs may switch on an audited **test-only** Pass offer visible only to the owner's staff account, for the run only; test-only subscriptions are **cancelled immediately** at the end of a test so the US and UK tests can run the same day; free access stays on and real charging starts only when you say so. Design and plan being written, then built task by task with reviews.
- [x] **Standing permission start date** (27 Nov 2026): `MAISON_REVIEW_STANDING_FROM=2027-11-30T00:00:00+05:30`, set on Render; it takes effect at the next deploy. Until then every title needs your Monday approval.
- [x] **Side-by-side column width** (27 Nov 2026): widen the desktop side-by-side reader to about 1,040 px (about 450 px per column); mobile and single-language reading unchanged. Ships with the next release.
- [ ] **Classroom pilot teachers 2 and 3:** still on hold until teacher 1's feedback is reviewed (27 Nov).

## Done
- [x] Approved Phases 5–9 design, plan, merge and deploy (25 Nov 2026).
- [x] Approved ক্ষুধিত পাষাণ clearance and cover.
- [x] Import ক্ষুধিত পাষাণ as an unpublished draft (25 Nov 2026).
- [x] ক্ষুধিত পাষাণ published (25 Nov 2026).
- [x] Missing covers designed by Claude in the series style (প্রায়শ্চিত্ত, আপদ, ঠাকুর্দ্দা, প্রতিহিংসা), 25 Nov 2026.
- [x] D11 footnote style in the reader for মেঘ ও রৌদ্র (25 Nov 2026).
- [x] Monday-page approval of the 12 pipeline titles (clearance and cover) and The Hungry Stone (clearance, cover, AI-translation label), 26 Nov 2026; all 13 published the same day.
- [x] D8 Monday-page approval unlocks publishing; D9 two-click cancel; D10 public podcast previews.

## 2 Dec 2026: one-command audiovisual skill (`eav make`)
Design and plan: `docs/superpowers/specs/2026-12-02-eav-make-design.md`. Owner answers: books/owned texts first then knowledge series; `bn` and `en` together; pre-approval of the shot plan (G4) allowed for styles the owner has listened to, inside an approved quote. The owner still approves the quote, the first listen per style pack and language, watching the first package, and publishing.

- [x] **ঠাকুর্দ্দা ElevenLabs narration approved** (2 Dec 2026): "Narration approved, proceed with frames." after the owner listened to the full review mix (`production/audiovisual/thakurda/maison/review/review-mix.mp3`, sha256 `134a00fb09275342e638677ce34a4895c338449275032570e449934c339d5b2d`, 27 min 13 s). Job narration-elevenlabs-4c5a4e84 (takes digest 148e3eb40c96, quality 74.1; the six flagged takes accepted by the owner on 2 Dec 2026, see `quality/owner-listen-20261202/OWNER_DECISION.md`). "Proceed with frames" confirms the proposed spoken frames: title "ঠাকুর্দ্দা", author "রবীন্দ্রনাথ ঠাকুর", closing "সমাপ্ত।". Next, only on the owner's word: bundle, clearance evidence, staging, browser check, publish.

- [x] **ঠাকুর্দ্দা themed scored audiobook approved** (2 Dec 2026): "Themed mix approved, build the bundle." after the owner listened to the full themed scored review mix (`production/audiovisual/thakurda/maison/review-themed/review-mix.mp3`, sha256 `93fc8a87e41dd312e982e74ba00d984c53ecd9af7da3a8f238a88f23a6e38b85`, 27 min 13 s: narration, spoken frames, and the ACE-Step Bengali chamber score `music-8e657e0c` arranged across the story). Job narration-elevenlabs-4c5a4e84 (takes digest 148e3eb40c96, quality 74.1 accepted by the owner for the six listened takes). Supersedes the piano/harp (VCSL) review mix, which the owner did not approve. Next, only on the owner's word: clearance evidence, staging, browser check, publish.

- [x] **ElevenLabs roster voices cleared for commercial use** (3 Dec 2026): owner's words, "All seven voices confirmed, commercial use allowed on Creator plan." Voices: Subhajit (bn narrator), Rahat, VALF (bn male), Israt, Girija, Indrani K (bn female), Sakshi (en narrator). The rights notes in `skills/earnalism-audiovisual/references/voices-elevenlabs.json` cite this confirmation and the library workspace ids only. Indrani K still needs her "patri" pronunciation fixed and re-tested before use. The roster has no elder voice.

- [x] **Standing Modal authority per title** (4 Dec 2026): owner's words, "Confirmed, record it." to the question put in the root session. Modal spend up to US$6 per title (the existing per-title cap), each time bounded by the quote the owner decides at G2; the US$42.50 month cap stays the hard backstop across all sessions; anything over the decided figure reopens G2 instead of spending. The first pilot title (Bengali, then its English derived language) and the second pilot (a non-book series) each get their own US$6. The title cap is read as the Modal share, not the total. Not covered: ElevenLabs credits, Colab compute units, rights and device acceptance. The real title needs its own measured quote at G2 (the US$8.06 worst case came from the synthetic pilot fixture). Real-provider pilots run only through the modal-jobs workflow.

## Xendit for SG, PH, TH (processor; sandbox build, 4 Dec 2026)

- [ ] **Xendit merchant account** for the Maison entity with SG, PH and TH enabled; confirm which channels each market offers (cards everywhere; PayNow for SG, GCash/Maya for PH, PromptPay for TH are not assumed). Stop and tell Claude if a market cannot be onboarded (alternatives: HitPay or Stripe for SG, 2C2P or Omise for TH, PayMongo for PH).
- [ ] **Sandbox credentials**: `XENDIT_SECRET_KEY` (xnd_development_...), `XENDIT_PUBLIC_KEY`, callback token (`XENDIT_CALLBACK_TOKEN`) and the callback URL `/api/v1/webhooks/xendit` for the invoice events, entered as secrets (never in the repository).
- [ ] **Prices**: one 30-day Pass price per market in SGD, PHP and THB (`XENDIT_PASS_PRICES`, JSON of `pass-sg-30d`, `pass-ph-30d`, `pass-th-30d` to minor units). No default exists.
- [ ] **Tax (Maison is the seller)**: GST registration (SG), VAT registration (PH, TH), the rate and whether prices include tax, per market (`XENDIT_TAX`: mode `inclusive`, `rate_bps`, registration number). Registration, filing and remittance are yours and your accountant's; code only displays and records what you configure. Tax-exclusive pricing needs a further decision.
- [ ] **Attended sandbox run** per market (cards; plus PayNow/GCash/Maya/PromptPay where Xendit offers them): pay, refund, expiry; record each as passed, failed, needs_owner or not_observed. Every `VERIFY` line of `billing/xendit_fields.py` is confirmed or corrected here.
- [ ] **Live decision** (later): `XENDIT_LIVE_APPROVED`, and the per-market tax invoice policy that live checkout still needs.

- [x] **Growth-engine rubric items approved** (4 Dec 2026): owner's words, "Four growth items => Approved. No blocking." `picture.packaging`, `story.rehook_spacing`, `story.chapter_cards` and `story.benchmark` stay advisory; none is blocking.
- [x] **ঠাকুর্দ্দা is a Bengali original** (4 Dec 2026): owner's words, "ঠাকুর্দ্দা is a Bengali original." Bengali is the source language of the first real run; English is the derived language and carries the AI translation label.

## Payments owner preparation (4 December 2026; sign-off pending)

- [ ] Section 0 — decisions: complete the private [owner worksheet](payments/OWNER_WORKSHEET.md#0-decisions).
- [ ] Section 1 — Razorpay: complete the private [owner worksheet](payments/OWNER_WORKSHEET.md#1-razorpay--in).
- [ ] Section 2 — Paddle: complete the private [owner worksheet](payments/OWNER_WORKSHEET.md#2-paddle--us-and-gb-only) after resolving the subscription/prepaid mismatch.
- [ ] Section 3 — Xendit SG/PH/TH: complete the private [owner worksheet](payments/OWNER_WORKSHEET.md#3-xendit--sg-ph-th) and accountant requirements.
- [ ] Section 4 — legal/finance: complete the private [owner worksheet](payments/OWNER_WORKSHEET.md#4-legal-and-finance).
- [ ] Section 5 — held sign-off: review the [owner worksheet](payments/OWNER_WORKSHEET.md#5-sign-off-held), runbook and switch-on log; no live changes authorized by this preparation.
