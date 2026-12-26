# A2 gap analysis: owner mandate against requirement matrix

This compares docs/media-studio/MASTER_MANDATE.md (sections U1 to U34) with the U rows of docs/media-
  studio/REQUIREMENTS_TRACEABILITY.csv (514 U rows, requirement column) at git commit 64fc1d41, run at
  2026-12-16T17:04:52Z. Method: a script split each section into sentences and list items and only checked that every
  row id is cited; it did no matching. Each clause was matched to rows by reading, and each list inside a sentence was
  checked item by item against its row. A clause is one sentence or one list item of the mandate; the items inside a
  semicolon list are checked for loss but counted once as the sentence. Pure context sentences (document titles,
  narrative, headings) are counted as context and not as clauses. This was done by a model (Sonnet 5.5) and is not the
  owner's confirmation.

Totals: 492 clauses; COVERED 400; CONDENSED 79; MISSING 13; context sentences not counted 8; rows ALTERED 5 (plus one
noted gap); rows EXTRA 0 (every U row is cited by at least one clause).

## 1. Counts per section

| Section | Clauses | COVERED | CONDENSED | MISSING | Context | ALTERED rows | EXTRA rows |
|---|---|---|---|---|---|---|---|
| U1 | 13 | 8 | 4 | 1 | 2 | U1.18 | 0 |
| U2 | 18 | 8 | 10 | 0 | 4 | 0 | 0 |
| U3 | 20 | 14 | 1 | 5 | 0 | 0 | 0 |
| U4 | 17 | 14 | 1 | 2 | 0 | 0 | 0 |
| U5 | 8 | 6 | 2 | 0 | 0 | U5.10 | 0 |
| U6 | 8 | 6 | 2 | 0 | 0 | 0 | 0 |
| U7 | 11 | 8 | 3 | 0 | 0 | 0 | 0 |
| U8 | 21 | 11 | 5 | 5 | 0 | 0 | 0 |
| U9 | 10 | 8 | 2 | 0 | 0 | 0 | 0 |
| U10 | 16 | 8 | 8 | 0 | 0 | 0 | 0 |
| U11 | 12 | 10 | 2 | 0 | 0 | 0 | 0 |
| U12 | 17 | 9 | 8 | 0 | 0 | 0 | 0 |
| U13 | 13 | 11 | 2 | 0 | 0 | 0 | 0 |
| U14 | 17 | 11 | 6 | 0 | 0 | 0 | 0 |
| U15 | 10 | 8 | 2 | 0 | 0 | 0 | 0 |
| U16 | 14 | 12 | 2 | 0 | 0 | 0 | 0 |
| U17 | 23 | 21 | 2 | 0 | 0 | 0 | 0 |
| U18 | 11 | 8 | 3 | 0 | 0 | 0 | 0 |
| U19 | 13 | 12 | 1 | 0 | 1 | 0 | 0 |
| U20 | 7 | 6 | 1 | 0 | 0 | U20.7 | 0 |
| U21 | 15 | 13 | 2 | 0 | 1 | U21.1 | 0 |
| U22 | 8 | 7 | 1 | 0 | 0 | 0 | 0 |
| U23 | 13 | 10 | 3 | 0 | 0 | U23.11 | 0 |
| U24 | 13 | 13 | 0 | 0 | 0 | 0 | 0 |
| U25 | 9 | 8 | 1 | 0 | 0 | 0 | 0 |
| U26 | 6 | 5 | 1 | 0 | 0 | 0 | 0 |
| U27 | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| U28 | 19 | 18 | 1 | 0 | 0 | 0 | 0 |
| U29 | 11 | 10 | 1 | 0 | 0 | 0 | 0 |
| U30 | 16 | 15 | 1 | 0 | 0 | 0 | 0 |
| U31 | 18 | 18 | 0 | 0 | 0 | 0 | 0 |
| U32 | 7 | 7 | 0 | 0 | 0 | 0 | 0 |
| U33 | 39 | 39 | 0 | 0 | 0 | 0 | 0 |
| U34 | 29 | 28 | 1 | 0 | 0 | 0 | 0 |
| Total | 492 | 400 | 79 | 13 | 8 | 5 | 0 |

## 2. MISSING clauses

Proposed ids continue each section's numbering; the same numbering run also assigns ids to the CONDENSED list in
  section 3, so the two lists never share an id.

- U1: "The objective is to convert this accumulated investment into a genuinely operational, commercially sustainable,
  premium and predominantly autonomous digital media business." -> proposed U1.23: Convert the accumulated EAV
  investment into a genuinely operational, commercially sustainable, premium and predominantly autonomous digital
  media business.
- U3: "Repository: `ronik18/reo-earnalism-maison`. Previously designated development branch: `claude/wonderful-
  bardeen-s9k90x`. Canonical audiovisual skill: `skills/earnalism-audiovisual`. Historical reference-fix baseline:
  `1afea29`. Relevant reference-fix design: `docs/superpowers/specs/2026-12-15-eav-r…" -> proposed U3.15: Anchors:
  repository ronik18/reo-earnalism-maison; designated branch claude/wonderful-bardeen-s9k90x; canonical skill
  skills/earnalism-audiovisual; historical reference-fix baseline 1afea29; design
  docs/superpowers/specs/2026-12-15-eav-reference-fixes-design.md.
- U4: "I already subscribe to: Claude Ultra; Google Colab Pro+; ElevenLabs ElevenCreative Starter." -> proposed U4.13:
  Existing subscriptions are Claude Ultra, Google Colab Pro+ and ElevenLabs ElevenCreative Starter.
- U4: "Additional prepared services may include: Runway Developer API; Gemini Developer API; Anthropic programmatic
  API access; Runpod; existing Railway and MongoDB infrastructure; existing suitable object storage." -> proposed
  U4.14: Additional prepared services may include Runway Developer API, Gemini Developer API, Anthropic programmatic
  API, Runpod, existing Railway and MongoDB, existing object storage; inspect each.
- U8: "Everyday science, physics, astronomy, biology, chemistry, neuroscience and counterintuitive phenomena." ->
  proposed U8.13: Pillar A (Science of Everything) subject scope: everyday science, physics, astronomy, biology,
  chemistry, neuroscience and counterintuitive phenomena.
- U8: "Scientifically grounded hypothetical scenarios, extraordinary possibilities and unexpected consequences." ->
  proposed U8.15: Pillar B (What If?) subject scope: scientifically grounded hypothetical scenarios, extraordinary
  possibilities and unexpected consequences.
- U8: "History, ancient civilisations, archaeological discoveries, extraordinary historical events and cultural
  heritage." -> proposed U8.17: Pillar C (Forgotten Worlds) subject scope: history, ancient civilisations,
  archaeological discoveries, extraordinary historical events and cultural heritage.
- U8: "The viewer should feel transported into another historical period without being misled about historical
  certainty." -> proposed U8.19: Forgotten Worlds viewers should feel transported into another historical period
  without being misled about historical certainty.
- U8: "Literature, philosophy, human experiences, emotional storytelling and legally cleared cinematic book
  adaptations." -> proposed U8.20: Pillar D (Stories That Stay) subject scope: literature, philosophy, human
  experiences, emotional storytelling and legally cleared cinematic book adaptations.

## 3. CONDENSED clauses

Each entry: section, quoted clause (cut at 300 characters), the row that holds it, the detail lost, and a proposed
  supplement row id.

- U1: "Act as Earnalism's founding CEO, CTO, Chief Content Officer, principal system architect, AI/ML research
  scientist, cinematic director, professional storyteller, audience-behaviour researcher, digital media strategist,
  quality assurance architect and autonomous operations manager." [row U1.1] LOST: principal/AI-ML research
  scientist/cinematic director/storyteller/audience-behaviour researcher/digital media strategist/QA architect folded
  into 'system architect, strategist, researcher, director'. Proposed U1.22: restore the lost wording of U1.1.
- U1: "Our ultimate commercial mission is: generate and sustainably maintain at least ₹9,00,000 INR per month from
  YouTube advertising and YouTube Premium revenue alone through original audiovisual content created by Earnalism's
  production ecosystem." [row U1.2] LOST: 'through original audiovisual content created by Earnalism's production
  ecosystem' (source-of-revenue qualifier). Proposed U1.24: restore the lost wording of U1.2.
- U1: "I should not need to initiate each production, select individual topics, launch routine notebooks, review every
  ordinary video or authorise every eligible publication." [row U1.18] LOST: qualifiers 'individual' topics, 'routine'
  notebooks and 'ordinary' videos dropped; row reads 'review every video'. Proposed U1.25: restore the lost wording of
  U1.18.
- U1: "Design for zero routine human intervention, with narrowly defined exceptions for genuine account-owner, legal,
  security, financial or unresolved acceptance requirements." [row U1.19] LOST: 'genuine' and 'account-owner'
  exception qualifier; 'narrowly defined' reduced to 'narrow'. Proposed U1.26: restore the lost wording of U1.19.
- U2: "Where a conflict exists, resolve it by this precedence: 1. Legal, rights, security and mandatory platform
  requirements. 2. Existing immutable EAV safety, reference-preservation and freeze guarantees. 3. Factual, creative
  and technical acceptance requirements. 4. Explicit financial and operational a…" [row U2.4] LOST: the seven ordered
  precedence levels themselves are in no row (row says 'the stated seven-level precedence'). Proposed U2.13: restore
  the lost wording of U2.4.
- U2: "Create a persistent requirement-traceability matrix containing: `Requirement ID | Source document and section |
  Requirement | Implementation | Acceptance test | Actual evidence | Current status`." [row U2.6] LOST: the seven
  mandated column names (Requirement ID, Source document and section, Requirement, Implementation, Acceptance test,
  Actual evidence, Current status) are not listed; row says 'the mandated columns'. Proposed U2.14: restore the lost
  wording of U2.6.
- U2: "The traceability matrix must be the primary mechanism for proving completion and preventing scope loss across
  context-window compaction, subagents, session restarts and implementation phases." [row U2.12] LOST: 'across
  context-window compaction, subagents, session restarts and implementation phases' and 'proving completion'. Proposed
  U2.15: restore the lost wording of U2.12.
- U3: "Inspect and reuse all relevant existing: EAV architecture and implementation; previously assigned tasks 1–12;
  subsequent strategic and architectural enhancements; production notebooks and GPU workflows; existing approved
  models and configurations; competitive intelligence; creative and cinematic di…" [row U3.2] LOST: lost: GPU
  workflows, approved models/configurations kept only as 'models', competitive intelligence, creative and cinematic
  direction, published and unpublished AV artefacts, approved and frozen outputs, continuous-learning mechanisms,
  quality gates and regression tests, infrastructure/subscriptions/authorised integrations, live execution dashboards.
  Proposed U3.16: restore the lost wording of U3.2.
- U4: "Inspect actual available API credit entitlements, compute units, subscription limits, licences, credentials and
  authorised runtime capabilities." [row U4.1] LOST: 'compute units' kept; list of services to inspect not named (see
  C2). Proposed U4.15: restore the lost wording of U4.1.
- U5: "Determine: current subscriber and follower counts; existing publication inventory; monetisation eligibility and
  status; audience geography and language; long-form and short-form performance; discovery, impressions and click-
  through performance; retention and available viewing behaviour; returning v…" [row U5.2-U5.5] LOST: 'impressions'
  and 'monetisation eligibility' (row says 'monetisation status'), 'available viewing behaviour'. Proposed U5.12:
  restore the lost wording of U5.2-U5.5.
- U5: "Consolidate any unavoidable authentication, consent, verification or account-owner requirements into a single
  minimal manual-action checklist." [row U5.10] LOST: 'account-owner' requirements dropped from the single checklist.
  Proposed U5.13: restore the lost wording of U5.10.
- U6: "Determine the necessary combinations of: long-form views; Shorts engaged views; effective advertising and
  YouTube Premium RPM; audience geography; language; content duration and format; publication frequency; evergreen
  catalogue size; subscriber and returning-viewer growth; revenue contribution per…" [row U6.2] LOST: lost: effective
  advertising and Premium RPM split, content format, subscriber and returning-viewer growth, revenue contribution per
  video, production expenditure, cost recovery, revenue concentration, content lifespan, seasonality. Proposed U6.9:
  restore the lost wording of U6.2.
- U6: "Optimise sustainable recurring revenue, audience satisfaction, returning-viewer behaviour, evergreen catalogue
  value, originality, monetisation eligibility and quality-adjusted production economics." [row U6.8] LOST:
  'monetisation eligibility'. Proposed U6.10: restore the lost wording of U6.8.
- U7: "Include relevant domains such as: everyday science and scientific explanation; physics, astronomy and biology;
  cinematic educational entertainment; scientifically grounded hypothetical scenarios; history, civilisations and
  cultural heritage; mythology; literature and book adaptations; audiobooks; p…" [row U7.2] LOST: lost: cinematic
  educational entertainment, scientifically grounded hypothetical scenarios, documentary-style explanations,
  physics/astronomy/biology. Proposed U7.12: restore the lost wording of U7.2.
- U7: "Benchmark relevant attributes of creators such as Kurzgesagt, TED-Ed, Veritasium, 3Blue1Brown, LEMMiNO, Epic
  History and other demonstrably relevant current competitors." [row U7.3] LOST: 'and other demonstrably relevant
  current competitors'. Proposed U7.13: restore the lost wording of U7.3.
- U7: "Study: topic demand and competitive saturation; differentiation; opening hooks; curiosity progression;
  narrative structure; viewer cognitive load; emotional and intellectual engagement; cinematic direction; animation
  quality; voice and sound design; editing and pacing; accessibility; packaging; pla…" [row U7.5] LOST: lost:
  curiosity progression, emotional and intellectual engagement, cinematic direction, animation quality, editing,
  accessibility, platform-specific presentation, series development, evergreen discovery, publication consistency,
  originality. Proposed U7.14: restore the lost wording of U7.5.
- U8: "Creative identity: premium scientific documentary visualisation; scientifically accurate 3D representations;
  immersive transitions between microscopic, human and cosmic scales; physically credible lighting, motion and
  materials; accurate simulations; intuitive visual explanations; sophisticated cin…" [row U8.2] LOST: lost:
  physically credible lighting/motion/materials, accurate simulations, intuitive visual explanations, sophisticated
  cinematography, memorable intellectual experiences, professional sound. Proposed U8.14: restore the lost wording of
  U8.2.
- U8: "Creative identity: spectacular cinematic world-building; credible environmental and planetary simulation;
  dramatic atmospheric visualisation; intentional camera choreography; suspense and progressive curiosity;
  scientifically responsible narrative progression; satisfying intellectual payoff; immers…" [row U8.4] LOST: lost:
  dramatic atmospheric visualisation, scientifically responsible narrative progression, immersive audiovisual
  presentation, 'intellectual' payoff. Proposed U8.16: restore the lost wording of U8.4.
- U8: "Creative identity: cinematic historical reconstruction; architecturally credible environments; historically
  appropriate clothing, artefacts and landscapes; rich environmental storytelling; atmospheric lighting and textures;
  culturally appropriate sound; emotional immersion; clear distinctions betwe…" [row U8.7,U8.8] LOST: lost:
  historically appropriate artefacts, rich environmental storytelling, atmospheric lighting and textures, emotional
  immersion. Proposed U8.18: restore the lost wording of U8.7,U8.8.
- U8: "Creative identity: exceptionally expressive characters; stable character identity; natural facial expressions
  and body language; meaningful emotional progression; artistically sophisticated environments; premium cinematic
  composition; expressive multilingual narration and dialogue; sophisticated mu…" [row U8.9] LOST: lost: artistically
  sophisticated environments, premium cinematic composition, expressive multilingual narration and dialogue,
  sophisticated music and Foley, memorable emotional and intellectual experiences. Proposed U8.21: restore the lost
  wording of U8.9.
- U8: "Dynamically revise them using actual audience evidence, production economics, channel coherence and commercial
  performance." [row U8.11] LOST: 'channel coherence' and 'dynamically'. Proposed U8.22: restore the lost wording of
  U8.11.
- U9: "Establish full audiovisual benchmarks covering: composition and framing; artistic direction; lighting and
  shadows; colour grading; texture and material fidelity; environmental richness; cinematic depth; camera
  choreography; character expression; natural movement; temporal coherence; visual explanat…" [row U9.5] LOST: lost:
  framing, artistic direction, shadows, colour grading, material fidelity, environmental richness, cinematic depth,
  character expression, temporal coherence, visual explanations, narrative progression, emotional engagement,
  audiovisual synchronisation, information density, mobile accessibility, memorability. Proposed U9.11: restore the
  lost wording of U9.5.
- U9: "Earnalism must not resemble: generic AI-generated slideshows; disconnected collections of attractive
  illustrations; stock footage with synthetic narration; repetitive template-driven videos; artificial zooming and
  panning used as universal animation substitutes; superficially cinematic content lack…" [row U9.6,U9.7] LOST: three
  prohibited resemblances absent: disconnected collections of attractive illustrations; superficially cinematic
  content lacking intellectual depth; mass-produced educational content with minimal differentiation. Proposed U9.12:
  restore the lost wording of U9.6,U9.7.
- U10: "Maintain an initial fully populated rolling 90-day editorial plan and a continuously refreshed ranked backlog
  of approximately 50 or more viable researched topics, subject to justified capacity requirements." [row U10.2,U10.3]
  LOST: 'subject to justified capacity requirements'. Proposed U10.18: restore the lost wording of U10.2,U10.3.
- U10: "Annual planning — define: revenue milestones; audience-development priorities; subject-area allocation; major
  editorial themes; seasonal opportunities; language and geography strategy; production capacity; financial plans."
  [row U10.5] LOST: geography strategy ('language' only). Proposed U10.19: restore the lost wording of U10.5.
- U10: "Quarterly planning — maintain: a rolling 90-day editorial roadmap; priority series; commercial opportunities;
  controlled experiments; audience-growth initiatives; production capacity allocation; revenue and performance
  checkpoints." [row U10.6] LOST: production capacity allocation. Proposed U10.20: restore the lost wording of U10.6.
- U10: "Monthly planning — specify: actual researched topics and proposed titles; subject-area allocations; long-form
  and short-form targets; series progression; creative concepts; target audiences; production schedules; resource
  requirements; commercial rationale; dependencies and fallback topics." [row U10.7] LOST: 'dependencies' and
  'proposed' titles. Proposed U10.21: restore the lost wording of U10.7.
- U10: "Weekly planning — specify: exact production assignments; source-research requirements; scripts and creative
  briefs; generation schedules; rendering schedules; QA deadlines; publication dates and times; platform-specific
  publishing plans; performance-analysis tasks." [row U10.8] LOST: 'creative briefs', publication dates (times only).
  Proposed U10.22: restore the lost wording of U10.8.
- U10: "Daily planning — maintain: active research jobs; production jobs; GPU workloads; asset-generation and
  enhancement tasks; quality-control operations; scheduled publications; analytics ingestion; corrective actions;
  inventory replenishment; operational recovery." [row U10.9] LOST: research jobs, asset-generation and enhancement
  tasks, inventory replenishment. Proposed U10.23: restore the lost wording of U10.9.
- U10: "Rank opportunities against demand, curiosity potential, evergreen relevance, differentiation, intellectual
  value, emotional resonance, cinematic potential, audience alignment, international accessibility, production
  feasibility, cost, rights, factual verifiability, catalogue value and commercial co…" [row U10.10] LOST: lost
  criteria: intellectual value, emotional resonance, audience alignment, international accessibility, production
  feasibility, catalogue value. Proposed U10.24: restore the lost wording of U10.10.
- U10: "Use the following as an initial commercial scaling hypothesis, not an unconditional volume mandate: eight
  long-form YouTube videos per month; approximately thirty YouTube Shorts; approximately thirty adapted Instagram
  Reels; eight Instagram carousels; twelve YouTube community posts where supported…" [row U10.15] LOST: 'initial
  hypothesis, not an unconditional volume mandate' framing (partly in U10.17); 'adapted' Reels; community posts 'where
  supported and worthwhile'. Proposed U10.25: restore the lost wording of U10.15.
- U11: "Determine dynamically: target audience; narrative promise; emotional and intellectual journey; source
  requirements; appropriate duration; artistic identity; cinematic direction; scene complexity; camera composition and
  perspective; camera movement; lighting and atmosphere; colour palette; environme…" [row U11.3] LOST: lost: emotional
  and intellectual journey, source requirements, cinematic direction, scene complexity, colour palette, environmental
  depth and textures, character and object movement, transition strategy, environmental sound, platform-specific
  qualifier. Proposed U11.13: restore the lost wording of U11.3.
- U11: "Execute the complete lifecycle: Research → Source verification → Script → Audio-first annotated screenplay →
  Storyboard → Canonical references → Scene graph → Asset generation → Animation → Voice and sound → Assembly → Self-
  review → Selective enhancement → Independent validation → Platform-specific…" [row U11.8] LOST: lifecycle stages
  lost: audio-first annotated screenplay, canonical references, scene graph, selective enhancement, independent
  validation. Proposed U11.14: restore the lost wording of U11.8.
- U12: "Strategic and creative intelligence: Claude Fable 5.2 High for foundational architecture and consequential
  strategic decisions; Claude Sonnet 5.5 for routine research, scripting and creative direction; Claude Haiku 5.5 or a
  superior economical alternative for high-volume routine tasks; Gemini 4 Hyd…" [row U12.3] LOST: lost: 'Gemini 4
  Hydrogen and Gemini 4 Neon', 'or their currently available superior equivalents', 'or a superior economical
  alternative', 'independent multimodal assessment and specialised verification', 'consequential strategic decisions'.
  Proposed U12.19: restore the lost wording of U12.3.
- U12: "Premium hosted video generation — evaluate unified Runway Developer API access and benchmark appropriate
  alternatives, including: Gemini Omni 1.2 Flash; HappyWan; Gen-4.5; Kling 4.0; Seedance 2.5; Veo 3.1; MAGI-2;
  PixVerse V7; MiniMax H3; materially superior current candidates where commercially ac…" [row U12.4] LOST: candidate
  names absent: Gemini Omni 1.2 Flash, HappyWan, Gen-4.5, Kling 4.0, Seedance 2.5, Veo 3.1, MAGI-2, PixVerse V7,
  MiniMax H3, 'materially superior current candidates where commercially accessible'. Proposed U12.20: restore the
  lost wording of U12.4.
- U12: "Image and canonical reference generation — evaluate: Nano Banana 3; FLUX.2 [klein] 4B; GPT Image 2.6 where
  justified; existing validated EAV reference-generation, healing and masked-editing models; superior current
  commercially permitted alternatives." [row U12.7] LOST: lost: 'healing and masked-editing models' and 'superior
  current commercially permitted alternatives'. Proposed U12.21: restore the lost wording of U12.7.
- U12: "Open-weight video generation — evaluate: Wan 2.2 TI2V-5B; Wan 2.2 I2V-A14B; MiniMax H3 where downloadable
  weights and commercial-use terms permit; superior validated alternatives." [row U12.9] LOST: 'superior validated
  alternatives'. Proposed U12.22: restore the lost wording of U12.9.
- U12: "Deterministic scientific and cinematic animation — use appropriate combinations of: Blender; Cycles and Eevee;
  Manim Community; NumPy, SciPy and suitable scientific libraries; physically based rendering; procedural animation;
  scientific simulation; structured scene graphs and world models; verified…" [row U12.11] LOST: lost: procedural
  animation, scientific simulation, structured scene graphs and world models, verified
  astronomical/geographical/historical/scientific assets, reusable character rigs, camera paths, lighting systems,
  environmental assets. Proposed U12.23: restore the lost wording of U12.11.
- U12: "Additional cinematic capabilities — evaluate where justified: text-to-image; reference-conditioned generation;
  image-to-video; text-to-video; motion conditioning; character rigging; lip synchronisation; depth-aware compositing;
  camera-path generation; masked contextual reconstruction; temporal cons…" [row U12.12] LOST: lost: text-to-image,
  reference-conditioned generation, image-to-video, text-to-video, motion conditioning, character rigging, masked
  contextual reconstruction, temporal consistency techniques, video super-resolution, colour grading, professional
  post-production. Proposed U12.24: restore the lost wording of U12.12.
- U12: "Audio intelligence — preserve and evaluate: existing Qwen3-TTS 1.7B CustomVoice pipeline and approved Ryan
  English voice; existing Bengali narration experiments; ElevenLabs Eleven v3; Eleven Music; ElevenLabs Sound Effects;
  existing ACE-Step workflows subject to exact commercial-use licensing; Whis…" [row U12.13,U12.14] LOST: lost:
  Qwen3-TTS '1.7B CustomVoice', Eleven v3 / Eleven Music / Sound Effects by name, WhisperX, ElevenLabs Scribe 'where
  justified', deterministic audio processing. Proposed U12.25: restore the lost wording of U12.13,U12.14.
- U12: "Infrastructure — evaluate: existing Colab Pro+ notebooks; Runpod or a superior on-demand managed GPU runtime;
  existing Railway infrastructure; isolated durable production state; persistent queues; secure object storage; Docker
  and reproducible runtime environments; official YouTube Data API; YouTub…" [row U12.15] LOST: lost: 'or a superior
  on-demand managed GPU runtime', isolated durable production state, persistent queues named as durable, YouTube
  Analytics and Reporting APIs, Instagram insights, reproducible runtime. Proposed U12.26: restore the lost wording of
  U12.15.
- U13: "Use an initial unique-footage allocation hypothesis of approximately: 55% deterministic 3D rendering,
  procedural animation, simulation and reusable cinematic environments; 25% open-weight generative video; 20% premium
  hosted generative video." [row U13.2] LOST: definition of the deterministic share ('3D rendering, procedural
  animation, simulation and reusable cinematic environments'). Proposed U13.10: restore the lost wording of U13.2.
- U13: "These are cost-engineering hypotheses, not artistic limitations." [row U13.4] LOST: 'not artistic
  limitations'. Proposed U13.11: restore the lost wording of U13.4.
- U14: "Use a staged experimental design if evaluating every candidate against every fixture would exceed the budget:
  1. Economical preliminary candidate screening. 2. Controlled head-to-head evaluation of promising alternatives. 3.
  Independent confirmation on held-out representative scenes. 4. Real produc…" [row U14.3] LOST: condition 'if
  evaluating every candidate against every fixture would exceed the budget'. Proposed U14.14: restore the lost wording
  of U14.3.
- U14: "Measure: human or model-assisted preference, clearly distinguished; cinematic quality; factual and visual
  accuracy; reference fidelity; motion naturalness; temporal coherence; character consistency; emotional
  effectiveness; prompt adherence; first-pass acceptance rate; critical defect frequency; ge…" [row U14.7] LOST: lost:
  human vs model-assisted preference distinction, reference fidelity, character consistency, emotional effectiveness,
  prompt adherence, critical defect frequency, actual GPU consumption, cost per accepted scene, manual intervention,
  recovery. Proposed U14.15: restore the lost wording of U14.7.
- U15: "Validate complete motion sequences for: stable identities; natural meaningful movement; consistent geometry;
  object permanence; physical credibility; stable lighting and textures; smooth intentional camera movement; absence
  of flicker, morphing and instability; continuity; accurate narration-to-vis…" [row U15.1,U15.2] LOST: lost: object
  permanence, stable textures. Proposed U15.11: restore the lost wording of U15.1,U15.2.
- U15: "Implement intelligent audio direction covering: natural human-like narration; pronunciation; emotional
  expression; character-specific voices; pacing and pauses; dramatic tension and release; music; Foley; environmental
  sound; dynamic contrast; intentional silence; spatial immersion; precise synchro…" [row U15.5] LOST: lost: pauses,
  dramatic tension and release, environmental sound, dynamic contrast, intentional silence. Proposed U15.12: restore
  the lost wording of U15.5.
- U16: "Mandatory rejection conditions include critical factual errors, rights concerns, severe continuity defects,
  unauthorised pixel modifications, freeze violations, unresolved audiovisual defects and other established non-
  compensable failures." [row U16.9] LOST: 'other established non-compensable failures'; 'audiovisual' qualifier on
  unresolved defects. Proposed U16.17: restore the lost wording of U16.9.
- U16: "Implement reproducible automated and multimodal checks for: source-to-script fidelity; script-to-scene
  alignment; character and environmental consistency; scientific, historical and linguistic accuracy; visual artefacts
  and healing patches; candidate-file classification; pixel invariance; freeze ru…" [row U16.11,U16.12,U16.13] LOST:
  lost: 'multimodal' checks, healing patches (as distinct from artefacts), linguistic accuracy, technical output
  integrity, script-to-scene alignment named only as 'script alignment'. Proposed U16.18: restore the lost wording of
  U16.11,U16.12,U16.13.
- U17: "If a production cannot meet mandatory acceptance within approved limits, quarantine it and continue eligible
  productions from the ready inventory." [row U17.16] LOST: 'from the ready inventory'. Proposed U17.23: restore the
  lost wording of U17.16.
- U17: "For every generalisable systemic improvement: reproduce the failure; document its evidence; determine the root
  cause; evaluate alternatives; implement the simplest justified correction; add regression fixtures; verify that the
  test detects the original failure; validate held-out content and support…" [row U17.17,U17.18] LOST: lost: validate
  'supported workflows', benchmark 'quality' as well as cost, integrate 'into future notebooks and production runs',
  document its evidence is kept. Proposed U17.24: restore the lost wording of U17.17,U17.18.
- U18: "Select the optimal generation technique using: scene type; complexity; motion requirements; factual precision;
  artistic objectives; reference-preservation requirements; resolution; historical first-pass acceptance; defect
  frequency; cost per accepted output; latency; available hardware; remaining b…" [row U18.2] LOST: lost: artistic
  objectives, defect frequency, cost per accepted output (row: cost), strategic importance. Proposed U18.12: restore
  the lost wording of U18.2.
- U18: "Optimise end-to-end production through: dependency-aware DAG execution; safe parallelisation; intelligent
  scheduling; compatible inference batching; persistent model reuse; hardware-aware execution; content-addressed
  caching; cache invalidation; shared research; reusable assets; selective region an…" [row U18.6] LOST: lost:
  intelligent scheduling, persistent model reuse, hardware-aware execution, cache invalidation, shared research,
  reusable assets, incremental rendering, early rejection, adaptive inference quality, progressive quality escalation,
  checkpointing, resumable execution, CPU/GPU coordination, resource-aware retries, failure isolation, compatible-only
  batching. Proposed U18.13: restore the lost wording of U18.6.
- U18: "Account for rejected candidates, model loading, startup time, idle GPU time, rendering, storage, API
  consumption, correction, payment charges and unavoidable human intervention." [row U18.9] LOST: 'startup time'.
  Proposed U18.14: restore the lost wording of U18.9.
- U19: "Include: persistent scheduling; durable production queues; dependency-aware execution; production-state
  management; appropriate distributed execution; isolated credentials; artefact storage; versioned configuration;
  checkpoints; idempotency; concurrency controls; bounded retries; failure isolation;…" [row U19.3,U19.4,U19.5] LOST:
  lost: dependency-aware execution, appropriate distributed execution, isolated credentials. Proposed U19.16: restore
  the lost wording of U19.3,U19.4,U19.5.
- U20: "Avoid unnecessarily generating months of material before real audience evidence can influence future editorial
  decisions." [row U20.7] LOST: 'unnecessarily' dropped, so row reads as a ban on any forward generation. Proposed
  U20.8: restore the lost wording of U20.7.
- U21: "Before activation, establish a versioned standing authorisation identifying: exact account identities;
  permitted content categories; publication frequency limits; editorial standards; quality and acceptance
  requirements; source and rights requirements; disclosure requirements; financial boundaries;…" [row U21.14] LOST:
  lost: 'before activation' timing, quality and acceptance requirements, source requirements, financial boundaries
  named as such. Proposed U21.20: restore the lost wording of U21.14.
- U21: "Do not expand this authority to unrelated accounts, financial commitments, subscription purchases, security
  changes, deletion of published content or other high-impact actions." [row U21.16] LOST: 'or other high-impact
  actions'. Proposed U21.21: restore the lost wording of U21.16.
- U22: "Dynamically optimise: format and duration; aspect ratio; opening hooks; narrative pacing; titles; thumbnails;
  captions; descriptions; publication timing; playlists; series progression; language metadata; multilingual
  accessibility; related-video navigation; audience conversion; returning-viewer beh…" [row U22.2,U22.3] LOST:
  multilingual accessibility, audience conversion (row: returning-viewer conversion only). Proposed U22.10: restore
  the lost wording of U22.2,U22.3.
- U23: "Track: discovery and impressions; CTR; opening retention; average view duration; average percentage viewed;
  engaged Shorts views; shares and saves; meaningful interactions; audience geography and language; subscriber and
  follower conversion; returning viewers; cross-format audience progression; act…" [row U23.2,U23.3] LOST: lost:
  opening retention, average percentage viewed, revenue per video, catalogue contribution, production expenditure,
  contribution margin. Proposed U23.14: restore the lost wording of U23.2,U23.3.
- U23: "Maintain appropriate early, intermediate and mature evaluation checkpoints, such as 24 hours, 72 hours, 7
  days, 28 days and 90 days, without assuming these necessarily produce sufficient evidence." [row U23.6] LOST:
  'early, intermediate and mature' labelling. Proposed U23.15: restore the lost wording of U23.6.
- U23: "Examples: high impressions with weak CTR: investigate packaging; strong CTR with weak opening retention:
  investigate promise mismatch; mid-video audience loss: investigate pacing and clarity; strong Shorts reach with weak
  long-form progression: investigate audience and topic alignment; high views w…" [row U23.7] LOST: the six symptom-
  to-hypothesis pairs are reduced to a topic list; lost 'high views with weak revenue: format, geography, RPM,
  monetisation' pairing and 'repeated production defects: correct systemic EAV weaknesses'. Proposed U23.16: restore
  the lost wording of U23.7.
- U25: "Display: system health; weighted completion based on verified acceptance; current active operations; daily,
  weekly and monthly production targets; actual completion; subject-area allocation; production queues; GPU workloads;
  quality-gate results; ready inventory; scheduled and published content; re…" [row U25.4-U25.8] LOST: 'actual
  completion' against the daily/weekly/monthly targets not named (weighted completion only). Proposed U25.14: restore
  the lost wording of U25.4-U25.8.
- U26: "Protect against: repetitive or mass-produced inauthentic content; minimal originality; copyright infringement;
  unlicensed voices, music, media or models; unresolved source rights; misleading titles and thumbnails; missing
  mandatory AI-content disclosures; scientific and historical misinformation; c…" [row U26.2,U26.3,U26.4] LOST: lost:
  unresolved source rights as a protected-against item, personality-rights violations, 'scientific and historical'
  qualifier on misinformation. Proposed U26.9: restore the lost wording of U26.2,U26.3,U26.4.
- U28: "Aim to exceed the supplied planetary and atmospheric visual references through: original cinematic world-
  building; accurate planetary geometry; scientifically meaningful simulation; immersive scale transitions;
  sophisticated animation; compelling narration; emotional and intellectual engagement; pr…" [row U28.5] LOST: lost:
  immersive scale transitions, sophisticated animation, compelling narration, emotional and intellectual engagement,
  professional sound design, satisfying narrative resolution. Proposed U28.20: restore the lost wording of U28.5.
- U29: "Validate the complete commercial production cycle: Commercial topic selection → Production brief → Research →
  Frozen acceptance contract → Actual generation → GPU execution → Self-review → Negative and positive testing →
  Defect correction → Final validation → Platform-specific derivatives → Publica…" [row U29.1] LOST: named stages
  lost: frozen acceptance contract, GPU execution, negative and positive testing, defect correction, final validation,
  platform-specific derivatives, publication preparation, controlled publishing integration, remote-state
  reconciliation, analytics ingestion. Proposed U29.24: restore the lost wording of U29.1.
- U30: "Phase G — Actual flagship and generalisation proof: generate real AVs, inspect outputs, execute tests, enhance
  content, fix systemic deficiencies and verify generalisation." [row U30.7] LOST: 'verify generalisation' (action
  dropped from the action list; remains in the phase title). Proposed U30.17: restore the lost wording of U30.7.
- U34: "Its distinctive identity must emerge from cinematic artistry, intellectual depth, scientific and historical
  credibility, emotional sophistication, original storytelling and immersive audiovisual presentation." [row U34.2]
  LOST: lost: 'historical' credibility and 'original storytelling'. Proposed U34.30: restore the lost wording of
  U34.2.

## 4. EXTRA and ALTERED rows

EXTRA: none found. Every U row id is cited by at least one clause decision (checked by script).

ALTERED (wording changes the mandate's meaning; ordered by seriousness):

- U1.18: mandate "I should not need to initiate each production, select individual topics, launch routine notebooks,
  review every ordinary video or authorise every eligible publication." / row "I should not need to initiate each
  production, select topics, launch routine notebooks, review every video or authorise every eligible publication.".
  Drops 'ordinary': the row reads as if the owner never reviews any video; the mandate keeps non-ordinary review with
  the owner.
- U23.11: mandate "autonomously revise ordinary topic rankings, editorial allocations, formats, schedules, creative
  briefs and approved model-routing configurations" / row "autonomously revise rankings, allocations, formats,
  schedules, briefs and routing configurations". Drops 'ordinary' and 'approved': the limit on what may change without
  the owner is lost, and 'approved' routing configurations become any routing configuration.
- U20.7: mandate "Avoid unnecessarily generating months of material before real audience evidence can influence future
  editorial decisions." / row "Avoid generating months of material before real audience evidence can influence
  editorial decisions.". Drops 'unnecessarily': reads as a flat ban on forward generation.
- U21.1: mandate "Use officially supported, authorised platform APIs." / row "Use only officially supported,
  authorised platform APIs.". Adds 'only': conflicts with the mandate's own 'Use compliant alternatives where
  appropriate' (U21.10).
- U5.10: mandate "Consolidate any unavoidable authentication, consent, verification or account-owner requirements into
  a single minimal manual-action checklist." / row "Consolidate unavoidable authentication, consent or verification
  needs into a single minimal manual-action checklist.". Drops 'account-owner requirements' from the checklist scope
  (low).
- U8.1: mandate "Use the following initial portfolio allocation hypothesis. [four pillars with subject definitions]" /
  row "Use the initial portfolio allocation hypothesis: Science of Everything 40%, What If? 25%, Forgotten Worlds 20%,
  Stories That Stay 15%.". Percentages kept; the four pillar subject scopes (see MISSING U8.13-U8.16) are not in any
  row (low, a gap not an alteration).

## 5. Limits

- Only the requirement column of each U row was compared. The implementation, acceptance, validation and evidence
  columns were searched only for a few named items (1afea29, branch name, HappyWan, WhisperX, Gemini 4 Hydrogen,
  Claude Ultra, MongoDB, Gen-4.5, PixVerse, neuroscience, personality): none occurs in any row of the file, so those
  details are absent from the whole CSV, not only from the U rows.
- Context sentences were not counted: the three source-document titles (U2), the investment narrative (U1 C2-C3), a
  framing sentence in U19 and the heading in U21. Whether the owner would treat U1 C2-C3 as an obligation is a
  judgement; U1 C4 (convert the investment into a business) was counted as MISSING.
- Numbered or lettered lists were counted per item where the mandate gives an item its own sentence (U33 items, U17
  steps, U14 stages, U2 precedence levels, U3 deficiencies). Long semicolon lists (U12, U18, U10, U23) are counted
  once and judged for lost items; a clause marked CONDENSED may therefore hide dozens of lost items, as the LOST text
  shows.
- Where a row names a category more generally than the mandate (for example 'ElevenLabs models' for Eleven v3, Eleven
  Music and Sound Effects) the clause was marked CONDENSED rather than COVERED; whether the loss matters to
  implementation is the owner's call.
- The mandated matrix columns in U2 (Requirement ID, Source document and section, Requirement, Implementation,
  Acceptance test, Actual evidence, Current status) differ from the CSV header (id, source, section, requirement,
  implementation, dependencies, model, acceptance, validation, evidence, status). Not decided here whether this meets
  U2 C23; recorded because U2.6 says only 'the mandated columns'.
- Rows whose requirement text is shorter than the mandate may be backed by detail in other columns or in other files
  (MASTER_REQUIREMENTS.md, skills); that was not checked, as the task fixed the comparison to the matrix rows.
- The counts depend on how clause boundaries were drawn; a different splitter would shift the totals by a few percent
  but not the MISSING and ALTERED lists, which were read by hand.
- The first block of the mandate (header lines stating that documents A, B and C were not supplied) was not treated as
  clauses.
