# Independent read of earth-stops contract v15 (draft), 25 December 2026

Reviewer: a Claude Sonnet 5.6 subagent that wrote neither the draft nor any clip, card or rights row. An AI model's read,
not the owner's and not a lawyer's. No paid or network call; no contract edited; no file written in the repository but
this one.

Checked: a field-by-field walk of `contract-v14.json` against `contract-v15.json`; the tool's own digest; rows elsewhere
in v15 that touch the same pictures and credits; the v21a, v21b and v21c clip reviews; the Moon, cloud, ice and night
lights rows of `rights/assets.json`; description v10's cloud credit; still frames of shots 30, 35 (two), 54, 55 and 65.

Not checked: nothing was watched in real time or heard; no whole master; the estimate's removal was not re-traced shot by
shot (v21c's trace is relied on, plus a search of the v21 media manifests and edit list for the two estimate hashes, which
found none); no licence page was re-read.

Files: v14 file sha256 `b95982c018e1f904b84f45056653240614f0ff24a5fadc546fad9cea67f40b51`, frozen digest `88448381a8a3…`
(recomputed, equal, and named in v15's `supersedes`). v15 file sha256
`02bfc9ccff6337a53e888275ddf4e5763096cc4526d3c37fa1b0b58990e8ea4b`, tool digest
`bc7f7ad4fe4fdb1b52a1bafb1cf7ea4636cc6da4f6adaad2418b04ba08f57b9f` (as expected).

## 1. What changed

Only: `version`; `frozen` removed; `supersedes`; and one `must_show` line each in es07, es08, es13 and es15. Pass mark,
dimension floors, requirements, rejection criteria, gates, budget, notes and every `must_not_show` are identical.

## 2. The four rows

- **es07.** Testable and truthful; frame agrees (waning side dark, no temperature colour). "Not a photograph" is tested
  from the clip's provenance: no on-screen string says it. Forgives: a photograph-like rendered Moon in place of a plain
  disc, with no label of its own (only the end card's "Views rendered by Earnalism."); relief shading exaggerated 1.6
  times and an accelerated day line, neither stated on screen (both noted as minor by the v21b review). No figure or
  claim changes, and nothing calls it a photograph.
- **es08.** Testable and truthful. Forgives: a lit, turning, banded globe with flow streaks in place of a flat disc. No
  geography, arrowhead or own drift, "schematic" and "Today" kept, so it names no place and reads as a diagram.
- **es13.** Testable. Forgives: the backing card on Case 1. Case tag and content are unchanged.
- **es15.** The five credit strings match the card (shot 65, `44001a9c…`) word for word.

No rights credit that a used asset needs is lost by these rows, and no legibility requirement changes.

## 3. es15 against what the film uses

Dropping the "Some clouds estimated" line is right: it credited the 8192 estimate, whose rights row was removed as unused.
The Moon maps line matches the two Moon rows' attribution. The 2048 Blue Marble cloud map is still used; the card covers
it under "Maps: NASA Visible Earth and NASA Earth Observatory.", and its full authors' credit is in description v10. That
description line must stay.

## 4. Findings (none blocks)

1. **es13, Case 2 (low).** The next item still reads "The panel 'Case 2: a slow fade'", and shot 55 has no backing card
   either. The v21a review asked for both items to be reworded. Read "panel" there as the tagged group, as that review
   did for shot 54; "no backing card is needed" in the Case 1 item must not be read as requiring one for Case 2.
2. **es15, night lights (low, unchanged from v14).** The card also carries a night lights credit, the film uses that map,
   and the row does not list the line. R-E2 ("its attribution is applied") still requires it.
3. **es08 wording (low).** "The same evenly spaced pattern" refers back to v14; read it as "evenly spaced".
4. **Outside the contract.** `rights/disclosure.json`'s `on_screen_end_card_v7` block still lists the old cloud line and
   not the new card; bring it up to date before a release gate reads it.

Nothing here is acceptance of the film, rights clearance or permission to publish.

Verdict: FREEZE
