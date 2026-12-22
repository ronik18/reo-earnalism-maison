#!/usr/bin/env python3
"""W1-v3 (review e, E-01): the wires and two switch plates of v1's still, painted out without touching the roofs.
Wires are traced by hand; the eaves, brackets and lamp chains are protected; filled pixels get the surrounding
wall's colour and the grain of a clean piece of the same wall. Run from this folder."""
import hashlib
from pathlib import Path

import cv2
import numpy as np

T = Path(__file__).resolve().parents[5] / "production/audiovisual/thakurda"
p = T / "stills/stills-d1178c77/f01s001-15--c1.png"
assert hashlib.sha256(p.read_bytes()).hexdigest().startswith("fcf13722")
im = cv2.imread(str(p))
H, W = im.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]
mask = np.zeros((H, W), np.uint8)


def wire(pts, width=6):
    cv2.polylines(mask, [np.array(pts, np.int32)], False, 255, width)


# the strands coming down to the back of the upper eave
wire([(422, 0), (425, 23), (420, 45), (420, 105), (425, 121), (431, 130)], 7)
wire([(427, 0), (428, 60), (432, 99), (434, 120), (437, 136)], 7)
wire([(421, 40), (424, 75), (428, 100), (429, 135)], 5)
# along the cornice and down the wall
wire([(508, 0), (530, 20), (560, 48), (577, 66)], 8)
wire([(512, 0), (545, 30), (572, 55), (580, 80), (579, 140), (575, 200), (570, 240), (568, 252)], 9)
wire([(565, 0), (566, 34), (573, 50), (577, 66)], 7)
wire([(574, 60), (573, 120), (578, 180), (566, 250)], 7)
# from under the upper eave to the knot
wire([(428, 196), (436, 208), (450, 222), (470, 232), (500, 238), (530, 241), (548, 251), (568, 253)], 9)
wire([(445, 190), (455, 205), (480, 220), (505, 231), (530, 240), (567, 251)], 8)
wire([(460, 195), (490, 222), (525, 233), (567, 250)], 6)
cv2.ellipse(mask, (568, 255), (16, 13), 0, 0, 360, 255, -1)          # the knot
wire([(568, 262), (572, 274)], 7)
# the long wire to the far corner
wire([(575, 253), (660, 253), (720, 247), (780, 238), (850, 222), (900, 202), (947, 178), (1005, 150), (1064, 116)], 6)
# from the knot down past the lower eave to its fixing
wire([(575, 260), (578, 268), (581, 282), (584, 298), (586, 306)], 6)
wire([(584, 306), (586, 318), (593, 333), (603, 339), (612, 332), (617, 324), (626, 323)], 7)
wire([(620, 322), (627, 328)], 7)

for poly in ([(430, 196), (452, 196), (480, 214), (510, 226), (540, 230), (562, 240), (584, 250), (582, 270), (556, 270), (530, 256),
              (500, 250), (470, 240), (445, 224)],):                   # the wires' wide shadow under the upper eave
    cv2.fillPoly(mask, [np.array(poly, np.int32)], 255)

mask[0:44, 411:438] = 255                                            # where the first strands enter the frame

protect = np.zeros((H, W), np.uint8)
upper_roof = (xx >= 300) & (xx <= 496) & (yy >= 100 + (xx - 385) * 0.69) & (yy <= 196)       # tiles, beam, bracket
lower_roof = (xx >= 418) & (xx <= 600) & (yy >= 237 + (xx - 422) * 0.39) & (yy <= 345) & ~((xx > 580) & (yy > 313))
protect[upper_roof | lower_roof] = 255
for strand in ([(916, 135), (907, 193), (889, 255)], [(920, 140), (911, 193), (899, 262)], [(923, 140), (923, 320)],
               [(929, 140), (937, 180), (947, 210), (961, 256)], [(932, 140), (943, 187), (966, 258)]):
    cv2.polylines(protect, [np.array(strand, np.int32)], False, 255, 7)
mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))                          # takes each wire's soft shadow too
mask[protect > 0] = 0
base = cv2.inpaint(im, mask, 4, cv2.INPAINT_NS).astype(np.float32)
base = cv2.GaussianBlur(base, (0, 0), 1.0)
clean = im[262:338, 785:848].astype(np.float32)                              # bare wall between the wires
grain = clean - cv2.GaussianBlur(clean, (0, 0), 2.5)
grain = np.pad(grain, ((0, H - grain.shape[0]), (0, W - grain.shape[1]), (0, 0)), mode="symmetric")
soft = cv2.GaussianBlur(mask, (0, 0), 0.8).astype(np.float32)[..., None] / 255
soft[protect > 0] = 0
out = im * (1 - soft) + (base + grain) * soft
# where the wires crossed the cornice, its own courses are cloned along its slope
band = (xx >= 515) & (xx <= 650) & (yy >= 1.03 * xx - 562) & (yy <= 1.03 * xx - 522)
for y, x in zip(*np.nonzero(band & (soft[..., 0] > 0.02))):
    for d in (30, -30, 45, -45, 60, -60, 75):
        v, u = y + int(round(1.03 * d)), x + d
        if 0 <= v < H and soft[v, u, 0] <= 0.02:
            out[y, x] = im[v, u]
            break
# the two switch plates: the same wall a little to one side is cloned over each (their shadows included)
for x0, y0, x1, y1, dx in ((417, 453, 431, 480, -18), (538, 474, 556, 508, 17)):
    m = np.zeros((H, W), np.float32)
    m[y0:y1, x0:x1] = 1
    m = cv2.GaussianBlur(m, (0, 0), 1.0)[..., None]
    out = out * (1 - m) + np.roll(im, -dx, axis=1) * m
assert np.array_equal(np.clip(out + 0.5, 0, 255).astype(np.uint8)[protect > 0], im[protect > 0])
cv2.imwrite("stills/f01s001-15-nowire-v3.png", np.clip(out + 0.5, 0, 255).astype(np.uint8))
