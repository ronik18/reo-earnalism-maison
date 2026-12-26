"""Shots 37 and 38 (contract es09): the core shown as a three-dimensional wedge cut out of the planet, in the style of
shot 14's cutaway (P05), with the same flow marks, ring of current and labels; the sentence builds clause by clause (M10)
and notes are larger (M1).  The planet is the film's own MV-3 render: shot 37 keeps the accepted build's frames and window,
shot 38 carries the same turn on."""
import math
from functools import lru_cache

import cv2
import numpy as np

import cues_v23c as Q
import mv3_v23c as M
from look_v23c import *  # noqa: F401,F403

C, R = (1045.5, 545.5), 481.0                  # the MV-3 globe in the accepted window of shot 37
WINDOW = (1.147125, (86.25, 101.38))
FOOTAGE = {37: "MV-3 files 70 to 260 (window zoom 1.147125, origin 86.25,101.38)",
           38: "MV-3 files 261 to 391 (the same window)"}
RIC, ROC = 0.19, 0.546                          # inner and outer core radius, Earth radii (PREM, rounded)
A = np.array((0.0, 0.866, 0.5))                 # the spin axis: the normal of the floor of the cut
_b0, _c0 = np.array((1.0, 0.0, 0.0)), np.array((0.0, -0.5, 0.866))
B, K = (_b0 + _c0) / math.sqrt(2), (-_b0 + _c0) / math.sqrt(2)
NORMALS = (A, B, K)                             # floor, left-facing wall (on the right), right-facing wall (on the left)
AXES = ((B, K), (K, A), (B, A))                 # in-plane axes of each face
LIGHT = unit((0.30, 0.62, 0.72))


@lru_cache(maxsize=1)
def _noise():
    rng = np.random.default_rng(61)
    out = np.zeros((512, 512), np.float32)
    for cells, w in ((8, 0.45), (21, 0.30), (64, 0.17), (160, 0.08)):
        n = rng.random((cells, cells), dtype=np.float32)
        n = np.tile(n, (2, 2))
        out += w * cv2.resize(n, (1024, 1024), interpolation=cv2.INTER_CUBIC)[256:768, 256:768]
    return np.pad(out, ((0, 1), (0, 1)), mode="wrap")


def tex(u, v):
    n = _noise()
    return cv2.remap(n, np.mod(u * 512, 512).astype(np.float32), np.mod(v * 512, 512).astype(np.float32), cv2.INTER_LINEAR)


def scr(p, c=C, r=R):
    p = np.atleast_2d(p)
    return np.stack([c[0] + r * p[:, 0], c[1] - r * p[:, 1]], 1)


def wedge(img, t, alpha=1.0, c=C, r=R):
    """The cut: where a ray meets the removed eighth it sees the face behind it, or the inner core standing in the cut."""
    ss = 2
    x0, y0, x1, y1 = int(c[0] - r - 4), max(0, int(c[1] - r - 4)), int(c[0] + r + 5), min(H, int(c[1] + r + 5))
    X = (x0 + (np.arange((x1 - x0) * ss, dtype=np.float32) + 0.5) / ss - c[0]) / r
    Y = -(y0 + (np.arange((y1 - y0) * ss, dtype=np.float32) + 0.5) / ss - c[1]) / r
    X, Y = np.meshgrid(X, Y)
    rr = X * X + Y * Y
    z1 = np.sqrt(np.clip(1 - rr, 0, 1))
    ts = np.stack([-(n[0] * X + n[1] * Y) / n[2] for n in NORMALS]).astype(np.float32)
    face = np.argmax(ts, 0)
    T = ts.max(0)
    cut = (rr < 1) & (T < z1)
    see = cut & (T <= -z1)                                   # right through the cut: sky
    P = np.stack([X, Y, T], -1).astype(np.float32)
    rho = np.sqrt((P ** 2).sum(-1))
    out = np.zeros(X.shape + (3,), np.float32)
    for f, (n, (e1, e2)) in enumerate(zip(NORMALS, AXES)):
        m = cut & (face == f) & ~see
        if not m.any():
            continue
        u = (P @ e1.astype(np.float32)).astype(np.float32)
        v = (P @ e2.astype(np.float32)).astype(np.float32)
        rock = tex(u * 0.9 + 0.13 * f, v * 0.9 + 0.31 * f)
        fine = tex(u * 2.6, v * 2.6 + 0.5)
        col = np.zeros_like(out)
        col[:] = np.array(c8(62, 38, 28), np.float32) + (rock[..., None] - 0.45) * np.array(c8(150, 96, 60), np.float32)
        col += (fine[..., None] - 0.5) * 0.16
        col = np.where((rho > 0.80)[..., None], col * np.array((0.86, 0.90, 0.92), np.float32), col)
        # the liquid outer core: a moving, streaked glow (its motion is what the cut is there to show)
        th = np.arctan2(v, u)
        sw = th / math.pi * 1.6 + 0.055 * np.sin(rho * 34 - t * 2.4 + th * 6) + t * 0.085
        flow = tex(sw, rho * 2.2 + 0.05 * np.sin(th * 9 + t * 1.9))
        hot = 1 - smooth(RIC, ROC, rho)
        liq = np.array(c8(168, 62, 10), np.float32) + np.array(c8(70, 70, 24), np.float32) * hot[..., None]
        liq = liq + smooth(0.42, 0.72, flow)[..., None] * np.array(c8(86, 96, 46), np.float32)
        col = np.where((rho < ROC)[..., None], liq, col)
        col = np.where((rho < RIC)[..., None], np.array(c8(236, 204, 122), np.float32) + (fine[..., None] - 0.5) * 0.12, col)
        edge = np.exp(-((rho - ROC) * r / 2.6) ** 2)[..., None]
        col = col * (1 - edge) + np.array(c8(255, 196, 108), np.float32) * edge
        crust = smooth(0.978, 0.983, rho)[..., None]
        col = col * (1 - crust) + np.array(c8(46, 92, 140), np.float32) * crust
        others = [k for k in range(3) if k != f]
        near = np.minimum(np.abs(P @ NORMALS[others[0]].astype(np.float32)), np.abs(P @ NORMALS[others[1]].astype(np.float32)))
        shade = (0.42 + 0.62 * max(0.0, float(n @ LIGHT))) * (1 - 0.38 * np.exp(-near / 0.075))
        glow = (rho < ROC)
        shade = np.where(glow, 0.55 + 0.45 * shade, shade)
        out[m] = (col * shade[..., None])[m]
    # the inner core, a solid sphere standing where the three faces meet
    zb = np.sqrt(np.clip(RIC * RIC - rr, 0, None))
    ball = cut & (rr < RIC * RIC) & (zb > T)
    nrm = np.stack([X, Y, zb], -1) / RIC
    lam = np.clip(nrm @ LIGHT.astype(np.float32), 0, 1)
    bcol = np.array(c8(255, 224, 140), np.float32) * (0.42 + 0.66 * lam)[..., None] + (lam ** 18)[..., None] * 0.20
    out = np.where(ball[..., None], np.clip(bcol, 0, 1), out)
    # the cut edge of the surface catches the light
    lip = cut & (np.abs(T - z1) * r * np.clip(z1, 0.15, 1) < 3.0)
    out = np.where(lip[..., None], np.array(c8(214, 224, 236), np.float32), out)
    out = np.where(see[..., None], 0.0, out)
    both = np.dstack([out * cut[..., None], cut.astype(np.float32)]).astype(np.float32)
    both = cv2.resize(both, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    a = both[..., 3:] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + both[..., :3] * alpha


def on_face(f, ang, rad):
    """A 3D point on face f at `ang` degrees from its first in-plane axis towards its second."""
    e1, e2 = AXES[f]
    q = math.radians(ang)
    return rad * (math.cos(q) * e1 + math.sin(q) * e2)


def rolls(img, t, alpha):
    """Convection rolls drawn in the outer core on all three faces: curled arrows that turn (the existing marks)."""
    if alpha <= 0.003:
        return
    mid = (RIC + ROC) / 2
    for f in range(3):
        e1, e2 = AXES[f]
        for k, ang in enumerate((24.0, 66.0)):
            centre = on_face(f, ang, mid)
            spin = 1 if (f + k) % 2 == 0 else -1
            for half in (0, 1):
                q0 = math.radians(half * 180 + spin * t * 105 + f * 40)
                pts = scr(np.array([centre + 0.092 * (math.cos(q0 + spin * d) * e1 + math.sin(q0 + spin * d) * e2)
                                    for d in np.linspace(0, math.radians(128), 24)]))
                stroke(img, [pts], 7.5, c8(60, 24, 4), alpha * 0.55)
                arrow(img, pts, 4.6, c8(255, 244, 224), alpha, head=17, glow=0.0)


RING_R = 0.37


def ring(img, t, alpha):
    """The ring of electric current, in the middle of the outer core round the spin axis; the part in the cut is solid, the
    part inside the rock fainter."""
    if alpha <= 0.003:
        return
    front = scr(np.array([on_face(0, a, RING_R) for a in np.linspace(0, 90, 60)]))
    back = scr(np.array([on_face(0, a, RING_R) for a in np.linspace(90, 360, 180)]))
    stroke(img, dashes(back, 20, 12, phase=70 * t), 6.0, c8(84, 228, 204), 0.62 * alpha)
    stroke(img, [front], 17.0, c8(4, 46, 44), 0.6 * alpha)
    stroke(img, [front], 11.0, c8(84, 228, 204), alpha, glow=0.45)
    stroke(img, dashes(front, 6, 34, phase=110 * t), 11.0, c8(228, 255, 248), alpha)
    for a in ((t * 55) % 90, (t * 55 + 45) % 90):
        p = scr(np.array([on_face(0, x, RING_R) for x in (a - 2, a + 2)]))
        arrow(img, p, 4.0, c8(232, 255, 250), alpha, head=24, glow=0.0)


def label(img, s_rows, x, y, px, colour, alpha, target, align="left"):
    if alpha <= 0.003:
        return
    w = max(width_of(s, "s", px) for s in s_rows)
    start = (x - 16, y - px * 0.33) if align == "left" else (x + 16, y - px * 0.33)
    leader(img, target, start, alpha, colour=colour)
    for k, s in enumerate(s_rows):
        text(img, s, x, y + k * px * 1.15, px, colour, alpha, face="s", align=align)


def footage(n):
    return M.window(n, *WINDOW)


def backdrop(n):
    f = footage(n)
    s = sky()
    lum = f.max(axis=2, keepdims=True)
    dark = np.clip(1 - lum / 0.02, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    outside = (((xx - C[0]) ** 2 + (yy - C[1]) ** 2) > (R + 6) ** 2)[..., None]
    return f + s * dark * outside                            # stars only where the footage is empty sky


def notes(img):
    lines(img, ["rendered from", "satellite data,", "not a live view", "or a photograph"], 136, 864, 44, 50, colour=NOTE)
    lines(img, ["schematic,", "not to scale"], 1800, 962, 44, 52, colour=NOTE, align="right")


def sentence(img, i, fld, alpha=1.0):
    """The fixed sentence as plain text, clause by clause (M10).  `i` counts from the start of shot 37."""
    px, x = 48, 136
    for segs, y in (([("Liquid iron", 0)], 246), ([("flowing in Earth's", Q.on(37, "flowing"))], 304),
                    ([("outer core", Q.on(37, "outer"))], 362),
                    ([("drives", Q.on(37, "drives")), ("electric", Q.on(37, "electric"))], 432),
                    ([("currents,", Q.on(37, "currents"))], 490), ([("and those currents", Q.on(37, "and"))], 560),
                    ([("make most of our", Q.on(37, "make"))], 618)):
        build(img, i, segs, x, y, px, alpha=alpha)
    text(img, "magnetic field", x, 676, px, INK, fld * alpha)


def chain(img, alpha_cur, alpha_fld):
    """The cause and effect column: electric currents, an arrow, magnetic field."""
    q = tuple(scr(on_face(0, 6, RING_R))[0])
    label(img, ["electric", "currents"], 1570, 590, 52, c8(120, 236, 214), alpha_cur, q)
    if alpha_fld > 0:
        arrow(img, [(1660, 686), (1660, 730)], 9.0, INK, alpha_fld, head=30)
    text(img, "magnetic", 1570, 816, 52, INK, alpha_fld, face="s")
    text(img, "field", 1570, 876, 52, INK, alpha_fld, face="s")


def shot37(i):
    t = i / FPS
    img = backdrop(70 + i)
    wedge(img, t)
    rolls(img, t, 1.0)
    cur = fr(i, Q.at(37, "electric") - 6, 8)
    ring(img, t, cur)
    q = lambda f, ang, rad: tuple(scr(on_face(f, ang, rad))[0])
    label(img, ["liquid iron"], 1570, 300, 52, INK, 1.0, q(1, 52, 0.47))
    fld = fr(i, Q.at(37, "magnetic") - 6, 6)
    chain(img, cur, fld)
    sentence(img, i, fld)
    tag(img, "Today")
    notes(img)
    return img


def shot38(i):
    t = i / FPS
    t37 = (Q.frames(37) + i) / FPS                          # the flow and the ring carry straight on over the cut
    img = backdrop(261 + i)
    wedge(img, t37)
    col = fr(i, Q.at(38, "columns") - 8, 14)
    rolls(img, t37, 1 - 0.85 * col)
    keep = 1 - ease(t, 2.0, 2.333)                        # the sentence, its currents and its field leave together
    ring(img, t37, keep)
    # the spin axis and its arrow, eastward
    spin = fr(i, Q.at(38, "Rotation") - 6, 12)
    if spin > 0:
        top = 1.075
        stroke(img, dashes(scr(np.array([A * s for s in np.linspace(0, top + 0.03, 60)])), 18, 12), 4.0, INK, 0.9 * spin)
        e1, e2 = unit((1.0, 0.0, 0.0)), np.cross(A, (1.0, 0.0, 0.0))        # in the plane across the axis
        circ = lambda a: A * 1.0 + 0.30 * (math.cos(a) * e1 + math.sin(a) * e2)
        pts = scr(np.array([circ(a) for a in np.linspace(math.radians(150), math.radians(150 + 250 * spin), 80)]))
        stroke(img, [pts], 13.0, c8(4, 20, 36), 0.6 * spin)
        arrow(img, pts, 8.0, SKY, spin, head=30)
    if col > 0:
        k = 0
        for f, e in ((1, 0), (2, 0)):                        # the two walls: axis direction is their second in-plane axis
            e1, e2 = AXES[f]
            for s in (0.25, 0.335, 0.42):
                top = math.sqrt(0.525 ** 2 - s * s)
                up = 1 if k % 2 == 0 else -1
                k += 1
                h0, h1 = 0.035, lerp(0.035, top - 0.02, col)
                seg = scr(np.array([s * e1 + h * e2 for h in np.linspace(h0, h1, 20)]))
                if up < 0:
                    seg = seg[::-1]
                stroke(img, [seg], 11.0, c8(60, 24, 4), 0.55 * col)
                stroke(img, [seg], 6.0, c8(190, 236, 255), col)
                stroke(img, dashes(seg, 8, 26, phase=80 * t), 6.0, INK, col)
                arrow(img, seg[-4:], 6.0, c8(214, 244, 255), col, head=20, glow=0.0)
    q = lambda f, ang, rad: tuple(scr(on_face(f, ang, rad))[0])
    # "liquid iron" holds its place over the cut (no blink); its leader fades to shot 38's point as the chain leaves
    m = ease(t, 2.0, 2.45)
    # The two leaders cross-fade: a sliding point would pass over the solid inner core, which is not liquid.
    start = (1570 - 16, 300 - 52 * 0.33)
    leader(img, q(1, 52, 0.47), start, 1 - m, colour=INK)
    leader(img, q(0, 10, 0.45), start, m, colour=INK)
    text(img, "liquid iron", 1570, 300, 52, INK, 1.0, face="s")
    label(img, ["columns"], 500, 650, 52, INK, fr(i, Q.at(38, "columns") - 6), tuple(scr(0.335 * K + 0.14 * A)[0]),
          align="right")
    label(img, ["axis"], 500, 270, 52, INK, fr(i, Q.at(38, "axis") - 6), tuple(scr(A * 0.90)[0]), align="right")
    chain(img, keep, keep)
    sentence(img, Q.frames(37) + i, 1.0, keep)
    tag(img, "Today")
    notes(img)
    return img


SHOTS = {37: shot37, 38: shot38}
