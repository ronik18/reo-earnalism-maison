# Thakurda: third set of repair clips (22 December 2026, maker's index)

**PROPOSED. Nothing is accepted.** The maker (Claude Sonnet 5.6) does not approve these. No generative model and no paid
call: each clip is one bicubic re-framing of a still the title already has (`repair-tools/render_repairs.py`). Network use:
read-only private-store gets (`cd61f22a`, and seven shot-5 stills into scratch to look for an embrace). Answers
`repair-clip-review-b-20261222.md`. Cut j is not here, so no join with sound was seen.

Files: `repair-assets-20261222c/recipes.json` (source and sha256, rectangles, slot), `results.json` (clip sha256),
`checks.json` (all frames decoded; difference from the still), `clips/` (git-ignored, **not** pushed to the private
store: they exist only in this container). The maker looked at the slot-first and slot-last frame of each, and one S9
frame at 1920x1080.

| Clip (THK-) | sha256 | j slot | Answers | What a reviewer must check |
|---|---|---|---|---|
| F1-W3-mansion-v2 | `4c2fff7b` | 348-431 | B-02 | scene 10 shot 16, the empty decayed mansion; no person. Returns at scene 10 shot 16 |
| F5-S9-kusum-tears | `d26b09bb` | 32763-32827 (derived: 65 frames before S10, from the plan) | B-01 | **lay with S10 (`c21975ab`, set b) in one edit.** S9 is Kusum crying, narrator in the doorway (still `cd61f22a`, the later adoption's shot 9); S10 is the eyes close-up (`64e2de60`). Different drawing and framing; hair black in both |
| RF-0824-tobacco-tin | `1da6feac` | 12115-12188 | B-03, B-04 | object insert (open tin, `3784b573`) on "বেশ তামাক"; no face. Does not use with F2 fallback E2 (same tin) |

**Honest limits.** F5: S9 has a bindi and a dark room, S10 has none and a bright orange one (B-05 stands, now one cut
earlier); S10's eyes are dry and angry; K1 after it is still a proxy. RF-0824: the insert removes the white-bearded
profile but not the face change between scene 9 shot 1 and shot 3, so R-FACES stays open (matched pictures are needed);
the tin was on screen at about 08:01.8. Drop `THK-RF-0824-elder-hookah`.

## Other open rows: why nothing was built

- F6-G: none of the six shot-5 candidates or the shot-5 clip start still shows an embrace; it needs a new picture.
- F7: the three score stems are listed in the private store, but the cut-j mix placements and a listener are not here.
- F5-K (Kusum from j's own edited picture), F5-F, F5-M: j's edited shot 8, the animated take and the cut mix were not found here.
- F1 collage: the collage is not among the title's assets here. F1-W1/W4 modern fittings (B-09) and F6-S8 drop (B-10): paint-out is pixel editing, not done in this pass.
- F4, F3-V, F3-B, L7/L8, T1, T2, T2-V: native listener first. F6-N1, R-DRESS, V2-5: new pictures or the owner's acceptance. N-PAN, N-BANDS: need the cut.
- F2, F3-I: clips already exist from earlier sets and await the timeline. Section S and f01s008 shot 4: not touched.
