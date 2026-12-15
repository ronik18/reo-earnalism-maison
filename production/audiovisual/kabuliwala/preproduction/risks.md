# Kabuliwala: risks and the gate that catches each

Draft for root and the owner. Each risk names where it bites in this story, what Thakurda taught, and the check that
stops it before the owner sees a cut. "Owner" marks what only the owner decides.

## Story and depiction

| Risk | Where | Prevention | Gate |
|---|---|---|---|
| **Child depiction.** Mini is five for most of the film. The service is adults-only and collects no child data, but Mini is a story character | s001 to s018 | Illustrated, never photoreal; ordinary 1890s Bengali child's dress; decorous framing; never sexualised; no close physical contact with Rahamat drawn (raisins and talk across a gap, the narrator present) | world-bible `depiction_rules`; anchor review at plan approval; anomaly review of every still; owner G3 |
| **Mini as a bride.** The text implies a young bride; drawing a child bride is a judgement | s019 to s028 (seen in s026) | Veiled, back or side view, adult proportions only if the owner decides; never a close face | **Owner decision** recorded before anchors (README) |
| **Respect for Rahamat and the Afghans.** Caricature, menace, or "exotic" framing | throughout | Dignified, warm, specific: loose shirt and salwar, waistcoat, turban, bag, dried fruit; his own speech pattern voiced, not mocked; Afghan caravan drawn as travellers, not threat | world-bible character lines; owner G3 cultural review |
| **The mother's prejudice and the word "goras" / frontier talk.** The text voices fear of kidnappers and slavers | s006, s008, s013 | Narration keeps the words (it is the text); the picture shows her worry, never a dramatised abduction; no maps or borders drawn for the frontier talk | anomaly review; owner G3 |
| **Violence.** The stabbing, the knife and the blood | s015 to s017 | The stabbing is told, never drawn. In s016 the constables lead him bound, boys trailing; the text's blood on his clothes and the knife in a constable's hand are narrated, not drawn. No knife, wound or blood in any still or clip | world-bible rule; lookbook-check of prompts; anomaly review |
| **Prison** | s018 | Never shown; time passes on the narrator's side (seasons in the lane, the study) | world-bible rule; plan review |
| **The daughter in Afghanistan** | s024, s025 | Only the handprint on paper; she is never given a face | world-bible rule |
| **The handprint** (the peak) | s025 | One clear hand, five fingers, soot on a folded paper; drawn as a still with a slow push, not a Wan clip | identity gate and anomaly review on the still; hands check |

## Picture

| Risk | Where | Prevention | Gate |
|---|---|---|---|
| **Identity drift.** Rahamat before and after prison, Mini at five and as a bride, the narrator young and later | all scenes | Separate anchors for each age; every clip source must match the picked still; consistency edits batched before clips | identity gate and facegate at plan approval; continuity stills pass. Thakurda: the identity gate can crop the neighbour, so check crops by eye |
| **Hands.** Fists of raisins, a palm, unfolding paper, a grip on a bag, the handprint | s004, s007, s009, s024, s025, s028 | Hands closed or out of frame where the beat allows; one hand per still where it matters | anomaly review; hand count in the defect round |
| **Period errors.** Electric light, gas lamps, wires, poles, modern police kit, wrong bridal dress | lanes, s016, the wedding s019 to s028 | `bengal-1880s` lexicon; prompts use "bamboo frame", "oil lamp", "earthen lamp"; constables in red turbans and dark serge (verify against a period source); bridal red-and-gold with veil. The text names electric light at the wedding (p68): narrate it, do not draw it | lookbook-check and the job stills period check; anomaly review |
| **Overhead wires in lane shots.** Thakurda hard-failed 55 of 350 stills on wires | every street shot | Lane prompts name the eaves, balconies and sky; no "street" with modern cues | edgegate; anomaly review |
| **Lettering and numerals.** Proofs on the narrator's desk, an account book, a coin, a banknote, book spines | s002, s003, s008, s015, s021, s028 | Novel pages, proofs and the account book as page shapes with no script; blank-faced half-rupee (s008); folded unreadable banknote (s028); the dateline stays in narration | stills checks; anomaly review. Rule: no lettering or numerals in stills |
| **Wan failures.** Stutter, thin objects melting, loose cloth, static flames on new information | the 8 beats | Pick beats with one body movement; keep thin objects and loose cloth out; no fire or lamps in Wan beats | motiongate and the `new_info` static-span check; qc hitches |
| **Bookends** | open and close | Hook as a quotation with Tagore's byline; collage, not black; official logo pixels untouched; Bengali shaping checked in the title frame | bookends rules; owner G5 |

## Sound

| Risk | Where | Prevention | Gate |
|---|---|---|---|
| **Narration redo rate.** Thakurda redid 58 % against a 15 % plan | both languages | Pronunciation list in `audiobook.md` set before takes; fix source quirks first; one scene per take | voicecheck; `import-take` exact-text match; ElevenLabs ledger |
| **Pronunciation.** Rahamat, Kabul, Kabuliwala, Pathan, raisins and nuts words, Bengali honorifics in English | both | Pronunciation list; respelling only where the voice fails | voicecheck; owner listen |
| **Source-text quirks.** p8, p10, p13, p22, p23, p24, p34, p37, p45, p63 (listed in `audiobook.md`) | Bengali | Check against the scan before export; the narrated text must equal the imported text | owner source check; `import-take` |
| **Score.** More than one key, uncued sounds | whole film | One key (LR-001), VCSL route, sounds only where a cue names them | score check (80 or more); cue lint |

## Budget and process

| Risk | Prevention | Gate |
|---|---|---|
| **Modal over US$10.** Thakurda-style re-rolls would cost about US$50 | The `estimate.md` order; worst case reserved before the Wan job; one re-roll round; overflow to Colab | `modal-request` cap exit 3; root reads each worst case. The code cap reads US$100,000, so this is a discipline, not an enforcement (**owner decision**) |
| **English route.** The derived-language lane reads `translations["en"]`, which `export_audiovisual_source` does not write | Owner and root choose: add the block to the export, or run English as its own title (`kabuliwala-en` clearance draft) | `eav init` refuses without it |
| **AI-translation label.** The English text is a draft translation | Label it as such where the policy requires; owner approves the text | owner G3/G5; Maison stage clearance |
| **Rights and clearance.** Both clearance drafts are `DRAFT_PENDING_OWNER_APPROVAL`, cover the reader format only, and say audio/video is not covered | Nothing is generated until the owner approves a clearance that covers audio and video in all six regions (IN, US, GB, SG, PH, TH) | Maison import and stage clearance; `eav init` refusal; owner |
