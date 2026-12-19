# Script clearance record v3: "What Would Happen If Earth Stopped Rotating?" (script v7.5)

Written 18 December 2026 by the narration worker for the coordinator. Script cleared: `docs/media-studio/flagship/earth-stops/script-v7.5.md`,
sha256 `838090f17562e84c35b84ff72f046a429addbc916101b7fa782b798d28d06b50` (computed at writing). It is `script-v7.4.md` with one word added
(change C37, sentence S43). `script-clearance-v1.md` and `script-clearance-v2.md` (for v7.4, sha256 `a667b3a8529c...`) are kept unchanged as
history. Machine-readable copy: `script-clearance.json` beside this file, rewritten for v7.5.

This is not legal advice. It gives no worldwide clearance and no guarantee for any region. Editorial approval, factual verification, originality,
ownership and legal release stay five separate decisions. Each is PASS, HOLD or FAIL on evidence. The owner's authorization of 18 December 2026
(section 3) turns no HOLD into a PASS; it settles two stated points and leaves the rest to evidence.

## 1. The five decisions

| decision | v2 (v7.4) | v3 (v7.5) | why, in one line |
|---|---|---|---|
| Editorial approval | HOLD | HOLD | C37 is the owner's own wording ("I approve adding the scientifically appropriate qualifier "partly" to the S43 narration", section G item 1); the one open item is v2's C21 punctuation confirmation |
| Factual verification | HOLD | PASS | 53 factual sentences: 53 SUPPORTED, 0 PARTLY, 0 UNSUPPORTED, 0 WRONG; S43 moved to SUPPORTED on `review-s43-20261218.md`, S64 on Codex's primary-source receipt (section 2a). Binds this exact script hash; a later wording change reopens it |
| Originality | HOLD | HOLD | one word added inside S43 cannot lengthen a shared run; v2's runs are not re-computed by a reader for v7.5; popular treatments still not compared |
| Ownership | HOLD | HOLD | the owner's authorization (section 3) settles commissioning and authority to use; authorship and copyright subsistence of machine-drafted text stay a lawyer's question |
| Legal release (IN, US, GB, SG, PH, TH) | HOLD in all six | HOLD in all six | no violation found; territories, third-party text findings and NOAA's identification clause need evidence |

## 2. What changed against v2

- S43 (C37): "Today's broad wind belts get their shape partly from the planet's turning, so change the rotation and the pattern changes."
  Tags unchanged: F-17.4, F-17.5, F-17.6, P-04, class P. Spoken words 1,358 to 1,359; the checker (`check-script-v7.5.py`) exits 0.
- The independent read of 18 December (`review-s43-20261218.md`, filed by the coordinator; the writer of this record did not grade the wording)
  returns SUPPORTED with no wording change: every NOAA row names rotation together with another cause (F-17.5 "Atmospheric circulation and the
  Coriolis effect", F-17.6 "in combination with an area of high pressure"), and "partly" matches that. This closes v2's open item "S43 PARTLY".
- Note for the register, not a sentence change: the written step of P-04 in `sources.md` still leans on F-17.2 and F-17.3, which S43 no longer
  cites (the reader's note). `sources.md` was not edited here.
- Narration: only passage 7 (the passage holding S43) was made again (take `p07-t03`, one generation); the other eleven takes are unchanged.
  Both local recognisers hear every word of it; the meters are inside their limits; see `voice/narration-verification.json`. No validated
  Gemini panel model has heard the new take (section 4 of that file). Captions v5, timing v5 and the narration master v5 follow script v7.5.

## 2a. S64 and the receipt (update of 04:10 UTC)

Evidence: Codex's receipt, branch `origin/codex/earth-support-20261217`, commit `75b61e88`, path
`production/audiovisual/earth-stops-second-host/primary-science-evidence-20261218.json`, blob sha256
`8016d6b17281b034c65ca70476093f45287bd2251ddc066e2eebc2678795e136` (7,718 bytes; not copied into this branch). It reads the Energy Institute
Statistical Review of World Energy 2025 (74th edition) as distributed by its coauthor KPMG (PDF sha256 `5f7783c0262fa2186e772a51a4a1efeb2cad1c653da8b3bfb5f6a003888a2822`):
Total World 2024 = 592.22 EJ (printed p. 13), six fuel lines on printed p. 14, method on printed p. 69 (total energy supply, physical energy content).
My arithmetic: the six lines sum to 592.22 EJ; 2.137e29 J / 592.22e18 J = 3.608e8 years (my own recomputation from standard constants: 2.1368e29 J,
3.608e8 years), so "roughly 360 million years" holds. The v7.5 sentence says "the world's total energy supply at the 2024 rate", which is the report's own
measure and claims neither electricity nor useful energy. Result: S64 SUPPORTED. Caveats: the Institute's own host returned 403 (the PDF is its coauthor's
copy; byte identity with the original is not asserted); the energy figure is the script's own rigid-body derivation (class D).
The same receipt carries corrected primary receipts for S11 (fastest wind speed listed by NASA, 100 m/s, ratio 4.65) and S46 (rotation plus core, qualitative):
recorded as additional evidence for those rows, both already SUPPORTED.

Decisions that change: factual verification only (HOLD to PASS), because every factual sentence is now SUPPORTED. The other four stay HOLD: editorial
approval (C21 confirmation open), originality (popular treatments, v7.5 runs not re-computed), ownership (authorship and the API-key question) and legal
release (territories, NOAA clause).

## 3. The owner's script authorization (18 December 2026, `OWNER_AMENDMENTS_20261218.md` section G item 2), in the owner's words

"I confirm that Earnalism has commissioned and directed the development of the Earth flagship script through its AI-assisted production workflow.
I authorize its continued development, adaptation, narration, production and commercial use on behalf of Earnalism, subject to independently
verified rights and compliance. This is authorization to proceed, not an unsupported declaration of exclusive copyright ownership or automatic
worldwide legal clearance."

Settled by it:
1. The commissioning and direction of the script by Earnalism (a statement of fact by the owner that the title's decisions agree with).
2. The authority of Earnalism's production to continue developing, adapt, narrate, produce and commercially use the script, on the owner's own
   condition ("subject to independently verified rights and compliance").

Still needing evidence (each stays HOLD until it has it):
- Territories: official copyright and content-rule sources for IN, SG, PH and TH (not opened in v2); GB and US law is open and unsettled for
  largely machine-drafted text.
- Third-party text findings: popular treatments of the same question compared with the script.
- NOAA's identification clause for the description (a lawyer's question; fail-closed fallback in v2).
- Whether any production session used an API key or console rather than the personal plan (v2 section 6).
- Region rules on synthetic-content disclosure, and the reader's re-computation of shared runs for v7.5.

Nothing here is a statement that Earnalism holds exclusive copyright, and nothing here clears the film in any region.
