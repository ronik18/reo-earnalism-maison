#!/usr/bin/env python3
"""Batch h5: the doorway of S12 graded to meet S13. Uses batches h2 and h3.

    python3 recut5.py THK-F4-S12b-doorway-v5 --out <folder> [--frames 0,40]
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'repair-assets-20261223h3'))
import recut as h3
from recut import *


def doorway(close=1.65):
    """the open doorway without him, from the word "ran" to the end of the phrase: as he nears the glare the
    exposure closes, so the walls fall into shade while the opening stays lit, down to the level of the next shot (S13)"""
    im = load('clip-sources/f01s020-12.png')[:640, :820]; one = enlarge(im); big = cv2.GaussianBlur(cv2.resize(one, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), (0, 0), 1.5); n = 12 + 66 + 12; fine = move(scale=1 / S)
    HH, WW = big.shape[:2]; yy, xx = np.mgrid[0:HH, 0:WW].astype(np.float32); sx, sy = xx / 4, yy / 4
    lead = np.interp(sx, [140, 177, 236], [0, 1, 0]).astype(np.float32) * np.clip((sy - 150) / 40, 0, 1)                # the leaf of the door, from its hinge; the plain wall of the lane takes up the slack
    v = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype(np.float32); op = np.clip((v.min(-1) - 150) / 90, 0, 1); op[:, 150:] = 0
    halo = sum(k * cv2.GaussianBlur(op, (0, 0), s) for k, s in ((.5, 14), (.6, 45), (.5, 100))); halo = cv2.resize(halo, (WW, HH), interpolation=cv2.INTER_LINEAR)
    lane = poly((HH, WW), [(4 * x, 4 * y) for x, y in ((150,150),(160,122),(170,117),(200,124),(236,150),(258,195),(269,235),(269,600),(176,600),(176,236),(152,214))], feather=5); room = (1 - .8 * lane).astype(np.float32)
    r = np.random.RandomState(12); dust = [(r.uniform(130, 470), r.uniform(80, 440), r.uniform(-9, 7), r.uniform(-5, 6), r.uniform(.8, 1.7), r.uniform(0, 6.283), r.uniform(1.0, 1.25)) for _ in range(42)]
    def c(i):
        t = (i - 6) / (n - 18); e = smoother(.12 + .88 * t) if t > 0 else smoother(.12 + .3 * t); run = 1 - smoother((t - .45) / .45); st = 6.283 * 1.55 * i / FPS
        b = lerp(box(10, 78, 790), box(6, 104, 485), e); a = 4.5 * run
        return cam([b[0] + a * .5 * np.sin(st), b[1] - a * abs(np.sin(st)), b[2] + a * .5 * np.sin(st), b[3] - a * abs(np.sin(st))])
    def fr(i):
        t = i / FPS; sw = 3.2 * (np.sin(6.283 * .42 * t + .6) + .35 * np.sin(6.283 * .97 * t))
        src = cv2.remap(big, (xx - 4 * sw * lead).astype(np.float32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        g = .12 + .05 * noise(i, 9, .35)
        lit = 255 - (255 - src) * np.exp(-np.maximum(g, .02) * halo[..., None] * np.array([.80, .95, 1.05], np.float32))
        k = close * smoother((i - 10) / 70); Y = np.clip(lit @ np.array([.114, .587, .299], np.float32), 50, 255) / 255; lit = lit * (Y ** (k * room))[..., None]              # by brightness, so no hue changes; the lane outside stays lit
        o = sum(warp(lit, c(i + d) @ fine) for d in np.linspace(-.26, .26, 9)) / 9; M = c(i)
        for x, y, vx, vy, s, p, z in dust:
            q = M @ np.array([x + vx * t + 3 * np.sin(.9 * t + p), y + vy * t + 2 * np.sin(1.3 * t + 2 * p), 1.]); q[:2] = (q[:2] - (W / 2, H / 2)) * z + (W / 2, H / 2)
            R = s * M[0, 0] * z; X, Y = int(q[0]), int(q[1]); k = int(3 * R) + 2
            if not (k < X < W - k and k < Y < H - k): continue
            gy, gx = np.mgrid[Y - k:Y + k + 1, X - k:X + k + 1]; a = .42 * (.55 + .45 * np.sin(1.7 * t + 3 * p)) * np.exp(-(((gx - q[0]) ** 2 + (gy - q[1]) ** 2) / (R * R)) ** .9)
            P = o[Y - k:Y + k + 1, X - k:X + k + 1]; P += (np.array([214, 240, 255]) - P) * a[..., None]
        return o
    return n, fr


CLIPS = {'THK-F4-S12b-doorway-v5': doorway}
if __name__ == '__main__': h3.CLIPS = CLIPS; h3.main()
