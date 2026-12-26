# Earth V10: what sits under the top-right logo watermark (23 December 2026)

Master read only: `private-master-v10.mp4`, sha256 `320dc503…a12028`. Rule: references/bookends.md, "Logo watermark".
Tool: `skills/earnalism-audiovisual/software/scripts/watermark.py`. No fix below has been applied.

**V10 carries no logo anywhere** in the 1 fps sample; only the end credits card has "Earnalism" as plain type.

**Method.** One frame per second (537 frames) looked at by eye, plus a per-frame pixel scan of the mark rectangle.
At 1920×1080 the lockup canvas is x 1508–1872, y 48–158; the glow reaches x 1442–1920, y 0–224. Times are to about
0.5 s. This is a picture check by its maker, not an independent review. Fixes move the label, never the mark.
"Down N" means lower the label block by about N px; each must be re-checked against the picture below it.

## Text or graphic under the mark (16 shots)

| Shot | Time | Under the mark | Smallest fix |
|---|---|---|---|
| 01 | 00:03–00:08.5 | "time-lapse: about 1,400 times real speed" | right column down 140 |
| 03 | 00:19–00:22 | "not the Sun" and struck Sun | right column down 120 |
| 07 | 00:53–00:57.7 | "Cloud time-lapse" box | box down 130 |
| 16 | 02:12–02:18 | "6,357 km" and top of the spheroid inset (inset from 02:04) | inset column down 110 |
| 24 | 03:28.5–03:32 | "schematic: a stopped Earth" inset over the NASA photograph | inset left about 420 (moving it down would cover the limb) |
| 31 | 04:11–04:13 | "Earth: atmosphere today" | label down 140, shorter leader |
| 37 | 04:51–04:59 | long outer-core caption | right column and core inset down 120 |
| 43 | 05:47–05:49 | "far side" | label down 130, shorter leader |
| 46 | 06:11–06:13 | struck Sun icon | icon down 130 |
| 49 | 06:36–06:42 | "altitude 35,786 km" | down 130 (check the orbit ring) |
| 50 | 06:44–06:57 | "period depends on size", "23 h 56 min" | down 130 (check the orbit ring) |
| 56 | 07:51–07:57 | speed dial | dial down 110 |
| 59 | 08:03–08:05.5 | "time-lapse: about 1,400 times real speed" | label down 130 |
| 60 | 08:06–08:18 | chart title "excess over 86,400 s, milliseconds" | title left 300 (clear of the "In 2015" tag) |
| 62 | 08:28–08:30.5 | end of "biggest influence" | label and leader start left 130 |
| 64 | 08:42–08:46 | "braking ends when a day matches a lengthened month" | down 130 |

## Picture under the mark

| Shot | Time | Content | Proposal |
|---|---|---|---|
| 05, 07, 13 | 00:33–00:37, 00:48–00:58, 01:38–01:44 | close Africa terrain and cloud | keep; no single feature is lost |
| 34 | 04:29–04:36 | NASA/NOAA 2012 satellite composite | keep under the whole-video rule, but the reviewer and the rights record should see it: a brand mark over a third-party composite must not read as ownership (the credit stays) |
| 24 | 03:28.5–03:32 | black sky of the NASA ISS photograph | fine once the inset moves; same note as shot 34 |

Minor, no change proposed: a thin globe limb, orbit dash or ring crosses the rectangle in shots 16, 20, 26, 27, 29, 36,
40, 45; shot 54's "ground: stopped" panel border touches its lower edge (text is clear).

## Two things the preview shows about the mark itself

- The lockup's gold tagline "Where Learning Becomes Earning" is weak against the glow, most on bright frames (the glow was softened on 23 December at the owner's choice). The
  logo may not be altered; a variant of the lockup made for video would be the owner's asset to approve.
- At a 390 px wide view the symbol reads; the three text lines do not (the mark is about 74 px wide). This follows
  from the 19% size.

## Added the same day: the automatic check and the glow

Owner rule (bookends.md): the mark never covers on-screen text, in any frame. `eav film-check --stage master --picture
<unwatermarked master>` (`watermark_clear`, LR-037) read all 12,879 frames of V10: it flags all 16 shots above and
one false alarm (shot 45, 4 frames near 06:07, no text there). Its thresholds were chosen on this film, so this is not
a held-out proof, and it misses faint or fading text (shot 03's label is seen from about 19.0 s, flagged from 19.5 s).
Until the labels move, the mark can be left off with
`watermark.py --off-frames 66-211,457-532,1271-1395,3150-3327,4993-5104,6010-6077,6977-7191,8325-8389,8857-8967,9489-9663,9696-9842,9845-10025,11303-11469,11578-11970,12180-12264,12527-12630`
(the check's ranges, half a second wider each side, without shot 45's). The owner then chose a middle glow strength
(`watermark-still-sheet-v3.png`); the lockup, its size and position are unchanged.

## Later the same day: the tagline

Owner: "Choose the Golden glow in a softer way so that 'Where Learning Becomes Earning' text is clearly readable."
The glow is softer, the tagline row gets little of it and a soft dark edge shaped by its letters, and the REO line a
light of its own (`watermark-still-sheet-v4.png`). This replaces the "gold tagline is weak" note above. At a 390 px
view the three text lines are still too small to read: that follows from the 19% size.
