"""Offline check of the footage rule's exit code (no media needed)."""
import math

import numpy as np
from PIL import Image, ImageDraw

from measure_rd4 import MATCH_MIN, code_disc, disc_match, exit_code, no_verdict


def res(by_frame, whole, needed=4664):
    return {"pass_by_frame": by_frame >= needed, "pass_whole_shots": whole >= needed}


assert exit_code(res(4807, 4722), partial=False) == 0
assert exit_code(res(4725, 4640), partial=False) == 1  # by frame passes, whole shots fail
assert exit_code(res(4616, 4531), partial=False) == 1
assert exit_code(res(4807, 4722), partial=True) == 2  # part of the film, or clips substituted: no verdict
assert exit_code(res(4725, 4640), partial=True) == 2
assert not no_verdict(None, {}, "master.mp4", 1)
assert no_verdict(None, {}, "master.mp4", 3)  # a sampled run never passes: a skipped frame may fail
assert no_verdict([7], {}, "master.mp4", 1)
assert no_verdict(None, {"07": "clip"}, "master.mp4", 1)
assert no_verdict(None, {}, None, 1)


def third(d):
    return math.pi * d[2] ** 2 / (1920 * 1080) >= 1 / 3          # all these discs lie inside the frame


for shot in (36, 42, 43, 57):
    assert third(code_disc(shot, 0, 100))
assert not third(code_disc(45, 100, 267))                        # the Moon's-ring framing stays uncounted
assert not third(code_disc(46, 0, 115)) and third(code_disc(46, 40, 115))
assert code_disc(1, 0, 100) is None                              # every other shot is read from its pixels


# the pixel match, on a textured stand-in planet (no media): right disc, missing, shifted, wrong size, rings outside it
tex = np.random.default_rng(1).integers(20, 230, (27, 48)).astype(np.uint8)
ref = Image.fromarray(tex).resize((1920, 1080), Image.BILINEAR)


def shown(cx, cy, r, ring=None):
    k = r / 500.0
    laid = ref.transform((1920, 1080), Image.AFFINE, (1 / k, 0, 960 - cx / k, 0, 1 / k, 540 - cy / k), resample=Image.BILINEAR)
    img = Image.new("L", (1920, 1080), 0)
    hole = Image.new("L", (1920, 1080), 0)
    ImageDraw.Draw(hole).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    img.paste(laid, (0, 0), hole)
    if ring:
        ImageDraw.Draw(img).ellipse([cx - ring, cy - ring, cx + ring, cy + ring], outline=220, width=4)
    return np.dstack([np.asarray(img)] * 3)


disc = (1286.0, 548.0, 492.0)
assert disc_match(shown(*disc), ref, disc) >= MATCH_MIN
for ring in (505, 540, 600):
    assert disc_match(shown(*disc, ring=ring), ref, disc) >= MATCH_MIN          # a moving ring changes nothing
assert disc_match(np.zeros((1080, 1920, 3), np.uint8), ref, disc) < MATCH_MIN     # no planet: held
assert disc_match(shown(1298.0, 548.0, 492.0), ref, disc) < MATCH_MIN             # shifted: held
assert disc_match(shown(1286.0, 548.0, 394.0), ref, disc) < MATCH_MIN             # smaller than coded: held
print("ok")
