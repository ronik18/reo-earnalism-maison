# Cinematic standards: the six sections

**No person in the review loop (owner, 24 December 2026; [autonomy](autonomy.md)).** Where this file says the owner or a person reviews, listens, watches, picks or signs off creative work, that step is met by an independent review (`review/independent/*.json`, `eav.independent-review/1`, `eav/indreview.py`): a reviewer that did not make the work, named as itself, bound to the sha256; a model is said to have heard only through a validated audio check for that language, else the record says `listening: nobody` and the publish verdict says so. Publishing, spending, rights, waivers and scores below a pass mark stay the owner's own words.

The owner supplied a private reference pack on 17 Dec 2026. This page turns it into standards the skill can test. The
machine-read form is `section-profiles.json` (schema `eav.section-profiles/1`, read and checked by `eav/sections.py`).
The profiles feed the existing PROVE contract ([prove](prove.md)); they are not a second acceptance system. Every number
here is an uncalibrated starting value.

## What the six sections are

| Section id | Role | Prior share |
|---|---|---|
| `earth-flagship` | cross-cutting benchmark | none |
| `science-of-everything` | pillar | 40 |
| `what-if` | pillar | 25 |
| `forgotten-worlds` | pillar | 20 |
| `stories-that-stay` | pillar | 15 |
| `mythology` | pillar | none: the owner has set no share |

The Earth flagship ("What Would Happen If Earth Stopped Rotating?") is a standard for planets, atmosphere and light that
the other sections inherit. It is **not a content allocation**: it takes no share of the programme. The four earlier
pillars carry the shares they had in the previous portfolio. Those figures are a prior, not a decision, and nothing here
rebalances them or invents a share for Mythology. The six sections are adapters on one pipeline, not six pipelines.

## Rules for using a reference

- A reference is a **minimum benchmark for the attribute it names**, never an image to copy. The film is original; it
  has to match or beat the reference on that attribute at a matched view and resolution, and beat it in motion,
  clarity, composition control, sound and continuity.
- **A still comparison proves still attributes only.** Motion, sound and pacing stay unverified until decoded footage
  and a complete playback have been judged. "Exceeds" needs attribute-specific matched evidence and an independent
  judgement of stronger original execution, not a claimed model grade.
- **Museum works are iconographic and material references.** They show an object, a posture, a tradition or a light.
  They are not video, not evidence that a render is acceptable, not the look of a whole site or a character in another
  work, and not proof of a historical or supernatural event.
- **NASA material:** no implied endorsement. Check each asset's rights, third-party marks and audio licence before
  publication. A NASA still is a visual or diagram example, not a simulation result produced here.
- A reference page is a source, not a licence. The pack is private and is not a publication authorisation.
- The reference images are **not in this repository**. They are named by id, with the credit and the source page, so a
  reviewer opens the page itself. A reviewer who has not seen a reference records INSUFFICIENT EVIDENCE for it.

## The seven common hard gates

Any failure is a hold. A score never makes up for one. `contract_seed` adds each as a contract gate (`c1` to `c7`) and
as a rejection criterion (`X-C1` to `X-C7`).

1. **C1 Source ledger and rights.** Facts, edition or translation, permissions, territories and platform rules are in a
   ledger; evidence, reconstruction, myth or tradition, illustration and counterfactual are told apart; nothing is
   invented.
2. **C2 Canon and fidelity.** Geography, physics, culture, chronology, characters and objects match the source; a fixed
   text or audio is exact; pronunciation, captions and timing are checked.
3. **C3 Visual craft.** Full frame, phone size and crop edges; coherent light and materials; continuous identity and
   scale; real movement; no patch, halo, seam, ghost, warp, jitter, flicker or abrupt cut in decoded motion.
4. **C4 Repair and freeze.** Heal only a small isolated defect on a flat, evenly lit, low-texture ground; a lossless
   edit leaves every pixel outside its mask equal; frozen assets are untouched; every rejected candidate is a defect row;
   masks and diagnostics are never delivered; a lossy export has its own motion check.
5. **C5 Audio and captions.** Approved soundtrack kept; narration intelligible and correctly pronounced; a meaningful
   mix; source-bound captions in sync; complete playback of both compositions; a speech transcript alone never accepts
   audio.
6. **C6 Financial, security and operational safety.** Credentials stay in custody; no private analytics in commits;
   idempotent calls; caps hold under parallel reservations and retries; bounded provider waits; approval before a paid
   call.
7. **C7 Release.** An independent reviewer that did not make it reviewed the exact candidate end to end (what nobody
   could judge is named); platform and rights checks passed; destination and
   time are authorised and the returned identity is verified; a held or unverified artifact is never published. The
   release decision is the owner's (`owner_only`).

## The rubric and its floors

| Dimension id | Weight |
|---|---:|
| `source_accuracy` | 25 |
| `visual_fidelity` | 20 |
| `motion_continuity` | 20 |
| `story_learning` | 15 |
| `voice_music_captions` | 10 |
| `platform_composition` | 10 |

Acceptance asks for: every hard gate satisfied; a weighted total of at least `threshold` 90; every dimension at least
`dimension_floor_pct` 80 of its own maximum (a median of 8 on the 0 to 10 scale); and no regression against the best
comparable approved baseline. The floor is enforced by `prove-verdict` (see [prove](prove.md)). The baseline rule is
checked with `prove-compare` and recorded in the contract's notes; the verdict does not compute it.

These are starting values. No films have been scored against them, they do not predict audience results, and they are to
be recalibrated on blinded human review and observed outcomes.

## The sections

Hard-gate ids below are the profile's; the text is in `section-profiles.json`.

| Section | Creative language (in order) | Rendering route | Hard gates | References: what each teaches |
|---|---|---|---|---|
| `earth-flagship` | opening hero, rotation, premise, mechanism cutaway, day and night, consequences, resolution | deterministic globe from geospatial data, separate cloud and atmosphere layers, seeded rigs; generative only for illustrative action | EF-H1 to EF-H7: claim ledger and frame; stable geometry; no patch or flicker; exact pixels outside a mask; no heal on texture; cleared provenance and no endorsement; decoded footage reviewed | R01 globe geometry and colour; R02 sunrise limb and scattering; R03 twilight gradient without neon halo; R04 cloud layers and staging; R05 night-light emission from data; R06 day-night composite as editorial separation |
| `science-of-everything` | hook, familiar observation, macro-to-micro, causal animation, implication, payoff | deterministic geometry and data visualisation; bounded generative cutaways | SE-H1 to SE-H6: source, units, causality; labelled scale and time; no wrong arrows or anatomy; stable objects; no staged data; phone legibility | S01 causal labels and hierarchy; S02 satellite-informed motion; inherits R01 to R06 |
| `what-if` | premise, held constant and changed, baseline against counterfactual, consequences, boundary, payoff | data-informed ray tracing or physics; generative only if labelled conceptual | WI-H1 to WI-H6: explicit assumptions and frame; verified physics; no speculation as fact; no fake simulation; no shot contradicts another; no clickbait | W01 lensing around a disk; W02 binary simulation light; inherits R01 to R06 |
| `forgotten-worlds` | artefact, map and time, evidence-led reconstruction, ordinary lives, uncertainty, return | period asset bibles, modular architecture; constrained actors only if needed | FW-H1 to FW-H5: date and place continuity; no anachronism; uncertainty and no invented evidence; no stereotype; archive told from reconstruction | H01 seal as material evidence; H02 inscribed architectural texture; H03 mastaba proportion as context |
| `stories-that-stay` | concrete first image, character action, progression, tension and silence, resolution | exact source and approved audio; fixed bible; native acting motion | ST-H1 to ST-H6: rights per jurisdiction; exact alignment; no invented quote or plot; no wrong person or prop; no omission; Bengali and English tested apart | L01 mood and posture in natural light; L02 quiet interior composition |
| `mythology` | hook, tradition and setting, relationships, epic reveal, consequence, context | per-tradition bible of identities and attributes; painterly or rendered 3D, restrained effects | MY-H1 to MY-H7: source and chronology; verified names and iconography; no conflated versions; no inaccurate sacred object or disrespect; myth, belief, history kept apart; documented specialist review; cleared source and rights | M01 manuscript Ramayana iconography; M02 Cambodian Ramayana iconography; M03 Greek siren; M04 Shri Nathji devotional image |

Reference credits and source pages are in `section-profiles.json` as given by the pack's manifests: R01, R04, S01, S02,
W01 and W02 are NASA Scientific Visualization Studio pages; R02 and R03 are NASA Earth Observatory pages of ISS
photography; R05 is NASA/NOAA; R06 is NASA Earth Observatory; H, L and M references are The Metropolitan Museum of Art
collection pages.

## Evidence kinds for the source ledger

Each profile lists the kinds of evidence its claims are sorted into, so a ledger shows what a statement rests on:
Earth, source and dataset against scenario assumption against illustration; Science, measured data against stylised
mechanism; What If, what is held constant against what changes and the reference frame; Forgotten Worlds, artefact
evidence against reconstruction; Stories, edition, translation and adaptation; Mythology, tradition and edition, variants,
devotional retelling against documented history, specialist review.

## Starting a contract

`python3 -m eav.cli prove-init --root <title root> --prompt "<requirement>" --section <section id>` writes
`prove/contract-v1.json` as a draft. It holds the rubric with its floor, the default gates plus `c1` to `c7`, one
rejection criterion per common and section hard gate, one mandatory `reference` requirement per reference (its text is
"meets or exceeds reference <id> for: ..."; its procedure is the side-by-side reading with the verdicts BELOW,
COMPARABLE, EXCEEDS or INSUFFICIENT EVIDENCE), and the section id and the profiles file's version and sha256. Then add
the film's own audience, promise, requirements, scenes and budget, run `prove-check`, and freeze it. Without `--section`
nothing changes.

## What is not built

- **No per-section preview has been produced.** Nothing here shows that any section's standard has been met by a
  render; the profiles are specifications and tests of the contract, not results.
- **The rubric is uncalibrated.** The threshold and the floor are starting values with no scored films behind them.
- **The reference images are not in the repository.** A reviewer needs the source pages, and a still comparison covers
  still attributes only.
- Motion references, the playback of both compositions, and every release step stay with people: the verdict never
  satisfies the owner's gates.
