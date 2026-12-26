# Kabuliwala: finishing pack (24 December 2026)

**Release decision: HOLD. There is no film.** Narration exists in both languages; there is no accepted picture,
no shot plan, no music and no master. Nothing here is a review, a rights clearance or a permission to publish.
Picture generation belongs to another session; this folder only reads its records.

## Inventory

| Part | Bengali (`kabuliwala`) | English (`kabuliwala-en`) | State |
|---|---|---|---|
| Source text and rights file | 69 paragraphs, public domain, six regions | 69 paragraphs, AI translation, six regions | Rights files written on the owner's words (12 Dec). No lawyer |
| Narration | 176 units, score 80.1, 23:19 | 190 units, score 92.1, 23:37 | Rebuilt today byte-identical to the recorded mixes. -18.4 LUFS. Full listen **not recorded** |
| Reference pictures | 18 subjects, **0 frozen** | reuses the Bengali pictures | 132 candidates reviewed, each has an open defect. Masked round 2 queued |
| Shot plan, stills, clips | none | none | MISSING |
| Music, ambience, effects | none (VCSL route proposed) | none | MISSING |
| Film master | none | none | MISSING |
| Captions | 302 cues, review-mix timeline | 319 cues, review-mix timeline | Draft. Make again on the film timeline |
| Title, description, credits, disclosure | drafted | drafted | `publishing.md`; needs owner and native check |
| Thumbnail | 3 concepts | same | Needs an accepted picture |
| End sequence | plan; logo video exists | same | Glimpse title and footage not chosen |
| Animatic (slates and narration, no pictures) | 23:19 | 23:37 | `animatic/.media.json`, private store |

Partial acceptances on record: the owner accepted two flagged lines (f01s001-002, f01s017-003) and two pause spots
of the Bengali mix (14 and 15 Dec). The 12 December FLUX anchor picks belong to the old route and are superseded.

## Missing, per subject and scene

- `reference-inventory.csv`: for each of the 18 subjects, the candidates reviewed, how many have no high defect, and
  the one with the fewest open defects with those defects listed.
  - 13 subjects have at least one candidate with no high defect (medium or low defects remain).
  - 5 have none: `anchor-rahamat-default`, `plate-lane-day`, `plate-lane-winter`, `plate-pass-vision-day`,
    `plate-street-door-day`. These need new pictures by a changed method.
- `edit-map.csv`: all 28 scenes with paragraphs, Bengali and English in and out times, place, mood, the references
  each scene needs and the figures with no sheet (caravan, lane boys, wedding household, shehnai players). Every
  scene reads `MISSING`. The English film has 34 narration scenes, so cut it by **paragraph** times from this map.

## Exact next actions

### Generation owner (the other session)

1. **Time limit:** `edit-kabuliwala-maskfix-round2-20261223` is "waiting for Colab"; its signed links expire
   **24 Dec 20:57 UTC**. Run and collect it, or re-sign (no GPU spend). Then an independent canon review.
2. Put one sitting to the owner: the 18 best candidates with their defects (`reference-inventory.csv`, updated with
   round 2), to freeze or reject. Thakurda's sheets were frozen this way, with listed defects.
3. Remake the subjects with no usable candidate by a different method, not more seeds.
4. After freeze: shot plan from `edit-map.csv` (no spend), `film-estimate`, owner's cap decision, stills, clips.
5. After the owner records the narration approval: `scene-voice`, VCSL score, assembly, captions from `eav` on the
   film timeline, English cut by paragraph, then full-master review by someone who did not assemble it.

### Owner

1. Listen to both review mixes in full and record the approval in `docs/OWNER_TASKS.md`, naming the job and take
   digest: Bengali `narration-elevenlabs-b4986301` / `987c90dc3804`; English `narration-elevenlabs-9d3c32c4` /
   `9e9e8df059bd`. `scene-voice` refuses without it.
2. Picture route: freeze best candidates with defects, or pay for more rounds. Also Mini-bride framing (every
   candidate cut at the thighs) and Rahamat's bag on the wrong side (`review/maskfix-plan-20261223.md`).
3. Raise the title's Colab cap (below) or choose a smaller film.
4. Name the film that the end sequence previews after this one.

### Others

- **Native Bengali reader:** hear the Bengali mix; check the ten source-text points in
  `production/audiovisual/kabuliwala/preproduction/audiobook.md` section 6; check the Bengali wording in `publishing.md`.
- **Human editor:** review the AI translation (required by its clearance record; passages listed in
  `docs/ENGLISH_EDITIONS_STATUS.md`).
- **Lawyer or rights owner:** the items marked HOLD in `rights-checklist.md`.

## Cost of the missing pictures (rough estimate, not a quote)

Spent or reserved so far: 40.46 of the title's 60 CU Colab cap (34.68 CU of sheet rounds, 5.78 CU reserved for round
2) and about US$0.50 on RunPod. **19.54 CU is left under the cap.** No balance was read.

| Step | Basis | Estimate |
|---|---|---|
| Finish references after round 2 | logged: 30 sheet candidates cost 6.06 CU; 6 masked candidates were forecast 5.78 CU | about 10-25 CU |
| Shot stills, about 340 shots, 2-3 candidates | about 70 s a candidate, 12.4 CU an hour (16 Dec masked edits; shot count scaled from Thakurda) | about 165-245 CU |
| Motion clips, 8 key beats, 2 takes | `rates.json` `film_clips`, A100 | about 10-20 CU |
| Score | VCSL, local | 0 |
| Narration | approved takes reused; optional welcome line about 250 ElevenLabs credits per language | 0 to 500 credits |
| **Total still needed** | | **about 185-290 CU**, against 19.54 CU of headroom |

A smaller film (about 150 shots with slow camera moves, fewer clips) would need roughly 90-150 CU: still above the cap.
The 12 December `preproduction/estimate.md` (about US$8.30 on Modal) priced the old route and no longer applies.

## Rebuild

`python build_prep.py` rewrites the captions and `edit-map.csv` from the records and `timing/`. The timing files came
from `bundle-audio --review` run on a scratch copy; both mixes matched the recorded sha256 (`fb15a34b…`, `24eb1167…`).
Sync is checked by signal only: every unit starts within 0.3 s of a quiet point. **Sound and captions in real time: UNTESTED.**
