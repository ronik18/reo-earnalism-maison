# Advisory convergence check: reference row R-ref-R04 on MV-3 frames 1-216

Filed by root from the reviewer's text, with the reference's own figures and the private source's file details replaced by words; nothing else changed.

Status: ADVISORY. Accepts nothing; not the contract's record. Independent reviewer; made none of the material.
Material: MV-3 frames 1-216 (2560x1440 PNG) read in memory from the four batch tars; frame PNG sha256 prefixes
f1 a10a4fd7, f54 24c9fd9d, f108 56db049f, f156 fc7dfb23, f162 38d6a131, f216 4279c7b6.
Framings judged at 1920x1080 delivery: whole frame (shots 59, 61, and shot 64's end), a 1.08 centre crop (shot 64's start),
an upper-left 1.15 crop (shot 37; the plan names no exact crop, so this is an assumption), and 390 px copies.

## Part A: still attributes (measures re-run on the reference first)

The reference's own figures are held privately with the reviewer's notes; the table gives MV-3's figures and how each stands beside the reference.

| Measure | MV-3 f1-f216, whole frame at 1920 | Beside the reference |
|---|---|---|
| White-cloud share of disc | 27.1 -> 18.5 % (thresholds sat<0.12, Y>0.55) | not like for like: the reference's whites are tinted |
| Clipped share (any channel >=254) | 0 % | lower than the reference |
| Cloud-white luminance p50 / p95 | 0.65-0.68 / 0.76-0.77 | dimmer than the reference |
| Disc luminance median | 0.38-0.45 | darker than the reference |
| Edge rise 75->155, px (median/p25/p75) | 4 / 3 / 6-7 at 1920; 3 / 2 / 4 when reduced to the reference's size | equal at the reference's size (median and lower quartile the same, upper quartile tighter) |
| Ocean RGB | about (27, 45, 62) slate | the reference's ocean is a deeper navy |

Crops for shots 37 and 64 give the same figures (edge rise 4-5 / 3 / 7). No blobbing or combing seen at 1920 or 390.

| Attribute | Verdict | Deciding evidence |
|---|---|---|
| Global cloud patterns | COMPARABLE | ITCZ band, mid-latitude frontal arcs and open/closed cells over the Atlantic read as real global structure at 1920 and at 390. |
| Planetary staging | COMPARABLE | Full disc, 92 % of frame height, centred, black surround, terminator on the right; same staging at every framing in the plan. |
| Separate layers | COMPARABLE (narrow) | Cloud reads as its own translucent layer over land and sea (thin edges show ground through); cloud shadows, though enabled in the spec, are not resolvable at delivery size. Equal to the reference's evidence, not more. |
| Consistent cloud morphology | COMPARABLE | Edge rise at the reference's size equals the reference; at native size the texture is soft (about 2 px per texel at the disc centre) but this does not show at 1920. |
| Restrained optical depth | COMPARABLE | No clipping (0 %, below the reference's share); cores opaque, edges thin. Whites are dimmer than the reference, a grade defect below, not a failure of restraint. |

No still attribute would make the row fail on these shots as rendered.

## Part B: movement standard

The reference's source page names a moving source; one rendition of it was fetched from the source host (another link
returned 404) and is held privately, outside the repository. Comparing the same geography at several times across a
40-second stretch: cloud features keep their exact shape and stay fixed to coastlines. The reference's clouds are a
static layer turning with the globe (no advection, no evolution). Its spin is several times slower than MV-3's (a rough
figure; its camera also reframes and zooms).

MV-3 measured on the frames (own measurement): a 48 px patch at the disc centre moves 10 px every 3 frames over all of
frames 1-216 (71 of 71 steps identical), dy 0; patches on cloud and on clear ground at eight points move 8-10 px (the
smaller values toward the disc edge, as projection requires) with match residual 0.5-2.5 levels. Rigid, uniform,
locked camera; clouds do not move against the ground.

Movement verdict: COMPARABLE. It rests on the reference itself having a frozen cloud layer, so M1 (frozen weather) is not
below the reference standard; MV-3 is steadier (locked camera) and faster (6 degrees/s, about 1,400 times real speed).
M1 remains a truthfulness defect of the label, not a movement failure: a frozen cloud layer labelled a time-lapse
implies weather that would have moved about 1,400 times faster. Graded Medium until the label is changed.

## Defects

| Id | Grade | Where | Finding |
|---|---|---|---|
| A1 | Medium | all frames | M1 confirmed: clouds frozen to the globe while the label says time-lapse about 1,400 times. Fix by label, not render. |
| A2 | Medium | all frames | Cloud whites dim and greyish (p95 0.77, disc median 0.38-0.45) and ocean slate (27, 45, 62) rather than navy; the globe reads flat beside the reference. Grade fix in composite; no re-render. |
| A3 | Low-Medium | f156 native about x 1720-1740, y 300-325; f108 at 1920 about (1205, 265) and (1240, 400) | Saturated neon-green inland water (and turquoise-green on nearby inland seas); unnatural against the surrounding palette. Visible at 1920. Fix in grade by masked desaturation, or in the surface texture for the second half. |
| A4 | Low | f108 native, disc centre | Cloud texture soft, about 2 px per texel; invisible at 1920 whole frame, would show in any push beyond about 1.15. |
| A5 | Low | limb, all frames | Thin blue rim line, no wide glow (atmosphere is a separate pass); fine for the row, note for compositing. |

## Part C: advice

1. Continue rendering frames 217-430 unchanged. Nothing found needs a change of the render to meet the row; changing
   now would make the two halves differ.
2. Smallest changes: (a) change the label so it does not imply moving weather, for example "time-lapse of the turn,
   about 1,400 times real speed; the cloud layer is held still" (no re-render); (b) a grade in composite to lift cloud
   whites and deepen the ocean, with a masked desaturation for A3 (no re-render). Evolving or advecting clouds would
   need a different cloud source and all 430 frames again; the reference does not require it.

## Not judged

The exact crop of shot 37 (plan gives only "toward the upper left"; 1.15 assumed); compression of the delivered shots;
frames 217-430; the reference's own time-lapse factor precisely; whether a cloud-shadow layer exists at native size
(not resolvable here); the reference's thin-cloud behaviour in motion beyond what the small source rendition shows.
