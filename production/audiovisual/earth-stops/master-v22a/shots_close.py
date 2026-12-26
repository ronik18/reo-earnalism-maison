#!/usr/bin/env python3
"""Shots 06, 07 and 09, version 7 (lane A).  The same MV-2 globe (ground stopped, cloud drifting east), re-framed so that
 - the icons the contract asks for stand in a bordered `schematic` strip under the globe, never on the planet (06, 09);
 - the speed read-out stands on black beside the globe, not over it (07, finding W02).

    shots_close.py N --stills DIR F ...        (python -B, EAV_SCRATCH set)
    shots_close.py N                           full clip
The cloud phase, timings, strings and frame counts are those of version 6.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
import lib as L                      # noqa: E402
import mv2_synth as G2               # noqa: E402

FRAMES = {6: 258, 7: 226, 9: 185}
END05 = (1.15, (166.956522, 187.826087))        # shot 05's last window (its spec's zoom_end, origin_end)
# a pose places the 1920 x 1080 globe picture on the frame: (scale, x, y).  The MV-2 disc already leaves the frame at the top,
# so moving it up, or scaling it with its top kept on the frame's top, shows no new edge.
FULL, RAISED, ASIDE = (1.0, 0.0, 0.0), (1.0, 0.0, -236.0), (0.9, 700.0, 0.0)
# title-safe (nothing lettered below y 1026).  Shot 06 keeps the strip's top, 12 px under the lowest sea arrow, and only its
# foot comes up; shot 09 has no arrow there, so its strip and all in it rise by LIFT.
STRIP6, LIFT = (96, 692, 1824, 1032), 28
STRIP9 = (96, 692 - LIFT, 1824, 1060 - LIFT)

_globe = None


def mix(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def globe(phase, zoom=1.0, origin=(0.0, 0.0), pose=FULL):
    global _globe
    if _globe is None:
        _globe = G2.Globe()
    im = _globe(phase, zoom, origin)
    s, x, y = pose
    if pose != FULL:
        im = im.transform((1920, 1080), Image.AFFINE, (1 / s, 0, -x / s, 0, 1 / s, -y / s), resample=Image.BICUBIC)
    return im.convert("RGBA")


def _proj():
    cam = G2.SPEC["camera"]
    v = {"camera": cam, "axis": G2.SPEC["axis"], "start_lon_deg": G2.SPEC["start_lon_deg"], "spin": G2.SPEC["spin"]}
    M = np.array(G2.ES.planet_matrix(v, 0.0))
    B = np.array(G2.ES.camera_basis(cam))
    C = np.array(cam["position"])
    flat = G2.ES.wgs84_scale_z(G2.SPEC.get("flattening", G2.ES.WGS84_FLATTENING))
    return M, B, C, flat, 18.0 / cam["lens_mm"]


PM = _proj()


def screen(lon, lat, zoom=1.0, origin=(0.0, 0.0), pose=FULL):
    """Place of a ground point on the 1920 frame, and whether it faces the camera."""
    M, B, C, flat, th = PM
    p = np.array(G2.ES.geo_to_local(lon, lat))
    p[2] *= flat
    w = M @ p
    c = B.T @ (w - C)
    x = (c[0] / -c[2] / th) * G2.W / 2 + G2.W / 2
    y = G2.H / 2 - (c[1] / -c[2] / th) * G2.W / 2
    k = zoom * 1920 / G2.W
    s, px, py = pose
    return (float((x - origin[0]) * k * s + px), float((y - origin[1]) * k * s + py)), float(np.dot(w, C - w)) > 0


def parallel(lat, lon0, lon1, zoom=1.0, origin=(0.0, 0.0), n=40, pose=FULL):
    pts = [screen(lon0 + (lon1 - lon0) * i / n, lat, zoom, origin, pose) for i in range(n + 1)]
    return [p for p, f in pts if f]


def east(im, alpha):
    L.arrow(im, (1590, 222), (1700, 222), L.SKY, 8, 28, alpha)
    L.text(im, (1718, 240), "east", 52, "Medium", alpha=alpha)


# ------------------------------------------------------------------ shot 06: Newton's first law, air and sea, the bus
def shot06(f):
    t = f / 24.0
    u = L.ramp(f / 250.0)
    zoom = END05[0] + (1.0 - END05[0]) * u
    origin = (END05[1][0] * (1 - u), END05[1][1] * (1 - u))
    pose = mix(FULL, RAISED, L.ramp((f - 4) / 32.0))        # the globe lifts to make room for the strip
    im = globe(104 + f, zoom, origin, pose)
    clean = im.copy()
    L.case_tag(clean)
    a5 = 1.0 - L.fade(t, 0.0, 0.4)                          # shot 05's marks leave
    if a5 > 0.003:
        line = parallel(0.0, -92, 72, zoom, origin, 120, pose)
        L.put(im, lambda d: L._line(d, line, L.INK + (255,), 5), a5, halo=0.5)
        L.put(im, lambda d: d.rounded_rectangle([770 * 2, 682 * 2, 1151 * 2, 750 * 2], radius=24, fill=(7, 13, 24, 170)), a5, halo=0)
        L.text(im, (960, 728), "only the ground", 46, anchor="ms", alpha=a5)
        L.text(im, (1808, 740), "air,", 46, "Regular", anchor="rs", alpha=a5)
        L.text(im, (1808, 788), "illustrative", 46, "Regular", anchor="rs", alpha=a5)
        L.text(im, (1808, 904), "ground: stopped", 46, "Regular", anchor="rs", alpha=a5)
    L.case_tag(im)
    east(im, L.fade(t, 0.6))

    ap = L.fade(t, 1.0, 0.4)
    L.strip(im, STRIP6, ap, header="Newton\u2019s first law")
    ground = 990
    if ap > 0.003:
        L.ground_line(im, 420, 1776, ground, ap)

    # 1. a body keeps moving as it was
    a1 = L.fade(t, 1.3, 0.4) * (1 - L.fade(t, 5.4, 0.45))
    if a1 > 0.003:
        v, t_f, t_s = 135.0, 4.45, 5.95
        d = max(0.0, min(t, t_s) - t_f)
        x = 700 + v * (min(t, t_f) - 1.3) + v * d - 0.5 * v / (t_s - t_f) * d * d
        left = 1.0 - d / (t_s - t_f)
        L.box_body(im, x, ground - 4, 1.2, a1)
        if left > 0.3:
            L.arrow(im, (x - 64, 830), (x - 64 + 150 * left, 830), L.SKY, 9, 30, a1)
        L.text(im, (x + 8, 806), "east", 50, alpha=a1, anchor="ms")
        af = a1 * L.fade(t, t_f - 0.1, 0.25)
        if af > 0.003:
            L.arrow(im, (x + 232, 928), (x + 84, 928), L.INK, 11, 36, af)

    # 2. the air and the sea carry on east (marks on the globe itself)
    for key, lat, lon0, t0, label in (("air", 9.0, -34.0, 6.1, "air"), ("sea", 1.0, -39.0, 6.7, "sea"),
                                      ("air2", 7.0, -4.0, 6.3, None), ("sea2", -20.0, -22.0, 6.9, None)):
        a = L.fade(t, t0, 0.4) * (1.0 if key in ("air", "sea") else 1 - L.fade(t, 7.6, 0.4))
        if a <= 0.003:
            continue
        head = lon0 + 3.0 * (t - t0)
        pts = parallel(lat, head, head + 13.0, zoom, origin, pose=pose)
        L.path_arrow(im, pts, L.BRIGHT if label != "sea" else L.SKY, 10, 34, a)
        if label:
            mid = pts[len(pts) // 2]
            L.text(im, (mid[0], mid[1] - 30), label, 60, "SemiBold", alpha=a, anchor="ms")

    # 3. like passengers when a bus brakes (it rolls in as the box leaves, so the strip is not left empty)
    a3 = L.fade(t, 6.0, 0.4)
    if a3 > 0.003:
        v, t_brake, t_stop = 230.0, 9.35, 9.95
        x0 = 1120.0
        if t <= t_brake:
            x = x0 + v * (t - 7.75)
        else:
            d = min(t, t_stop) - t_brake
            x = x0 + v * (t_brake - 7.75) + v * d - 0.5 * v / (t_stop - t_brake) * d * d
        L.bus(im, x, ground - 2, a3)
        y = ground - 2 - 140
        seat = x - 108.0
        free = x0 + v * (t - 7.75) - 108.0
        px = min(free, x + 118.0)
        if px - seat > 24:
            L.put(im, lambda d: L._circle(d, (seat, y), 17, L.GREY + (255,), 3), a3, halo=0)
            L.arrow(im, (seat + 20, y), (px - 22, y), L.INK, 5, 18, a3 * L.fade(px - seat, 24, 40), glow=False)
        L.put(im, lambda d: L._dot(d, (px, y), 17, L.BRIGHT + (255,)), a3, halo=0.5, glow=L.BRIGHT)
        L.arrow(im, (px - 30, 766), (px + 100, 766), L.SKY, 9, 30, a3)
        L.text(im, (px + 30, 746), "east", 46, alpha=a3, anchor="ms")
    return Image.blend(im, clean, L.ramp((f - 247) / 10.0)) if f > 247 else im


# ------------------------------------------------------------------ shot 07: the ground's former speed, beside the globe
def shot07(f):
    pose = mix(RAISED, ASIDE, L.ramp(f / 30.0))            # from shot 06's framing to the right-hand side
    im = globe(362 + f, pose=pose)
    sweep = L.ramp((f - 60) / 18.0) if f >= 60 else 0.0
    if sweep > 0:
        pts = parallel(0.0, -52.0, -52.0 + 44.0 * sweep, n=96, pose=pose)
        if len(pts) > 1 and math.dist(pts[0], pts[-1]) > 45:
            L.path_arrow(im, pts, L.SKY, 11, 38, 1.0)
    L.case_tag(im)
    fade = lambda a, b: L.ramp((f - a) / 8.0) * (1.0 if b is None else L.ramp((b - f) / 8.0))
    a = fade(16, 85)
    L.text(im, (116, 420), "ground: stopped", 58, "Medium", alpha=a)
    b = fade(36, 85)
    L.text(im, (116, 540), "air: drifting east,", 58, "Medium", alpha=b)
    L.text(im, (116, 612), "illustrative", 58, "Medium", alpha=b)
    c = fade(83, None)
    L.text(im, (116, 310), "The ground\u2019s", 64, "SemiBold", alpha=c)
    L.text(im, (116, 388), "former speed", 64, "SemiBold", alpha=c)
    d = fade(124, None)
    L.text(im, (116, 512), "Up to", 54, "Medium", alpha=d)
    L.text(im, (108, 660), "1,674 km/h", 148, "Bold", L.BRIGHT, alpha=d)
    L.text(im, (116, 750), "at the equator", 54, "Medium", alpha=d)
    first = "rendered from satellite data, not a photograph"
    L.text(im, (96, 962), first, 44, "Regular", L.NOTE, alpha=L.ramp(f / 8.0), halo=0.6)
    L.text(im, (96, 1016), "clouds illustrative, about 1,400\u00d7 real speed", 44, "Regular", L.NOTE,
           alpha=fade(124, None), halo=0.6)
    return im


# ------------------------------------------------------------------ shot 09: car, boulder, person at the same starting speed
def shot09(f):
    t = f / 24.0
    pose = mix(FULL, RAISED, L.ramp((f - 16) / 30.0))       # opens full; lifts to make room as the glyphs are spoken
    im = globe(120 + f, pose=pose)
    line = parallel(0.0, -88, 70, n=120, pose=pose)
    L.put(im, lambda d: L._line(d, line, L.INK + (220,), 5), L.fade(t, 0.3, 0.5), halo=0.5)
    L.case_tag(im)
    east(im, L.fade(t, 0.4))
    ap = L.fade(t, 1.6, 0.4)                                # the strip arrives with its first glyph, never as an empty box
    L.strip(im, STRIP9, ap)
    ground = 956 - LIFT
    if ap > 0.003:
        L.ground_line(im, 140, 1780, ground, ap)
    slide = 70.0 * max(0.0, t - 2.1)                        # one speed for all three, so their spacing never changes
    for icon, x0, k, t0 in ((L.car, 390.0, 1.45, 2.1), (L.boulder, 850.0, 1.35, 2.75), (L.person, 1310.0, 1.0, 3.45)):
        a = L.fade(t, t0, 0.35)
        if a <= 0.003:
            continue
        icon(im, x0 + slide, ground - 6, k, a)
        L.arrow(im, (x0 + slide - 100, 738 - LIFT), (x0 + slide + 100, 738 - LIFT), L.SKY, 11, 36, a)
    L.text(im, (960, 1040 - LIFT), "same starting speed", 60, "SemiBold", alpha=L.fade(t, 4.5, 0.5), anchor="ms")
    return im


SHOTS = {6: shot06, 7: shot07, 9: shot09}


def main(argv):
    n = int(argv[0])
    fn = SHOTS[n]
    if argv[1:2] == ["--stills"]:
        out = Path(argv[2])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[3:]):
            fn(f).convert("RGB").save(out / f"shot-{n:02d}-f{f:04d}-new.png")
        return
    here = Path(__file__).resolve().parent
    L.encode(n, FRAMES[n], (fn(f) for f in range(FRAMES[n])),
             [here / "shots_close.py", here / "lib.py", here / "mv2_synth.py"],
             {"source": "MV-2 view fitted over MV-2 frames 1-226 (NASA-derived day map and NASA cloud_combined_2048), cloud phase "
                        + {6: "104-361", 7: "362-587", 9: "120-304"}[n]})


if __name__ == "__main__":
    main(sys.argv[1:])
