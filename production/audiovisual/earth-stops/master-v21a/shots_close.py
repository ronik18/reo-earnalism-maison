#!/usr/bin/env python3
"""Shots 06, 07 and 09, version 6: one close globe (the MV-2 view), ground stopped, cloud drifting east; thin-line icons.

    shots_close.py N [--stills DIR F ...]          (python -B; run `mv2_synth.py fit` first)
Cloud phase runs on across the cuts: shot 05 ends at MV-2 file 103, shot 06 takes 104-361, shot 07 takes 362-587.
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

_globe = None


def globe(phase, zoom=1.0, origin=(0.0, 0.0)):
    global _globe
    if _globe is None:
        _globe = G2.Globe()
    return _globe(phase, zoom, origin).convert("RGBA")


def _proj():
    cam = G2.SPEC["camera"]
    v = {"camera": cam, "axis": G2.SPEC["axis"], "start_lon_deg": G2.SPEC["start_lon_deg"], "spin": G2.SPEC["spin"]}
    M = np.array(G2.ES.planet_matrix(v, 0.0))
    B = np.array(G2.ES.camera_basis(cam))
    C = np.array(cam["position"])
    flat = G2.ES.wgs84_scale_z(G2.SPEC.get("flattening", G2.ES.WGS84_FLATTENING))
    return M, B, C, flat, 18.0 / cam["lens_mm"]


PM = _proj()


def screen(lon, lat, zoom=1.0, origin=(0.0, 0.0)):
    """Place of a ground point on the 1920 frame, and whether it faces the camera."""
    M, B, C, flat, th = PM
    p = np.array(G2.ES.geo_to_local(lon, lat))
    p[2] *= flat
    w = M @ p
    c = B.T @ (w - C)
    x = (c[0] / -c[2] / th) * G2.W / 2 + G2.W / 2
    y = G2.H / 2 - (c[1] / -c[2] / th) * G2.W / 2
    k = zoom * 1920 / G2.W
    return (float((x - origin[0]) * k), float((y - origin[1]) * k)), float(np.dot(w, C - w)) > 0


def parallel(lat, lon0, lon1, zoom=1.0, origin=(0.0, 0.0), n=40):
    pts = [screen(lon0 + (lon1 - lon0) * i / n, lat, zoom, origin) for i in range(n + 1)]
    return [p for p, f in pts if f]


# ------------------------------------------------------------------ shot 06: Newton's first law, air and sea, the bus
def shot06(f):
    t = f / 24.0
    u = L.ramp(f / 250.0)
    zoom = END05[0] + (1.0 - END05[0]) * u
    origin = (END05[1][0] * (1 - u), END05[1][1] * (1 - u))
    im = globe(104 + f, zoom, origin)
    clean = im.copy()
    L.case_tag(clean)
    # shot 05's marks leave over the first third of a second instead of vanishing at the cut
    a5 = 1.0 - L.fade(t, 0.0, 0.4)
    if a5 > 0.003:
        line = parallel(0.0, -92, 72, zoom, origin, 120)
        L.put(im, lambda d: L._line(d, line, L.INK + (255,), 5), a5, halo=0.5)
        L.put(im, lambda d: d.rounded_rectangle([770 * 2, 682 * 2, 1151 * 2, 750 * 2], radius=24, fill=(7, 13, 24, 170)), a5, halo=0)
        L.text(im, (960, 728), "only the ground", 46, anchor="ms", alpha=a5)
        L.text(im, (1808, 740), "air,", 46, "Regular", anchor="rs", alpha=a5)
        L.text(im, (1808, 788), "illustrative", 46, "Regular", anchor="rs", alpha=a5)
        L.text(im, (1808, 904), "ground: stopped", 46, "Regular", anchor="rs", alpha=a5)
    L.case_tag(im)
    L.text(im, (116, 228), "Newton\u2019s first law", 54, "SemiBold", alpha=L.fade(t, 0.3, 0.4))
    # east, to the right: a legend that stays
    le = L.fade(t, 0.6)
    L.arrow(im, (1590, 222), (1700, 222), L.SKY, 8, 28, le)
    L.text(im, (1718, 240), "east", 52, "Medium", alpha=le)

    # 1. a body keeps moving as it was
    a1 = L.fade(t, 1.3, 0.4) * (1 - L.fade(t, 5.4, 0.45))
    if a1 > 0.003:
        L.scrim(im, (460, 580, 1460, 940), 0.62 * a1)
        # steady until the force acts on 'force'; then it slows (it never goes back)
        v, t_f, t_s = 135.0, 4.45, 5.95
        d = max(0.0, min(t, t_s) - t_f)
        x = 640 + v * (min(t, t_f) - 1.3) + v * d - 0.5 * v / (t_s - t_f) * d * d
        left = 1.0 - d / (t_s - t_f)                    # the share of the speed still held
        L.ground_line(im, 520, 1400, 866, a1)
        L.box_body(im, x, 862, 1.15, a1)
        if left > 0.3:
            L.arrow(im, (x - 62, 690), (x - 62 + 140 * left, 690), L.SKY, 9, 30, a1)
        L.text(im, (x + 8, 652), "east", 50, alpha=a1, anchor="ms")
        af = a1 * L.fade(t, t_f - 0.1, 0.25)
        if af > 0.003:                                   # the force, as the shot drew it before: against the motion
            L.arrow(im, (x + 222, 800), (x + 78, 800), L.INK, 11, 36, af)

    # 2. the air and the sea carry on east
    for key, lat, lon0, t0, label in (("air", 9.0, -44.0, 6.1, "air"), ("sea", 1.0, -49.0, 6.7, "sea"),
                                      ("air2", 7.0, 5.0, 6.3, None), ("sea2", -20.0, -22.0, 6.9, None)):
        a = L.fade(t, t0, 0.4) * (1.0 if key in ("air", "sea") else 1 - L.fade(t, 7.6, 0.4))
        if a <= 0.003:
            continue
        head = lon0 + 3.0 * (t - t0)
        pts = parallel(lat, head, head + 13.0, zoom, origin)
        L.path_arrow(im, pts, L.BRIGHT if label != "sea" else L.SKY, 10, 34, a)
        if label:
            mid = pts[len(pts) // 2]
            L.text(im, (mid[0], mid[1] - 30), label, 60, "SemiBold", alpha=a, anchor="ms")

    # 3. like passengers when a bus brakes
    a3 = L.fade(t, 7.75, 0.4)
    if a3 > 0.003:
        L.scrim(im, (560, 640, 1420, 960), 0.72 * a3)
        v, t_brake, t_stop = 230.0, 9.35, 9.95          # the bus: steady, then braking to rest on 'brakes'
        x0 = 660.0
        if t <= t_brake:
            x = x0 + v * (t - 7.75)
        else:
            d = min(t, t_stop) - t_brake
            x = x0 + v * (t_brake - 7.75) + v * d - 0.5 * v / (t_stop - t_brake) * d * d
        L.ground_line(im, 420, 1620, 932, a3)
        L.bus(im, x, 930, a3)
        seat = x - 108.0
        # the passenger keeps the old speed while the bus slows
        free = x0 + v * (t - 7.75) - 108.0
        px = min(free, x + 118.0)
        if px - seat > 24:
            L.put(im, lambda d: L._circle(d, (seat, 790), 17, L.GREY + (255,), 3), a3, halo=0)
            L.arrow(im, (seat + 20, 790), (px - 22, 790), L.INK, 5, 18, a3 * L.fade(px - seat, 24, 40), glow=False)
        L.put(im, lambda d: L._dot(d, (px, 790), 17, L.BRIGHT + (255,)), a3, halo=0.5, glow=L.BRIGHT)
        L.arrow(im, (px - 30, 686), (px + 100, 686), L.SKY, 9, 30, a3)
        L.text(im, (px + 30, 650), "east", 50, alpha=a3, anchor="ms")
    # the analogies and arrows leave before the cut, so shot 07 takes over the same globe
    return Image.blend(im, clean, L.ramp((f - 247) / 10.0)) if f > 247 else im


# ------------------------------------------------------------------ shot 07: the ground's former speed
def shot07(f):
    im = globe(362 + f)
    sweep = L.ramp((f - 60) / 18.0) if f >= 60 else 0.0
    if sweep > 0:
        pts = parallel(0.0, -40.0, -40.0 + 58.0 * sweep, n=96)
        if len(pts) > 1 and math.dist(pts[0], pts[-1]) > 45:
            L.path_arrow(im, pts, L.SKY, 11, 38, 1.0)
    L.case_tag(im)
    fade = lambda a, b: L.ramp((f - a) / 8.0) * (1.0 if b is None else L.ramp((b - f) / 8.0))
    a = fade(16, 85)                                   # both leave together: no half-gone label behind the other
    L.text(im, (116, 236), "ground: stopped", 50, "Medium", alpha=a)
    b = fade(36, 85)
    L.text(im, (116, 320), "air: drifting east, illustrative", 50, "Medium", alpha=b)
    c = fade(83, None)
    L.text(im, (116, 232), "The ground\u2019s former speed", 50, "Medium", alpha=c)
    d = fade(124, None)
    L.text(im, (116, 310), "Up to", 50, "Medium", alpha=d)
    L.text(im, (108, 448), "1,674 km/h", 142, "Bold", L.BRIGHT, alpha=d)
    L.text(im, (116, 532), "at the equator", 50, "Medium", alpha=d)
    # two short note lines at the foot, on the black under the globe
    first = "rendered from satellite data, not a photograph"
    L.text(im, (96, 974), first, 44, "Regular", L.NOTE, alpha=L.ramp(f / 8.0), halo=0.6)
    L.text(im, (96, 1028), "clouds illustrative, about 1,400\u00d7 real speed", 44, "Regular", L.NOTE,
           alpha=fade(124, None), halo=0.6)
    return im


# ------------------------------------------------------------------ shot 09: car, boulder, person at the same starting speed
def shot09(f):
    t = f / 24.0
    im = globe(120 + f)
    line = parallel(0.0, -88, 70, n=120)
    L.put(im, lambda d: L._line(d, line, L.INK + (200,), 4), L.fade(t, 0.3, 0.5), halo=0.5)
    L.scrim(im, (300, 330, 1640, 760), 0.38 * L.fade(t, 1.6, 0.8), 130)
    L.case_tag(im)
    le = L.fade(t, 0.4)
    L.arrow(im, (1240, 222), (1350, 222), L.SKY, 8, 28, le)      # left of where the person's arrow ends up
    L.text(im, (1368, 240), "east", 52, "Medium", alpha=le)
    for icon, lon, t0 in ((L.car, -45.0, 2.1), (L.boulder, -23.0, 2.75), (L.person, -3.0, 3.45)):
        a = L.fade(t, t0, 0.35)
        if a <= 0.003:
            continue
        here = lon + 6.0 * (t - t0)                     # the cloud's own 6 degrees a second, the same for all three
        (x, y), _ = screen(here, 0.0)
        icon(im, x, y - 6, 1.28, a)
        top = {L.car: 128, L.boulder: 152, L.person: 244}[icon] + 46
        L.arrow(im, (x - 92, y - top), (x + 92, y - top), L.SKY, 10, 34, a)
    L.text(im, (960, 866), "same starting speed", 76, "SemiBold", alpha=L.fade(t, 4.5, 0.5), anchor="ms")
    return im


SHOTS = {6: shot06, 7: shot07, 9: shot09}


def main(argv):
    n = int(argv[0])
    fn = SHOTS[n]
    if argv[1:2] == ["--stills"]:
        out = Path(argv[2])
        out.mkdir(parents=True, exist_ok=True)
        for f in map(int, argv[3:]):
            fn(f).convert("RGB").save(out / f"s{n:02d}-{f:04d}.png")
        return
    here = Path(__file__).resolve().parent
    L.encode(n, FRAMES[n], (fn(f) for f in range(FRAMES[n])),
             [here / "shots_close.py", here / "lib.py", here / "mv2_synth.py"],
             {"source": "MV-2 view fitted over MV-2 frames 1-226 (NASA-derived day map and NASA cloud_combined_2048), cloud phase "
                        + {6: "104-361", 7: "362-587", 9: "120-304"}[n]})


if __name__ == "__main__":
    main(sys.argv[1:])
