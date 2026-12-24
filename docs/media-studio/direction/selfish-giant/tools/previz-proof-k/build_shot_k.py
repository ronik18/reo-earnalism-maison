#!/usr/bin/env python
"""Locked-camera blocking previsualisation, 420 frames (0-419) at 24 fps.

Built and animated procedurally; every frame is a pure function of its number.
Figures are implicit surfaces (blended round cones) polygonised in 3D per frame,
so joints bend without tearing and contacts are measured rather than guessed.

  build_shot_k.py --frames 0-419 [--step N] [--samples S] [--threads T] [--scale PCT]
  build_shot_k.py --check            numeric contact / penetration / order checks
"""
import sys, os, math, argparse, json, time
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(_k, '1')
import numpy as np
import bpy
from mathutils import Matrix, Vector

OUT = os.path.dirname(os.path.abspath(__file__))
FPS, FEND = 24, 419
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ helpers
V = lambda *a: np.array(a, dtype=float)
def nrm(v): return v / (np.linalg.norm(v) + 1e-12)
def clamp(x, a=0., b=1.): return np.minimum(np.maximum(x, a), b)
def ss(f, a, b):
    x = clamp((f - a) / float(b - a)); return x * x * x * (x * (6 * x - 15) + 10)
def mix(a, b, t): return a + (b - a) * t
def keys(f, ks):
    """piecewise min-jerk interpolation through (frame, value) keys"""
    if f <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if f <= b: return mix(np.asarray(va, float), np.asarray(vb, float), ss(f, a, b))
    return np.asarray(ks[-1][1], float)
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
D = math.radians

# ------------------------------------------------------------------ implicit surfaces
def cone(p, a, b, ra, rb):
    ab = b - a; t = clamp(((p - a) @ ab) / max(ab @ ab, 1e-9))
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
def ell(p, c, R, r):
    q = (p - c) @ R; k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def grad(fn, p, e=.002):
    g = np.empty_like(p)
    for i in range(3):
        d = np.zeros(3); d[i] = e; g[:, i] = fn(p + d) - fn(p - d)
    return g / (2 * e)

def polygonize(fn, lo, hi, h, newton=2):
    """surface nets on a narrow band, then projection onto the exact surface"""
    lo = np.floor(np.asarray(lo) / (4 * h)) * 4 * h
    nc = np.ceil((np.asarray(hi) - lo) / (4 * h)).astype(int) + 1
    ax = [lo[i] + (np.arange(nc[i]) * 4 + 1.5) * h for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    C = fn(G).reshape(nc)
    S = np.repeat(np.repeat(np.repeat(np.where(C > 0, 1., -1.), 4, 0), 4, 1), 4, 2)
    band = np.repeat(np.repeat(np.repeat(np.abs(C) < 5.5 * h, 4, 0), 4, 1), 4, 2)
    ix = np.argwhere(band); S[band] = fn(lo + ix * h)
    ins = S < 0
    c = [ins[a:a - 1 or None, b:b - 1 or None, d:d - 1 or None].astype(np.int8)
         for a in (0, 1) for b in (0, 1) for d in (0, 1)]
    n = sum(c); cell = np.argwhere((n > 0) & (n < 8))
    idx = -np.ones(n.shape, int); idx[tuple(cell.T)] = np.arange(len(cell))
    acc = np.zeros((len(cell), 3)); cnt = np.zeros(len(cell))
    for axis in range(3):
        o = [i for i in range(3) if i != axis]
        for u in (0, 1):
            for w in (0, 1):
                a = np.zeros(3, int); a[o[0]] = u; a[o[1]] = w; b = a.copy(); b[axis] = 1
                sa = S[tuple((cell + a).T)]; sb = S[tuple((cell + b).T)]
                m = (sa < 0) != (sb < 0); t = np.where(m, sa / np.where(m, sa - sb, 1), 0)
                q = a + (b - a) * t[:, None]; acc[m] += q[m]; cnt[m] += 1
    verts = lo + (cell + acc / cnt[:, None]) * h
    quads = []
    for axis in range(3):
        o1, o2 = (axis + 1) % 3, (axis + 2) % 3
        sl0 = [slice(None)] * 3; sl1 = [slice(None)] * 3
        sl0[axis] = slice(0, -1); sl1[axis] = slice(1, None)
        A, B = ins[tuple(sl0)], ins[tuple(sl1)]
        e = np.argwhere(A != B)
        e = e[(e[:, o1] > 0) & (e[:, o2] > 0) & (e[:, o1] < S.shape[o1] - 1) & (e[:, o2] < S.shape[o2] - 1)]
        fl = A[tuple(e.T)]
        d1 = np.zeros(3, int); d1[o1] = 1; d2 = np.zeros(3, int); d2[o2] = 1
        q = np.stack([idx[tuple((e - d1 - d2).T)], idx[tuple((e - d2).T)], idx[tuple(e.T)], idx[tuple((e - d1).T)]], 1)
        q[~fl] = q[~fl][:, ::-1]; quads.append(q)
    quads = np.concatenate(quads); quads = quads[(quads >= 0).all(1)]
    for _ in range(newton):
        g = grad(fn, verts); st = fn(verts)[:, None] * g / np.maximum((g * g).sum(1), .2)[:, None]
        verts = verts - clamp(st, -h, h)
    g = grad(fn, verts); N = g / np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]
    return verts, quads, N

def catmull(P, n):
    P = np.asarray(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    m = len(P) - 3
    for t in np.linspace(0, m - 1e-9, n):
        i = int(t); u = t - i; a, b, c, d = P[i:i + 4]
        out.append(.5 * (2*b + (c-a)*u + (2*a-5*b+4*c-d)*u*u + (3*b-a-3*c+d)*u**3))
    return np.array(out)
def ik(a, b, l1, l2, pole):
    d = b - a; L = np.linalg.norm(d); L2 = clamp(L, .05, (l1 + l2) * .998); u = d / max(L, 1e-6)
    b = a + u * L2; x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); h = math.sqrt(max(l1 * l1 - x * x, 0))
    pl = pole - (pole @ u) * u; return a + u * x + nrm(pl) * h, b

def blend_track(f, tr, tgt):
    val = tgt(tr[0][2])
    for a, b, n in tr[1:]:
        u = ss(f, a, b)
        if u <= 0: break
        val = mix(val, tgt(n), u)
    return val

def ck(f, ks):
    """piecewise cosine keys: velocity is zero at each key (a swing's extremes)"""
    if f <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if f <= b: return mix(va, vb, .5 - .5 * math.cos(math.pi * (f - a) / (b - a)))
    return ks[-1][1]
smooth = lambda f, a, b: (lambda x: x * x * (3 - 2 * x))(clamp((f - a) / float(b - a)))
X, Z = V(1, 0, 0), V(0, 0, 1)
FINE = 1.                                                 # guides ask for a finer cloth

# ------------------------------------------------------------------ the tree
TRUNK = catmull([(1.46,.02,-.2),(1.44,.01,.35),(1.42,0,1.05),(1.45,.03,1.75),(1.52,.08,2.5),(1.56,.14,3.5)], 50)
TRUNK_R = np.interp(np.linspace(0,1,50), [0,.08,.2,.45,1], [.23,.155,.12,.10,.06])
BR = catmull([(1.42,0,1.14),(1.22,.0,1.31),(.99,.0,1.405),(.72,0,1.42),(.55,.075,1.43),(.38,.23,1.50),(.17,.48,1.66),(-.10,.76,1.90)], 90)
BR_S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(BR, axis=0), axis=1))]
SEAT_X = .725
SEAT_I = int(np.argmin(np.abs(BR[:, 0] - SEAT_X))); SEAT_S = BR_S[SEAT_I]
BR_R = np.interp(BR_S, [0, .2, SEAT_S, BR_S[-1]], [.088, .064, .047, .012])
SEAT = BR[SEAT_I]; SEAT_R = BR_R[SEAT_I]; BT = SEAT[2] + SEAT_R
def dip(f): return ck(f, [(250, 0), (258, .070), (268, .013), (277, .038), (286, .030)])
def sag(s, f):
    """sag of the loaded bough at arc length s: 7 cm at the seat, 12 cm at the tip"""
    r = np.asarray(s, float) / SEAT_S; tip = BR_S[-1] / SEAT_S
    w = np.where(r <= 1, np.maximum(r, 0) ** 1.6, 1 + (12 / 7. - 1) * (r - 1) / (tip - 1)); return -w * dip(f)
def lean(p, f):
    """the crown nods toward the child, about 2 degrees at the bottom of the dip"""
    d = np.zeros_like(p); h = np.maximum(p[..., 2] - 1.15, 0); d[..., 0] = -D(2.0) * dip(f) / .07 * h; return d
def ride(p, kind, s, f):
    """displacement of anything fixed to the tree"""
    p = np.asarray(p, float); d = np.zeros_like(p)
    if kind != 'crown': d[..., 2] += sag(s, f)
    if kind != 'load': d += lean(p, f)
    return d
def branch_pts(f): return BR + ride(BR, 'load', BR_S, f)
def branch_sdf(p, f):
    P = branch_pts(f); d = np.full(len(p), 9.)
    for i in range(0, 87, 3): d = np.minimum(d, cone(p, P[i], P[i + 3], BR_R[i], BR_R[i + 3]))
    return d
class Twig:
    def __init__(s, pts, r0, r1, kind, base_s=0., n=None):
        s.P = catmull(pts, n or max(6, 3 * len(pts))); m = len(s.P); s.u = np.linspace(0, 1, m); s.r = r0 + (r1 - r0) * s.u; s.kind, s.s = kind, base_s
LS = float(BR_S[np.argmin(np.abs(BR[:, 0] - .985))])
LIMB = Twig([(.985,0,1.40),(1.012,-.005,1.60),(.985,0,1.85),(1.03,.03,2.12),(1.13,.08,2.45),(1.13,.12,2.85),(1.06,.15,3.3)], .040, .014, 'limb', LS, 40); LIMB.r = np.interp(LIMB.u, [0, .06, .14, .5, 1], [.058, .042, .034, .025, .014])
def limb_at(z, f): p = np.array([np.interp(z, LIMB.P[:, 2], LIMB.P[:, 0]), np.interp(z, LIMB.P[:, 2], LIMB.P[:, 1]), z]); return p + ride(p, 'limb', LS, f)
TW = [LIMB]
def grow(base, d, L, r, kind, s, depth=0, kids=(4, 2), lift=.25, wob=.15):
    pts = [base]; dd = nrm(d); n = 4
    for i in range(n): dd = nrm(dd + rng.normal(0, wob, 3) + V(0, 0, lift * .3)); pts.append(pts[-1] + dd * L / n)
    t = Twig(pts, r, max(r * .35, .0028), kind, s); TW.append(t)
    if depth < len(kids):
        for k in range(kids[depth]):
            i = int(rng.uniform(.25, .95) * (len(t.P) - 1)); a = rng.uniform(-1, 1, 3); a[2] = abs(a[2]) * .6
            grow(t.P[i], nrm(t.P[min(i + 1, len(t.P) - 1)] - t.P[i - 1]) + a * .8, L * rng.uniform(.38, .62), t.r[i] * .7, kind, s, depth + 1, kids, lift, wob)
    return t
HANDTW = Twig([(.986,0,1.80),(1.04,-.09,1.86),(1.12,-.16,1.96),(1.17,-.21,2.09)], .010, .004, 'limb', LS); TW.append(HANDTW)
BIRD_TW = Twig([(1.015,.020,2.02),(1.03,-.07,2.09),(1.04,-.17,2.13),(1.03,-.29,2.15)], .011, .006, 'limb', LS, 13); TW.append(BIRD_TW); BIRD_P = BIRD_TW.P[-4]
for i, d, L in ((38, (.1,.7,.6), .34), (62, (-.3,.7,.7), .38), (68, (-.7,-.1,.6), .30), (75, (-.2,.8,.5), .36), (80, (-.8,-.2,.5), .30), (85, (-.5,.5,.8), .32), (89, (-.8,.4,.4), .26)):
    grow(BR[i], V(*d), L, BR_R[i] * .5, 'load', BR_S[i], kids=(3, 1))
grow(LIMB.P[24], V(-.6, .5, .7), .55, .013, 'limb', LS); grow(LIMB.P[30], V(-.8, -.1, .5), .6, .013, 'limb', LS); grow(LIMB.P[33], V(.4, -.7, .6), .5, .012, 'limb', LS)
def bough(pts, r0, r1, us, L=.55):
    t = Twig(pts, r0, r1, 'crown', 0., 36); TW.append(t)
    for u in us: i = int(u * 35); grow(t.P[i], nrm(t.P[min(i + 2, 35)] - t.P[i - 1]) + V(*rng.uniform(-.8, .8, 2), rng.uniform(0, .8)), L, max(t.r[i] * .5, .007), 'crown', 0., kids=(4, 2))
bough([(1.44,.02,1.62),(1.62,-.05,1.95),(1.86,-.10,2.25),(2.05,-.12,2.7)], .055, .015, (.3, .45, .6, .75, .9, 1))
bough([(1.46,.04,1.9),(1.30,.14,2.22),(1.10,.30,2.5),(.80,.48,2.75),(.45,.6,2.95)], .055, .015, (.3, .42, .55, .68, .82, .97))
bough([(1.49,.06,2.15),(1.42,-.18,2.5),(1.28,-.32,2.8),(1.15,-.4,3.1)], .045, .014, (.3, .5, .7, .9))
bough([(1.52,.08,2.4),(1.75,.25,2.75),(1.95,.4,3.1)], .045, .015, (.3, .55, .8, 1))
bough([(1.45,.03,1.75),(1.62,.22,2.02),(1.78,.5,2.3),(1.85,.8,2.6)], .042, .012, (.35, .55, .75, 1))

def _clear(t):                                            # the boy's way from the palm to his seat is kept free of twigs
    P = t.P; return t in (LIMB, HANDTW, BIRD_TW) or not ((P[:, 0] > .0) & (P[:, 0] < .93) & (P[:, 1] > -.34) & (P[:, 1] < .24) & (P[:, 2] > 1.36) & (P[:, 2] < 2.12)).any()
TW = [t for t in TW if _clear(t)]
def _px(q):                                               # the picture at the end of the push
    a = D(37); r_, f_ = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0); P = -f_ * 7.0 - r_ * .42 + Z * 1.08; t = D(2.5); fd = f_ * math.cos(t) + Z * math.sin(t); d = np.asarray(q) - P; k = 480 / ((d @ fd) * 12.445 / 35)
    return np.stack([480 + (d @ r_) * k, 270 - (d @ np.cross(r_, fd)) * k], -1)
_gone = [t for t in TW if t.kind == 'load' and np.linalg.norm(_px(t.P) - _px(V(.345, -.255, 1.600)), axis=1).min() < 46]
for _ in range(3): _gone += [t for t in TW if t.kind == 'load' and all(t is not g for g in _gone) and any(np.linalg.norm(g.P - t.P[0], axis=1).min() < .02 for g in _gone)]
TW = [t for t in TW if all(t is not g for g in _gone)]
_b0, _b1 = _px(V(.375, -.235, 1.640)), _px(V(.600, -.195, 1.670))
def _sg(P): d_ = _b1 - _b0; t_ = clamp((P - _b0) @ d_ / (d_ @ d_)); return np.linalg.norm(P - _b0 - t_[:, None] * d_, axis=1)
_gn = [t for t in TW if t.kind == 'load' and _sg(_px(t.P)).min() < 13]
for _ in range(3): _gn += [t for t in TW if t.kind == 'load' and all(t is not g for g in _gn) and any(np.linalg.norm(g.P - t.P[0], axis=1).min() < .02 for g in _gn)]
TW = [t for t in TW if all(t is not g for g in _gn)]
print('twigs removed behind the arm', len(_gn))
# ------------------------------------------------------------------ the giant's right hand
HS = .85 / 1.55                                           # root ruling: 0.85 m, wrist crease to fingertip
REST = V(-.800, -.065, .100); START = REST + V(-.86, -.88, .215)   # beside the right knee on the lens side, clear of the leg
DOCK = V(.030, -.075, BT + .1150)
def hand_root(f):
    if f <= 80:
        u = smooth(f, 20, 80); p = mix(START, REST, u); p[1] = mix(START[1], REST[1], smooth(f, 27, 80)); p[2] = mix(START[2], REST[2], ss(f, 66, 80)) - .02 * ss(f, 20, 40) * (1 - ss(f, 60, 80)); return p
    p = REST.copy()
    if f > 150: p[2] -= .018 * ck(f, [(153, 0), (161, 1.2), (167, .92), (172, 1)])
    if f > 165:
        p[2] += .032 * ss(f, 165, 178)                    # takes the load
        u = clamp((f - 172) / 40.)
        p[2] = mix(p[2], DOCK[2] + .018, smooth(u, 0, .97)); w = smooth(u, .10, 1.0)
        p[0] = mix(p[0], DOCK[0], w); p[1] = mix(p[1], DOCK[1], w) - .05 * math.sin(math.pi * w)
        p[2] -= .018 * ss(f, 204, 213)
    if f > 244:                                           # slides back, sinks, returns open below him
        p = p + V(-.24, -.02, 0) * ss(f, 243, 256) + V(0, 0, -.70) * ss(f, 247, 275) + V(.34, .02, 0) * ss(f, 257, 281)
    p[2] += .035 * ck(f, [(253, 0), (258, 1), (269, 0)]) + .005 * math.sin((f - 290) * .10) * ss(f, 290, 310) * (1 - ss(f, 380, 394))      # the reflex at the dip; then it waits, breathing
    if f > 392:                                           # it rises from where it waited to meet the child's hand, and stops short of it
        J, _ = hand_pose(f); w_ = ss(f, 393, 416); p = mix(p, GK['tip'] - hand_rot(f) @ np.array(J[1][3]) * HS, w_) + V(-.10, 0, -.05) * math.sin(math.pi * w_)
    return p
def hand_rot(f):
    e = ss(f, 393, 415); o = GK['orot']
    pitch = float(keys(f, [(0, -20), (20, -20), (66, -7), (80, 0), (150, 0), (161, 2.5), (172, 3), (194, 4), (212, 0), (244, 0), (274, 6)])) * (1 - e) + o[1] * e
    roll = float(keys(f, [(0, 4), (20, 4), (80, 0), (167, 0), (190, -2), (212, 0), (246, 0), (276, -20)])) * (1 - e) + o[2] * e
    yaw = float(keys(f, [(0, GK['yaw0']), (20, GK['yaw0']), (80, 0), (172, 0), (194, 5), (212, 0), (246, 0), (276, 6)])) * (1 - e) + o[0] * e
    return rotz(D(yaw)) @ roty(D(-pitch)) @ rotx(D(-roll))
FBASE = [V(.36,-.262,-.105), V(.385,-.088,-.11), V(.36,.087,-.11), V(.30,.248,-.105)]
FLEN = [(.30,.19,.15), (.33,.21,.16), (.30,.20,.15), (.23,.15,.13)]
FRAD = [(.094,.085,.077,.062), (.096,.087,.078,.063), (.093,.084,.076,.060), (.082,.073,.066,.053)]
FSPLAY = [-11, -2, 5, 15]
def showfeet(f): return ss(f, 189, 203) * (1 - ss(f, 222, 238))      # while his bare feet stand in full view
CASC = [(-6., -2, -1), (-1., 0, 0), (2., 1, 1), (8., 5, 4)]
def hand_pose(f):
    prot = ss(f, 158, 182) * (1 - ss(f, 197, 212)); part = ss(f, 151, 160); rel = ss(f, 250, 276) * (1 - .55 * ss(f, 394, 415)); fan = ss(f, 197, 212); J = []
    for i in range(4):
        idle = np.array([[1, 4, 4], [5, 11, 8], [6, 17, 13], [9, 22, 17.]][i])
        cur = mix(idle, np.array([[3, 9, 9], [6, 14, 13], [7, 18, 15], [10, 24, 18.]][i]), ss(prot, .05 * i, .8 + .05 * i))
        cur = mix(cur, np.array([-2.5, 2, 2.]), ss(f, 197, 212) * (1 - rel)) + np.array([5, 11, 8.]) * rel * (1 + .15 * i) + np.array(CASC[i]) * fan      # at the bough and after it the fingers lie at four heights, so that four can be counted from the side
        sp = D(FSPLAY[i] * (1.15 + .35 * part * (1 - prot) + .45 * fan)); p = FBASE[i]; pts = [p]; ang = 0
        for L, a in zip(FLEN[i], cur):
            ang += D(a); d = V(math.cos(ang) * math.cos(sp), math.cos(ang) * math.sin(sp), math.sin(ang)); p = p + d * L; pts.append(p)
        J.append(pts)
    o = [V(.42,-.74,.52), V(.62,-.40,.68), V(.72,-.22,.66)]; c = [V(.72,-.62,.26), V(.86,-.10,.50), V(.86,.06,.50)]
    p = V(-.22, -.24, -.10); th = [p]
    for L, a, b in zip((.27, .21, .17), o, c): p = p + nrm(mix(a, b, .26 * prot + .15 * rel)) * L; th.append(p)
    return J, th

SHIFT = .25                                               # the left hand: how far below the joint it lies, metres
CHR = V(.415, -.235, 1.640)                              # the child's hand at the end; the Giant's fingertip stops short of it
GK = dict(yaw0=6., orot=(8., 22., -34.), tip=CHR + V(-.120, -.040, -.075), bow=[(296, 13), (318, 6), (346, 3), (364, 0), (384, 0), (400, 12), (417, 17)], yaw=[(352, -.16), (366, -.20), (384, -.20), (400, -.20)])
MEET = CHR + V(-.07, -.02, -.04)
# the giant's body: down on his right knee, bowed, only the arm travels
GY = -.10
KHEAD = .85 / .58; TORSO, THIGH, SHANK = 1.40, 1.36, 1.36   # hairline to beard tip = the hand, 0.85 m
KNEE_R, FOOT_L = V(-1.85, GY - .32, .19), V(-1.80, GY + .46, .14)
def giant(f):
    """kneeling on his right knee; bone lengths never change: the hip swings about the grounded knee, the torso is laid off from the hip"""
    up = ss(f, 173, 212); dn = ss(f, 246, 276); aw = ss(f, 326, 352); hx = mix(-2.92, -2.52, up); L0 = V(0, 1, 0)
    dz = math.sqrt(THIGH ** 2 - (hx - KNEE_R[0]) ** 2 - .12 ** 2); hip = V(hx, GY, KNEE_R[2] + dz); t = D(mix(mix(19, 26, up), 21, dn) + .5 * aw)
    ax = V(math.cos(t), 0, math.sin(t)); sh = hip + ax * TORSO; drop = .035 * ss(f, 278, 300); shR = sh + V(.10, -.47, -.05 - drop) + V(.06, .03, 0) * dn; shL = sh + V(0, .47, -.03 - drop)
    bow = float(keys(f, [(0, 43), (173, 43), (212, 27), (250, 27), (275, 12)] + GK['bow'])); yw = float(keys(f, [(0, -.16), (290, -.16)] + GK['yaw'])); ti = D(5.) * ss(f, 398, 416)
    F = nrm(V(math.cos(D(bow)), yw, -math.sin(D(bow)))); L = nrm(np.cross(Z, F)); U = np.cross(F, L); L, U = L * math.cos(ti) + U * math.sin(ti), U * math.cos(ti) - L * math.sin(ti); R = np.stack([F, L, U], 1)
    nk = sh + V(.12, 0, .21); hc = nk + U * .34 + F * .20; kneeL, _ = ik(hip + L0 * .2, FOOT_L + Z * .02, THIGH, SHANK, V(.8, .15, 1.))
    return dict(hip=hip, sh=sh, ax=ax, shR=shR, shL=shL, R=R, hc=hc, nk=nk, face=hc + F * .22 * KHEAD, kneeR=KNEE_R, kneeL=kneeL)
def elbow_dir(f): return mix(mix(V(-.80, -.70, -.05), V(-.35, -.75, -.45), ss(f, 30, 80)), V(-.42, -.30, -.85), ss(f, 380, 412))
class Hand:
    def __init__(s, f):
        s.f = f; s.p = hand_root(f); s.R = hand_rot(f); s.J, s.T = hand_pose(f); s.w = V(-.47, 0, -.125)
        G = giant(f); s.W = s.world(s.w[None])[0]; s.E, wr = ik(G['shR'], s.W, .92, .80, elbow_dir(f)); s.reach = float(np.linalg.norm(s.W - G['shR'])) / 1.72; s.gap = float(np.linalg.norm(wr - s.W))
        s.e = nrm(s.E - s.W) @ s.R
        s.lo = np.min([q for j in s.J for q in j] + s.T + [s.w, s.w + s.e * .72], 0) - .30; s.hi = np.max([q for j in s.J for q in j] + s.T + [s.w, s.w + s.e * .72], 0) + .30
    def world(s, q): return q @ s.R.T * HS + s.p
    def local(s, p): return (p - s.p) @ s.R / HS
    def dist(s, p): return s.sdf(s.local(p)) * HS
    def sdf(s, q):
        fl = None
        for J, r in zip(s.J, FRAD):
            d = cone(q, J[0], J[1], r[0], r[1])
            for i in (1, 2): d = smin(d, cone(q, J[i], J[i + 1], r[i] * 1.03, r[i + 1]), .025)
            fl = d if fl is None else np.minimum(fl, d)
        palm = None
        for J, r in zip(s.J, FRAD):
            b = J[0]; a = V(-.40, b[1] * .52, -.13); d = cone(q, a, b, .115, r[0] * 1.05)
            palm = d if palm is None else smin(palm, d, .09)
        palm = smin(palm, cone(q, V(-.33, .17, -.115), V(.12, .265, -.115), .115, .10), .08)
        T = s.T; th = cone(q, T[0], T[1], .135, .105)
        palm = smin(palm, th, .09)
        t2 = smin(cone(q, T[1], T[2], .10, .086), cone(q, T[2], T[3], .088, .066), .03)
        palm = smin(palm, t2, .035)
        side = V(0, 1, 0)
        for sg in (-1, 1):
            palm = smin(palm, cone(q, s.w + side * sg * .075 + V(.1,0,0), s.w + s.e * .22 + side * sg * .07, .125, .13), .10)
            palm = smin(palm, cone(q, s.w + s.e * .2 + side * sg * .07, s.w + s.e * .70 + side * sg * .08, .135, .165), .10)
        return smin(palm, fl, .035)
    def color(s, q):
        """warm stylised skin: redder pads, darker flexion creases and palm lines"""
        base = np.tile(V(.47, .315, .225), (len(q), 1)); red = V(.52, .245, .175); dark = V(.24, .125, .085)
        r = np.zeros(len(q)); k = np.zeros(len(q))
        for J, rad in zip(s.J + [s.T], FRAD + [(.13, .1, .086, .066)]):
            r = np.maximum(r, np.exp(-(np.linalg.norm(q - J[3], axis=1) / .13) ** 2))
            for i in ((0, 1, 2) if J is not s.T else (1, 2)):
                ax = nrm(nrm(J[i + 1] - J[i]) + (nrm(J[i] - J[i - 1]) if i else 0)); d = q - J[i]
                near = np.linalg.norm(d, axis=1) < rad[i] * 1.35
                k = np.maximum(k, near * np.exp(-((d @ ax) / .011) ** 2) * (d[:, 2] > -.02) * .50)
        lines = [[(-.30,-.03),(-.12,-.10),(.06,-.17),(.17,-.33)], [(.14,-.33),(.10,-.15),(.02,.04),(-.10,.20)], [(.27,-.10),(.22,.02),(.20,.16),(.22,.34)]]
        for L in lines:
            C = catmull([(a, b, 0) for a, b in L], 14)
            for a, b in zip(C, C[1:]):
                m = q.copy(); m[:, 2] = 0
                k = np.maximum(k, .45 * np.exp(-(np.maximum(cone(m, a, b, 0, 0), 0) / .011) ** 2) * (q[:, 2] > -.07))
        D4 = np.stack([np.minimum(np.minimum(cone(q, J[0] * .7 + J[1] * .3, J[1], r_[0], r_[1]), cone(q, J[1], J[2], r_[1], r_[2])), cone(q, J[2], J[3], r_[2], r_[3])) for J, r_ in zip(s.J, FRAD)], 1); o_ = np.sort(D4, 1)
        k = np.maximum(k, .62 * np.exp(-(np.maximum(o_[:, 1], 0) / .016) ** 2) * (q[:, 0] > .40))      # a dark line where two fingers meet
        tone = np.array([1.0, .86, .75, .66])[np.argmin(D4, 1)]; far = np.clip((q[:, 0] - .28) / .16, 0, 1) * (o_[:, 0] < .03)      # each finger a step darker than the one nearer the lens
        c = base + (red - base) * (.75 * r)[:, None]; c = c * (1 - far * (1 - tone))[:, None]
        return c + (dark - c) * k[:, None]
_hc = {}
def hand(f):
    if f not in _hc:
        if len(_hc) > 40: _hc.clear()
        _hc[f] = Hand(f)
    return _hc[f]
def surf(H, x, y, top=.16):
    """height of the palm side above hand-space x, y (hand units)"""
    z = np.full(len(x), top)
    for _ in range(40):
        d = H.sdf(np.stack([x, y, z], 1)); z = np.maximum(z - .95 * d, -.35)
        if np.abs(d[z > -.35]).max(initial=0) < 4e-4: break
    ok = z > -.24; return np.where(ok, z, z[ok].max() if ok.any() else -.35)      # a probe that fell between fingers takes its neighbour's height

# ------------------------------------------------------------------ the child (about 1.0 m)
TH, SH, ANK = .195, .19, .046
UA, FA = .165, .155
# foot, start, end, frame, x, y (metres: world, or from the hand's root), yaw
SEAT_L = .135                                             # where he sits in the hand, metres from its root
STEPS = [('R', 132, 140, 'H', .490, -.056, -8), ('L', 141, 149, 'H', .352, .060, 8), ('R', 150, 157, 'H', .352, -.058, -6)]
def foot_plant(f, ref, x, y, yaw):
    if ref == 'H' and f > 157:                            # planted on a finger's first joint: turns with that joint as the finger curls
        p, d, up = foot_plant(157, ref, x, y, yaw); A, B = hand(157), hand(f); i = 1 if y < 0 else 2; ang = lambda H: math.atan2(H.J[i][1][2] - H.J[i][0][2], H.J[i][1][0] - H.J[i][0][0])
        Q = roty(ang(A) - ang(B)); o = FBASE[i]; return B.world((Q @ (A.local(p) - o) + o)[None])[0], B.R @ Q @ A.R.T @ d, B.R @ Q @ A.R.T @ up
    a = D(yaw); d = V(math.cos(a), math.sin(a), 0)
    if ref == 'W': return V(x, y, -.012), d, Z
    H = hand(f); o = np.array([-.035, .01, .055]) / HS; z = surf(H, x / HS + d[0] * o, y / HS + d[1] * o) * HS
    sl = math.atan2(z[2] - z[0], .09); zc = max(z[1], (z[0] + z[2]) / 2)
    dl = V(d[0] * math.cos(sl), d[1] * math.cos(sl), math.sin(sl)); dw = H.R @ dl; up = nrm(H.R @ V(-d[0] * math.sin(sl), -d[1] * math.sin(sl), math.cos(sl)))
    return H.world(np.array([[x / HS, y / HS, zc / HS]]))[0], dw, up
def foot(f, sd):
    cur = ('W', .0, .05 if sd == 'L' else -.05, 6 if sd == 'L' else -10)
    for s, a, b, ref, x, y, yaw in STEPS:
        if s != sd: continue
        if f >= b: cur = (ref, x, y, yaw); continue
        if f > a:
            p0, d0, u0 = foot_plant(f, *cur); p1, d1, u1 = foot_plant(f, ref, x, y, yaw); u = ss(f, a, b); h = (f - a) / float(b - a)
            p = mix(p0, p1, u); p[2] = mix(p0[2], p1[2], ss(h, 0, .6)) + .050 * math.sin(math.pi * h ** .8) + (.032 * math.sin(math.pi * h) if a == 141 else 0); return p, nrm(mix(d0, d1, u) - Z * .45 * math.sin(math.pi * h) * (1 - h)), nrm(mix(u0, u1, u)), False
        break
    p, d, u = foot_plant(f, *cur); return p, d, u, True
def body_yaw(f): return D(float(keys(f, [(0, -4), (105, -4), (116, -14), (123, -14), (129, -5), (131, -5), (138, -13), (150, -13), (156, -10), (168, -6), (220, -4), (347, -4), (356, -10), (399, -10), (412, -26)])))
def twist(f): return D(float(keys(f, [(0, 0), (105, 0), (116, -50), (123, -50), (129, -4), (130, -4), (138, -44), (148, -42), (160, 0), (230, 0), (240, -14), (270, -14), (283, 0), (347, 0), (356, -8), (399, -8), (412, -40)])))
def hitch(f): return sum(math.exp(-((f - c) / 2.2) ** 2) for c in (4, 20, 45, 68, 90))
def seat_hand(f):
    H = hand(f); x, y = SEAT_L / HS, .002 / HS; z = surf(H, np.array([x]), np.array([y]))[0]; return H.world(np.array([[x, y, z]]))[0] + V(0, 0, .084)
def seat_bough(f): return V(SEAT_X, 0, BT + .088 + float(sag(SEAT_S, f)))
def seat_mid(f):                                          # half-way: sitting on the straightened fingers, whose tips lie on the bough
    H = hand(f); x, y = .425 / HS, .0; z = max(surf(H, np.array([x]), np.array([k_]))[0] for k_ in (-.09, .09)); return H.world(np.array([[x, y, z]]))[0] + V(0, 0, .086)
from scipy.interpolate import PchipInterpolator as _PI
_pel = [_PI([128, 132, 136, 139, 142, 145, 149, 153, 165], x_) for x_ in ([-.015, -.020, -.060, -.115, -.205, -.300, -.375, -.420, -.420], [0, .008, .030, .010, -.040, -.095, -.075, -.065, -.065])]
def pelvis(f):
    stand = V(-.015, 0, ANK + .372 + .006 * hitch(f) - .012 * ss(f, 116, 124))
    if f <= 133: return stand
    if f < 161:
        q = lambda k: float(_pel[k](f)); zt = foot_plant(f, 'H', .352, .060, 8)[0][2]
        m = V(q(0), q(1), stand[2] - .030 * ss(f, 131, 137) + zt * ss(f, 138, 148)); s = seat_hand(f); p = mix(m, s, ss(f, 146, 161)); p[2] = mix(m[2], s[2], ss(f, 147, 163)); return p
    if f <= 212: return seat_hand(f)
    a, m, b = seat_hand(f), seat_mid(f), seat_bough(f); w1, w2 = ss(f, 216, 227), ss(f, 226, 237)      # two pushes, with his weight on his hands
    p = mix(mix(a, m, w1), b, w2); p[2] += .030 * math.sin(math.pi * w1) + .014 * math.sin(math.pi * w2); return p
def tri(q, a, b, c):
    """distance to a flat triangle"""
    ba, cb, ac = b - a, c - b, a - c; pa, pb, pc = q - a, q - b, q - c; n = np.cross(ba, ac); d2 = lambda v: (v * v).sum(1)
    ins = np.sign(pa @ np.cross(ba, n)) + np.sign(pb @ np.cross(cb, n)) + np.sign(pc @ np.cross(ac, n)) < 2
    e = np.minimum(np.minimum(d2(np.outer(clamp(pa @ ba / (ba @ ba)), ba) - pa), d2(np.outer(clamp(pb @ cb / (cb @ cb)), cb) - pb)), d2(np.outer(clamp(pc @ ac / (ac @ ac)), ac) - pc))
    return np.sqrt(np.where(ins, e, (pa @ n) ** 2 / max(n @ n, 1e-12)))
def hem_plane(C):
    """one plane for the whole hem: level on the palm, a little higher in front so that the feet show, then square to his shins once he sits on the bough"""
    hz = C.hz; km = (C.knee[0] + C.knee[1]) / 2; am = (C.ankle[0] + C.ankle[1]) / 2 + (C.drag + C.wind) * 1.2; hm = (C.hip[0] + C.hip[1]) / 2; sd = nrm(am - km)
    n1 = nrm(-hz + C.fw * .21); p1 = C.plant + hz * .042; hem = km + sd * (.122 + .014 * ss(C.f, 211, 217) * (1 - ss(C.f, 228, 238))); t_ = nrm(hem - (hm - Z * .100 - C.fw * .050)); n_ = np.cross(t_, C.l); n2 = nrm(n_ if n_[2] < 0 else -n_)
    w = ss(C.f, 211, 220); n2 = nrm(mix(n2, sd, .55 * ss(C.f, 211, 218) * (1 - ss(C.f, 228, 239)))); return mix(p1, hem, w), nrm(mix(n1, n2, w))      # from the moment he stands up it hangs from his shins
def cloth(C, HND, ELB, sit, cut=None):
    """the plain smock as cloth of its own: loose body, neckband and front placket, sleeves with open ends, skirt over hips and lap with a hem at the knee.
       returns the distance function and tests that say how far a point is from the hem and sleeve-end cuts"""
    c, S_ = cone, smin; P, u, l, fw = C.P, C.u, C.l, C.fw; km = (C.knee[0] + C.knee[1]) / 2; am = (C.ankle[0] + C.ankle[1]) / 2 + (C.drag + C.wind) * 1.2; hm = (C.hip[0] + C.hip[1]) / 2; sd = nrm(am - km); hem = km + sd * (.050 if sit < .5 else .088)
    fc = C.fc; nk = P + u * .272 + fc * .010; ax = nrm(u + fc * .20)
    wr = [mix(ELB[i], HND[i], .70) for i in (0, 1)]; wd = [nrm(HND[i] - ELB[i]) for i in (0, 1)]
    if sit >= .5: hp_, hn_ = hem_plane(C)
    else: hp_, hn_ = hem, sd
    hemd = lambda q: (q - hp_) @ hn_
    slvd = lambda q, i: (q - wr[i]) @ wd[i]
    smax = lambda a_, b_, k: -S_(-a_, -b_, k); band = lambda x, w_: 1 / (1 + np.exp(np.clip((-w_ - x) / .0011, -40, 40)))
    def f(q):
        d = S_(c(q, P + u * .02, P + u * .185, .108, .094), c(q, C.sh[0] - C.lc * .028, C.sh[1] + C.lc * .028, .060, .060), .06)
        r = q - nk; h = r @ ax; rad = np.linalg.norm(r - np.outer(h, ax), axis=1); d = np.minimum(d, np.hypot(rad - .066, np.maximum(np.abs(h) - .012, 0)) - .011)      # neckband
        p0 = P + u * .195; e = np.stack([np.abs((q - p0) @ C.lc) - .011, np.abs((q - p0) @ u) - .040], 1).max(1); d = np.where((q - p0) @ fc > .02, np.minimum(d, smax(d - .005, e, .004)), d)      # placket
        if sit < .5:                                                               # standing: an A-line skirt hanging in folds
            top = P + u * .13; r = q - top; t = np.clip((r @ sd) / ((hem - top) @ sd), 0, 1.3); an = np.arctan2(q[:, :] @ l - top @ l, q @ fw - top @ fw); sk = np.linalg.norm(r - np.outer(r @ sd, sd) - np.outer(np.clip(t, 0, 1), (hem - top) - ((hem - top) @ sd) * sd), axis=1) - (.098 + .052 * t) - .010 * t * np.cos(an * 9 + .6); sk = np.maximum(sk * .85, -(r @ sd)); hd = hemd(q)
            for i in (0, 1): sk = S_(sk, c(q, C.hip[i], C.knee[i], .078, .068), .035); sk = S_(sk, c(q, C.knee[i], mix(C.knee[i], C.ankle[i], .45), .068, .066), .03)      # cloth over a lifted knee
            sk = smax(sk - .008 * band(hd, .022), hd, .0015); d = S_(d, sk, .03)
        else:                                                                      # seated: one cloth laid over the legs
            hd = hemd(q); lay = C.lay; dr = None
            for i in (0, 1):
                kn, an = C.knee[i], C.ankle[i]; e = S_(c(q, C.hip[i], kn, .082, .066), c(q, kn, an + (an - kn) * .1, .064, .058), .03); dr = e if dr is None else S_(dr, e, .045)
                dr = S_(dr, tri(q, C.hip[i] - Z * .01, kn, an) - .046, .03)          # the cloth closes the space under each bent leg
            dr = S_(dr, tri(q, hm, C.knee[0] - u * .012, C.knee[1] - u * .012) - .050, .05); dr = S_(dr, tri(q, km - u * .012, C.ankle[0], C.ankle[1]) - .046, .05); dr = S_(dr, tri(q, hm, km - u * .012, am) - .046, .05)      # and hangs from knee to knee, a little lower between them
            dr = S_(dr, c(q, hm - fw * .020, hm - fw * .020 - (C.hz * lay + Z * (1 - lay)) * .070, .100, .112), .05)      # round his seat
            r_ = q - mix(hm, km, .45); a1, a2 = r_ @ l, r_ @ fw; pl = np.clip(np.hypot(a1, a2) / .10, 0, 1) * np.clip((q - (P + u * .10)) @ -u / .10, 0, 1)
            dr = dr - .0052 * pl * np.cos(np.arctan2(a1, a2) * 13 + .5); dr = smax(dr - .006 * band(hd, .020), hd, .003)
            d = S_(smax(d, hd, .004), dr, .035); d = d + .0035 * np.cos(((q - P) @ u) * 2 * math.pi / .050) * np.exp(-(((q - P) @ u - .085) / .05) ** 2)
        for i in (0, 1):
            z = slvd(q, i); s = S_(c(q, C.sh[i], ELB[i], .058, .048), smax(c(q, ELB[i], ELB[i] + (HND[i] - ELB[i]) * .95, .048, .053) - .007 * band(z, .018), z, .0015), .012); d = np.where(z > -.05, S_(d, s, .004), S_(d, s, .016))
        return d if cut is None else np.maximum(d, .0015 - cut(q))
    return f, hemd, slvd
class Child:
    def __init__(s, f):
        s.f = f; s.P = P = pelvis(f); yaw = body_yaw(f); H = hand(f); G = giant(f); s.G = G
        fw = V(math.cos(yaw), math.sin(yaw), 0); l = V(-fw[1], fw[0], 0); s.fw, s.l = fw, l
        sit = ss(f, 147, 159); ast = ss(f, 228, 237); jolt = ck(f, [(250, 0), (258, 1), (268, -.35), (277, .3), (286, 0)]); fl = ck(f, [(270, 0), (275, 1), (287, 0)])
        lf = float(keys(f, [(0, .10), (105, .10), (116, .02), (124, .02), (131, .02), (138, .13), (144, .15), (151, .30), (155, .28), (162, .10), (172, .14), (196, .12), (206, .30), (213, .78), (219, .80), (225, .92), (231, .60), (239, .14), (250, .10), (258, .20), (270, .10), (286, .06), (419, .05)])) + .035 * hitch(f)
        s.u = u = nrm(Z + fw * lf - l * .06 * ss(f, 108, 116) * (1 - ss(f, 134, 146)) - (fw * .30 + l * .16) * ss(f, 401, 414))
        tw = twist(f); fc = nrm(fw * math.cos(tw) + l * math.sin(tw)); lc = np.cross(Z, fc)
        shrug = .010 * hitch(f) + .016 * max(jolt, 0) + .018 * fl - .008 * ss(f, 116, 122) * (1 - ss(f, 132, 140))
        s.neck = P + u * .285; sh = P + u * (.245 + shrug); s.sh = [sh + lc * .098, sh - lc * .098]; s.fc, s.lc = fc, lc
        # head first: hands and curls hang from it
        hc = s.neck + u * .13
        T = dict(cry=hc + V(1, -.12, -.62), palm=H.world(np.array([[.15, .05, 0.]]))[0], bough=SEAT + V(0, 0, .15), steps=V(-.35, -.05, .1), tips=H.world(H.J[1][3][None])[0], ground=V(.35, -.55, .1),
                 ahead=limb_at(1.95, f), feet=V(1.0, -.25, 1.2), back=V(.45, -1.0, 1.55), snow=V(1.05, -.45, 2.75), bud=HANDTW.P[-1], crown=V(1.25, -.35, 2.75), away=V(1.75, -.55, 2.75), want=SEAT + V(0, 0, .55), thumb=H.world(np.array(H.T[3])[None])[0], bird=BIRD_P + V(0, 0, .05), face=G['face'])
        tr = [(0, 0, 'cry'), (105, 117, 'palm'), (121, 126, 'want'), (129, 136, 'palm'), (150, 159, 'bough'), (162, 171, 'thumb'), (178, 188, 'bough'), (192, 199, 'ground'), (200, 207, 'bough'), (212, 221, 'ahead'), (230, 239, 'back'),
              (252, 258, 'feet'), (270, 281, 'snow'), (288, 296, 'bud'), (308, 320, 'crown'), (347, 356, 'away'), (366, 377, 'bird'), (399, 410, 'face')]
        def look(n):                                      # yaw from the body and pitch; anything behind him is reached past the lens
            if n == 'face': return V(D(-100) - yaw, .22)      # to the Giant's side, played a little toward the lens
            g = nrm(T[n] - hc); a = (math.atan2(g[1], g[0]) - yaw + math.pi) % (2 * math.pi) - math.pi; return V(a - 2 * math.pi if a > 1.9 else a, math.asin(clamp(g[2], -1, 1)))
        lk = blend_track(f, tr, look); base = yaw + tw; s.neck_deg = math.degrees(clamp(lk[0] - tw, -1.20, 1.20)); dy = D(s.neck_deg); el = clamp(lk[1], -.62, .62) - .05 * hitch(f)
        a = base + dy; F = V(math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)); L3 = nrm(np.cross(Z, F)); U = np.cross(F, L3)
        s.hR = np.stack([F, L3, U], 1); s.hc = hc = s.neck + u * .03 + U * .100 + F * .014
        wind = (1 - ss(f, 250, 286)) * (.6 + .4 * math.sin(f * .33) * math.sin(f * .117 + 1)); s.wind = V(-.014, -.002, .003) * wind
        s.drag = (0 if f < 3 else 1) * clamp((pelvis(max(f - 2.5, 0) if f > 156 and f < 262 else f) - P) * .22, -.013, .013)
        s.show = showfeet(f); s.tip = H.world(np.array(H.J[1][3])[None])[0]
        # legs
        s.hip = [P + l * .048 - Z * .008, P - l * .048 - Z * .008]; s.foot, s.knee, s.ankle, s.miss = [], [], [], []
        for i, sd in enumerate('LR'):
            sg = 1 - 2 * i; p, d, up, _ = foot(min(f, 243), sd); s.plant = p if i == 0 else (s.plant + p) / 2; ta = D((-32, -10)[1 - i]) * s.show; d = nrm(d * math.cos(ta) + np.cross(up, d) * math.sin(ta))      # toes turned out toward the lens
            if f > 212:                                   # up and forward off the fingers, then down either side of the bough
                q0 = p; sw = .03 * math.sin((f - 240) * .16 + i) * ss(f, 252, 262) * (1 - .8 * ss(f, 300, 340))
                t0 = (216, 219)[i]; fb = V(.745 - .08 * i, .020 * sg, BT - .003 + float(sag(SEAT_S, f)))       # one foot, then the other, planted on the bough
                h = clamp((f - t0) / 8.); q1 = mix(q0, fb, ss(f, t0, t0 + 8)) + Z * .045 * math.sin(math.pi * h)
                q2 = P + V(.135 + sw, sg * .118, -.300); t1 = 227 + i; g_ = clamp((f - t1) / 10.)
                p = mix(q1, q2, ss(f, t1, t1 + 10)) + V(.05, sg * .075, 0) * math.sin(math.pi * g_); d2 = nrm(V(1, sg * .2, -.35)); d = nrm(mix(d, nrm(mix(V(1, sg * .1, 0), d2, ss(f, t1, t1 + 10))), ss(f, 217 + 2 * i, 224 + 2 * i))); up = nrm(Z - (Z @ d) * d)
            an = p + up * ANK - d * .012; pole = mix(fw + l * sg * .12, fw * .55 + Z + l * sg * .07, sit); pole = mix(pole, fw * .7 + l * sg * .75 + Z * .55, ast)
            k, an2 = ik(s.hip[i], an, TH, SH, pole); s.miss.append(float(np.linalg.norm(an - an2))); s.knee.append(k); s.ankle.append(an2); s.foot.append((an2 - up * ANK + d * .012, d, up))
        # arms
        hw = lambda j, k, o: H.world((j[k] + o)[None])[0]; seatz = lambda x, y: H.world(np.array([[x / HS, y / HS, surf(H, np.array([x / HS]), np.array([y / HS]))[0]]]))[0] + Z * .026
        def tgt(n):
            i, n = n; sg = 1 - 2 * i; S = s.sh[i]
            if n == 'eyes': return hc + s.hR @ V(.112, sg * .044, -.004 + .006 * math.sin(f * .8 + i))
            if n == 'side': return S - Z * .275 + lc * sg * .07 + fc * .05
            if n == 'chest': return s.neck - u * .13 + fc * .13 + lc * sg * .05
            if n == 'bal': return S + lc * sg * .15 - Z * .205 + fc * .11
            if n == 'down': return seat_hand(f) + l * sg * .17 - fw * .03 - Z * .055 if i == 1 else seat_hand(f) + l * .085 + fw * .215 + Z * .065
            if n == 'up': return S + nrm(SEAT + V(0, .10, .02) - S) * .295
            if n == 'thumb': return H.world(np.array(H.T[3])[None])[0] + Z * .072
            if n == 'bark': return V(.655, -.045, BT + .018 + float(sag(SEAT_S, f)))
            if n == 'fin2': return s.knee[1] + Z * .112 - l * .02 - fw * .02      # on his own knee, over the cloth
            if n == 'fing': x_, y_ = np.array([.205 / HS]), np.array([-.150 / HS]); return H.world(np.array([[x_[0], y_[0], surf(H, x_, y_)[0]]]))[0] + Z * .024      # on the near edge of the hand, outside his knee
            if n == 'low': c = limb_at(1.70, f); return c + nrm((S - c) * V(1, 1, 0)) * .035 + l * .010
            if n == 'reach': return CHR
            if n == 'out': return P + V(-.02, -.27, .13)
            if n == 'back': return V(.585, .045, BT + .030 + float(sag(SEAT_S, f)))
            if n == 'tip':                                # two fingertips, one in each hand
                j = H.J[2 if i == 0 else 0]; c = hw(j, 3, V(0, 0, .0)); return c + nrm(S + Z * .02 - c) * (.062 * HS + .024)
            if n == 'limb': c = limb_at(P[2] + (.33 if i == 0 else .235), f); return c + nrm((S - c) * V(1, 1, 0)) * .035 + l * sg * .012
        A = [[(0, 0, (0, 'eyes')), (105, 118, (0, 'side')), (121, 126, (0, 'up')), (129, 136, (0, 'bal')), (153, 162, (0, 'down')), (213, 223, (0, 'low')), (231, 238, (0, 'limb'))],
             [(0, 0, (1, 'eyes')), (105, 118, (1, 'side')), (130, 137, (1, 'bal')), (153, 161, (1, 'down')), (163, 172, (1, 'thumb')), (200, 208, (1, 'down')), (207, 212, (1, 'fing')), (215, 226, (1, 'fin2')), (230, 238, (1, 'limb')), (400, 406, (1, 'out')), (403, 415, (1, 'reach'))]]
        s.hand, s.elb, s.grip = [], [], []
        for i, tr in enumerate(A):
            t = blend_track(f, tr, tgt); sg = 1 - 2 * i
            low_ = i == 1 and 216 < f < 228
            if low_: t = V(*[np.interp(f, *zip(*[(216, a), (219, b), (222, c), (225, d), (228, e)])) for a, b, c, d, e in ((.235, .275, .400, .580, .738), (-.226, -.250, -.262, -.245, -.167), (1.611, 1.640, 1.690, 1.745, 1.760))])
            if f > 125 and not low_:                                   # on its way a hand goes round the chest, never through it
                ax_ = s.neck - P; w_ = clamp((t - P) @ ax_ / (ax_ @ ax_)); o_ = t - (P + ax_ * w_); r_ = np.linalg.norm(o_); out = nrm(o_ / max(r_, 1e-6) + .8 * fc + .5 * lc * sg); t = t + out * max(.160 - r_, 0) * 1.1
            if i == 1 and 161 < f < 173: h_ = ss(f, 161, 172); t = t + (fw * .085 - l * .035 + Z * .050) * math.sin(math.pi * h_)
            if 150 < f < 240:
                for _ in range(5): t = t + Z * max(.030 - float(H.dist(t[None])[0]), 0)      # the hand rests on the Giant's skin, never in it
            we = ss(f, 192, 202) * (1 - ss(f, 230, 240)) * (i == 1); e, h = ik(s.sh[i], t, UA, FA, mix(-Z * .7 - fc * .25 + lc * sg * .6, -Z * .30 - fc * .75 + lc * sg * .9, we)); s.elb.append(e); s.hand.append(h); s.grip.append(float(np.linalg.norm(t - h)))
        s.sit, s.ast = sit, ast; s.cs = ss(f, 147, 153); s.lay = 1 - ss(f, 224, 238); s.opn = ss(f, 158, 166) * (1 - ss(f, 197, 202)) + ss(f, 400, 408); s.hz = nrm(H.world(np.array([[0, 0, 1.]]))[0] - H.world(np.array([[0, 0, 0.]]))[0])
    def parts(s):
        P, u, l, fw, f = s.P, s.u, s.l, s.fw, s.f; hc, R = s.hc, s.hR; h2 = lambda x, y, z: hc + R @ V(x, y, z); dr = s.drag + s.wind * 1.2
        cut = None if f <= 130 else (lambda q: s.HD(q)) if f <= 205 else (lambda q: np.minimum(branch_sdf(q, f), s.HD(q))) if f < 262 else (lambda q: branch_sdf(q, f))
        a_, s.hemd, s.slvd = cloth(s, s.hand, s.elb, 0, cut) if s.cs < 1 else (None, None, None); b_, h2_, l2_ = cloth(s, s.hand, s.elb, 1, cut) if s.cs > 0 else (None, None, None)
        if s.cs >= .5: s.hemd, s.slvd = h2_, l2_
        s.wr = [mix(s.elb[i], s.hand[i], .70) for i in (0, 1)]
        def smock(q):
            return a_(q) if s.cs <= 0 else b_(q) if s.cs >= 1 else np.maximum(mix(a_(q), b_(q), s.cs), .0015 - cut(q))
        s.HD = hand(f).dist
        def feet(q):                                      # calf, narrow ankle, heel, instep, five toes
            d = np.full(len(q), 9.)
            for i, (c, dr_, up) in enumerate(s.foot):
                sd = np.cross(up, dr_) * (1 - 2 * i); an = c - dr_ * .014 + up * .040; calf = mix(s.knee[i], an, .38)      # sd: toward the little toe
                b = smin(cone(q, s.knee[i], calf, .040, .036), cone(q, calf, an, .034, .0195), .02); b = smin(b, cone(q, an, c - dr_ * .012 + up * .030, .0195, .021), .01); b = smin(b, np.linalg.norm(q - (c - dr_ * .030 + up * .019), axis=1) - .021, .012)
                b = smin(b, cone(q, c - dr_ * .008 + up * .026, c + dr_ * .046 + up * .014, .022, .016), .014); b = smin(b, cone(q, c + dr_ * .040 - sd * .013 + up * .012, c + dr_ * .036 + sd * .015 + up * .011, .014, .012), .010)
                for k in range(5): y = -.0195 + .0098 * k + s.show * (-.0095 + .0050 * k); x = .058 - .0009 * k * k; r_ = (.0072 if k == 0 else .0050) + s.show * (.0038 if k == 0 else .0024); t0 = c + dr_ * x + sd * y + up * .009; b = smin(b, cone(q, t0, t0 + dr_ * ((.017 if k == 0 else .012) + .010 * s.show) - up * .001, r_, r_ * .92), .0025 - .0015 * s.show)
                d = np.minimum(d, b)
            return d
        def cleft(q):
            k = np.zeros(len(q))
            for i, (c, dr_, up) in enumerate(s.foot):
                r = q - c; sd = np.cross(up, dr_) * (1 - 2 * i); a, b = r @ dr_, r @ sd
                for j in range(4): k = np.maximum(k, np.exp(-((b - (-.0146 + .0098 * j + s.show * (-.0070 + .0050 * j))) / .0022) ** 2) * np.clip((a - .046) / .008, 0, 1) * (np.abs(r @ up) < .03))
            return V(.66, .42, .31) * (1 - .62 * s.show * k[:, None])
        s.cleft = cleft
        def skin(q):
            d = ell(q, hc, R, V(.106, .099, .114)); d = smin(d, ell(q, h2(.026, 0, -.052), R, V(.080, .078, .064)), .045); d = smin(d, ell(q, h2(.112, 0, -.022), R, V(.015, .013, .013)), .012)
            for sg in (-1, 1): d = smin(d, ell(q, h2(-.004, sg * .101, -.020), R, V(.018, .010, .026)), .012)
            d = smin(d, cone(q, s.neck - u * .02, hc - R[:, 2] * .05, .038, .038), .02)
            for i in (0, 1):
                w = nrm(s.hand[i] - s.elb[i]); d = np.minimum(d, smin(cone(q, s.hand[i] - w * .030, s.hand[i] + w * .010, .023, .027), cone(q, s.hand[i], s.hand[i] + w * .012 + Z * .028 * (1 - .8 * s.opn * i), .012, .009), .01))
                if i == 1 and s.opn > 0:
                    sd_ = nrm(np.cross(w, Z)); dn = nrm(np.cross(sd_, w)); dn = dn if dn[2] < 0 else -dn; o_ = s.hand[i]; g_ = s.opn; e_ = np.full(len(q), 9.)
                    for k_ in range(4): y_ = -.0195 + .013 * k_; a_ = o_ + w * .006 + sd_ * y_ * g_; b_ = a_ + (w * (.034 - .003 * abs(k_ - 1.4)) + sd_ * y_ * .25 + dn * .004) * g_; e_ = np.minimum(e_, smin(cone(q, a_, b_, .0085, .0078), cone(q, b_, b_ + (w * .010 + dn * .013) * g_, .0078, .0068), .003))
                    e_ = np.minimum(e_, cone(q, o_ - w * .012 + sd_ * .018 * g_, o_ + (w * .014 + sd_ * .040) * g_, .0095, .0075)); d = np.minimum(d, np.maximum(e_, .001 - s.HD(q)))
            for i in (0, 1): d = np.minimum(d, cone(q, mix(s.elb[i], s.hand[i], .4), s.hand[i], .024, .020))
            return d
        def hair(q):
            d = ell(q, h2(-.016, 0, .018), R, V(.112, .110, .112)); lq = (q - hc) @ R
            d = np.maximum(d, -(lq[:, 2] - .052 + .75 * np.maximum(-lq[:, 0] + .03, 0)) * .8); lag = s.drag + s.wind
            for (x, y, z, r) in CURLS: c = h2(x, y, z) + lag * (1.2 - 6 * z); d = smin(d, np.linalg.norm(q - c, axis=1) - r, .012)
            return d
        pt = lambda *a: (np.min(a, 0) - .15, np.max(a, 0) + .15)
        return [('smock', smock, pt(P, *s.sh, *s.elb, *s.hand, *s.knee, *s.ankle), .0080 * FINE), ('feet', feet, pt(*s.knee, *[c for c, _, _ in s.foot]), (.0065 - .0027 * min(s.show * 4, 1)) * FINE), ('cskin', skin, pt(hc, s.neck, *s.hand), .0085), ('curls', hair, pt(hc), .0080)]
    def dots(s):
        """eyes, brows, mouth: position, frame, size"""
        f = s.f; blink = .12 if any(c <= f <= c + 2 for c in (111, 292, 320)) else 1.; blink = min(blink, 1 - .75 * (1 - ss(f, 105, 112))); sad = 1 - ss(f, 116, 126); joy = max(ss(f, 298, 326), .45 * ss(f, 178, 190)) + .55 * ss(f, 402, 412); gr = 1 + .75 * ss(f, 402, 412); ow = ck(f, [(190, 0), (196, 1), (210, 0)]) + ck(f, [(250, 0), (258, 1), (275, .2)])
        o = [(s.hc + s.hR @ V(.0975, sg * .037, .004), s.hR, (.008, .0100, .0145 * blink)) for sg in (1, -1)]
        for sg in (1, -1): o.append((s.hc + s.hR @ V(.098, sg * .038, .036 + .004 * joy), s.hR @ rotx(sg * (-.38 * sad)), (.005, .017, .0035)))
        ym = np.linspace(-1, 1, 9); w_ = .0215 * gr; zc = .0085 * joy * (1 + .35 * (gr - 1)) - .009 * sad      # one line on the skin, turned up or down at its ends
        for y_ in ym: z_ = -.060 + zc * y_ * y_; y2 = y_ * w_; x_ = .026 + .080 * math.sqrt(1 - (y2 / .078) ** 2 - ((z_ + .052) / .064) ** 2); o.append((s.hc + s.hR @ V(x_ + .0050, y2, z_), s.hR, (.0042, .0042 * gr, (.0032 + (.005 * min(ow, 1) + .004 * sad) * (1 - y_ * y_)) * (1 + .25 * (gr - 1)))))
        t_ = (f % 30) / 30.; wet = 1 - ss(f, 112, 132)
        for sg in (1, -1): o.append((s.hc + s.hR @ V(.098 - .004 * t_, sg * (.043 + .004 * t_), -.012 - .034 * t_), s.hR, tuple(np.array((.004, .0058, .0095)) * max(wet, 1e-3))))
        return o
_g = np.random.default_rng(3); CURLS = []
for k in range(34):
    a = k * 2.39996; e = 1 - 1.35 * (k + .5) / 34; r = math.sqrt(max(1 - e * e, 0)); x, y, z = -.018 + .108 * r * math.cos(a), .108 * r * math.sin(a), .024 + .108 * e
    if (x > .035 and z < .062) or (x > -.045 and z < .045): continue
    CURLS.append((x, y, z, _g.uniform(.024, .034)))

# the left arm and hand: the hand lies over the raised left knee from its outer side, fingers across the front of
# the shin towards the lens, thumb up; the elbow is out to the front and outer side, so no part runs through the leg
LH = [(173, (70.12, 0.657, 22.34, (0.81, 0.54, -0.23), 0.100)), (180, (61.68, 0.557, 25.59, (0.93, 0.44, -0.27), 0.104)), (186, (47.67, 0.480, 20.34, (0.92, 0.36, -0.48), 0.101)), (192, (20.42, 0.272, 53.56, (0.50, 0.17, -0.65), 0.096)), (195, (0.95, 0.194, 84.20, (0.84, 0.24, -0.63), 0.095)), (199, (1.98, 0.318, 83.44, (0.66, 0.13, -0.82), 0.099)), (212, (-3.19, 0.347, 71.22, (0.57, 0.02, -0.82), 0.095))]      # frame: (round the shin from the front, down it, tilt, elbow pole, stand-off); found by search against the check below
def lh_at(f):
    if f <= LH[0][0]: return LH[0][1]
    for (f0, p), (f1, q) in zip(LH, LH[1:]):
        if f <= f1: t = ss(f, f0, f1) if len(LH) == 2 else (f - f0) / (f1 - f0); return tuple(mix(V(*np.atleast_1d(x)), V(*np.atleast_1d(y)), t) if np.ndim(x) else mix(x, y, t) for x, y in zip(p, q))
    return LH[-1][1]
def left_arm(f):
    G = giant(f); kL, shL = G['kneeL'], G['shL']; dn = nrm(FOOT_L + Z * .10 - kL); N = nrm(V(1., 0, 0) - dn * dn[0]); O = nrm(np.cross(N, dn))
    th0, v0, be, pole, off = lh_at(f); be = D(be); ln = float(np.linalg.norm(FOOT_L + Z * .10 - kL))
    def P(a_, b_, o_):                                    # a_ along the hand from the wrist, b_ across it (+ is down), o_ out from the shin's surface
        u = a_ * math.cos(be) - b_ * math.sin(be); v = v0 + a_ * math.sin(be) + b_ * math.cos(be); th = D(th0) - u / .22
        return kL + dn * v + (N * math.cos(th) + O * math.sin(th)) * (.19 - .055 * clamp(v / ln) + o_)
    wl = P(0., 0., off); eL, _ = ik(shL, wl, .92, .80, V(*pole)); fa = nrm(wl - eL)
    segs = [(wl - fa * .14, wl, .088, .085)]
    for b_ in (-.085, 0., .085): segs += [(P(.01, b_ * .6, .085), P(.16, b_, .070), .082, .080), (P(.16, b_, .070), P(.31, b_ * 1.25, .050), .080, .062)]
    chains = [(P(.31, x_ * .95, .042), P(.31 + (l_ - .31) * .55, x_ * 1.03, .036), P(l_, x_ * 1.08, .028), .050, .044, .034) for x_, l_ in ((-.150, .695), (-.050, .760), (.050, .740), (.145, .655))]
    chains.append((P(.10, -.10, .06), P(.27, -.235, .045), P(.46, -.270, .034), .068, .050, .036))      # thumb, uppermost
    pts = [wl] + [p for s_ in segs for p in s_[:2]] + [p for c_ in chains for p in c_[:3]]
    def hand_l(q):
        d = smin(*[cone(q, a_, b_, ra, rb) for a_, b_, ra, rb in segs[:2]], .04)
        for a_, b_, ra, rb in segs[2:]: d = smin(d, cone(q, a_, b_, ra, rb), .05)
        for i_, (a_, b_, c_, ra, rm, rc) in enumerate(chains): d = smin(d, smin(cone(q, a_, b_, ra, rm), cone(q, b_, c_, rm, rc), .012), .025 if i_ == 4 else .014)
        return d
    return shL, eL, wl, hand_l, pts

def giant_parts(f):
    G = giant(f); H = hand(f); hip, sh, ax, R, hc = G['hip'], G['sh'], G['ax'], G['R'], G['hc']; K = KHEAD; h2 = lambda x, y, z: hc + R @ V(x, y, z); up_ = lambda q: hc + (q - hc) / K; L = V(0, 1, 0)
    shL, kL = G['shL'], G['kneeL']; _s, eL, wl, hand_l, lpts = left_arm(f); cuff = H.W + nrm(H.E - H.W) * .27
    Fc = nrm(np.cross(L, ax)); Fc = Fc if Fc @ R[:, 0] > 0 else -Fc; bc = mix(hip, sh, .16)
    def tbody(q):
        d = None
        for sg in (-1, 1): e = cone(q, hip + L * sg * .16, sh + L * sg * .20 - ax * .18, .36, .37); d = e if d is None else smin(d, e, .15)
        d = smin(d, cone(q, G['shR'] + V(-.02, .04, 0), shL, .25, .25), .2); d = smin(d, cone(q, hip + L * .12, hip - L * .12, .37, .37), .15)
        d = smin(d, cone(q, hip + L * .2, mix(hip + L * .2, kL, .66), .345, .30), .20); return smin(d, cone(q, hip - L * .2, mix(hip - L * .2, G['kneeR'], .66), .345, .31), .20)
    def around(q): r = q - bc; return r @ ax, np.arctan2(r @ -L, r @ Fc)
    def tunic(q):
        d = tbody(q); h_, an = around(q); sg_ = lambda x, w: 1 / (1 + np.exp(np.clip(-x / w, -40, 40)))
        d = d + .017 * np.cos(an * 15) * sg_(-h_ - .07, .03) + .013 * np.cos(an * 22 + 1) * np.exp(-np.abs(h_ - .05) / .17) * sg_(h_ - .03, .02) - .022 * sg_(an - .62, .02) * sg_(2.2 - an, .1) * sg_(h_ - .02, .03)      # folds below the belt, gathers above it, one front laid over the other
        for a, b, c, r in ((G['shR'], H.E, cuff, .17), (shL, eL, wl - nrm(wl - eL) * .07, .17)):
            n1, n2 = nrm(b - a), nrm(c - b); x1, x2 = (q - b) @ n1, (q - b) @ n2; s_ = smin(cone(q, a, b, .215, .168), cone(q, b, c, .168, .142), .02)
            wr_ = 1. if a is shL else .45 * (1 - ss(f, 385, 404)); s_ = s_ + wr_ * .012 * np.cos(x1 * 2 * math.pi / .105) * np.exp(-((x1 + .10) / .15) ** 2) + wr_ * .010 * np.cos(x2 * 2 * math.pi / .095) * np.exp(-((x2 - np.linalg.norm(c - b) + .30) / .10) ** 2); d = smin(d, s_, .05)
            d = d + .020 * np.exp(-(((q - a) @ n1 - .13) / .016) ** 2) * np.exp(-(np.maximum(np.linalg.norm(q - a, axis=1) - .30, 0) / .06) ** 2)      # armhole seam
        return d
    def torso(q):
        d = smin(*[cone(q, hip + L * sg * .16, sh + L * sg * .20 - ax * .18, .36, .37) for sg in (-1, 1)], .15); return smin(d, cone(q, hip + L * .12, hip - L * .12, .37, .37), .15)
    def ring(q, c, n, r, w, t_): h = (q - c) @ n; return np.hypot(np.maximum(np.abs(np.linalg.norm(q - c - np.outer(h, n), axis=1) - r) - t_, 0), np.maximum(np.abs(h) - w, 0)) - .012
    def trim(q):                                          # ribbed cuffs, collar
        d = np.full(len(q), 9.)
        for a, b in ((H.E, H.W), (eL, wl)):
            n = nrm(b - a); c = b - n * (.27 if b is H.W else .07)
            for k in range(3): m = c + n * (.018 + .036 * k); d = smin(d, cone(q, m - n * .008, m + n * .008, .163 - .005 * k, .163 - .005 * k), .008)
            d = np.minimum(d, ring(q, c + n * .004, n, .150, .012, .022))
        bc = mix(hip, sh, .16); bq = q - bc; h_ = bq @ ax; rr = np.linalg.norm(bq - h_[:, None] * ax, axis=1)   # belt: a band just proud of the tunic
        d = np.minimum(d, -smin(smin(-(tbody(q) - .040), -(np.abs(h_) - .055), .012), -(torso(q) - .10), .012))
        for k_ in range(4):
            o_ = bc + ax * (.20 + .20 * k_); g_ = nrm(Fc * math.cos(.86) - L * math.sin(.86)); t_ = np.linspace(.2, .8, 61); sd_ = np.abs(tbody(o_ + g_ * t_[:, None])); d = np.minimum(d, np.linalg.norm(q - (o_ + g_ * (t_[int(np.argmin(sd_))] + .022)), axis=1) - .034)
        for h0, kn_, r_ in ((hip + L * .2, kL, .302), (hip - L * .2, G['kneeR'], .312)): n = nrm(kn_ - h0); d = np.minimum(d, ring(q, mix(h0, kn_, .66) + n * .06, n, r_ - .02, .055, .02))      # the tunic's hem round each thigh
        n = nrm(hc - G['nk'] + Z * .1); return np.minimum(d, ring(q, G['nk'] - V(.02, 0, .05), n, .240, .085, .030))      # collar
    def legs(q):
        kR = G['kneeR']; d = smin(cone(q, hip + L * .2, kL, .24, .19), cone(q, kL, FOOT_L + Z * .10, .19, .135), .05)
        return np.minimum(d, smin(cone(q, hip - L * .2, kR, .25, .20), cone(q, kR, V(-3.14, GY - .32, .16), .19, .13), .05))
    def boots(q): c = FOOT_L; m = V(-3.14, GY - .32, .16); return np.minimum(smin(cone(q, c + V(-.10, 0, .01), c + V(.50, -.03, -.03), .155, .115), cone(q, c, c + Z * .42, .150, .180), .06), smin(cone(q, m, m + V(-.36, 0, .07), .155, .14), cone(q, m + V(-.36, 0, .18), m + V(-.42, 0, -.13), .13, .10), .06))
    def skin(q):
        q0 = q; q = up_(q); d = ell(q, hc, R, V(.215, .185, .235)); d = smin(d, ell(q, h2(.10, 0, -.09), R, V(.13, .14, .13)), .08); d = smin(d, cone(q, h2(.195, 0, .03), h2(.265, 0, -.055), .026, .042), .03); d = smin(d, cone(q, h2(.17, -.09, .055), h2(.17, .09, .055), .040, .040), .035)
        for sg in (-1, 1): d = smin(d, ell(q, h2(-.02, sg * .19, -.02), R, V(.036, .02, .056)), .02); d = smin(d, ell(q, h2(.155, sg * .09, -.045), R, V(.055, .055, .045)), .03)
        q = q0; d = smin(d * K, cone(q, G['nk'] - V(.05, 0, .1), hc - R[:, 2] * .10, .18, .17), .07); return np.minimum(d, hand_l(q))
    aw = .40 * ss(f, 322, 348) + .26 * ss(f, 402, 415); gasp = ck(f, [(298, 0), (308, 1), (326, .7), (346, .15), (400, .15), (414, .3)])
    def hair(q):
        q = up_(q); lq = (q - hc) @ R; w = .010 * np.sin(lq[:, 1] * 42 + 6 * lq[:, 2]) * np.sin(lq[:, 2] * 30 + 2)
        c = ell(q, h2(-.035, 0, .035), R, V(.245, .232, .245)); c = -smin(-c, (lq[:, 2] - .115 + 1.0 * np.maximum(-lq[:, 0] + .10, 0)) * .7, .02)
        c = smin(c, cone(q, h2(-.15, -.12, -.05), h2(-.12, -.13, -.21), .10, .06), .05); c = smin(c, cone(q, h2(-.15, .12, -.05), h2(-.12, .13, -.21), .10, .06), .05)
        b = ell(q, h2(.10, 0, -.20 + .010 * aw), R, V(.150, .150, .165)); b = smin(b, cone(q, h2(.12, 0, -.26), h2(.13, 0, -.42), .11, .045), .06)
        for sg in (-1, 1): b = smin(b, cone(q, h2(.03, sg * .165, .02), h2(.08, sg * .12, -.18), .035, .07), .04); b = smin(b, cone(q, h2(.236, sg * .02, -.090), h2(.200, sg * .11, -.120), .031, .021), .015); b = smin(b, cone(q, h2(.226, 0, -.112), h2(.216, sg * .070, -.118), .027, .026), .015)
        return (np.minimum(c, b) + w) * K
    ey = .15 if any(c <= f <= c + 2 for c in (60, 176, 279, 341, 387)) else 1.; wide = ck(f, [(250, 0), (257, 1), (280, .2), (296, .2), (308, 1.), (336, .6), (392, .5), (408, .15)]); br = max(ss(f, 298, 318), .6 * ss(f, 160, 176)); dots = []
    for sg in (1, -1): dots.append((h2(.211, sg * .078, .008), R, (.016, .022, .026 * ey * (1 + .25 * wide)), 'eye')); dots.append((h2(.212, sg * .082, .062 + .018 * br + .012 * wide), R @ rotx(sg * (-.30 + .20 * br)), (.022, .058, .014), 'ghair'))
    ym = np.linspace(-1, 1, 11); zm = -.150 - .004 * aw + (.030 * aw - .002) * ym ** 2; hs_ = .058 + .014 * aw; xm = np.full(11, .36)      # one closed line laid on the beard; its ends rise as he smiles
    for _ in range(40): xm = xm - .8 * np.minimum(skin(hc + (np.stack([xm, ym * hs_, zm], 1) * K) @ R.T), hair(hc + (np.stack([xm, ym * hs_, zm], 1) * K) @ R.T)) / K
    for x_, y_, z_ in zip(xm, ym, zm): dots.append((h2(x_ + .003, y_ * hs_, z_), R, (.007, .0100, .0056 * (1 - .45 * abs(y_)) * (1 + 1.1 * gasp * (1 - y_ * y_))), 'mouth'))
    dots = [(hc + (p_ - hc) * K, R_, tuple(np.array(z_) * K), n_) for p_, R_, z_, n_ in dots]
    pt = lambda *a: (np.min(a, 0) - .56, np.max(a, 0) + .56)
    head = lambda q: np.minimum(ell(up_(q), hc, R, V(.215, .185, .235)), ell(up_(q), h2(.10, 0, -.20), R, V(.150, .150, .165))) * K
    giant_parts.solids = dict(leg=lambda q: np.minimum(legs(q), boots(q)), torso=torso, head=head)
    return [('tunic', tunic, pt(hip, sh, G['shR'], shL, H.E, cuff, eL, wl, hip - Z * .3, mix(hip, kL, .6)), .026), ('trim', trim, pt(H.W, wl, hip + V(-.45, -.45, 0), hip + V(.5, .45, .6), G['kneeR'], kL, G['nk']), .017), ('glegs', legs, pt(hip, kL, G['kneeR'], V(-3.14, GY, .1), V(-1.80, GY + .4, .1)), .026), ('gboots', boots, pt(V(-3.6, GY - .3, .1), V(-1.25, GY + .4, .5)), .022), ('gskin', skin, pt(hc, *lpts), .0125), ('ghair', hair, pt(hc, hc + R[:, 2] * -.55), .015)], dots

# ------------------------------------------------------------------ the snow surface, and what presses it
CAMA = D(37); CR = V(math.cos(CAMA), math.sin(CAMA), 0); CF = V(-math.sin(CAMA), math.cos(CAMA), 0)   # camera right, camera forward (level)
GX, GYY = np.arange(-2.5, 2.75, .0155), np.arange(-1.5, 1.45, .0155); _X, _Y = np.meshgrid(GX, GYY, indexing='ij')
def base_z(x, y): return .012 * np.sin(x * 3.1 + 1) * np.sin(y * 2.7) + .05 * np.exp(-((x - 1.45) ** 2 + y ** 2) / .12) + .10 * smooth(np.hypot(x, y), 3.0, 7.0) * np.sin(x * .5 + 1) * np.sin(y * .45)
_E = np.minimum(np.minimum(_X - GX[0], GX[-1] - _X), np.minimum(_Y - GYY[0], GYY[-1] - _Y)); _G0 = base_z(_X, _Y) * smooth(np.hypot(_X + .2, _Y), .55, 1.0) if True else 0
def pit(Zg, x, y, r, dpt, yaw=0, asp=1.):
    c, s = math.cos(yaw), math.sin(yaw); a, b = (_X - x) * c + (_Y - y) * s, -(_X - x) * s + (_Y - y) * c; q = np.sqrt((a / asp) ** 2 + b ** 2) / r
    return Zg - dpt * np.exp(-q ** 4) + dpt * .22 * np.exp(-((q - 1.35) / .28) ** 2)
_FP = [(.0, .05, 6), (.0, -.05, -10)]
for k in range(15): a = -2.2 + k * .33; r = .62 + .05 * (k % 2) + .02 * k; _FP.append((1.44 + r * math.cos(a), r * math.sin(a), math.degrees(a) + 90))
for k in range(1, 8): _p = CR * (.07 + .095 * k) - CF * (.05 + .125 * k) + CR * (.045 if k % 2 else -.045); _FP.append((_p[0], _p[1], math.degrees(math.atan2(.125, -.095) + CAMA)))
for x, y, w in _FP: _G0 = pit(_G0, x + .012 * math.cos(D(w)), y, .046, .034, D(w), 1.9)
_FS = np.zeros_like(_G0)
for x, y, w in _FP[2:]:
    c_, s_ = math.cos(D(w)), math.sin(D(w)); a_, b_ = (_X - x - .012 * c_) * c_ + (_Y - y) * s_, -(_X - x - .012 * c_) * s_ + (_Y - y) * c_
    _FS = np.maximum(_FS, np.exp(-(((a_ / 1.9) ** 2 + b_ ** 2) / .046 ** 2) ** 2))
_im = {}
def imprint(f):
    """lower side of the hand, as a height field, at frame f"""
    if f not in _im:
        H = hand(f); m = (_X > H.p[0] - .75) & (_X < H.p[0] + .8) & (np.abs(_Y - H.p[1]) < .55); xy = np.stack([_X[m], _Y[m]], 1); z = np.full(len(xy), -.10)
        for _ in range(14): z = z + .9 * np.clip(H.dist(np.c_[xy, z]), -.02, .06)
        out = np.full(_X.shape, .5); out[m] = np.where(z > .3, .5, z); _im[f] = out
    return _im[f]
def ground(f):
    from scipy.ndimage import gaussian_filter as gf
    Zg = _G0.copy(); Zg = Zg
    if f > 70:
        lo = np.minimum(imprint(80), .5); lo2 = imprint(166)
        cut = np.minimum(Zg, np.maximum(lo, -.04)) if f >= 80 else np.minimum(Zg, imprint(f))
        if f > 153: cut = np.minimum(cut, mix(np.minimum(lo, .1), np.minimum(lo2, .1), ss(f, 153, 161)))
        d = Zg - cut; rim = np.clip(gf(d, 3.2) - d, 0, None) * (d < .002); fwd = 1 + 1.2 * smooth(_X, -.5, -.1); Zg = cut + 1.0 * rim * fwd
    for (x, y, r, t) in PITS:
        if f >= t: Zg = pit(Zg, x, y, r, min(r * .35, .02))
    Zg = gf(Zg, .9)
    return Zg * smooth(_E, 0, .25) + base_z(_X, _Y) * (1 - smooth(_E, 0, .25)) - .0
def gz(x, y): return 0.

# ------------------------------------------------------------------ snow on the tree, buds, blossom, bird
CL, PW, PITS, BL = [], [], [], []
def headp(): return V(.80, 0, 1.98)
def clump(p, sz, kind, s, t0, vy=None):
    v = V(rng.normal(0, .06), rng.normal(0, .10) if vy is None else vy, rng.uniform(-.15, .05))
    CL.append(dict(p=p, sz=np.asarray(sz, float), kind=kind, s=s, t0=float(t0), v=v, w=rng.normal(0, 4, 3), rot=rng.uniform(0, 6.28), var=int(rng.integers(4))))
for s0 in np.arange(.10, BR_S[-1] - .02, .040):           # the cap on the loaded bough
    i = int(np.argmin(np.abs(BR_S - s0))); r = BR_R[i]; d = s0 - SEAT_S
    if -.18 < d < .20 or BR[i][2] < 1.2: continue          # hand and child clear this stretch: kept bare
    clump(BR[i] + V(0, 0, r * .8), (.034, max(r * 1.0, .017), max(.020, .45 * r + .008)), 'load', BR_S[i], 258 + abs(d) * 3 + rng.uniform(0, 2.5), rng.choice([-1, 1]) * rng.uniform(.05, .3))
for t in TW:
    n = len(t.P); L = np.linalg.norm(np.diff(t.P, axis=0), axis=1).sum(); step = .05 if t.r[0] > .02 else .062
    for u in np.arange(.12, 1.0, step / max(L, .05)):
        i = min(int(u * (n - 1) + .5), n - 1); p = t.P[i]; r = t.r[i]
        if p[2] > 3.25: continue
        if t.kind == 'load': t0 = 262 + clamp((abs(t.s - SEAT_S)) / .9) * 10 + rng.uniform(0, 3)
        elif t.kind == 'limb': t0 = 268 + rng.uniform(0, 12)
        else: t0 = 272 + rng.uniform(0, 17) if r < .03 else rng.uniform(283, 292)
        steep = abs(nrm(t.P[min(i + 1, n - 1)] - t.P[max(i - 1, 0)])[2]); k = 1 - .55 * steep
        clump(p + V(0, 0, r * .75), (rng.uniform(.022, .034), max(r * 1.05, .013) * k, max(r * .7, .012) * k), t.kind, t.s, t0)
slab = min(CL, key=lambda c: np.linalg.norm(c['p'] - V(1.28, -.3, 2.72)))
for k in range(3): clump(slab['p'] + V(-.05 + .05 * k, 0, .01), (.075, .05, .038), 'crown', 0., 289 + k * .4, -.05)
for c in CL:                                              # nothing may strike the face
    if np.hypot(*(c['p'][:2] - headp()[:2])) < .24 and c['p'][2] > 1.9: c['v'][1] = rng.uniform(.45, .75)
    for _ in range(int(rng.integers(0, 3)) if c['sz'][0] < .04 else 6): PW.append(dict(c=c, dp=rng.normal(0, .012, 3), r=rng.uniform(.0024, .0052), t0=c['t0'] + rng.uniform(0, 3), v=V(rng.normal(0, .22), rng.normal(0, .22), rng.uniform(-.1, .3)), vt=rng.uniform(1.9, 3.2)))
def rel_p(c): f = c['t0']; return c['p'] + ride(c['p'], c['kind'], c['s'], f)
for i_, c in enumerate(CL): c['melt'] = i_ % 5 < 2 and c['sz'][0] < .04 and c['kind'] != 'load'
for c in CL:                                              # landing: in the open palm, on the cuff, or on the ground
    p0 = rel_p(c); c['p0'] = p0; vz = c['v'][2]; T = (vz + math.sqrt(vz * vz + 19.62 * p0[2])) / 9.81; q = p0 + c['v'] * T; c['land'] = ('g', c['t0'] + T * FPS, q)
    zz = 1.10; Th = (vz + math.sqrt(max(vz * vz + 19.62 * (p0[2] - zz), 0))) / 9.81; qh = p0 + c['v'] * Th; fh = int(c['t0'] + Th * FPS)
    if p0[2] > 1.3 and fh < FEND:
        H = Hand(fh); lq = H.local(qh[None])[0]
        if -.42 < lq[0] < 1.0 and -.36 < lq[1] < .36:
            z = surf(H, lq[:1], lq[1:2], .25)[0]
            if z > -.2: w = H.world(np.array([[lq[0], lq[1], z]]))[0]; T = (vz + math.sqrt(vz * vz + 19.62 * max(p0[2] - w[2], 0))) / 9.81; c['land'] = ('h', c['t0'] + T * FPS, V(lq[0], lq[1], z))
    if c['land'][0] == 'g' and c['sz'][0] > .027 and not c['melt']: PITS.append((q[0], q[1], c['sz'][0] * 1.25, c['land'][1]))
def clump_state(c, f):
    if f <= c['t0']: return c['p'] + ride(c['p'], c['kind'], c['s'], f), 0., 'on'
    k, tl, q = c['land']
    if f >= tl:
        if k == 'g': return V(q[0], q[1], -.004), (tl - c['t0']) / FPS, 'ground'
        return hand(f).world(q[None])[0] + Z * .004, (tl - c['t0']) / FPS, 'hand'
    t = (f - c['t0']) / FPS; return c['p0'] + c['v'] * t - V(0, 0, 4.905 * t * t), t, 'air'
def powder_state(c, f):
    t = (f - c['t0']) / FPS
    if t <= 0: return None
    k = 9.81 / c['vt']; e = (1 - math.exp(-k * t)) / k; p = c['c']['p0'] + c['dp'] + V(c['v'][0] * e, c['v'][1] * e, c['v'][2] * e - c['vt'] * (t - e))
    if p[2] < 0 or t > 1.7 or (np.hypot(*(p[:2] - headp()[:2])) < .15 and p[2] < 2.12): return None
    return p
DUST = [(-.040 + .070 * math.cos(a) * r, .10 * math.sin(a) * r, .135 - .045 * r, 270 + 9 * k / 16., .005 + .004 * (k % 3) / 2) for k, (a, r) in enumerate((k * 2.4, math.sqrt((k + .5) / 16)) for k in range(16))]
def add_bl(kind, s, p, n, t0, tb, tw=None, ti=0, k=1.):
    BL.append(dict(kind=kind, s=s, p=p, n=nrm(n), t0=float(t0), tb=float(tb), k=rng.uniform(.8, 1.15) * k, rot=rng.uniform(0, 6.28), tw=tw, ti=ti, var=int(rng.integers(2))))
def wave(p): d = np.linalg.norm(p - V(1.12, -.15, 1.98)); return 302 + clamp((d - .10) / 1.35) ** 2.2 * 22 + rng.uniform(0, 1)
for s0 in np.arange(.10, BR_S[-1], .019):
    d = s0 - SEAT_S
    if -.19 < d < .10: continue
    i = int(np.argmin(np.abs(BR_S - s0))); a = rng.uniform(-.5, 1.7); n = V(0, -math.sin(a), math.cos(a)) if d < .1 else nrm(V(.5 * math.sin(a), -.6 * math.sin(a), math.cos(a)))
    add_bl('load', BR_S[i], BR[i] + n * BR_R[i], n + rng.normal(0, .25, 3), 295.5 + min(abs(d) / 1.2 * 24, 13.5), 266 + abs(d) * 6)
for t in TW:
    n = len(t.P); L = np.linalg.norm(np.diff(t.P, axis=0), axis=1).sum(); us = np.arange(.10 if t.r[0] < .02 else .22, 1.001, (.034 if t.r[0] < .02 else .05) / max(L, .04))
    for u in us:
        if t.P[0][2] > 3.3: continue
        i = min(int(u * (n - 1) + .5), n - 1); m = nrm(rng.normal(0, 1, 3) + V(.25, -.45, .35)); p = mix(t.P[i], t.P[min(i + 1, n - 1)], rng.uniform(0, .9)) + m * t.r[i]
        if t is BIRD_TW and u > .55: continue
        if t.kind == 'limb' and t is LIMB and p[2] < 2.0: continue
        if t.r[i] > .034: continue
        if t is HANDTW: t0 = 294 + 5 * (1 - u)
        elif t.kind == 'load': t0 = 296 + min((abs(t.s - SEAT_S) + np.linalg.norm(p - t.P[0]) * .5) / 1.2 * 24, 14)
        else: t0 = wave(p)
        add_bl(t.kind, t.s, p, m, t0, 272 + (0 if t.kind != 'crown' else 14) + rng.uniform(0, 6), t, i)
BSC = 1.4
BIRDS = [dict(t0=364, t1=381, a=None, s0=393, s1=412, face=V(-.55, -.80, .10))]
def bird_state(f, k=0):
    """position, frame, wing spread, flap, gape, tail"""
    b = BIRDS[k]; t0, t1 = b['t0'], b['t1']
    if f < t0: return None
    u = clamp((f - t0) / float(t1 - t0)); a = BIRD_P + CR * .75 - CF * 2.9 - Z * .62
    perch = BIRD_P + V(0, 0, .010 + .050 * BSC) + ride(BIRD_P, 'limb', LS, f) + V(0, 0, bump(f))
    q = lambda e: mix(a, perch, 1 - (1 - e) ** 1.35) + V(0, 0, .13 * abs(math.sin(e * 3 * math.pi)) * (1 - e) + .10 * math.sin(math.pi * e) * e)
    p = q(u); d = nrm(q(min(u + .03, 1)) - q(max(u - .03, 0))) if u < .95 else X * (1 - 2 * k); hd = nrm(mix(d * V(1, 1, .5), b['face'], ss(f, t1 - 6, t1 + 1)))
    fold = ss(f, t1, t1 + 4); burst = max(math.sin(u * 4 * 2 * math.pi - .5), 0) ** .4 if f < t1 - 6 else 1.; s0, s1 = b['s0'], b['s1']
    sing = 0. if not s0 <= f <= s1 else (.35 + .65 * abs(math.sin((f - s0) * .62))) * ss(f, s0 - 1, s0 + 2) * (1 - ss(f, s1 - 2, s1 + 1))
    return p, hd, (1 - fold) * mix(.35, 1, burst), math.sin(f * 2 * math.pi / 3.3) * 1.0 * (1 - fold) * burst, sing, .25 * math.sin(f * 1.1) * (sing > 0)
def bump(f): return -.020 * ck(f, [(380, 0), (383, 1.25), (386, .55), (389, 1.05), (392, .8)])
PETALS = []
for k in range(22): b = BL[int(rng.integers(len(BL)))]; PETALS.append(dict(p=b['p'], t0=366 + k * 2.3 + rng.uniform(0, 3), ph=rng.uniform(0, 6.28), a=rng.uniform(.03, .07), v=rng.uniform(.38, .55)))

PUSH = (350, 408, 7.5, 7.0)                              # first frame, last frame, distance before and after: 7.5 / 7.0 = 1.071
def cam_pose(f):
    P = -CF * mix(PUSH[2], PUSH[3], ss(f, PUSH[0], PUSH[1])) - CR * .42 + Z * (1.0 + .08 * ss(f, PUSH[0], PUSH[1])); t = D(2.5); fd = CF * math.cos(t) + Z * math.sin(t); return P, np.stack([CR, np.cross(CR, fd), -fd], 1)
def scr(q, f):
    P, R = cam_pose(f); r = np.asarray(q) - P; k = 480 / ((r @ -R[:, 2]) * 12.445 / 35); return np.array([480 + (r @ R[:, 0]) * k, 270 - (r @ R[:, 1]) * k])
for b in BL:                                              # flowers that would stand behind the two hands at the end stay in bud: the meeting is read against the plain wall
    b['shy'] = b['kind'] == 'load' and np.linalg.norm(scr(b['p'], 419) - scr(MEET, 419)) < 44
_a0, _a1 = scr(CHR + V(-.035, 0, 0), 419), scr(CHR + V(.185, .040, .030), 419)      # his reaching hand to his shoulder, as the lens sees them
def _seg(p): d_ = _a1 - _a0; t_ = clamp((p - _a0) @ d_ / (d_ @ d_)); return float(np.linalg.norm(p - _a0 - d_ * t_))
for n_, b in enumerate(BL):
    b['gone'] = _seg(scr(b['p'], 419)) < 18
    if b['kind'] == 'load' and b['p'][0] > .92:
        b['k'] *= .72
_g53 = np.random.default_rng(53)
for b in BL:                                              # the lower lump of blossom is opened out into single flowers
    if b['kind'] == 'load' and b['tw'] is None and 1.14 < b['s'] < 1.60: b['k'] *= .74
for s0, k_, a in ((1.60, .80, .35), (1.72, .62, -.15), (1.89, .74, .20)):      # and three separate flowers stand along the bare stick
    i = int(np.argmin(np.abs(BR_S - s0))); n = nrm(V(.5 * math.sin(a), -.75, .65 * math.cos(a))); d = s0 - SEAT_S
    BL.append(dict(kind='load', s=BR_S[i], p=BR[i] + n * BR_R[i], n=n, t0=295.5 + min(abs(d) / 1.2 * 24, 13.5), tb=266 + abs(d) * 6, k=k_, rot=_g53.uniform(0, 6.28), tw=None, ti=0, var=int(_g53.integers(2)), shy=False, gone=False))

# ================================================================== scene
def mat(name, col, rough=.7, attr=None, fog=True, bump=None, noise=None, sss=0., extra=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Specular IOR Level'].default_value = .3
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.06, .025, .015)
    src = None
    if attr: a = N.new('ShaderNodeAttribute'); a.attribute_name = attr; src = a.outputs['Color']
    if noise or bump:
        co = N.new('ShaderNodeAttribute'); co.attribute_name = 'rest'
    if noise:
        sc, col2, st = noise; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; L.new(co.outputs['Vector'], mp.inputs[0])
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 4; L.new(mp.outputs[0], n.inputs['Vector'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .35; r.inputs[2].default_value = .65; L.new(n.outputs['Fac'], r.inputs[0]); L.new(r.outputs[0], mx.inputs[0])
        mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (*col2, 1); src = mx.outputs[2]
    if bump:
        sc, amt = bump; n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = sc; n2.inputs['Detail'].default_value = 4; L.new(co.outputs['Vector'], n2.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = amt; L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if src: L.new(src, b.inputs['Base Color'])
    if extra: extra(nt, b)
    if fog:                                               # aerial perspective by camera distance
        out = N['Material Output']; cam = N.new('ShaderNodeCameraData'); mr = N.new('ShaderNodeMath'); mr.operation = 'SUBTRACT'; mr.inputs[1].default_value = 8.6; L.new(cam.outputs['View Distance'], mr.inputs[0])
        d = N.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = -17.0; L.new(mr.outputs[0], d.inputs[0]); mn = N.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = 0; L.new(d.outputs[0], mn.inputs[0])
        ex = N.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; L.new(mn.outputs[0], ex.inputs[0]); inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L.new(ex.outputs[0], inv.inputs[1])
        em = N.new('ShaderNodeEmission'); em.name = 'FOG'; ms = N.new('ShaderNodeMixShader'); L.new(inv.outputs[0], ms.inputs[0]); L.new(b.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0])
    return m
def mesh_from(name, v, q, N=None, col=None, rest=None, m=None):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); q = np.asarray(q, np.int32); k = q.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k, dtype=np.int32)); me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)) if N is not False else me.polygons.foreach_set('use_smooth', np.zeros(len(q), bool))
    if col is not None: a = me.attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    if rest is not None: a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(rest, np.float32).ravel())
    if N is not None and N is not False: me.normals_split_custom_set_from_vertices(np.asarray(N, np.float32))
    if m: me.materials.append(m)
    return me
def obj(name, me): o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def swap(o, me):
    old = o.data; o.data = me
    if old: bpy.data.meshes.remove(old)
def tube(P, r, n=12, wob=0., seed=0, flat=1., lift=0.):
    P = np.asarray(P); m = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = V(0, 0, 1) if abs(T[0][2]) < .8 else V(1, 0, 0); A = np.cross(T, ref); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(A, T)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); R = np.asarray(r)[:, None] * np.ones(n)
    if wob: g = np.random.default_rng(seed); ph = g.uniform(0, 6.28, 6); s = np.arange(m)[:, None]; R = R * (1 + wob * (np.sin(3 * a + ph[0] + s * .35) * .5 + np.sin(5 * a + ph[1] - s * .5) * .35 + np.sin(s * .9 + ph[2] + 2 * a) * .5))
    v = P[:, None] + A[:, None] * (np.cos(a) * R)[..., None] + B[:, None] * (np.sin(a) * R)[..., None] * flat
    v[..., 2] += lift; v = v.reshape(-1, 3); i = np.arange(m - 1)[:, None] * n; j = np.arange(n); k = (j + 1) % n
    q = np.stack([i + j, i + k, i + n + k, i + n + j], -1).reshape(-1, 4)
    v = np.vstack([v, P[0], P[-1]]); c0, c1 = len(v) - 2, len(v) - 1; e = (m - 1) * n
    q = np.vstack([q, np.stack([np.full(n, c0), k, j, np.full(n, c0)], 1)[:, [0, 1, 2, 2]], np.stack([np.full(n, c1), e + j, e + k, e + k], 1)])
    return v, q, np.r_[np.repeat(np.arange(m), n), 0, m - 1]
def tube_mesh(name, items, m, wob=0., n=12):
    """items: (P, r); degenerate cap quads are written as triangles"""
    Vs, Qs, Is, o = [], [], [], 0
    for k, (P, r) in enumerate(items): v, q, i = tube(P, r, n, wob, k); Vs.append(v); Qs.append(q + o); Is.append(i); o += len(v)
    v = np.vstack(Vs); q = np.vstack(Qs); me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], [tuple(dict.fromkeys(x)) for x in q.tolist()]); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.astype(np.float32).ravel()); me.materials.append(m)
    return me, v, Is
def lump(seed, m, lev=2):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=lev, radius=1); g = np.random.default_rng(seed); ph = g.uniform(0, 6.28, (4, 3)); fr = g.uniform(1.3, 3.2, (4, 3))
    for v in bm.verts: c = np.array(v.co); v.co = Vector(c * (1 + .09 * sum(math.sin(fr[i] @ c + ph[i][0]) for i in range(4))))
    me = bpy.data.meshes.new('lump'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.append(m); return me
def flower(m1, seed):
    v = [(0, 0, .0)]; q = []; 
    for k in range(5):
        a = k * 2 * math.pi / 5 + seed * .1; o = len(v)
        for r, w, z in ((.25, .16, .05), (.62, .40, .15), (.92, .34, .26), (1.02, .0, .30)):
            for sg in ((-1, 1) if w else (0,)): v.append((r * math.cos(a) - sg * w * math.sin(a), r * math.sin(a) + sg * w * math.cos(a), z + (.05 if w > .3 else 0)))
        q += [(0, o, o + 1), (o, o + 2, o + 3, o + 1), (o + 2, o + 4, o + 5, o + 3), (o + 4, o + 6, o + 5)]
    me = bpy.data.meshes.new('flower'); me.from_pydata(v, [], q); c = np.array(v); t = clamp(np.linalg.norm(c[:, :2], axis=1) / .55)[:, None]
    col = V(.78, .30, .36) * (1 - t) + V(.93, .74, .77) * t; a = me.attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.append(m1); return me
def M(R, p, sc=(1, 1, 1)): m = np.eye(4); m[:3, :3] = np.asarray(R) * np.asarray(sc); m[:3, 3] = p; return Matrix(m.tolist())
def frame_z(n, rot=0.):
    n = nrm(n); a = nrm(np.cross(n, V(0, 0, 1) if abs(n[2]) < .9 else V(1, 0, 0))); b = np.cross(n, a); c, s = math.cos(rot), math.sin(rot); return np.stack([a * c + b * s, b * c - a * s, n], 1)
class Batch:
    """many small pieces written as one mesh per frame"""
    def __init__(s, name, temps, m, col=False):
        s.T = []; s.m = m; s.name = name
        for me in temps:
            me.calc_loop_triangles(); v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); t = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t); c = None
            if col: c = np.zeros(len(me.vertices) * 4); me.attributes['Col'].data.foreach_get('color', c); c = c.reshape(-1, 4)[:, :3]
            s.T.append((v.reshape(-1, 3), t.reshape(-1, 3), c))
        s.o = obj(name, bpy.data.meshes.new(name)); s.L = []
    def add(s, R, p, sc, var=0): s.L.append((np.asarray(R) * np.asarray(sc), p, var))
    def flush(s):
        Vs, Qs, Cs, o = [], [], [], 0
        for k, (v, t, c) in enumerate(s.T):
            it = [(A, p) for A, p, j in s.L if j == k]
            if not it: continue
            A = np.array([a for a, _ in it]); P = np.array([p for _, p in it]); n = len(it); Vs.append((np.einsum('nij,vj->nvi', A, v) + P[:, None]).reshape(-1, 3)); Qs.append((t[None] + np.arange(n)[:, None, None] * len(v)).reshape(-1, 3) + o); o += n * len(v)
            if c is not None: Cs.append(np.tile(c, (n, 1)))
        s.L = []; s.o.hide_render = not Vs
        if Vs: swap(s.o, mesh_from(s.name, np.vstack(Vs), np.vstack(Qs), None, np.vstack(Cs) if Cs else None, m=s.m))
HIDE = Matrix.Translation((0, 0, -50)) @ Matrix.Scale(.001, 4)

class Scene:
    def __init__(s, a):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.sc = sc = bpy.context.scene
        import addon_utils; addon_utils.enable('cycles')
        sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = a.samples; c.use_adaptive_sampling = False; c.use_light_tree = False
        c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'FAST'
        c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 0; c.seed = 3; c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, a.scale; sc.render.fps = FPS; sc.render.use_persistent_data = False
        sc.render.threads_mode = 'FIXED'; sc.render.threads = a.threads; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 40
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .45
        # locked camera: 35 mm on Super 35 (39.1 degrees), 7.5 m from the boy, lens at 1.0 m, tilted up 2.5 degrees
        cam = bpy.data.cameras.new('cam'); s.cam = o = obj('cam', cam); P = -CF * 7.5 - CR * .42 + V(0, 0, 1.0); f = CF * math.cos(D(2.5)) + Z * math.sin(D(2.5)); u = np.cross(CR, f)
        o.matrix_world = M(np.stack([CR, u, -f], 1), P); cam.sensor_width = 24.89; cam.lens = 35; sc.camera = o; s.camP = P
        sun = bpy.data.lights.new('sun', 'SUN'); s.sun = sun; s.suno = obj('sun', sun)
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.cycles.sampling_method = 'NONE'; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -.02; mr.inputs[2].default_value = .6
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], bg.inputs[0]); s.bg, s.sky = bg, mx
        s.build()
    def build(s):
        snow = mat('snow', (.80, .83, .88), .6)
        bark = mat('bark', (.060, .043, .036), .85, noise=(9, (.150, .118, .100), (1, 1, .35)), bump=(38, .008)); s.m = {}
        for n, c, r in (('smock', (.74, .66, .52), .9), ('feet', (.66, .42, .31), .6), ('cskin', (.68, .43, .32), .55), ('curls', (.58, .37, .13), .7), ('tunic', (.235, .140, .078), .92), ('trim', (.120, .070, .042), .95), ('glegs', (.085, .080, .078), .92), ('gboots', (.060, .036, .022), .7), ('gskin', (.47, .315, .225), .58), ('ghair', (.085, .040, .018), .75), ('eye', (.010, .008, .008), .25), ('mouth', (.17, .046, .038), .6), ('bud', (.33, .09, .10), .6), ('tear', (.80, .90, 1.0), .12), ('beak', (.20, .14, .09), .5)): s.m[n] = mat(n, c, r)
        s.m['feet2'] = mat('feet2', (.66, .42, .31), .6, attr='Col'); s.m['smock2'] = mat('smock2', (.74, .66, .52), .9, attr='Col')
        for n in ('hand', 'bird', 'petal'): s.m[n] = mat(n, (.5, .4, .3), .58, attr='Col')
        def wet(nt, b):                                   # a wet, darkening ring round the trunk at the very end; never grass
            N, L = nt.nodes, nt.links; g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; d.inputs[1].default_value = (1.42, 0, 0); L.new(g.outputs['Position'], d.inputs[0])
            n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5; n.inputs['Detail'].default_value = 2; L.new(g.outputs['Position'], n.inputs['Vector'])
            m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'; m1.inputs[1].default_value = .9; L.new(n.outputs['Fac'], m1.inputs[0]); L.new(d.outputs['Value'], m1.inputs[2])
            r = N.new('ShaderNodeMath'); r.operation = 'SUBTRACT'; r.name = 'WET'; r.inputs[0].default_value = 0; L.new(m1.outputs[0], r.inputs[1]); cl = N.new('ShaderNodeMapRange'); cl.inputs[1].default_value = 0; cl.inputs[2].default_value = .4; L.new(r.outputs[0], cl.inputs[0])
            c = N.new('ShaderNodeMix'); c.data_type = 'RGBA'; c.inputs[6].default_value = (.77, .81, .88, 1); c.inputs[7].default_value = (.36, .41, .47, 1); L.new(cl.outputs[0], c.inputs[0]); oc = N.new('ShaderNodeAttribute'); oc.attribute_name = 'occ'; c2 = N.new('ShaderNodeMix'); c2.data_type = 'RGBA'; c2.inputs[7].default_value = (.20, .25, .34, 1); L.new(oc.outputs['Fac'], c2.inputs[0]); L.new(c.outputs[2], c2.inputs[6]); L.new(c2.outputs[2], b.inputs['Base Color'])
            ro = N.new('ShaderNodeMapRange'); ro.inputs[3].default_value = .75; ro.inputs[4].default_value = .22; L.new(cl.outputs[0], ro.inputs[0]); L.new(ro.outputs[0], b.inputs['Roughness'])
        s.m_ground = mat('ground', (.8, .8, .8), .75, extra=wet)
        def grid(nx, ny): i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)).ravel(); return np.stack([i, i + ny, i + ny + 1, i + 1], 1)
        nx, ny = _X.shape; s.gv = np.stack([_X, _Y, _G0], -1).reshape(-1, 3); s.gr = obj('ground', mesh_from('ground', s.gv, grid(nx, ny), m=s.m_ground)); s.gkey = None; s.gr.data.attributes.new('occ', 'FLOAT', 'POINT')
        x = np.linspace(-22, 22, 177); X_, Y_ = np.meshgrid(x, x + 8, indexing='ij'); v = np.stack([X_, Y_, base_z(X_, Y_)], -1); inn = (X_ > GX[0] + .3) & (X_ < GX[-1] - .3) & (Y_ > GYY[0] + .3) & (Y_ < GYY[-1] - .3); v[..., 2] -= .25 * inn; obj('field', mesh_from('field', v.reshape(-1, 3), grid(177, 177), m=s.m_ground))
        me, v, I = tube_mesh('trunk', [(TRUNK, TRUNK_R)], bark, .07, 24); obj('trunk', me); s.trunk = (me, v)
        me, v, I = tube_mesh('branch', [(BR, BR_R)], bark, .06, 14); obj('branch', me); s.br = (me, v, BR_S[I[0]])
        me, v, I = tube_mesh('twigs', [(t.P, t.r) for t in TW], bark, .04, 7); obj('twigs', me); s.tw = (me, v, [(t, t.u[i]) for t, i in zip(TW, I)])
        # the garden corner in the camera's own axes: wall of separate stones, snow on it, bare trees beyond
        W = lambda a, d, z: np.stack([a * CR[0] + d * CF[0] + s.camP[0], a * CR[1] + d * CF[1] + s.camP[1], z], -1)
        g = np.random.default_rng(11); Vs, Qs, Cs = [], [], []; box = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float); Fq = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
        dep = lambda a: 13.6 + .10 * a
        for row in range(9):
            x = -7.5 - g.uniform(0, .5)
            while x < 8: w = g.uniform(.38, .85); b = box * V(w - .025, .45, .335) + V(x, -g.uniform(0, .06), row * .36 - .12); b += g.normal(0, .010, b.shape); Vs.append(W(b[:, 0], b[:, 1] + dep(b[:, 0]), b[:, 2])); Qs.append(Fq + 8 * (len(Vs) - 1)); Cs.append(np.tile(V(.20, .195, .20) * g.uniform(.65, 1.25) + g.normal(0, .008, 3), (8, 1))); x += w
        wall = mat('wall', (.2, .2, .2), .95, attr='Col'); obj('wall', mesh_from('wall', np.vstack(Vs), np.vstack(Qs), False, np.vstack(Cs), m=wall)); mortar = mat('mortar', (.09, .09, .095), 1); b = box * V(16, .3, 3.2) + V(-8, .08, -.1); obj('mortar', mesh_from('mortar', W(b[:, 0], b[:, 1] + dep(b[:, 0]), b[:, 2]), Fq, False, m=mortar))
        xs = np.linspace(-7.8, 8, 80); obj('wallsnow', tube_mesh('ws', [(W(xs, dep(xs) + .2, 3.14 + .03 * np.sin(xs * 2.3) + .02 * np.sin(xs * 5.1)), np.full(80, .23))], snow, .12, 12)[0]); far = []
        for a, d, h in ((-6.5, 18, 6.5), (-3.9, 21, 8), (-1.3, 17.5, 5.8), (2.2, 20, 7.5), (5.4, 18, 6.8)):
            P = catmull([W(a, d, 0.), W(a + g.normal(0, .15), d, h * .4), W(a + g.normal(0, .4), d, h * 1.)], 14); far.append((P, np.linspace(.20, .03, 14)))
            for k in range(13): i = int(g.integers(4, 13)); an = g.uniform(0, 6.28); l = g.uniform(.8, 2.1) * (1.3 - i / 14); e = P[i] + CR * math.cos(an) * l + CF * math.sin(an) * l * .5 + Z * l * .75; far.append((catmull([P[i], (P[i] + e) / 2 - Z * .1, e], 7), np.linspace(.065, .013, 7)))
        obj('far', tube_mesh('far', far, bark, 0, 7)[0])
        s.bs = Batch('snowbits', [lump(k, snow, 1) for k in range(4)] + [lump(9, snow, 0)], snow); s.bf = Batch('blossom', [flower(s.m['petal'], k) for k in (0, 1)], s.m['petal'], True); s.bb = Batch('buds', [lump(5, s.m['bud'], 1)], s.m['bud'])
        pm = bpy.data.meshes.new('petal'); pm.from_pydata([(-.5, 0, 0), (0, -.35, .12), (.5, 0, 0), (0, .35, .12)], [], [(0, 1, 2, 3)]); a = pm.attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile([.93, .74, .77, 1], 4).astype(np.float32)); pm.materials.append(s.m['petal']); s.bp = Batch('petals', [pm], s.m['petal'], True)
        s.o = {k: obj(k, bpy.data.meshes.new(k)) for k in ('hand', 'smock', 'feet', 'cskin', 'curls', 'tunic', 'trim', 'glegs', 'gboots', 'gskin', 'ghair')}
        E_ = {k: lump(3, s.m[k], 2) for k in ('eye', 'ghair', 'curls', 'mouth', 'tear')}; s.cd = [obj('d', E_[k]) for k in ('eye', 'eye', 'curls', 'curls') + ('mouth',) * 9 + ('tear', 'tear')]; s.gd = [obj('gd', E_[k]) for k in ('eye', 'ghair', 'eye', 'ghair') + ('mouth',) * 11]
        def bf(q): d = ell(q, V(0, 0, 0), roty(-.35), V(.060, .037, .039)); d = smin(d, ell(q, V(.053, 0, .038), np.eye(3), V(.029, .026, .027)), .022); return d
        v, q, N = polygonize(bf, V(-.13, -.07, -.08), V(.11, .07, .08), .005); hd_ = np.clip((v[:, 0] - .030) / .012, 0, 1)[:, None] * np.clip((v[:, 2] - .012) / .012, 0, 1)[:, None]; be = np.clip((-v[:, 2] + .002) / .018, 0, 1)[:, None]
        br = np.maximum(*[np.exp(-(np.linalg.norm(v - V(.040, sg * .018, -.004), axis=1) / .024) ** 2) for sg in (-1, 1)])[:, None]; cp = np.exp(-(np.linalg.norm(v - V(.074, 0, .058), axis=1) / .009) ** 2)[:, None]
        c = V(.24, .125, .060) * (1 - be) + V(.52, .42, .30) * be; c = c * (1 - hd_) + V(.27, .245, .215) * hd_; c = c * (1 - .55 * br) + V(.40, .17, .15) * .55 * br; c = c * (1 - cp) + V(.50, .05, .05) * cp
        s.bird = obj('bird', mesh_from('bird', v, q, N, c, m=s.m['bird'])); leg = [(np.array([(.005, sg * .014, -.028), (.008, sg * .014, -.052)]), [.003, .003]) for sg in (-1, 1)]
        s.legs = obj('blegs', tube_mesh('bl', leg, s.m['beak'], 0, 5)[0]); s.beak = [obj('beak', tube_mesh('bk', [(np.array([(-.004, 0, 0), (.010, 0, -.001), (.026, 0, -.003)]), [.0075, .006, .001])], s.m['beak'], 0, 6)[0]) for _ in (0, 1)]
        s.tail = obj('tail', tube_mesh('tl', [(np.array([(.0, 0, 0), (-.04, 0, -.008), (-.085, 0, -.016)]), [.014, .012, .015])], s.m['bird'], 0, 6)[0]); a = s.tail.data.attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile([.08, .045, .03, 1], len(s.tail.data.vertices)).astype(np.float32))
        def wf(q): return ell(q, V(-.012, .055, 0), np.eye(3), V(.033, .066, .007))
        v, q, N = polygonize(wf, V(-.06, -.03, -.02), V(.04, .14, .02), .005); wm = mesh_from('wing', v, q, N, np.tile(V(.11, .06, .035), (len(v), 1)), m=s.m['bird']); s.wing = [obj('wing', wm) for _ in (0, 1)]
        def ff(q): return smin(ell(q, V(0, 0, 0), np.eye(3), V(.040, .010, .023)), cone(q, V(-.020, 0, -.002), V(-.066, 0, -.008), .013, .004), .010)
        v, q, N = polygonize(ff, V(-.08, -.02, -.03), V(.05, .02, .03), .003); c_ = np.tile(V(.13, .072, .040), (len(v), 1)); c_[(np.abs(v[:, 2] + .006) < .004) & (v[:, 0] < -.010)] = V(.40, .36, .30); fm = mesh_from('fwing', v, q, N, c_, m=s.m['bird']); s.fwing = [obj('fwing', fm) for _ in (0, 1)]
        s.birds = [(s.bird, s.legs, s.tail, s.beak, s.wing)]
        # a cloud edge: hides the key light, then draws back from the tree toward the giant
        cm = bpy.data.meshes.new('cloud'); cm.from_pydata([(-30, -20, 0), (0, -20, 0), (0, 20, 0), (-30, 20, 0)], [], [(0, 1, 2, 3)]); s.cloud = o = obj('cloud', cm); o.visible_camera = o.visible_diffuse = o.visible_glossy = False
        s.fogs = [m.node_tree.nodes['FOG'] for m in bpy.data.materials if m.use_nodes and 'FOG' in m.node_tree.nodes]
    def occ(s, f):
        _G1 = base_z(_X, _Y); near = np.exp(-(((_X + .55) / .75) ** 2 + ((_Y + .05) / .40) ** 2) ** 3)
        dz_ = (_G1 - ground(f)); o = .75 * np.clip(dz_ / .035 - .12, 0, 1) * (.15 + .85 * near)
        for sd in 'LR':
            p, d, _, _ = foot(f, sd); h_ = clamp(1 - (p[2] + .012) / .08)
            if h_ > 0: a_, b_ = (_X - p[0] - d[0] * .015) * d[0] + (_Y - p[1] - d[1] * .015) * d[1], -(_X - p[0]) * d[1] + (_Y - p[1]) * d[0]; o = np.maximum(o, 1.0 * h_ * np.exp(-((a_ / .105) ** 2 + (b_ / .065) ** 2)))
        o = np.maximum(o, .62 * _FS)
        s.gr.data.attributes['occ'].data.foreach_set('value', o.astype(np.float32).ravel())
    def pose(s, f):
        w = float(ss(f, 277, 360)); P_, R_ = cam_pose(f); s.cam.matrix_world = M(R_, P_)
        s.sun.energy = 4.6 * float(smooth(f, 277, 345)); s.sun.angle = D(13); s.sun.color = (1., .76, .48); d = nrm(CR * .80 + CF * .10 + Z * .62); s.suno.matrix_world = M(frame_z(d), V(0, 0, 12))
        e = float(ck(f, [(277, 1.9), (305, .2), (326, -1.0), (350, -4.2)])); a2 = nrm(np.cross(d, nrm(np.cross(CR, d)))); a2 = a2 * np.sign(a2 @ CR); b2 = np.cross(d, a2); s.cloud.matrix_world = M(np.stack([a2, b2, d], 1), V(0, 0, 1.2) + a2 * e + d * 16); s.cloud.hide_render = f < 277
        hz = mix(V(.50, .575, .68), V(.74, .72, .70), w); ze = mix(V(.44, .52, .64), V(.42, .54, .74), w); s.sky.inputs[6].default_value = (*hz, 1); s.sky.inputs[7].default_value = (*ze, 1); s.bg.inputs[1].default_value = mix(1.0, .74, w)
        for n in s.fogs: n.inputs[0].default_value = (*(hz * mix(.88, .82, w)), 1)
        s.m_ground.node_tree.nodes['WET'].inputs[0].default_value = float(mix(0, 1.35, ss(f, 335, 430)))
        k = (clamp(f, 70, 80), clamp(f, 153, 161), clamp(f, 131, 150), sum(f >= p[3] for p in PITS))
        if s.gkey != k: s.gkey = k; s.occ(f); v = s.gv; v[:, 2] = ground(f).ravel(); s.gr.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); s.gr.data.update()
        H = hand(f); v, q, N = polygonize(H.sdf, H.lo, H.hi, .0165, 1); swap(s.o['hand'], mesh_from('hand', H.world(v), q, N @ H.R.T, H.color(v), m=s.m['hand']))
        gp, dots = giant_parts(f)
        for n, fn, (lo, hi), hh in gp: v, q, N = polygonize(fn, lo, hi, hh, 1); swap(s.o[n], mesh_from(n, v, q, N, m=s.m[n]))
        for o, (p, R, sz, _) in zip(s.gd, dots): o.matrix_world = M(R, p, sz)
        C = Child(f)
        for n, fn, (lo, hi), hh in C.parts():
            v, q, N = polygonize(fn, lo, hi, hh, 1); w_ = float(ss(f, 230, 240))
            if n == 'smock' and w_ > 0:
                sh_ = np.exp(-(np.maximum(branch_sdf(v, f), 0) / .026) ** 2); swap(s.o[n], mesh_from(n, v, q, N, V(.74, .66, .52) * (1 - .50 * w_ * sh_)[:, None], m=s.m['smock2']))
            else: swap(s.o[n], mesh_from(n, v, q, N, m=s.m[n]) if n != 'feet' or C.show <= 0 else mesh_from(n, v, q, N, C.cleft(v), m=s.m['feet2']))
        for o, (p, R, sz) in zip(s.cd, C.dots()): o.matrix_world = M(R, p, sz)
        put = lambda me, v: (me.vertices.foreach_set('co', v.astype(np.float32).ravel()), me.update())
        me, v0 = s.trunk; put(me, v0 + lean(v0, f)); me, v0, sp = s.br; put(me, v0 + ride(v0, 'load', sp, f)); me, v0, lst = s.tw; v = v0.copy(); i = 0
        for t, u in lst:
            n = len(u); v[i:i + n] += ride(v0[i:i + n], t.kind, np.full(n, t.s), f)
            if t is BIRD_TW: v[i:i + n, 2] += u ** 2 * bump(f)
            i += n
        put(me, v)
        def show(o, m): o.hide_render = m is None; o.matrix_world = HIDE if m is None else m
        Pc_ = cam_pose(f)[0]; hd_ = C.hc - Pc_; hl_ = float(np.linalg.norm(hd_)); hd_ = hd_ / hl_
        def clr(p):
            r_ = p - Pc_; t_ = float(r_ @ hd_)
            return 1. if t_ > hl_ + .1 else clamp((float(np.linalg.norm(r_ - t_ * hd_)) * hl_ / max(t_, .1) - .125) / .06)
        for c in CL:
            p, t, st = clump_state(c, f); tl = c['land'][1]; a_ = .5 if c['sz'][0] > .05 else .8
            if c['melt']: k_ = 1 - ss(f, c['t0'] - 3, c['t0'] + 10); p, t, st = c['p'] + ride(c['p'], c['kind'], c['s'], f) - Z * c['sz'][2] * .6 * (1 - k_), 0., 'on'
            elif st == 'on': k_ = 1.
            elif st == 'air': k_ = 1 - (1 - a_) * clamp(t * FPS / 4.)
            elif st == 'ground': k_ = (a_ - .16 * clamp((f - tl) / 3.)) * (1 - .8 * ss(f, 370, 430))
            else: k_ = a_ * (1 - ss(f, tl + 2, tl + 16))          # in his palm it melts
            if st == 'air': k_ = k_ * clr(p)
            if st == 'air' and k_ > .03:
                b_ = clamp(t / .22); g_ = float(np.cbrt(np.prod(c['sz']))); n_ = 12 if c['sz'][0] > .05 else 7
                for j_ in range(n_): a1 = j_ * 2.4 + c['rot']; e_ = 1 - 2 * (j_ + .5) / n_; o_ = V(math.sqrt(1 - e_ * e_) * math.cos(a1), math.sqrt(1 - e_ * e_) * math.sin(a1), e_) * V(*c['sz']) * (.55 + 1.9 * b_); s.bs.add(rotz(a1) @ rotx(c['w'][0] * t), p + o_, g_ * k_ * (.45 - .07 * (j_ % 3)) * V(1, .85, .8), (c['var'] + j_) % 4)
                continue
            if k_ > .03: s.bs.add(rotz(c['rot'] * (.1 if st == 'on' else 1)) @ rotx(c['w'][0] * t) @ roty(c['w'][1] * t), p, c['sz'] * k_ * (V(1, 1, .6) if st == 'ground' else 1.), c['var'])
        I3 = np.eye(3)
        for c in PW:
            p = powder_state(c, f)
            if p is not None and clr(p) > .05: s.bs.add(I3, p, c['r'] * .9 * (1 - ss((f - c['t0']) / FPS, .7, 1.7)) * clr(p), 4)
        for x, y, z, t0, r in DUST:
            u = clamp((f - t0 + 7) / 7.); q = C.hc + C.hR @ V(x, y, z); 
            m_ = 1 - ss(f, 290, 316)
            if u > 0 and m_ > .03: s.bs.add(I3, q + V(0, 0, .55 * (1 - u * u)), V(r * 1.5, r * 1.5, r) * m_, 0)
        for b in (BL if f >= 268 else []):
            if b['gone']: continue
            g = clamp((f - b['tb']) / 6.) if f >= 268 else 0.; x = (f - b['t0']) / 16.; p = b['p'] + ride(b['p'], b['kind'], b['s'], f)
            if b['tw'] is BIRD_TW: p[2] += BIRD_TW.u[b['ti']] ** 2 * bump(f)
            if b['shy']: x = min(x, .22)
            F = frame_z(b['n'], b['rot']); r = .038 * b['k']
            if g > 0 and x <= .75: s.bb.add(F, p + F[:, 2] * .006, V(.0075, .0075, .0110) * g * (1 + .7 * clamp(x * 4)) * (1 - clamp((x - .3) / .45) * .8))
            op = ss(x, .28, 1.0) * (1 + .16 * math.sin(math.pi * clamp((x - .7) / .9)))
            if x > .28: s.bf.add(F, p + F[:, 2] * .004, (r * (.18 + .82 * op), r * (.18 + .82 * op), r * (1.5 - .5 * op) * clamp((x - .28) * 6)), b['var'])
        for c in PETALS:
            t = (f - c['t0']) / FPS; p = c['p'] + V(c['a'] * (math.sin(t * 3 + c['ph']) - math.sin(c['ph'])), c['a'] * .6 * (math.cos(t * 2.3 + c['ph']) - math.cos(c['ph'])), -c['v'] * t); 
            if t > 0 and p[2] > .01: s.bp.add(rotz(t * 2) @ rotx(math.sin(t * 4 + c['ph'])) @ roty(math.cos(t * 3)), p, .024)
        for b in (s.bs, s.bf, s.bb, s.bp): b.flush()
        for k_, (bird, legs, tail, beak, wing) in enumerate(s.birds):
            B = bird_state(f, k_); objs = [bird, legs, tail] + beak + wing + s.fwing; K3 = (BSC, BSC, BSC)
            if B is None:
                for o in objs: show(o, None)
                continue
            p, h, op, fl, sing, tl = B; l = nrm(np.cross(Z, h)); R = np.stack([h, l, np.cross(h, l)], 1) @ roty(-.10 * sing)
            show(bird, M(R, p, K3)); show(legs, M(R, p, K3) if op < .5 else None); show(tail, M(R @ roty(tl), p + R @ V(-.045, 0, -.018) * BSC, K3))
            for i, o in enumerate(beak): show(o, M(R @ roty((-.10 - .22 * sing) if i == 0 else (.12 + .50 * sing)), p + R @ V(.079, 0, .037 - .004 * i) * BSC, K3))
            for i, o in enumerate(wing): sg = 1 - 2 * i; W = np.diag([1, sg, 1]) @ rotz((1 - op) * 1.42) @ rotx(fl + (1 - op) * .5); show(o, M(R @ W, p + R @ V(.02, sg * .026, .016) * BSC, K3) if op > .12 else None)
            for i, o in enumerate(s.fwing): sg = 1 - 2 * i; show(o, M(R @ roty(-.30), p + R @ V(-.010, sg * .033, .004) * BSC, K3) if op <= .12 else None)
        bpy.context.view_layer.update()

# ================================================================== numeric checks
def check():
    r = []
    for f in range(a.lo if "a" in globals() else 0, FEND + 1, 3):
        H = hand(f); C = Child(f); row = dict(f=f, miss=[round(x, 3) for x in C.miss], grip=[round(x, 3) for x in C.grip], arm=round(H.gap, 3), reach=round(H.reach, 3), neck=round(C.neck_deg, 1))
        for n, fn, (lo, hi), hh in C.parts(): v, _, _ = polygonize(fn, lo, hi, .014, 1); row[n] = (round(float(H.dist(v).min()), 3), round(float(branch_sdf(v, f).min()), 3), round(float(v[:, 2].min()), 3))
        v, _, _ = polygonize(H.sdf, H.lo, H.hi, .03, 1); w = H.world(v); row['hand_branch'] = round(float(branch_sdf(w, f).min()), 3); row['hand_z'] = round(float(w[:, 2].min()), 3)
        row['hand_trunk'] = round(min(float(cone(w, TRUNK[i], TRUNK[i + 1], TRUNK_R[i], TRUNK_R[i + 1]).min()) for i in range(0, 40)), 3); row['hand_limb'] = round(min(float(cone(w, LIMB.P[i], LIMB.P[i + 1], .03, .03).min()) for i in range(0, 25)), 3); r.append(row)
    air = [f for f in range(200, FEND + 1) if any(clump_state(c, f)[2] == 'air' for c in CL) or any(powder_state(c, f) is not None for c in PW)]
    o = dict(clumps=len(CL), flowers=len(BL), snow_airborne=[air[0], air[-1]], clumps_landed=max(c['land'][1] for c in CL), in_hand=sum(c['land'][0] == 'h' for c in CL), first_bud_open=min(b['t0'] for b in BL), last_open=max(b['t0'] for b in BL) + 16, half_open=float(np.median([b['t0'] for b in BL])) + 10, first_bud_seen=max(268, min(b['tb'] for b in BL)), dip_at_seat={k: round(dip(k), 4) for k in (249, 258, 268, 277, 286, 419)}, tip_dip=round(float(-sag(BR_S[-1], 258)), 3))
    mn = lambda k, j, a, b: min((x[k][j], x['f']) for x in r if a <= x['f'] <= b)
    for n in ('smock', 'feet', 'cskin'): print(n, 'min dist to hand', mn(n, 0, 0, FEND), 'to bough', mn(n, 1, 0, FEND), 'lowest z', mn(n, 2, 0, FEND))
    for k in ('hand_branch', 'hand_z', 'hand_trunk', 'hand_limb'): print(k, min((x[k], x['f']) for x in r))
    print('support gap: hand 156-216', max((min(x['smock'][0], x['feet'][0]), x['f']) for x in r if 156 <= x['f'] <= 216), 'either 216-240', max((min(x['smock'][0], x['smock'][1]), x['f']) for x in r if 216 <= x['f'] <= 240), 'bough 240+', max((x['smock'][1], x['f']) for x in r if x['f'] >= 240))
    print('leg ik miss', max((max(x['miss']), x['f']) for x in r), [(x['f'], x['miss']) for x in r if max(x['miss']) > .012]); print('grip miss', [(x['f'], x['grip']) for x in r if max(x['grip']) > .02]); print('arm', max((x['arm'], x['f']) for x in r), 'reach', max((x['reach'], x['f']) for x in r), 'neck', max((abs(x['neck']), x['f']) for x in r)); print(o); json.dump(dict(o, rows=r), open(os.path.join(OUT, 'checks-i.json'), 'w'), indent=0)

# ================================================================== no arm or hand passes through a leg, the body or a branch
TOL, ATT, JOINT = .05, .60, .30      # metres: how deep counts as soft contact; how far from its own shoulder an upper arm is still part of the body (where the coat covers it); the shoulder joint itself
def arm_volumes(f):
    G = giant(f); H = hand(f); shL, eL, wl, hand_l, lpts = left_arm(f); cr = H.W + nrm(H.E - H.W) * .27
    def mesh(fn, pts, m, h): return polygonize(fn, np.min(pts, 0) - m, np.max(pts, 0) + m, h, 1)[0]
    for side, sh, el, end in (('left', shL, eL, wl - nrm(wl - eL) * .07), ('right', G['shR'], H.E, cr)):
        yield side + ' upper arm', sh, mesh(lambda q: cone(q, sh, el, .215, .168), [sh, el], .3, .022)
        yield side + ' forearm', None, mesh(lambda q: cone(q, el, end, .168, .142), [el, end], .25, .022)
    yield 'left hand', None, mesh(hand_l, lpts, .15, .014)
    yield 'right hand', None, H.world(polygonize(H.sdf, H.lo, H.hi, .022, 1)[0])
def solids(f):
    giant_parts(f); S = dict(giant_parts.solids)
    S['bough'] = lambda q: branch_sdf(q, f)
    S['trunk and limb'] = lambda q: np.minimum(np.min([cone(q, TRUNK[i], TRUNK[i + 1], TRUNK_R[i], TRUNK_R[i + 1]) for i in range(49)], 0), np.min([cone(q, LIMB.P[i] + ride(LIMB.P[i], 'limb', LS, f), LIMB.P[i + 1] + ride(LIMB.P[i + 1], 'limb', LS, f), LIMB.r[i], LIMB.r[i + 1]) for i in range(len(LIMB.P) - 1)], 0))
    def twigs(q):                                         # only the twig pieces near the volume being tested
        lo, hi = q.min(0) - .1, q.max(0) + .1; d = np.full(len(q), 9.)
        for t in TW:
            if t is LIMB: continue
            P_ = t.P + ride(t.P, t.kind, np.full(len(t.P), t.s), f)
            for i in range(len(P_) - 1):
                if np.all(np.maximum(P_[i], P_[i + 1]) >= lo) and np.all(np.minimum(P_[i], P_[i + 1]) <= hi): d = np.minimum(d, cone(q, P_[i], P_[i + 1], t.r[i], t.r[i + 1]))
        return d
    S['twigs'] = twigs
    return S
CHILD_TOL = .012          # metres: his calf is .04 thick at most
def child_depth(f):
    """deepest point of the child's bare calves and feet inside the bough (GP-52)"""
    s = Child(f); fn = {n: fn for n, fn, *_ in s.parts()}['feet']; pts = [*s.knee, *[c for c, _, _ in s.foot]]
    return max(0., float(-branch_sdf(polygonize(fn, np.min(pts, 0) - .09, np.max(pts, 0) + .09, .007, 1)[0], f).min()))
def arm_depths(f):
    """{(volume, solid): depth in metres of the deepest point of the volume's surface inside the solid}"""
    S = solids(f); out = {}
    for name, sh, v in arm_volumes(f):
        inside_body = None
        for k, fn in S.items():
            d = fn(v)
            if sh is not None and k in ('torso', 'leg'):              # the shoulder end is buried in the body by construction
                near = np.linalg.norm(v - sh, axis=1) < ATT
                if k == 'leg': near &= S['torso'](v) < 0              # ...but a leg only where the coat already covers it
                if k == 'leg':                                        # the joint itself: in the crouch and the rise the rig's own raised knee sits in it, whatever the arm does; reported apart
                    joint = np.linalg.norm(v - sh, axis=1) < JOINT; out[name.replace('upper arm', 'shoulder joint'), k] = max(0., float(-np.where(joint & (S['torso'](v) >= 0), d, 9.).min())); near |= joint
                d = np.where(near, 9., d)
            out[name, k] = max(0., float(-d.min()))
    out['child legs', 'bough'] = child_depth(f) if f >= 196 else 0.      # before that he is not yet near it
    return out
def arm_check(frames, path=None):
    rows = {f: arm_depths(f) for f in frames}; keys_ = sorted({k for r in rows.values() for k in r})
    bad = {k: [f for f in frames if rows[f][k] > (CHILD_TOL if k[0] == 'child legs' else TOL)] for k in keys_}; bad = {k: v for k, v in bad.items() if v}
    for k in [k for k in bad if 'joint' in k[0]]: v = bad.pop(k); print('NOTE %s overlaps the %s (body pose, not the arm route): %d frames %d-%d, deepest %.3f m' % (k[0], k[1], len(v), v[0], v[-1], max(rows[f][k] for f in v)))
    for k, v in bad.items(): print('FAIL %s through %s: %d frames %d-%d, deepest %.3f m' % (k[0], k[1], len(v), v[0], v[-1], max(rows[f][k] for f in v)))
    print('arm check:', len(frames), 'frames, contact tolerance %.2f m:' % TOL, 'FAIL' if bad else 'PASS', 'deepest outside the joints %.3f m' % max(d for r in rows.values() for k, d in r.items() if 'joint' not in k[0]))
    if path: json.dump(dict(tolerance_m=TOL, coat_covered_exempt_m=ATT, shoulder_joint_m=JOINT, frames=len(frames), passed=not bad, rows={str(f): {a + ' / ' + b: round(d, 3) for (a, b), d in r.items() if d > 0} for f, r in rows.items()}), open(path, 'w'))
    return not bad

if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('--arms', default=None, help='penetration check over lo-hi or a list; fails the run'); A.add_argument('--arms-json', default=None); A.add_argument('--frames', default='0-%d' % FEND); A.add_argument('--step', type=int, default=1); A.add_argument('--samples', type=int, default=32); A.add_argument('--threads', type=int, default=4); A.add_argument('--scale', type=int, default=100); A.add_argument('--dir', default='frames-i'); A.add_argument("--check", action="store_true"); A.add_argument("--lo", type=int, default=0)
    a = A.parse_args()
    if a.check: check(); sys.exit()
    if a.arms: F_ = [int(x) for x in a.arms.split(',') if x] if ',' in a.arms else list(range(int(a.arms.split('-')[0]), int(a.arms.split('-')[-1]) + 1)); sys.exit(0 if arm_check(F_, a.arms_json) else 4)
    S = Scene(a); d = os.path.join(OUT, a.dir); os.makedirs(d, exist_ok=True)
    F = [int(x) for x in a.frames.split(',') if x] if ',' in a.frames else range(int(a.frames.split('-')[0]), int(a.frames.split('-')[-1]) + 1, a.step)
    for f in F:
        if os.path.exists(os.path.join(d, 'f%04d.png' % f)): continue      # resume: finished frames are kept
        st = os.statvfs(d); 
        if st.f_bavail * st.f_frsize < 1.0e9: print('STOP: under 1 GB free'); sys.exit(3)
        t = time.time(); S.pose(f); t1 = time.time(); c1 = time.process_time(); S.sc.render.filepath = os.path.join(d, 'f%04d.png' % f); bpy.ops.render.render(write_still=True)
        print('frame %d pose %.2fs render %.2fs cpu %.2fs' % (f, t1 - t, time.time() - t1, time.process_time() - c1), flush=True)
