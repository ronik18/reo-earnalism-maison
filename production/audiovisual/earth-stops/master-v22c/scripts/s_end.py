"""Shots 53 and 64 (contract es13, es15).  53: the film's one globe held still, placed right so the whole question
stands from the first frame, larger (M12).  64: the MV-3 footage as before, the two lines earlier and larger (L11,
M1).  Both over the film's black star field."""
import numpy as np
from PIL import Image

import cues_v22c as Q
import mv3_v22c as M
from look_v22c import *  # noqa: F401,F403

NOTE53 = ["rendered from", "satellite data,", "not a live view", "or a photograph"]
C53, R53 = (1236.0, 546.0), 492.0


def shot53(i):
    n = Q.frames(53)
    img = sky()
    k = 0.965 + 0.035 * i / (n - 1)                        # the replaced shot's own slow push
    ease_in = 0.6 + 0.4 * ease(i, 0, 8)                    # P26: a short rise out of the cut, never near black
    globe(img, C53[0], C53[1], R53 * k, 6.0, -50.0, 0.0, sun=(0.52, 0.26, 0.81), gain=1.06 * ease_in)
    tag(img, "Today")
    q = [[("What would", Q.on(53, "what"))], [("happen if", Q.on(53, "happen"))],     # the question as it is said
         [("Earth", Q.on(53, "Earth")), ("stopped", Q.on(53, "stopped"))], [("rotating?", Q.on(53, "rotating"))]]
    for k, row in enumerate(q):
        build(img, i, row, 130, 258 + 96 * k, 80, face="s")
    panel(img, ["Earth held still", "for the question"], 110, 640, 52, 68, face="s")
    lines(img, NOTE53, 136, 846, 46, 56, colour=NOTE)
    return img


WIDE, TIGHT = 1.076, 1.0
CIRCLE64 = (961.4, 540.3, 500.4)                  # the globe's disc in this footage at zoom 1.0 (fitted)


def disc_mask(cx, cy, r):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.clip((r + 1.5 - np.hypot(xx - cx, yy - cy)) / 3.0, 0, 1)[..., None]


def footage64(i):
    u = i / (Q.frames(64) - 1)
    z = WIDE + (TIGHT - WIDE) * (1 - np.cos(np.pi * u)) / 2
    w, h = 2560 / z, 1440 / z
    box = (1280 - w / 2, 720 - h / 2, 1280 + w / 2, 720 + h / 2)
    im = Image.fromarray((np.clip(M.raw(224 + i), 0, 1) * 255 + 0.5).astype(np.uint8))
    out = np.asarray(im.resize((W, H), Image.LANCZOS, box=box), np.float32) / 255.0
    return out, z


def shot64(i):
    foot, z = footage64(i)
    m = disc_mask(CIRCLE64[0], CIRCLE64[1], CIRCLE64[2] * z + 1.0)
    img = sky() * (1 - m) + foot * m
    tag(img, "Today")
    for k, (s, w) in enumerate((("braking ends", "braking"), ("when a day", "when"), ("matches a", "matched"),
                                ("lengthened", "lengthened"), ("month", "month"))):
        build(img, i, [(s, Q.on(64, w))], 110, 262 + 62 * k, 48, face="s")
    b = fr(i, Q.at(64, "not") - 6)
    panel(img, ["not at a", "standstill"], 1514, 470, 56, 72, alpha=b, face="s", width=250)
    lines(img, NOTE53, 110, 800, 46, 56, colour=NOTE)
    return img


SHOTS = {53: shot53, 64: shot64}
