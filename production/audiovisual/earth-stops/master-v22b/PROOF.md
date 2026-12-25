# Version 7, lane B (worlds and figures): proof round

Maker's state. Stills only: no clip is rendered and nothing is accepted. The maker does not judge these.

Stills (new and version 6, same frame numbers) are in the session scratch `v7/b/`, named `shot-NN-fFRAME-{new,old}.png`.

Code: `shot30.py`, `shot35.py`, `shot41.py` with `lib.py` (`--stills DIR FRAME...` or `--out`); `rev_v22b.py SHOT`
(`--stills DIR FRAME...`, `--check` or `--out DIR`) for 33, 60 and 63 on the V20 vector recipe. No older folder is edited.
No word, figure, frame count or narration changes.

| Shot | Change | Finding |
|---|---|---|
| 30 | Moon and title at full strength from frame 0. Note bottom right, every frame: "rendered from NASA lunar data, not a photograph". Ground is the diagram `G-space` star field. Moon surface and motion unchanged | G05, G09 |
| 33 | Globe radius 270 to 330; loop, arrow heads and beads heavier; labels moved to suit | small dim loop at 4:19 |
| 35 | Featureless globe lit like the film's diagram globes (soft terminator, blue rim and halo). The same nine belts as flat tint, edge lines and evenly spaced dashes, carried by the globe only, in place of the streaks. Globe and heading at frame 0 | G03, G09 |
| 41 | Venus (cloud deck, thin halo) and Mercury (craters in relief, rays) as lit spheres made by code from seeded noise; no map or image; outline ring removed; a little larger (radius 236 to 256); text lines moved down. Venus and the "drawings · sizes not to scale" note at frame 0, Mercury dimmed until named | G02, G09 |
| 60 | Axis, ticks, title, day ring, zoom note and "2015" stand from frame 0; globe radius 165 to 212 | G09, small subject |
| 63 | "1.09 ms per century" and its bar arrive 36 frames (1.5 s) earlier, at about frame 149 | G08 |

## Not done, or for the reviewer

- **33 stays cloudless.** The direction asks for the film's clouds on diagram globes, but es08 forbids today's clouds as
  the weather of a planet with no spin, and shot 33 is tagged Case 3. The contract was followed.
- The sharpness and likeness of the drawn Venus and Mercury, and whether shot 35 still reads as banded, need an
  independent eye. Movement was not checked (stills only).
- Shot 60 before the bar grows has an empty plot area by design.
- Framing: `--check` passes for 33, 60 and 63; the text-box check passes on every fourth frame of 30, 35 and 41. No
  text is under the top-right emblem area in the stills.
- Before an assembly: clip manifests and verdicts, as for any new build. Inputs are those already recorded
  (`media/diagram-master-v21b/`, `media/diagram-master-v20b/`); shot 41 reads none.

Estimated full render on this 4-CPU container: about 8 to 10 minutes for all six.
