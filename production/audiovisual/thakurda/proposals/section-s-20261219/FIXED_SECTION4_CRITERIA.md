## 4. Rejection criteria for the first visual proof

Common to either method (any failure rejects the candidate):

1. Independent canon review: 0 HIGH. Every MEDIUM is listed, and none may be about identity, the chouki or light.
2. Daylight: frame mean L* ≥ 65, matching the 67–78 of the scene's daylight stills; no flame, candle or night window.
3. Style: line and palette match the room plate and the chosen neighbouring shots; a blind reviewer does not flag it
   off-style (R-VIS-03).
4. Delivery: native generation at the scene's still size (1328×1328). The candidate is not an upscaled or pasted crop,
   checked by SSIM ≤ 0.85 against the crop resized to the same box.
5. Exactly one visible face. No hand, limb or mouth artefact.
6. A 3→4→5 contact-strip review with the timing, by an independent reviewer: the address is readable and no cut breaks
   the geography.
7. A clean still is only still evidence. Motion, narration, captions, sound, the scene and the film each still need
   their own acceptance.

Neighbour close-up (the paper edit, modified):

- Hair: median L* of the scalp hair ≥ 45 and at least 20 L* lighter than the moustache. The crop measures 53 against
  17; the failed `49e06eab` has jet-black hair and would fail this test.
- Curled black moustache, beige chadar with maroon border on his left shoulder, collared white shirt. An independent
  reviewer judges him the same man as the crop.
- Looking screen-right and slightly up; mouth open as if speaking.
- Head-and-shoulders: face height 35–60 % of the frame height.

Kailas reaction (M1):

- Bald crown, a white tuft above each ear, white curled moustache, standing-collar kurta, chadar with two grey stripes
  on the left shoulder (anchor `0b7f0e29`).
- Seated on the carved chouki of shots 5 and 7, not the slatted one.
- Looking screen-left and slightly down.
- The expression and framing are visibly distinct from shot 1 (close-up, proud) and shot 8 (medium, drawing himself
  up, pleased).

Stop rule: if both candidates fail, the scene stays on HOLD and goes back to the owner with the measurements. There is
no third method in the same leg, no composite and no rewording-only retry.

Authority (unchanged): the paid leg needs the owner's own words, because the contract's `iterations_max` 3 is spent
and the record says "No further round without the owner's words". The regenerated plan needs an independent plan
review and new approval hashes. No reference is re-frozen.

