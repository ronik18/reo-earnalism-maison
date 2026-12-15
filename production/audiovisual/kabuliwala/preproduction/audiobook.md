# কাবুলিওয়ালা: narration plan (Bengali and English)

**DRAFT, nothing approved, no voice generated, no credits spent.** Voice slots and ids are in `cast-voices.draft.json`.

## 1. Two audiobooks, one film's pictures

| | Bengali (source) | English (AI translation) |
|---|---|---|
| Text | `library/intake/kabuliwala/source.json`, 69 paragraphs | scratchpad `kw-en/kabuliwala-en.source.json`, 69 paragraphs, 1:1 with the Bengali |
| Characters (as billed: every character, spaces included) | **15,012** | **17,558** |
| Characters without spaces | 12,737 | 14,330 |
| Words | 2,344 | 3,297 |
| Root | the title root `production/audiovisual/kabuliwala` | the derived child root `langs/en`, own ElevenLabs ledger, own listen and watch; labelled "AI translation" everywhere (`references/languages.md`) |
| Expected length | about 22 min of speech (Thakurda measured about 11.4 chars/s on its scene audio), about 23 min of scene audio | about 21 min at the roster's 14 chars/s estimate for Magellan (estimate until a first take is measured); about 28 min at Sakshi's measured 10.4 chars/s |

Counts are `len()` over the paragraph texts, NFC (the texts are already NFC). The English count is of the file as read on
12 Dec 2026 (sha256 `7b156933…0f68a`); recount if the translation changes.

## 2. The narrator

**Bengali: reuse Thakurda's narrator, Subhajit – Grounded Bengali Storyteller** (`j5PhP1QJv2DvlhRv3mEv`, settings `{}`, the
owner's pick of 30 Nov 2026 in `references/voices-elevenlabs.json`; every Thakurda narrator take in `elevenlabs-ledger.json`
used it). It suits this story: Kabuliwala is told in the first person by a Bengali writer and father, wry about himself,
tender about his daughter, and finally moved; Subhajit's register is a warm, unhurried storyteller.

Brief (the delivery the tagged scripts direct; tags describe delivery only, at most one per sentence):
- Scenes 1-12: amused, affectionate, light; let the self-mockery land (his stalled seventeenth chapter, the 'sister-in-law'
  aside, the sixteen-anna row) without winking.
- Scene 12's travel daydream: slower and wider, a man seeing mountains from his desk.
- Scene 13: the mother's fears with gentle irony, never contempt.
- Scenes 15-18: the winter morning goes quiet and plain; the stabbing is reported, not dramatised; 'murderer' (খুনী, ¶52)
  is said flatly, as the narrator's own recoil.
- Scenes 19-28: the shehnai's ache; the narrator's coldness to Rahamat (¶53, ¶56) is spoken as he meant it then; the
  handprint (¶62-63) is the turn: slow, close, with room around 'সেও পিতা আমিও পিতা'; the last paragraph ends warm.
- The narrator voices his own quoted lines (¶5, ¶14, ¶50, ¶53, ¶56, ¶67), as Thakurda did.

**English: Magellan - Deep Documentary Narrator** (`CJlEMfhTiz6ruIfdcWB8`), the roster's English narrator since the owner's
7 Dec 2026 decision (for the English documentary series). A male voice fits the first-person father. His register is
documentary rather than storyteller, so the owner may prefer Sakshi – Warm Bedtime Storyteller (`XdbTvfQSkW1sgZYKdZdF`,
tempo 1.08, the English narrator before 7 Dec, no longer in the roster file). The owner chooses. Proposed: a single voice
for the English first pass (no English character voices are rostered).

## 3. Character voices (Bengali, multi-voice as Thakurda)

| Speaker | Slot and voice | Lines (¶) | Note |
|---|---|---|---|
| রহমত (Rahamat) | male-1 Rahat (`2jEx4hVYePE2ZcBrZfqj`), alternative male-2 VALF | 12, 23, 25, 27, 39, 40, 51, 54, 57, 59, 60, 64 | the text gives him a voice "deep as rumbling cloud" (মেঘমন্দ্রস্বরে, ¶29); Rahat also voiced Kailas babu in Thakurda |
| মিনি (Mini) | female-1 Israt (`bAflOx3qWJ0dSskWpOUH`) | 2, 3, 7, 17, 19, 22, 26, 38 | an adult voice performing lightly and quickly; no child voice is designed, cloned or imitated (adults-only service, no child data) |
| মিনির মা (Mini's mother) | female-2 Girija (`3DF5lO2rtqNp6A9emuj0`) | 16, 18, 31 | anxious, loving, never parodied |

Mini as a bride has no lines. Indrani K (female-3) is left out: her roster entry says a pronunciation must be fixed first.

### Rahamat's speech

- **Bengali.** Tagore writes Rahamat's Bengali broken, and the spelling carries it: "হাঁঁতি" (with the "unnecessary
  chandrabindu" the narrator jokes about), "খোখী, তোমি সসুরবাড়ি কখুনু যাবে না!", "হামি সসুরকে মারবে", "সিখানেই যাচ্ছে",
  "সসুরাকে মারিতাম, কিন্তু কী করিব— হাত বাঁধা", "লড়কী", "খোঁখী". Speak exactly what is written (`import-take` refuses
  any word that differs from the book) and add no accent of your own: no put-on Pashto, no comic exaggeration. Warm, slow,
  big-chested, laughing in the joke lines; on the wedding day (¶51-64) his lines are in fuller literary Bengali (দিবেন,
  পাইব, স্মরণ থাকিবে): quiet, tired, dignified.
- **English.** The AI translation keeps the broken grammar ("Khokhi, you not ever go to your father-in-law's house!",
  "Me, I beat father-in-law!", "That is where I go now.", "Father-in-law I would have beaten, but what to do? Hands are
  tied.", "Khokhi, you going to your father-in-law's house?"). Read it as written, warm and slow, with no imitated accent.
  His wedding-day speech (¶60) is plain, formal English.

## 4. Pronunciation list

Lock one pronunciation per name before the first take; the owner hears it in the first listen. Respellings are for English
narration; in Bengali the text is read as written.

| Word (English text) | Bengali | Say | Note |
|---|---|---|---|
| Mini | মিনি | MI-ni (two short i's) | |
| Rahamat | রহমত | ROH-ho-mot (Bengali, recommended) or REH-mut (his own Pashto/Urdu Rahmat) | owner picks one; keep it for the whole film |
| Kabuliwala | কাবুলিওয়ালা | kah-BOO-lee-wah-lah | |
| Kabuli, Kabul | কাবুলি, কাবুল | kah-BOO-lee, KAH-bool | |
| Khokhi | খোখী / খোঁখী | KHO-khee (aspirated kh) | Rahamat's version of খুকি, 'little girl' |
| larki | লড়কী | LUR-kee (flapped r) | Hindustani 'girl' |
| Haanti | হাঁঁতি | HAAN-tee (nasal) | the elephant joke; the nasal is the joke |
| Babu, Baba, Ma | বাবু, বাবা, মা | BAA-boo, BAA-baa, maa | |
| agdum bagdum | আগ্‌ডুম বাগ্‌ডুম | AHG-doom BAHG-doom | a children's counting rhyme |
| kauwa | কৌয়া | KOW-wah | Hindustani for crow |
| Ramdayal | রামদয়াল | RAAM-doy-aal | the doorkeeper |
| Bhola | ভোলা | BHO-lah | |
| Pratapsingha | প্রতাপসিংহ | pro-TAAP-shing-ho | hero of the narrator's novel |
| Kanchanmala | কাঞ্চনমালা | KAAN-chon-maa-laa | |
| Abdur Rahman | আবদুর রহমান | AB-dur rah-MAAN | Amir of Afghanistan in the 1890s |
| Magh | মাঘ | maagh | Bengali month, mid-January to mid-February |
| Rampuri | রামপুরী | raam-POO-ree | a shawl from Rampur |
| Nabi | নবী | NO-bee | the groom (syce) |
| Kailash | কৈলাস | KOI-laash | the goddess's mountain home (Durga going home after Puja) |
| Puja | পূজা | POO-jaa | the autumn Durga Puja holidays |
| shehnai | সানাই | shay-NAI | Bengali sanai |
| Bhairavi | ভৈরবী | BHOI-ro-bee | the morning raga |
| Parvati | পার্বতী | PAAR-bo-tee | "little Parvati of the mountains", Rahamat's daughter |
| salaam | সেলাম | sa-LAAM | |
| annas | আনা | AH-nahs | sixteen annas made a rupee |
| Agrahayan 1299 | অগ্রহায়ণ ১২৯৯ | OG-gro-haa-yon, twelve ninety-nine | the dateline (¶69); in Bengali "অগ্রহায়ণ বারোশো নিরানব্বই" |
| Calcutta | কলিকাতা | as in English | the translation keeps "Calcutta" |

## 5. Credit estimate (ElevenLabs)

**Rate.** About **1 credit per character**: `skills/earnalism-audiovisual/references/earnalism-voice.md` lines 83-84 ("v4 costs
about one credit per character"); Thakurda's settled batches confirm it for eleven_v3 (`production/audiovisual/elevenlabs-ledger.json`
batches 1-3: `billed_chars` equals `settled_credits`). Thakurda's first pass billed **19,258 credits for 17,947 characters of
book text** (ratio 1.073: audio tags, the title, author and closing frame scripts and the multi-voice splits); its redo rounds
added **11,231** (58 % of the first pass; 30,489 in all). The owner's planning reserve for redos is **15 %**
(`rates.json` `eleven_redo_share`, owner 3 Dec 2026). `references/languages.md` gives a second check: the English
narration of the Thakurda test title cost 1,433 credits, slightly more than its paragraphs alone (1,428).

| | Bengali | English | Both |
|---|---|---|---|
| Book text, 1 credit per character (floor) | 15,012 | 17,558 | 32,570 |
| First pass (x 1.073, Thakurda's ratio) | 16,110 | 18,840 | 34,950 |
| + 15 % redo reserve (rates.json) | 2,420 | 2,830 | 5,250 |
| **Plan to approve** | **18,530** | **21,670** | **40,200** |
| Welcome voice-over (bookends; Thakurda's intro took 253) | about 250 | about 250 | about 500 |
| If redos run as in Thakurda (58 %) | about 25,500 | about 29,830 | about 55,330 |

The month's ElevenLabs allowance on record is 441,650 credits (`rates.json` `elevenlabs_monthly_credits`, from
`account_get_usage` on 3 Dec 2026); nothing was read from the account for this pack, so other titles' usage this month is
unknown. An audition of Rahamat's voice, if the owner wants one, is extra (a few hundred credits).

## 6. Source-text points to check before the Maison import

Narration reads the text exactly, so these Bengali points should be checked against the scan pages (188-198) by book
production first. None was changed here.

| ¶ | As in source.json | Check |
|---|---|---|
| 8 | কন্যারত্বের | probably কন্যারত্নের (ত্ন): a transcription slip or the print's own? |
| 10 | যদিচ’ | stray closing apostrophe after যদিচ |
| 13 | আনিলাম-সে | a hyphen where a dash is meant |
| 13, 14, 63 | তাঁহাকে | honorific chandrabindu for Mini (13, 63) and the Kabuliwala (14): print or transcription? |
| 22 | …জিজ্ঞাসা করিত, কাবুলিওয়ালা, … কী।” | the opening quotation mark is missing |
| 23 | হাঁঁতি | two chandrabindus; the joke needs one 'unnecessary' chandrabindu (হাঁতি) |
| 24 | সুক্ষ্ম (second time) | সূক্ষ্ম elsewhere in the same paragraph |
| 37 | ডাকতে … আসিল। ...। | ডাকিতে? and a trailing "...।" that may mark an omission |
| 45 | ঘেঁঁষাঘেঁঁষি | two chandrabindus twice |
| 69 | অগ্রহায়ণ ১২৯৯ | the dateline: narrate it, or mark it as a non-paragraph in Maison so it is captioned but not voiced |

The English translation follows the Bengali paragraph for paragraph (length ratios all within the expected range; ¶37 and ¶47
are the outliers and read correctly). Its own review (sense, names, the label) is a book-production step.

## 7. What the owner approves

1. The voices: Bengali narrator Subhajit (reuse), Rahamat (Rahat or VALF), Mini (Israt), the mother (Girija), or a
   single-voice Bengali narration; English narrator Magellan or Sakshi.
2. The route: eleven_v3 scene takes with three frame scripts (Thakurda's route, `make`) or Eleven v4 passages.
3. The credits: about 18,530 (Bengali) and 21,670 (English) including the 15 % redo reserve, through `make-quote --record`.
4. The pronunciation of "Rahamat" in English.
5. The first listen (G3) per language, and every later approval of an exact take set.
