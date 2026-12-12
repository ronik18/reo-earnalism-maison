# Kabuliwala: cost estimate

**An estimate, not a quote.** No provider was called to make it: no balance, credit or price lookup. Every figure below is
worked from Thakurda's settled ledger (`production/audiovisual/thakurda/allowance-ledger.json`,
`elevenlabs-ledger.json`), `skills/earnalism-audiovisual/software/rates.json` and the scene plan in `scenes.json`. The
real price is the one `film-estimate` and each `modal-request` give when the record exists, and the one Modal settles.

## What is being priced

| | Thakurda (settled) | Kabuliwala (planned) |
|---|---|---|
| Bengali source | 17,947 characters, 28 scenes | 15,012 characters, 28 scenes (ratio 0.836) |
| English source | none | 17,558 characters, same 28 scenes |
| Narration length | 1,658 s of scene audio | about 1,170 s Bengali, 1,650 s English (`eav` estimate at 120 wpm; real takes run longer) |
| Shots | 404 (379 glide, 25 Wan) | about 340 (scaled), of which 8 Wan beats (core) and 8 optional |
| Modal spend | US$59.47 | **US$10 plan, about US$8.30 expected** |
| Colab | 24.28 CU | 0 planned; held as the overflow route |
| ElevenLabs | 30,489 credits (19,258 first pass, 11,231 redos) | 18,530 Bengali, 21,670 English (plan) |

Thakurda's Modal spend breaks down as: film clips US$54.95, edit US$2.96, stills US$0.72, narration US$0.66, music
US$0.18. Its first-pass Wan work came to about US$19.24; re-rolls, depth redos and fixes added about US$35.70. Scaling
Thakurda as it was made by length (0.836) gives about **US$49.70**, five times the cap. The plan below keeps the film
inside US$10 by doing the expensive thing once.

## The US$10 Modal plan

Measured per-job figures used (Thakurda settled jobs): 5 shots / 10 HD clips / 54 depth maps US$2.82; 4 shots / 8 HD /
55 depth US$2.43; 2 shots / 5 SD US$1.13; single re-rolls US$0.83 to 1.10; 48 identity-redo stills US$0.122; 27
continuity stills US$0.088; a depth-only redo about US$0.62. Worst cases are what `modal-request` reserves before it
runs (Thakurda: single re-roll 2 SD US$3.60, one shot 2 HD US$3.10, a 5-shot job about US$5.33, depth-only US$2.60,
stills 9x3 US$1.97, 16x3 US$2.25).

| # | Job | What it holds | Expected settled | Worst-case reservation |
|---|---|---|---|---|
| 1 | Narration processing | alignment and timing on Modal as in Thakurda (US$0.66 x 0.836) | US$0.55 | about US$1.0 |
| 2 | Anchor stills | about 27 anchors (Mini at five, Mini as a bride, Rahamat before and after, narrator young and later, mother, places, props) | US$0.10 | about US$2.0 |
| 3 | Film-wide stills | about 340 stills, one candidate each, in two chunks | US$1.00 | about US$2.3 per chunk |
| 4 | Stills redo and defect rounds | identity, continuity, lettering and period fixes; batched | US$0.70 | about US$2.0 |
| 5 | Wan + depth, one job | the 8 core beats: 6 HD + 2 SD single clips of about 5 s, plus about 330 depth maps | US$3.25 | about US$5.5 |
| 6 | One batched re-roll round | at most 3 shots x 2 seeds, plus depth for the redone stills | US$1.70 | about US$4.0 |
| 7 | Music | VCSL score route US$0; one optional ACE-Step bed | US$0.20 | about US$0.5 |
| 8 | Edit / render | one final pass if run on Modal (Thakurda's edit jobs settled US$2.96 across many passes); US$0 if local | US$0.80 | about US$1.5 |
| | **Total** | | **about US$8.30** | |

Headroom is about US$1.70. The Wan job model behind row 5: base about US$0.62 per job, about US$0.22 per HD clip, about
US$0.15 per SD clip, about US$0.003 per depth map.

**The order keeps every reservation under the cap.** `modal-request` refuses (exit 3) when settled spend plus the pending
worst case passes the cap, so the jobs run in this order:

| Before job | Settled so far | + worst case | Under US$10 |
|---|---|---|---|
| 5 Wan + depth | about US$2.35 (rows 1 to 4) | + 5.5 = 7.85 | yes |
| 6 re-roll round | about US$5.60 | + 4.0 = 9.60 | yes, narrowly |
| 7 music | about US$7.30 | + 0.5 = 7.80 | yes |
| 8 edit | about US$7.50 | + 1.5 = 9.00 | yes |

**What does not fit.** A second re-roll round, the 8 optional Wan beats, or a Thakurda-style depth redo after picture
changes would pass US$10. Those go to Colab (the owner runs the session) or wait for the owner. Lessons that make the
plan hold: reserve the worst case before the main job, run one re-roll job per round, change the prompt rather than the
seed, keep thin objects and loose cloth out of Wan beats, and put identity and period fixes into stills before any clip
is made.

**Optional Wan beats (not in the plan).** s003, s006, s010, s014, s020, s022, s024, s026. On Modal each one-shot job is
about US$0.85 settled and US$3.10 to 3.60 reserved, so even one would crowd the cap after row 6.

## The cap: how the code reads it

AGENTS.md (8 December) keeps a US$10 Modal cap per title, and this brief asks for it. `rates.json` currently reads
`modal_title_cap_usd` 100000 and `modal_month_cap_usd` 100000 (the owner's 9 December "Consider no cap on modal"). A
title override below the title cap does not lower it for that title: the code refuses every request for such a title,
so a `kabuliwala: 10` override would block the film rather than hold it to US$10. Until the owner settles which rule
stands, root holds Kabuliwala to US$10 by the order above and by reading each `modal-request` worst case before
approving it. **Owner decision:** confirm US$10 for Kabuliwala, and whether the code should enforce it.

## Colab (the owner's own session)

Kabuliwala is not in `title-caps.json`, so the default 60 CU title cap applies. Thakurda used 24.28 CU (stills 12.85,
clips 11.43). An extra one-shot Wan job is about 2 CU; the 8 optional beats would be about 16 CU, plus a stills redo of
a few CU. Colab costs no Modal dollars but needs the owner to run each session.

## Hosted clips (owner only)

`hosted-terms.json` records the owner's acceptance of the vidIQ terms for MiniMax H3 on 11 December
(`references/hosted-clips.md` still says "not recorded"; that table is stale). This is a separate spend in vidIQ
credits, never started by root.

| Use | Basis | Credits |
|---|---|---|
| 8 core beats x 5 s | about 7.3 credits per second (the brief's figure) | about 290 |
| 16 beats x 5 s | same | about 580 |
| Whole film as clips, about 1,400 s | same | about 10,200 |

Repo evidence: the Thakurda pilot spent 400 vidIQ credits on 14 MiniMax H3 clips of about 4 s (about 29 a clip, about
7 a second), and estimated about 10,800 credits for all Thakurda glide shots. The vidIQ balance recorded in Thakurda's
decisions (44 add-on plus a 6,000 renewable bucket refilling 6 January 2027) was not checked for this pack.

## Narration (ElevenLabs credits)

About one credit per character (`references/earnalism-voice.md`); model `eleven_v3`; first-pass ratio 1.073 from
Thakurda; redo share 0.15 from `rates.json`. Details in `audiobook.md`.

| | Bengali | English | Both |
|---|---|---|---|
| Characters | 15,012 | 17,558 | 32,570 |
| First pass | about 16,110 | about 18,840 | about 34,950 |
| Redos at 15 % | about 2,420 | about 2,830 | about 5,250 |
| **Plan** | **about 18,530** | **about 21,670** | **about 40,200** |
| If redos run as in Thakurda (58 %) | about 25,500 | about 29,830 | about 55,330 |

Plus about 250 credits per language for the welcome and frame scripts. The plan is within the monthly 441,650 credits in
`rates.json`; the remaining balance was not checked.

## Not included

Owner time, cover art, any rights or clearance cost, store or distribution fees, Maison hosting, and any work past the
first approved cut.
