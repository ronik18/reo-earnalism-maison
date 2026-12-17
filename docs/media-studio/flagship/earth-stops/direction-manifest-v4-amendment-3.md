# Shot plan v4, amendment 3: three plate rows the round 7 review found wrong or undecided (root, 17 December 2026)

Status: ADOPTED by root, 17 December 2026, 21:17 UTC, after the independent reader of Earth round 8 part two read it
against the renders (`docs/media-studio/render/evidence/earth-ref-stills-review-round8b-20261217.md`: the PL-1 and
PL-9 sentences match what is rendered; the PL-13 item matches the cause of its defect S5, which stays open and is a
picture defect, not a plan defect). Drafted by root at 17:51 UTC. Plan v4 (`direction-manifest-v4.md`) and amendments
1 and 2 are unchanged. No picture is accepted by this file.

## Why

The independent reviews of Earth rounds 6 and 7 (`docs/media-studio/render/evidence/earth-ref-stills-review-round6-20261217.md`
items N9, N12, N13; round 7 section 4) found two plate rows whose own sentences contradict each other and one row the
render does not follow. In two cases the render is right and the row is wrong; in one the row is right and the render
is wrong.

## Changes

1. PL-1 (N13). The row gives the Sun "25 degrees to the right of the view axis" and then "a slight terminator at the
   right limb". With the Sun to the right it is the LEFT limb that darkens. Corrected sentence: "Sun 25 degrees to the
   right of the view axis, subsolar point about 15 N 65 E, so the disc is almost fully lit and darkens slightly toward
   the left limb." The Sun, the camera and the layers do not change. The render already does this.
2. PL-9 (N12). The row gives the Sun "85 degrees to the left of the view axis" and then says the terminator "runs
   through the right third". A Sun 85 degrees to the left puts the terminator about 5 degrees right of the disc's
   centre. The Sun angle stands (shots 26 and 29 use both halves: an observer on the lit side, then a cut to the night
   side). Corrected sentence: "Sun 85 degrees to the left of the view axis so the terminator runs just right of the
   centre, day on the left, night on the right." The render already does this.
3. PL-13 (N9). The row stands: "nothing poleward of about 70 degrees, so the polar cap is plain". The render shows the
   cloud map's polar thermal-infrared cloud as a grey film over the Arctic, which the row excludes. The render is to
   follow the row: the cloud layer's cover is ramped to zero between 68 and 72 degrees north on this plate only, and
   the README says so. No cloud is invented or moved.

## Not changed here

PL-11 and reference R04. The row asks for an oblique view from 1.35 R; the 2048 px cloud map does not hold at that
distance and NASA's 8192 px file is not being served (last tried 17:44 and 17:51 UTC, from the cloud session and from
the owner's machine). Round 7 rendered a full disc instead. Whether R04 may be judged on a full disc is a change to how
a frozen mandatory contract row is judged and is the owner's decision; until then PL-11 is not fit and shot 34 has no
plate.

PL-6 sea ice (N4): a data question, not a plan question. NASA's `land_ocean_ice_2048` composite on the Original Blue
Marble page the owner named shows sea ice; it is to be fetched, hashed and recorded in `render/assets.md` and used as
the ice cover of PL-6, said to be a composite in the asset record.
