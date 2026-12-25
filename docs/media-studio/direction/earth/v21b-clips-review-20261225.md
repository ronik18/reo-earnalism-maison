# Earth version 6: independent review of the five v21b clips (25 December 2026)

Reviewer: an independent AI model sub-agent (Claude Sonnet 5.6) that made none of these clips. **I cannot watch in real
time or hear.** Judged from decoded frames: 12-frame sheets of each clip and of the shot it replaces (master v20,
`199c8c2a…`), full-size and 390 px stills, the cuts in and out, per-frame differences and, where stated, pixel
differences and the build scripts. My view of each picture was formed before I opened the maker's note. Nothing here is
a film acceptance, a rights clearance or a contract change.

## Verdicts

| Shot | Verdict | Clip sha256 |
|---|---|---|
| 30, Moon | **PASS** (needs new contract wording) | `fba08aa4b25a73a1a2d6613a37a311d34bb528909f1919d84ceab13b1343bd96` |
| 35, wind belts | **SEND BACK** | `4a5560d5fbb3864827b3a0774aa7b0730cf008096b922e72032811fcfc05b29d` |
| 41, Venus and Mercury | **SEND BACK** (caption only) | `91235324c9c8f4f3c353b4fd8778b671a15acbb3100c2595793f4cc21bb37458` |
| 34, inset box | **PASS** | `186447d8a3fb21dfa3f5a75ad9581c7bbe08e66980e2fdf863a54ebaa31acb5b` |
| 23, limb band | **PASS** (R02 to be judged again) | `f4bc4e5e1ffe0157aed8f29fcc36719dd9cce74ed14d0585b2ebf7779e84940b` |

## Checks common to all five

- File hashes match `master-v21b/inputs/picture-fixes.json`; frame counts match the v20 EDL (381, 208, 295, 156, 75).
- Motion: no jump, reversal or flicker found. Largest mean frame difference (8-bit, 480x270): shot 30 3.90 (the Moon
  sliding left, a smooth curve), 35 1.67 and 41 1.74 (opening fades), 34 0.97, 23 0.38. Old shots: 0.75, 0.49, 0.96,
  0.87, 0.52.
- No text enters the top-right emblem area. All words are complete. Main text reads at 390 px.
- Cuts: 30, 35 and 41 now open from near black with a short fade, where the old shots opened with the object present.
  After the bright composite (34 to 35) this is a brief dip; acceptable.

## Shot 30: PASS

- Clearly better: a large, real Moon replaces a flat grey disc; figures are far larger. Words and figures unchanged.
- Honest: near side the right way round; the shadow line moves the waning way; the day bar has 29 full cells and one half.
- Minor, not blocking: relief shading is exaggerated 1.6 times (outline unchanged); the night side is faintly lifted;
  the shadow crosses about 3.8 Earth days' worth in 16 s with no time-lapse note (no figure is claimed). "almost no
  air" sits very low and would be under a player's captions. Shot 32 still shows a small plain Moon.
- es07 as written ("plain disc") is **not met literally**. Its purpose (the Moon's day, range and lack of air as a sense
  of scale, no temperature picture) is met. es07 must_not_show: none seen.

## Shot 35: SEND BACK

The turn direction (west to east), the arrow, the words, the dimming and the streaks (fixed to the surface, no
arrowheads, so no wind direction) are all sound. The problem is the real geography under an abstract band pattern.

- The bands are the old nine stripes (edges at about 6, 20, 34 and 51 degrees). On a blank disc they named no place.
  On a real Earth headed "TODAY'S WIND BELTS" they read as a map of where the wind blows.
- That map is wrong: strong streaks lie on the equatorial calms and across about 20 to 34 degrees (the Sahara), while
  the heart of the trade winds (about 6 to 20) and of the westerlies (about 34 to 51: Europe, most of the United States,
  the North Atlantic) is drawn empty. "schematic" does not undo that.
- Moving the bands to their real places is not open: es08 forbids three bands to a hemisphere and edges at 30 or 60.

**Smallest fix:** in `shot35.py`, replace the day map with a featureless lit globe (no land, sea or coastline). Keep the
size, light, turn, bands, streaks, arrow, words and cues. This departs from the direction page's "real globe"; record
that. (The turn then shows mainly through the streaks and the arrow.)

## Shot 41: SEND BACK

- Clearly better: two large, real worlds replace two small discs; all card text is complete. Venus turns backwards and
  Mercury forwards, at about the right ratio of periods (measured). "sizes not to scale" covers the equal sizes.
- The orange of Venus is **simulated colour** (NASA's pages for PIA00255 and PIA00256 say the hues are simulated from
  Venera 13 and 14 images). "radar map of the surface" does not say so, and the old card claimed no such surface or
  colour. A lay viewer will take this as what Venus looks like.

**Smallest fix:** note line "Venus: radar map of the surface, simulated colour · sizes not to scale". While there, raise
it from baseline 1052 to about 1025 (it is inside the bottom 5 per cent of the frame). es09's card text is met.

## Shot 34: PASS

The half-empty box (V07) is gone: the box grows over about frames 92 to 101, before the second statement fades in, and
text never leaves it. Against `composite-master-v16/shot-34.mov`, pixels differ by more than 4 levels only inside the
box area, so the composite, its caption and the R04 picture are unchanged. es08 and R-E8 items on this shot are met.

## Shot 23: PASS

A modest but real improvement on W07. At the reviewed frame (62), columns with near-white limb pixels (all channels
220 or more) fall from 29.5 to 8.1 per cent, the rest being mostly at the Sun. The band reads blue-grey with its layers
kept; words and movement are unchanged. The earlier R02 judgement does not carry to this new picture. The maker's note
says shot 56 uses the same render and was not graded; I did not check it, but the two should match.

## Contract wording a new version would need (contract v14 not edited)

- **es07 must_show, the Moon item:** "The Moon as a globe rendered from NASA lunar data, not a photograph, lit from one
  side, its day line moving in the waning direction, with no temperature colour or map on it, with the day bar 'about
  29.5 Earth days' and the temperature bar '-178 C' to '+117 C' marked 'at the Moon's equator', with the caption 'almost
  no air'"
- **es08 must_show, the wind-belt item (for the fixed shot 35):** "The plain card 'Today's wind belts' with a
  featureless lit globe (no land, sea or other geography) carrying unlabelled latitude bands tagged 'schematic', in the
  same evenly spaced pattern, streaks with no arrowhead and no drift of their own allowed, and a turn arrow labelled
  'the planet's turning', then the bands dimmed but still visible and the line 'change the rotation and the pattern
  changes'"

## New credit and rights rows

- es15 requires the end-card lines word for word, so a new line also needs the new contract version. Proposed: "Moon:
  NASA's Scientific Visualization Studio. Venus: NASA/JPL (Magellan radar, simulated colour). Mercury: NASA/Johns
  Hopkins University Applied Physics Laboratory/Carnegie Institution of Washington." The Earth map is under the existing
  "Maps:" line.
- The five new inputs (two Moon files, two Venus, one Mercury) have **no row** in `rights/assets.json`; R-E1 and R-E2
  need them, with NASA's terms checked, before a master.

Sources for the credits and the simulated colour (seen as search summaries, not full pages):
[SVS 4720](https://svs.gsfc.nasa.gov/4720), [PIA00255](https://webarchive.library.unt.edu/eot2008/20090830235651/http://photojournal.jpl.nasa.gov/catalog/PIA00255),
[PIA00256](https://photojournal.jpl.nasa.gov/catalog/PIA00256), [PIA15063](https://photojournal.jpl.nasa.gov/catalog/PIA15063).

## Second round: the re-rendered shots 35 and 41 (25 December 2026)

Same reviewer, same limits: **I cannot watch in real time or hear.** New 12-frame sheets, full-size and 390 px stills,
frame differences and the build scripts. The first round above is kept as written; these verdicts replace its two
SEND BACKs for the new files only.

| Shot | Verdict | Clip sha256 |
|---|---|---|
| 35, wind belts | **PASS** (needs the es08 wording above) | `480b1a58638dbdbeb76ef87536b2ead676840d40becf45f92fbf79d728f9a194` |
| 41, Venus and Mercury | **PASS** | `2b343f63b0f3b00b505cae1db9bc6ceadc1cc7017eb4d46f60d6b91a35b58354` |

**Shot 35.** The globe has no land, sea or coastline, so the bands name no place and the wrong wind map is gone. The nine
bands, streaks without arrowheads or drift of their own, turn arrow, words, dimming and "schematic" tag are kept; all
text is complete and reads at 390 px, with nothing under the emblem. No jump or flicker (largest mean frame difference
2.06 in the opening fade, 0.27 after frame 30). es08 must_not_show: none seen; "plain disc" is still not met literally.
The gain over the old shot is modest: it is lit, turns and has flow texture, but it is still a banded ball, which the v6
direction page says to avoid. Root should record that trade-off.

**Shot 41.** The note now reads "Venus: radar map of the surface, simulated colour · sizes not to scale", complete and
clear of the other text. The layout moved up and the globes are slightly smaller; the top of each clears the case tag by
a small margin. No jump or flicker (largest 1.63 in the opening fade, 0.69 after frame 30). es09 card text is met.

Still open before a master, as above: the new contract version (es07, es08, the es15 credit line) and the rights rows
for the new NASA files (now used by shots 30 and 41; shot 35 no longer uses the Earth day map).

## Third round: shot 41 redrawn without third-party images (25 December 2026)

Same reviewer, same limits: **I cannot watch in real time or hear.** Judged from decoded frames beside master v20 (review
version 5), full-size and 390 px stills, the cuts, frame differences and the build script.

| Shot | Verdict | Clip sha256 |
|---|---|---|
| 41, Venus and Mercury | **PASS** | `772b4c8060e9e8f970b2cb396c4a99d3a0205b9e0d5c4c699b13258c63768466` |

- **Honest.** Flat tones, outline rings, stepped light and the note "drawings · sizes not to scale": neither globe reads
  as a photograph. Stills rendered from `shot41.py` match the clip (mean difference about 1.4 levels, encoding) and no
  media file is opened while drawing. Venus turns backwards (29 px left over 274 frames; 31 expected) and Mercury
  forwards (14 px right over 34 frames; 16 expected). Names, 243, 59 and both field lines agree with captions 83 to 85.
- **Legible.** All text is complete and clear of the globes. At 390 px the smallest capitals are about 7 px ("turns once
  in") and 6.5 px (note). The top of each globe clears the case tag by only a few pixels. Nothing is under the emblem.
- **Cuts.** In from shot 40: the card starts almost empty and fills within 8 frames. Out to shot 42: the case tag holds
  its place.
- **Motion.** Largest mean frame difference 2.89 (opening fade), 0.82 after frame 30; no identical frames over the whole
  picture. At frame 250, the encoder's keyframe, Venus refreshes in one small step (0.43 against a usual 0.01; at most
  17 levels).
- **Contract es09.** Both card strings and the tag are as required; no must_not_show item seen.
- **Against version 5.** Better: large worlds with their own surfaces replace two small shaded dots. The type is smaller
  than in version 5 and still reads.

Not blockers, for root to know: the banded Venus can look like a gas giant, and the v6 direction page says to avoid
striped balls; its turn is so slow (about 1.5 px a second, true to the ratio) that the opposite direction is hard to see;
Mercury has a few straight-edged flat patches; "weaker than ours" appears about 1.7 s before it is spoken, where version 5
added it later (optional fix: fade those words in near frame 266); the direction page asks for code-made surfaces to be
labelled "schematic", and the note says "drawings" instead, which means the same to a viewer.

**This round supersedes, above:** shot 41 uses no NASA file, so the Venus and Mercury parts of the proposed credit line
and of the rights-row gap no longer apply. Only shot 30's two Moon maps are new third-party inputs; their rows now exist
(`v6-rights-20261225.md`, named reviews HOLD). Still open before a master: the new contract version (es07, es08, the es15
Moon credit line).

## Rows for the build

Each clip below is one I judged at this hash (23, 30 and 34 in the first round, 35 in the second, 41 in the third); each
file and its entry in `master-v21b/inputs/picture-fixes.json` were checked against it again. A clip acceptance only, with
the conditions written above (contract wording for 30 and 35; R02 to be judged again for 23): not a film acceptance.

| Shot | Clip sha256 | Verdict |
|---|---|---|
| 23 | f4bc4e5e1ffe0157aed8f29fcc36719dd9cce74ed14d0585b2ebf7779e84940b | ACCEPT AS CLIP |
| 30 | fba08aa4b25a73a1a2d6613a37a311d34bb528909f1919d84ceab13b1343bd96 | ACCEPT AS CLIP |
| 34 | 186447d8a3fb21dfa3f5a75ad9581c7bbe08e66980e2fdf863a54ebaa31acb5b | ACCEPT AS CLIP |
| 35 | 480b1a58638dbdbeb76ef87536b2ead676840d40becf45f92fbf79d728f9a194 | ACCEPT AS CLIP |
| 41 | 772b4c8060e9e8f970b2cb396c4a99d3a0205b9e0d5c4c699b13258c63768466 | ACCEPT AS CLIP |
