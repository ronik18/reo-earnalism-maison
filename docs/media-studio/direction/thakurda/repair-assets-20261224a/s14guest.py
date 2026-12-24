"""Scene 20 S14 (the guest), v5: batch h6's clip with the far eye painted as an almond with a white (finding H6-3)
and the flat black block under the ear replaced by hair that follows the outline (H6-4). Everything else is h6's.
"""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "repair-assets-20261223h6"))
import recut6 as r  # noqa: E402

SOURCE = "stills/stills-ed96d9b7-c3of4/f01s020-14--c1.png"


def paint(f, S):
    skin = np.median(f[215 * S:222 * S, 728 * S:745 * S].reshape(-1, 3), 0)
    f = r.shape(f, [(710.6, 221.5), (716.6, 221.5), (717, 232), (712, 232)], skin * .9)       # h6: the orange strip
    near = np.median(f[212 * S:216 * S, 721 * S:725 * S].reshape(-1, 3), 0)
    f = r.shape(f, r.curve([(706, 217), (712, 218.6), (717.5, 216.5), (718.5, 221), (716, 223), (710, 222.5)]), near, .6)
    almond = r.curve([(704.6, 213.6), (704.6, 213.6), (708.5, 210.6), (713, 210), (717, 211.8), (717, 211.8),
                      (715.5, 216), (711.5, 217.8), (708, 217)])
    f = r.shape(f, almond, r.WHITE, .6)
    mask = r.poly(f.shape, r.P(almond), feather=.5)[..., None]
    e = f
    for rad, col in ((3.3, (16, 28, 52)), (2.8, r.IRIS), (1.5, r.PUPIL)):
        e = r.shape(e, r.disc(712.4, 213.2, rad * .92, rad), col, .4)
    f = f * (1 - mask) + e * mask
    f = r.shape(f, r.disc(711.4, 212.4, .6), (250, 250, 250), .3)
    f = r.line(f, r.curve([(701, 216), (704.8, 212), (708.8, 209.6), (713, 209), (717.8, 211.2)], False), 2.0)
    f = r.line(f, r.curve([(707.5, 217.4), (711.5, 218.6), (715.5, 216.8)], False), .8)
    f = r.shape(f, r.curve([(835.5, 208.5), (840, 210.5), (843.5, 207), (846, 212), (850.5, 219), (846, 220.5),
                            (842, 217), (838, 213)]), (13, 12, 11), 1.2)
    return r.line(f, r.curve([(832.5, 205), (836.5, 210), (840.5, 211), (843.8, 206.5)], False), 1.3)


def build(g=.72, cool=(1.22, 1.03, .90)):
    """Returns (frame count, frame(i)) exactly as h6's guest() but with the new paint."""
    sc, m, _, _ = r.held(r.v2.Glide, r.h3.guest)
    f = paint(sc.fig.astype(np.float32), r.S)
    Y = np.clip(f @ np.array([.114, .587, .299], np.float32), 1, 255) / 255
    lift = Y ** (g - 1)
    k = np.clip((Y - .05) / .10, 0, 1)[..., None]
    sat = np.clip((f.max(-1) - f.min(-1)) / np.maximum(f.max(-1), 1) / .45, 0, 1)[..., None]
    q = f * lift[..., None] * (1 + (np.array(cool, np.float32) - 1) * (.15 + .85 * sat))
    q = np.where(q > 225, 225 + 25 * (1 - np.exp(-(q - 225) / 25)), q)
    f = f * (1 - k) + q * k
    sc.fig = np.clip(f, 0, 255).astype(sc.fig.dtype)
    eyes = [(757, 196, 14, 10, -.1), (712, 214, 7, 6, .1)]
    lid = sc.fig[185 * r.S, 790 * r.S].tolist()
    n = 12 + 124 + 12

    def fr(i):
        e = r.smoother(i / (n - 1))
        b = r.breath(i, 4.2)
        return sc.comp(r.cam(r.lerp(r.box(236, 0, 960), r.box(290, 4, 880), e)),
                       r.move(dx=6 - 12 * e, dy=2.2 * abs(np.sin(6.283 * .55 * i / r.FPS)) * (1 - e),
                              scale=1 + .006 * b, about=(880, 820)),
                       r.blink(sc.fig, eyes, r.blink_at(i, (52, 112)), lid))
    return n, fr
