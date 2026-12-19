# Independent review of `script-v7-proposed.md` and the PASS 8 additions (17 December 2026)

Reviewer: independent session, no part in writing v6, v7 or the audit. Files edited: none except this one. Rule applied: every narrated sentence is S, D, P or M, otherwise cut or reworded.

## Verdict

ACCEPT WITH FIXES: 0 high, 3 medium, 6 low. The physics (A2.19, A2.20) holds. The fixes are one internal contradiction, one implied unsupported prediction and one tag error.

## Checker

`python3 check-script-v7.py` (also with `-I`): exit code 0, "spoken words: 1376", tagged sentences 74, factual 51, meta 20, unknown 3, class S 15 / D 22 / P 12 / M 2, "problems: none". `diff check-script-v6.py check-script-v7.py` shows only the file name and docstring changed, as claimed. The checker proves digit and tag mechanics only.

## 1. Changes C1 to C11

| # | Verdict | Reason |
|---|---|---|
| C1 "could have eased" | AGREE | Rows F-10.4, F-10.6, F-10.3 support "can flow" and "could"; "would have" asserted a pace none gives. Natural English. Consistent with the 22-hour sentence before it. |
| C2 line 39 | AGREE WITH FIX (low, L1) | The conditional is honest, but "slowly enough for rock to flow" reads as if rock might not flow, which contradicts line 38 ("rock in Earth's mantle can flow"). What F-10.3 says is that the solid Earth keeps "in step". Fix: "If the spin faded slowly enough for the rock to keep pace, the rock would round out along with the sea." It is circular but says so, and no new word is added. |
| C3 line 107 | AGREE WITH FIX (low, L1) | Same wording as C2: "If the spin faded slowly enough for the rock to keep pace, the rock would round out along with the sea, and only a faster collapse would send water toward the poles." "Faster collapse" then means faster than the rock can keep pace, which matches line 40. |
| C4 line 52 | AGREE | Rerun and independently reproduced (section 3). "So almost everywhere it would rise in the west" is natural. Tag A2.20 added correctly. |
| C5 line 108 | AGREE | The retag to F-36, A2.19, P-03 is right: P-07 supports the direction only through a Wikipedia passage whose own text weakens the "slow" reading. "Spin Earth back up" is consistent with "spin Earth up" in line 88. |
| C6 line 88 | AGREE WITH FIX (medium, M1 and M3) | Dropping "slightly", "slowly", "nudge" is right. Two defects remain, below. |
| C7 line 57 | AGREE | "A real example of a long day" claims no ranking. Mercury's (175.9 d) and Venus's solar days are closer to a year, so the old "closest" was a comparison no page makes. Reads fine. |
| C8 line 58 | AGREE WITH FIX (medium, M2) | See M2. |
| C9 line 76 | AGREE | I re-opened NASA Venus (F-20.2): "does not have its own internally generated magnetic field". The cut clause rested only on Wikipedia (F-20.4), which leans the other way. The Mercury sentence after it still balances the pair. |
| C10 line 99 | AGREE | "Total energy supply by fuel in 2024" is the table label (F-28.2). The 592.22 EJ is the six-line sum, which is our arithmetic (A2.8, class D). Low option (L6): "equals 360 million years of the world's total energy supply at the 2024 rate" reads less clipped. |
| C11 line 87 tag | AGREE | F-22.6 is the opened primary statement that ocean tides brake the spin. |

## 2. A2.19 and the Phobos comparison

First principles, done before rerunning. A moon that orbits faster than the ground turns (here the ground does not turn) passes the tidal bulge. Dissipation makes the bulge respond late, so it sits behind the Moon along the orbit. The near bulge is the closer lump and is behind the Moon, so its pull on the Moon has a backward component. The Moon loses orbital angular momentum, and since a circular orbit's angular momentum grows with radius, the orbit shrinks. The equal and opposite torque on the planet is along the orbital sense, which is eastward, so the spin increases. With the bulge ahead (today's Earth), every sign reverses, so the Moon gains energy and recedes. That matches the observed 3.8 cm a year.

Rerun: the A2.19 code gives torque on the Moon negative and on the Earth equal and positive for a bulge behind the Moon, reversed for a bulge ahead. It agrees with the reasoning above. L_orb 2.858e34 against L_spin 5.861e33 reproduces.

Source check: I downloaded arXiv 2504.10941 (the arXiv version I fetched is v1, 15 April 2025) and read the text. It contains: "orbits shrink (a decreases) if Ωo > Ωs (P < Ps and Ωs consequently increases…" and "expand (a increases) if Ωo < Ωs … the Earth-Moon system"; "Tidal evolution of Ωs or a will not occur … if Ωo = Ωs"; "dissipation of tidal energy causing the bulge to 'lag' behind the companion"; and the three-quarters merger criterion in section 1.5. So F-36 says what the row claims. The chapter has no Phobos text (searched). Its sign-rule example is "hot Jupiters orbiting slowly rotating stars", which is the same sign rule and not a rocky planet with oceans. That is fine for class P with no magnitude.

Is "would pull it inward and begin to spin Earth up" supported? Yes for the sign, and for "begin", since no rate is given. One precision point (L2): the bulge pulls the Moon backward along its path. The inward motion is the consequence. The sentence compresses this without being false.

The Phobos comparison, as worded, claims more than F-37. NASA (re-opened) says only: "It orbits Mars three times a day"; "It's nearing Mars at a rate of six feet (1.8 meters) every hundred years"; "on a collision course". "The way Phobos is nearing Mars" attaches to the whole clause and tells a listener the mechanism is the same. The NASA page gives no mechanism. The mechanism is in Wikipedia P-07 (I re-opened it: "they orbit their planet faster than the planet rotates … tidal bulges … lag behind the moon … The planet's rotation also speeds up slightly"). The v7 tag for line 88 lists F-22.5 and not P-07 or F-37. See M3.

A2.19 side points (low, L5): step (8) says the Moon holds 83 per cent of the pair's angular momentum using today's spin. In case three the spin is zero, so the orbital share is 100 per cent, which is still above the 75 per cent limit. The check lands the right way but is stated for the wrong system. It is not spoken.

## 3. A2.20 and "almost everywhere"

Independent check (my own code, `geo.py` in the scratchpad: Sun on the ecliptic with eastward drift, a fixed place vector, find the negative-to-positive crossings of Sun·n, azimuth of each rise). Every latitude from 0 to 66 degrees gives all rises in the western half (azimuth 247 to 293 at the equator, 217 to 323 at 60, 192 to 348 at 66). At 67, 75 and 89 degrees some longitudes rise in the eastern half or on the north–south line. This reproduces A2.20: threshold 90 minus 23.44 = 66.56 degrees. I also reran the register code: it prints the same table and the 97.9 per cent area share.

"Almost everywhere" is the right qualifier. A strict "everywhere" is false poleward of 66.56 degrees. "Almost" costs 2 words and no new magnitude is spoken.

The script nowhere else implies "everywhere" for the sunrise direction. Lines 52 and 108 are both qualified. Line 54 ("Almost anywhere you stood, the Sun would be up for about half the year") is also qualified, which is correct: it fails only at the ecliptic-pole point (about 66.56 degrees N, one longitude), where the Sun sits on the horizon all year. Two caveats the narration does not mention but need not: "in the west" means the western half of the horizon (at 60 degrees latitude a rise can be south-west at 217 degrees), and the geometry ignores refraction and the Sun's disc. Visual note: `direction-manifest-v2-proposed.md` rows 20, 21 and 44 already carry the qualifier.

## 4. Whole-script read as a listener

NOT READY or at fault:

- M1 (medium), contradiction. Line 103: "On a stopped Earth the bulges would stay lined up with the Moon". Line 106: "the tides it raises, trailing behind it". These cannot both be heard as true. The reconciliation is physical (the equilibrium tide is aligned, friction adds a lag), but the script never says so, and the manifest row 37 draws the trailing bulge. Fix line 88 (and keep line 85 mild): line 85 "the bulges would follow the Moon" (from "would stay lined up with"); line 88 "...so friction would make the tides it raises trail behind it, and they would drag it inward and begin to spin Earth up, the way Phobos is nearing Mars." F-36 supports "dissipation causing the bulge to lag". "Friction" is the plain word for it, so it adds no new claim.
- M2 (medium). Line 76 (v7): "Unlike the Moon, Earth has an atmosphere today, and our question leaves its gravity alone." The first clause is S (F-38, F-15.2). The second clause is a statement about the question. Placed straight after "almost no air", it invites "so Earth keeps its air", which is exactly the unsourced retention prediction the audit removed from v6 ("since we leave gravity alone"). Its only function is the implication. Fix: "Unlike the Moon, Earth has an atmosphere today." (-7 words, about 1,369 total, still in the 1,300 to 1,400 range). Also the next sentence now opens "But its day would be about twelve times as long as the Moon's." The "but" no longer contrasts anything (low, L3). Use "And its day would be about twelve times as long as the Moon's." The checker pattern "about twelve times as long" still matches.
- M3 (medium), tags. Line 88 cites F-22.5. The audit itself records F-22.5's claim cell as defective ("synchronous radius", "spirals inward when faster"; not on the NASA page). The correct new row F-37 is not cited anywhere in v7 (`grep` shows F-37 only in the header line). The Phobos mechanism rests on P-07, which was dropped from the tag. Fix tag: `[F-36, A2.19, P-03, F-15.3, F-37, P-07, P]`. If the owner prefers to keep the mechanism out, cut the clause "the way Phobos is nearing Mars". Either is acceptable under the rule, but the tag must match the claim.
- L1: C2 and C3 wording (above).
- L2: "pull it inward" (above). Optional: "drag it inward".
- L3: the "But" connector (above).
- L4: line 30 and line 124, "would hand some of it back to the ground". P-03 gives conservation of the total only. Return of spin to the ground needs coupling (friction, core–mantle). The step is plausible and carries no magnitude, so I leave it as P but mark it a soft one. Unchanged from v6.
- L5: A2.19 step (8) scoping (above).
- L6: C10 phrasing, plus two small doc errors: the v7 change-list header says "two tag-only changes" and lists one (C11). Also line 65 "NOAA's textbook picture, with the equator heated as today, is…" blends the narrator's scope into NOAA's attribution (the audit already notes this).

Contradictions between sections, besides M1: none. Case labels agree with the question statement. Line 115's end state ("a day matched a lengthened month") is consistent with F-36 and does not conflict with case three.

Numbers spoken without a D or S tag: none found. I read every digit and number word. All appear in sentences tagged S, D or M. "Three cases" and "forty-five degrees" sit in meta or D sentences. The three `[unknown]` sentences are at the cap of three.

## What I could not open or verify

- https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html (F-38): my fetch returned no HTTP response (code 000); not re-opened. F-38 supports only "Earth has an atmosphere", which no one disputes. The Moon fact sheet (F-15.2) was also not re-opened by me.
- Wikipedia Equatorial bulge (F-10.3), NASA mantle page (F-10.6), NOAA pages, the Energy Institute table, and the Venus-dynamo study behind F-20.4: not opened by me. The register and audit stand for those.
- arXiv: I opened the PDF text at arxiv.org and checked the quoted sentences. I did not check the register's "21 pages, sha256 55719ab8…" (my copy's text runs to about 1,550 lines, and `file` reported 6 pages for the PDF container). The quoted sentences match.
- A2.19's magnitudes and A2.8's sum I reran or accepted from the register only where stated above.

## Findings by severity

- High: 0.
- Medium: 3 (M1 aligned-versus-trailing contradiction; M2 implied air-retention prediction in line 76 plus "but" connector; M3 line 88 tag cites a defective row F-22.5, leaves F-37 unused, and drops P-07 on which the Phobos mechanism rests).
- Low: 6 (L1 to L6).

Path: /home/user/reo-earnalism-maison/docs/media-studio/flagship/earth-stops/review-v7.md
