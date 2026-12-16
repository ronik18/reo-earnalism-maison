# Brief: The Antikythera Mechanism: A Computer From 2,000 Years Ago

## 1. Status

DRAFT brief (package C2). Not a script. No production accepted. Criteria not frozen. Nothing cleared.
Written 2026-12-16; sources fetched 15:15 to 15:21 UTC (per-row times in section 7). Pillar: Forgotten Worlds.
Backlog rank 3. Calendar target Thu 25 Feb 2027, 19:30 IST (`calendar-90d.md` section 3; a target, gated by G1 and G2).
The backlog's leads (Nature 2006, the project site) were never opened; they stay closed here (section 13). No model has been
chosen by the benchmark (`stack/benchmark-design.md`, not run); this brief names none.

## 2. Audience and narrative promise

Audience: adults (18+), general science and history viewers in IN, US, GB, SG, PH, TH. Not made for kids.
Promise (one sentence): the film shows how a corroded lump from a shipwreck was read with X-rays and what its gears and
inscriptions say it did, and it is plain about what is measured, what is a published reconstruction and what is ours.
The question the viewer keeps watching to resolve: "How do you read a machine that has been under the sea for 2,000 years,
and how much of what we are told about it is really known?"
After the film the viewer can explain: (1) what survives and how it was read, (2) what the back dials calculate (months,
eclipses), (3) why the planets and the maker's identity are still argued.

## 3. Pillar identity: how it shows "credible reconstruction" (U8.7, U8.8, U13.7)

Credibility comes from labelling. Every visual or narrative element carries one of three labels, spoken or on screen:
H historical evidence (what survives or is measured), I scholarly interpretation (a published reconstruction, with its
authors named), R artistic reconstruction (ours, said so). The machine is built on screen only from H and I.
Must NOT look like: (a) a generic AI slideshow of golden gears; (b) stock footage of ancient ruins under synthetic
narration; (c) one universal zoom-and-pan over a single image. Also not a "lost alien technology" tone.

## 4. Duration and structure (U11.6, U11.7)

Target runtime 10:00 (range 9:00 to 11:00). Reason: 13 beats of about 45 s; the story is explanation-heavy and diagrams are
cheap, so length is not driven by premium shots. Lane mix proposed 70 deterministic / 15 premium / 15 open-weight (higher
deterministic than the flagship's 55/25/20 because most content is geometry and numbers; to be agreed against gate D4).
Proposal only; not frozen.

| # | Film time | On screen, and its purpose | Lane, and why | Label | Must be accurate | Facts |
|---|---|---|---|---|---|---|
| 01 | 0:00-0:40 | A lump of green bronze, then 82 outlines assemble into a map of fragments. Purpose: the hook, "this is all that is left". | open-weight texture + deterministic overlay (numbers) | H | 82 fragments, about a third survives; not a photo of a real fragment unless licensed | AM-01 |
| 02 | 0:40-1:40 | Island and sea map; divers descend (no faces); a gear in rock in 1902. Purpose: how it came to be found. | deterministic map + premium reconstruction | H (dates), R (scene) | years 1900, 1901, 1902 as separate events; 45 m depth; scene labelled "reconstruction" | AM-02, AM-03, AM-04 |
| 03 | 1:40-2:30 | Fragment A with 27 of 30 gears marked; case size shown as a range box. Purpose: scale and loss. | deterministic | H | 27 of 30 gears; size marked "uncertain" | AM-01, AM-05, AM-06 |
| 04 | 2:30-3:30 | A slice-by-slice X-ray method diagram, then letters resolving. Purpose: how reading became possible. | deterministic (our own diagram, no paper figure) | H/I | 2005 CT; earlier 1971 X-rays; "thousands of tiny text characters" | AM-07, AM-08, AM-09 |
| 05 | 3:30-4:30 | Front dial: zodiac scale and calendar ring; a ring of holes counted. Purpose: the 354-or-365 argument. | deterministic | H/I | hole count shown as an estimate with its error, not as 365 or 354 alone | AM-10 |
| 06 | 4:30-5:30 | Back upper dial: a five-turn spiral of 235 months. Purpose: months against years. | deterministic | H/I | 235 months and 110 excluded days as sourced; "19 years" only after class D check | AM-11 |
| 07 | 5:30-6:40 | Back lower dial: four-turn spiral of 223 months, eclipse glyphs, a small dial adding eight hours. Purpose: how it predicts eclipses. | deterministic | H/I | 223 months; Saros and Exeligmos as the papers describe; "predicts" = the papers' reading | AM-12, AM-13 |
| 08 | 6:40-7:20 | Gear train with a pin riding in a slot, making a pointer speed up and slow down. Purpose: the Moon's uneven speed. | deterministic gear simulation | I | pin-and-slot shown only as the paper's model; no tooth counts unless from a fact row | AM-14, AM-15 |
| 09 | 7:20-8:30 | Empty front plate, then one proposed ring display; numbers 462 and 442 on inscriptions. Purpose: show a puzzle with missing evidence. | deterministic | I | labelled "one published model (Freeth 2021)"; convention "(5,8)" explained first | AM-16, AM-17, AM-18 |
| 10 | 8:30-9:10 | Timeline with bars for each date claim and for the wreck. Purpose: honesty about when and by whom. | deterministic | I/U | bars drawn as ranges; none picked | AM-19, AM-20, AM-21, AM-22 |
| 11 | 9:10-9:35 | A gear mesh with rough teeth jamming or running. Purpose: did it work at all. | deterministic | I/U | "one paper's cautious simulation"; no claim that it did or did not work | AM-23 |
| 12 | 9:35-9:50 | Hands (no faces) turn a crank under lamp-light; pointers move. Purpose: payoff for "computer". | premium, labelled "artistic reconstruction" | R | no room, clothing, tools or architecture shown (section 8); crank "now lost" so shown as conjecture | AM-24, AM-25 |
| 13 | 9:50-10:00 | Fragment map returns; end card. Purpose: close the loop of the hook. | deterministic | H | no new claim | AM-01 |

No effect without a stated purpose (U11.7); additions must be logged with their purpose in `decisions.jsonl`.

## 5. Camera, lighting, animation by lane

| Lane | Used for | Approach |
|---|---|---|
| deterministic 3D/diagram | dials, spirals, gear trains, rings, timelines, maps, X-ray method | Locked or slow-orbit camera, even light, metal materials; render parameters logged; every number from a fact row; gear animation driven by stated ratios only |
| premium generative | beat 02 (sea and divers), beat 12 (hands and crank) | Close, shallow depth of field, low warm light; no faces, text, inscriptions or readable Greek; no number on a shot; retry budget decided later |
| open-weight generative | corroded-bronze and sea textures | Macro, locked-off, short loops |

Deterministic by rule: anything with geometry, gear ratios, numbers or maps. A generated gear must never stand in for the real
object or for a sourced reconstruction: where a mechanism is shown it is deterministic. Generative inscriptions are banned.

## 6. Audio direction (U15.5)

- Voice: one synthetic English narrator, warm and unhurried, slower in beats 05 to 09 (pace to be measured; the flagship
  planned 150 words a minute; roster rate `en` 10.4 characters a second per `references/sources.md`, an estimate). Voice
  choice: not made; owner picks.
- Pronunciation. Opened: Antikythera, "AN-tik-ih-THEER-ə" and US also "AN-ty-kih-" (respelling on the English
  Wikipedia page). To be checked, no source opened: Metonic, Saros, Exeligmos, Callippic, Halieiad, Hipparchus, Posidonius,
  Rhodes (as the Greek name), Kontos, Stais, parapegma, apokatastasis, Glyphadia, Epagomenal.
- Emotion curve: wonder (hook), patience (discovery), concentration (dials), puzzlement (planets), humility (dates and makers),
  quiet satisfaction (close). No triumphal claim.
- Music: sparse, mechanical textures (ticks, bowed metal), no pastiche "ancient Greek" melody (no source opened for scale or
  instruments; do not imply authenticity); rights per asset in section 8.
- Foley and ambience: bronze ticks and gear mesh tied to the dial being shown; sea ambience in beat 02; room tone only (no
  workshop sounds, since no workshop is depicted).
- Silence: a held beat after the first X-ray letter appears (beat 04) and before the closing line.
- Sync points: each gear tick to the pointer movement; the "82 fragments" counter to the narrator's number; labels H, I, R to
  their first spoken use.

## 7. Fact table

Classes: S sourced, D derived, P principle, M named model, X unsupported. Time = fetched, UTC, 2026-12-16.
"single" = one source, so gate A3 is not yet met. No class D row exists yet; every figure needing arithmetic (19 years,
three Saros periods, ratios) is "D pending: compute and rerun by script".

| id | Statement as the film would use it | Cls | Source (title, host, URL) | Status | What the page says | Read |
|---|---|---|---|---|---|---|
| AM-01 | The mechanism survives in 82 fragments; about a third of the original; 30 gearwheels | S | Freeth et al. 2021, A Model of the Cosmos in the ancient Greek Antikythera Mechanism, pmc.ncbi.nlm.nih.gov, https://pmc.ncbi.nlm.nih.gov/articles/PMC7955085/ | opened | "Now split into 82 fragments, only a third of the original survives, including 30 corroded bronze gearwheels." Licence on page: CC BY 4.0 | 15:17 |
| AM-02 | Found in 1901 | S | same paper | opened | "has challenged researchers since its discovery in 1901". Wikipedia: wreck found early 1900; mechanism retrieved 1901 | 15:17 |
| AM-03 | Sponge divers found the wreck in 1900 at Point Glyphadia; a diver went to 45 m | S | Antikythera wreck, en.wikipedia.org, https://en.wikipedia.org/wiki/Antikythera_wreck | opened | "discovered by sponge divers off Point Glyphadia on the Greek island of Antikythera in 1900"; diver Elias Stadiatis "descended to 45 meters". Wikipedia only | 15:20 |
| AM-04 | A gear in the rock was noticed on 17 May 1902 | S | Antikythera mechanism, en.wikipedia.org, https://en.wikipedia.org/wiki/Antikythera_mechanism | opened | "On 17 May 1902, archaeologist Valerios Stais ... found one of the pieces of rock had a gear wheel embedded in it." Wikipedia only | 15:15 |
| AM-05 | Fragment A holds 27 of the 30 surviving gears | S | Freeth 2021 | opened | "Fragment A contains 27 of the surviving 30 gears" | 15:17 |
| AM-06 | The case: wooden frame, overall size uncertain; largest gear about 13 cm with 223 teeth | S | Wikipedia mechanism page | opened | "wooden-framed case of (uncertain) overall size 34 cm × 18 cm × 9 cm"; largest gear "about 13 cm ... originally had 223 teeth". Wikipedia only | 15:15 |
| AM-07 | CT scanning in 2005 decoded the rear; the front stayed unresolved | S | Freeth 2021 | opened | "X-ray CT in 2005 decoded the structure of the rear of the machine but the front remained largely unresolved." | 15:17 |
| AM-08 | The scans read thousands of tiny characters hidden inside the fragments | S | Freeth 2021 | opened | "thousands of tiny text characters, buried inside the fragments and unread for more than 2,000 years" | 15:17 |
| AM-09 | Earlier X-ray work: 1971 (Price and Karakalos); 2005 team led by Mike Edmunds | S | Wikipedia mechanism page | opened | "In 1971, Price and Greek nuclear physicist Charalampos Karakalos made X-ray and gamma-ray images of the 82 fragments." Wikipedia only | 15:15 |
| AM-10 | The calendar ring has about 354 or 355 divisions, not 365 | S | Woan and Bayley 2024, An improved calendar ring hole-count, arxiv.org, https://arxiv.org/abs/2403.00040 ; Wikipedia mechanism page | conflict | arXiv: estimate 355.24 (354.08 without holes near fractures); "one of 365 holes is not plausible". Wikipedia: another team's estimate 352.3 ± 1.5, "chances of N being as high as 365 are less than 1 in 10,000"; the ring "has been presumed" to be a 365-day calendar. The counts differ; 365 is disfavoured by both | 15:18, 15:15 |
| AM-11 | The upper back dial is a five-turn spiral of 235 lunar months with 110 excluded days | S | Freeth 2014, Eclipse prediction on the ancient Greek astronomical calculating machine, pmc.ncbi.nlm.nih.gov, https://pmc.ncbi.nlm.nih.gov/articles/PMC4116162/ | opened | "its five-turn spiral of 235 lunar months and 110 excluded days". Licence on page: Creative Commons Attribution. The 19-year link is class D pending | 15:17 |
| AM-12 | It predicted eclipses using the 223-month Saros cycle on a four-turn spiral | S | Freeth 2014 | opened | "predicted eclipses, based on the 223-lunar month Saros cycle"; "a four-turn spiral Saros Dial". The paper says it "was not entirely accurate" | 15:17 |
| AM-13 | A small dial inside adds eight hours for successive Saros periods | S | Freeth 2014 | opened | "the subsidiary Exeligmos Dial, which adds eight hours to the eclipse times for successive Saros periods" | 15:17 |
| AM-14 | The rear gearing mechanised the Moon's uneven speed (lunar anomaly) | S | Freeth 2021 | opened | "with the discovery of eclipse prediction and the mechanization of the lunar anomaly" | 15:17 |
| AM-15 | A pin and slot gives variable motion | M | Freeth 2021 | opened | "with a pin-and-slot on eccentric axes ... creating variable motion" (the paper's model of the planet and Moon trains) | 15:17 |
| AM-16 | The front display is a reconstruction; the front is controversial | M | Freeth 2021 | opened | "The front remained deeply controversial due to loss of physical evidence." "Our discoveries lead to a new model, satisfying and explaining the evidence." | 15:17 |
| AM-17 | Inscriptions give 462 (Venus section) and 442 (Saturn section) | S | Freeth 2021 | opened | convention "5 synodic cycles in 8 years for Venus ... denote by (5, 8)"; the numbers give "for Venus (289, 462) and Saturn (427, 442)" | 15:17 |
| AM-18 | It combines Babylonian cycles, Plato's Academy mathematics and Greek theory | S | Freeth 2021 | opened | "combining cycles from Babylonian astronomy, mathematics from Plato’s Academy and ancient Greek astronomical theories". This is the authors' reading. single | 15:17 |
| AM-19 | The rear dials' start date: 204 BC or 22/23 December 178 BC | S | Freeth 2014 vs Voulgaris et al., The Initial Calibration Date of the Antikythera Mechanism after the Saros spiral mechanical Apokatastasis, https://arxiv.org/abs/2203.15045 | conflict | Freeth: "The only matching date is FM 1 at-204 May-12", "should be treated with due caution". Voulgaris: "22/23 December 178BC is an ideal, functional and representative initial date". Both concern calibration or epoch, not when it was built | 15:17, 15:18 |
| AM-20 | Construction date: about 87 BC, 150 to 100 BC, or 205 BC | S | Wikipedia mechanism page | opened | "variously dated to about 87 BC, between 150 and 100 BC, or 205 BC". Wikipedia only | 15:15 |
| AM-21 | The wreck dates to about 70 to 60 BC | S | Wikipedia mechanism and wreck pages | opened | "approximately 70–60 BC"; wreck page: "second quarter of the first century BC". Two Wikipedia pages, one lineage | 15:15, 15:20 |
| AM-22 | Where made: Rhodes, or a Corinthian colony (Syracuse link) | S | Wikipedia mechanism page | opened | Rhodian-style vases led to "a hypothesis" of Posidonius's academy on Rhodes; the Antikythera Mechanism Research Project in 2008 suggested colonies of Corinth. Both hypotheses; Wikipedia only | 15:15 |
| AM-23 | Did it work? Triangular teeth and errors | M | Szigety et al. 2025, The Impact of Triangular-Toothed Gears on the Functionality of the Antikythera Mechanism, https://arxiv.org/abs/2504.00327 | opened | "either the mechanism never functioned or its actual errors were smaller than those reported by Edmunds"; results "must be interpreted with caution" | 15:18 |
| AM-24 | "Computer": a mechanical computer of bronze gears | S | Freeth 2021 | opened | "It was a mechanical computer of bronze gears that used ground-breaking technology to make astronomical predictions" | 15:17 |
| AM-25 | The hand crank is lost | S | Wikipedia mechanism page | opened | "operated by turning a small hand crank (now lost)". Wikipedia only; the operation shown in beat 12 is conjecture | 15:15 |
| AM-26 | The Games dial does not track Olympiad years | S | Wikipedia mechanism page | opened | "renamed the Games dial as it did not track Olympiad years (the four-year cycle it tracks most closely is the Halieiad)". Wikipedia only | 15:15 |
| AM-27 | Nothing as complex for centuries (14th century in western Europe) | X | Wikipedia mechanism page | opened | "did not appear again until the 14th century in western Europe". Wikipedia only and a broad negative claim: NOT to be spoken | 15:15 |
| AM-28 | Pronunciation of Antikythera | S | Wikipedia mechanism page | opened | "AN-tik-ih-THEER-ə, US also AN-ty-kih-" | 15:15 |

Counts (28 rows): `opened` 26, `lead, not opened` 0, `conflict` 2 (AM-10, AM-19). Wikipedia only (single lineage, not for anything
central): AM-03, 04, 06, 09, 20, 21, 22, 25, 26, 27, 28. AM-27 is class X and is not spoken. The title word "computer" rests on AM-24
(an opened paper, authors' own wording); dates and makers (AM-19 to AM-22) must be told as ranges and hypotheses.

### Debated or uncertain (never stated as settled)

1. Calendar ring count: 354, 355 or 352 divisions, not 365 (AM-10). 2. Start date of the dials: 204 BC or 178 BC (AM-19).
3. Construction date: 205 BC, 150-100 BC, 87 BC (AM-20). 4. Maker and place: Rhodes, Corinthian colonies (AM-22). 5. The planetary
display: one published model among others; the front's evidence is lost (AM-16, AM-17). 6. Whether the machine ran well or at all
(AM-23). 7. Size of the case (AM-06). 8. How the Games dial is named (AM-26).

### Element labels (U8.8, U13.7)

| Element | Label | Basis |
|---|---|---|
| Fragments, gear count, inscriptions read by CT | H | AM-01, AM-05, AM-08 |
| Metonic, Saros, Exeligmos dials | H/I (structure read, function interpreted) | AM-11 to AM-13 |
| Planetary ring display | I (one model, Freeth 2021) | AM-16, AM-17 |
| Dates, maker, place | I/U | AM-19 to AM-22 |
| Crank, user, room, lamp, hands | R (ours) | AM-25; no source for setting |
| Sea, divers, wreck scene | R | AM-03 supports only facts, not a visual scene |

Reconstruction constraints: architecture, clothing, workshop, tools, ship interior, landscape and lighting of the Hellenistic
world: no source opened: do not depict until sourced. The film therefore shows no people's faces, no rooms, no costume.

## 8. Visual evidence and rights

Nothing here is cleared. An open article does not free its figures.

| Item | What was read | Licence status |
|---|---|---|
| Freeth 2021 (PMC7955085) | Page: Creative Commons Attribution 4.0 | text and figures CC BY 4.0 as stated; third-party material inside: not checked |
| Freeth 2014 (PMC4116162) | Page: "open-access article distributed under ... Creative Commons Attribution License" | as stated; figures not checked |
| arXiv papers (2203.15045, 2403.00040, 2504.00327) | abstract pages only | licence not read |
| Photo of Fragment A (Commons), https://commons.wikimedia.org/wiki/File:Antikythera_Fragment_A_(Front).webp | Page: own work by Logg Tandy, 25 Feb 2025, CC BY 4.0, attribution required | stated by the uploader; the museum's own conditions for photographing the object: not read |
| Other Commons files in the Antikythera category (about 30 listed) | category page only | licence not read for any other file |
| X-ray CT slices and PTM images | not opened | licence not read |
| Own renders (dials, gears, maps, charts) | ours | our rights; only sourced numbers go in |

Plan: the film shows its own renders. Any reproduced photograph or paper figure needs its licence read and an attribution line
first; the National Archaeological Museum (Athens) conditions are a question for the owner (section 12).

## 9. Deliverables and derivatives (calendar section 5; U22.4, U22.5)

| Item | Date (target) | Standalone hook | Reuses |
|---|---|---|---|
| Long film | Thu 25 Feb 2027 | "How do you read a machine you cannot open?" | master |
| Reel, 30 s | Fri 26 Feb | Anatomy of the mechanism: dials front and back, one label each | own edit of the carousel diagram; own score |
| Short 1 | Sat 27 Feb | Calendar title "What the front dial showed". Change proposed: "What the front dial still shows, and what we have to guess", because the front is the controversial part (AM-16) | beats 05, 09 |
| Short 2 | Tue 2 Mar | "How X-rays read text inside a corroded lump" (AM-07, AM-08) | beat 04 |
| Carousel, 8 slides | Sun 28 Feb | Anatomy of the mechanism, each slide labelled H, I or R | beat 03 to 09 diagrams |

Each piece has its own hook and is not a cut of the same section twice. Publication stays with the owner.

## 10. Acceptance

Apply unchanged from `flagship/earth-stops/acceptance-contract-draft.md`: A1 to A7 (A3 is not met for single-source rows), B3 to B6,
C1 to C4, D1 to D5, E1 to E4, F1 to F4, G. B1 and B2 (globe rules) do not apply; B2's spirit does: no shot may present a lost part as
found. Film-specific proposals: (a) every element on screen carries an H, I or R label, shown or spoken; (b) a date or place claim is
shown as a range with its sources; (c) no inscription text is generated; (d) no depiction of the Hellenistic world without a source
row; (e) the title's word "computer" is justified by AM-24 and may not become "the first computer" without a source. Criteria must
be frozen before any costly generation (U11.4). This brief does not freeze them.

## 11. Budget (estimate; not a promise)

- Basis: the per-title Modal cap in force (AGENTS.md: US$10 per title; the overrides in `production/audiovisual/rates.json` stand and that
  file now holds larger figures and a 9 Dec owner remark, so root must confirm the active figure) and the pilot parts (Runway US$50, Gemini
  US$10, managed GPU US$15, US$75 in all).
- `stack/benchmark-design.md` section 2: the Runway pool is fully allocated to benchmark stages (22 + 9.90 + 13 + 5.10 = 50), the Gemini reviewer arm is
  OFF, 11 of 15 managed-GPU dollars are allocated. No pilot money is free for this film until the benchmark ends or the owner re-allocates.
  No balance was read.
- Estimate: about 85 percent of 600 s is deterministic or open-weight (CPU or Colab, inside the per-title cap); premium about 90 s (two
  beats), price not computable (no model chosen). The one cost observed in the repository is for another, much longer film; not a basis here.

## 12. Open questions and owner decisions

| Question | Who decides |
|---|---|
| Active per-title cap; whether pilot money goes to this film | owner; root records |
| Runtime 10:00 and lane mix 70/15/15 | principal, before freeze |
| Short 1's hook change (AM-16) | principal |
| Museum photograph terms (Athens) and whether any real image is shown | owner |
| Open primary sources: Nature 2006, 2008; project site; Budiselic 2020; Malin and Dickens | needs allowed hosts; research pass 2 |
| Which dating story the narration tells (a range, with each source named) | principal |
| Voice and music choice; synthetic-content disclosure | owner / principal (E3) |

## 13. Sources not opened

| Lead | Reason |
|---|---|
| Freeth et al. 2006, Nature, https://www.nature.com/articles/nature05357 (backlog lead 1) | nature.com is not on the allowed list; not tried |
| https://www.antikythera-mechanism.gr/ (backlog lead 2) | not on the allowed list; not tried |
| Freeth et al. 2008, Nature (Olympiad display, calendars) | cited by the opened papers; not on the allowed list; not tried |
| Budiselic et al. 2020; Malin and Dickens | named in Wikipedia and arXiv text only; neither was opened |
| arxiv.org/a/freeth_t_1 (author page tried) | HTTP 404 (15:15); nothing from it used |
| Commons: File:AntikytheraMechanismSchematic-Freeth12.png | HTTP 429 (15:19); not retried; licence not read |
| Museum of Athens pages | not on the allowed list; not tried |
| Hellenistic architecture, dress, workshop and ship sources | not searched: no source opened; do not depict |
