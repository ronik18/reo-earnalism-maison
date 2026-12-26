#!/usr/bin/env python3
"""V10 globe plates (review findings E15, N9-3 and V8-08): writes the Earth lane shot files of four still plates. Maker's state.

  rev_v10_plates.py --write | --print          (run with python -B)

Every plate is PL-6's scene with one thing changed, the camera (and with it which meridian faces it): the same NASA day map (June 2004
Blue Marble Next Generation, 8192 working copy) with the sea-ice composite, the same Sun (subsolar latitude 23.44 N, the June solstice the map
belongs to), the same surface values, the same analytic atmosphere pass, the same grade. No cloud layer, no night lights, no stars, no night-side
floor, no new source imagery. The day map is the MENDED ice composite (derive_sea_ice_v2.py), read from a data folder in which the file
`day_8192_june_ice.png` is that mended file: the map name in the shot file stays `day_8k_june_ice`, and the plate record names the map's sha256.

  pl-06b   PL-6's own camera (pole-on, 3.1 R, Sun at 6 o'clock, 0 E at 6 o'clock): the mended plate for the shots that keep PL-6's view
  pl-14    North Atlantic side: 4.2 R over 57 N 32 W, Sun from below, a little to the right (subsolar 23.44 N 20 W), turned about the view axis so
           that the coast at the Bay of Fundy (45.0 N 64.5 W) lies where shot 45's coast marker already stands (184.6 degrees on screen)
  pl-15    over northern Canada: 5.0 R over 58 N 96 W, north up, Sun from the lower left (subsolar 23.44 N 140 W)
  pl-16    pole-on from further out: 6.0 R over the pole, Sun at 3 o'clock, 100 W at 3 o'clock
  pl-17    (after the independent retest, finding V10-B1) pole-on from 10 R, for the tide shots 45 and 46: turned so that the coast at the head
           of the Gulf of Saint-Malo (48.65 N 1.6 W) lies at 184.6 degrees on screen, where the coast marker stands, with the Sun on that side
           (subsolar 23.44 N 36.2 W, at about 10 o'clock). Pole-on, so the flat ring is the Moon's track over the equator and a screen angle is
           a longitude: the Moon passes the marker's angle when it is over the marker's meridian. PL-14 stays on file; no accepted shot uses it.

The disc keeps PL-6's size on the plate (the lens follows the distance), and every camera aims at the planet's centre, so the disc is centred.
The files are written to shots-v7/v10/plates/ and not to render/shots/: the Earth lane's tests read every file of render/shots/ and hold that
only PL-6 uses an ice map. Nothing here is accepted; a plate is judged by an independent reviewer on the finished shot.
"""
import argparse
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo      # noqa: E402

OUT = HERE / "shots-v7" / "v10" / "plates"
BASE = HERE.parent / "shots" / "pl-06.json"
TILT = 23.44
COAST = (45.0, -64.5)          # the head of the Bay of Fundy: the place under shot 45's coast marker on PL-14
COAST_ANGLE = 184.5905         # shot 45's marker on PL-6: plate_xy (1235, 1135) from the centre (1920, 1080), counter-clockwise from screen right
D0, LENS0 = 3.1, 27.080543
COAST17 = (48.65, -1.6)        # the head of the Gulf of Saint-Malo: the place under the coast marker of shots 45 and 46 on PL-17
SUN17_SCREEN = 150.0           # the Sun's side on PL-17, degrees counter-clockwise from screen right (about 10 o'clock)
COASTS = {"pl-14": ("the head of the Bay of Fundy", COAST), "pl-17": ("the head of the Gulf of Saint-Malo", COAST17)}
MOON_LATITUDE_LIMIT = 28.7     # degrees: the Moon's greatest distance from the equator (the reviewer's figure, V10-B1)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


A = rot_y(math.radians(TILT))                 # axis-local -> world; the Sun is world +x, so its local azimuth is 0 and its latitude TILT


def lens_for(d):
    """The lens that keeps PL-6's disc size on the plate at distance d (planet radii)."""
    return LENS0 * math.tan(math.asin(1.0 / D0)) / math.tan(math.asin(1.0 / d))


def camera(lat_c, hour_deg, d, up_local_az=None, clock_of_sun=None):
    """Camera at d radii over latitude lat_c, `hour_deg` east of the Sun's meridian. `up`: the planet's axis (north up) unless the camera
    is on the axis; then `clock_of_sun` (degrees clockwise from image-up at which the Sun's side lies) sets it."""
    la, h = math.radians(lat_c), math.radians(hour_deg)
    loc = np.array([math.cos(la) * math.cos(h), math.cos(la) * math.sin(h), math.sin(la)])
    pos = d * (A @ loc)
    f = -pos / np.linalg.norm(pos)
    if clock_of_sun is None:
        up = A @ np.array([0.0, 0.0, 1.0])
        up = up - (up @ f) * f
    else:
        s = np.array([1.0, 0.0, 0.0])
        s = s - (s @ f) * f
        s /= np.linalg.norm(s)                 # the Sun's side, in the image plane
        r = np.cross(f, s)                     # 90 degrees from it, in the image plane
        a = math.radians(clock_of_sun)
        # image-up u with the Sun `clock_of_sun` degrees clockwise from it: s = cos(a) u + sin(a) right, right = f x u
        up = math.cos(a) * s - math.sin(a) * r
    up /= np.linalg.norm(up)
    return [round(float(v), 9) for v in pos], [round(float(v), 9) for v in up]


def screen_angle(s, lat, lon):
    """Direction of a place from the plate centre, degrees counter-clockwise from screen right (the compositor's convention), and its
    distance from the centre in disc radii (PL-6's disc: 0.9115 of the half height)."""
    cam = geo.PlateCamera(s)
    u, v, vis = cam.geo(lat, lon)
    if not vis:
        raise ValueError("the place is on the far side")
    dx, dy = (u - 0.5) * cam.aspect, -(v - 0.5)
    return math.degrees(math.atan2(dy, dx)) % 360.0, math.hypot(dx, dy) / (0.5 * DISC_SHARE)


DISC_SHARE = math.tan(math.asin(1.0 / D0)) / (0.5 * 36.0 * 9.0 / 16.0 / LENS0)      # PL-6's disc height as a share of the frame height


def make(name, seed, notes, lat_c, lon_c, hour_deg, d, clock_of_sun=None, place=None):
    """`place` = (lat, lon, angle): the camera is rolled about its axis until that place lies at `angle` degrees on screen."""
    s = copy.deepcopy(json.loads(BASE.read_text(encoding="utf-8")))
    pos, up = camera(lat_c, hour_deg, d, clock_of_sun=clock_of_sun)
    s["name"], s["seed"], s["notes"] = name, seed, notes
    s["camera"].update(position=pos, up=up, lens_mm=round(lens_for(d), 6), roll_deg=0.0)
    s["start_lon_deg"] = float(lon_c)
    if place:
        a0, _ = screen_angle(s, place[0], place[1])
        roll = ((a0 - place[2] + 180.0) % 360.0) - 180.0       # a positive roll turns the picture clockwise
        s["camera"]["roll_deg"] = round(roll, 4)
        a1, _ = screen_angle(s, place[0], place[1])
        if abs(((a1 - place[2] + 180.0) % 360.0) - 180.0) > 0.01:
            raise ValueError(f"roll {roll}: the place lies at {a1}, not {place[2]}")
    return s


def plates():
    out = {}
    base = json.loads(BASE.read_text(encoding="utf-8"))
    b = copy.deepcopy(base)
    b["name"], b["seed"] = "pl-06b", 306
    b["notes"] = ("PL-6b (V10, finding V8-08): PL-6's shot file unchanged but for its name; rendered with the mended sea-ice composite "
                  "(derive_sea_ice_v2.py) in the place of day_8192_june_ice.png. " + base["notes"])
    out["pl-06b"] = b
    out["pl-14"] = make("pl-14", 314,
                        "PL-14 (V10, finding E15): the North Atlantic side, for the tide shots 45 and 46. 4.2 R over 57 N 32 W, aimed at the "
                        "planet's centre, disc the size of PL-6's; Sun as PL-6's (subsolar latitude 23.44 N) at 20 W, 12 degrees east of the "
                        "camera's meridian, so the light comes from below and a little to the right, both shores of the ocean are in daylight and "
                        "the night is a thin arc beyond the pole. The camera is "
                        "turned about its own axis so that the coast at the Bay of Fundy (45.0 N 64.5 W) lies at 184.6 degrees on screen, where "
                        "shot 45's coast marker already stands (so the Moon's angles of shots 45 and 46 are unchanged); north is therefore a few "
                        "degrees right of screen-up. PL-6's maps (June day map with the MENDED sea-ice composite), surface values, atmosphere "
                        "pass and grade; no clouds, lights or stars.",
                        57.0, -32.0, -12.0, 4.2, place=(COAST[0], COAST[1], COAST_ANGLE))
    out["pl-15"] = make("pl-15", 315,
                        "PL-15 (V10, findings E15 and N9-3): over northern Canada. 5.0 R over 58 N 96 W, aimed at the planet's centre, north up, "
                        "disc the size of PL-6's; Sun as PL-6's at 140 W, 44 degrees west of the camera's meridian, so the light comes from the "
                        "lower left and the night is an arc at the upper right. PL-6's maps (MENDED ice), surface values, atmosphere pass and grade.",
                        58.0, -96.0, 44.0, 5.0)
    # pole-on: the camera is on the axis, so 'hour' only names the meridian that faces away from the Sun's side; start_lon is the meridian
    # under the camera's tiny lean (PL-6 uses a lean of 0 and start_lon 180 with the Sun at 0 E; here the lean is 0.0001 degree)
    out["pl-16"] = make("pl-16", 316,
                        "PL-16 (V10, finding E15): pole-on from further out. 6.0 R over the north pole (the visible cap reaches about 10 N, "
                        "against 19 N from PL-6's 3.1 R), disc the size of PL-6's; Sun as PL-6's with the subsolar meridian 100 W at 3 o'clock, so the "
                        "light comes from the right and the night is an arc on the left. PL-6's maps (MENDED ice), surface values, atmosphere pass "
                        "and grade.",
                        89.9999, 80.0, 180.0, 6.0, clock_of_sun=90.0)
    # pole-on again (retest finding V10-B1): the subsolar meridian is chosen so that the Sun's side lies SUN17_SCREEN on screen once the
    # camera is turned to put the coast at COAST_ANGLE; on a pole-on plate a screen angle is a longitude (east is counter-clockwise)
    sun_lon = COAST17[1] + (SUN17_SCREEN - COAST_ANGLE)
    out["pl-17"] = make("pl-17", 317,
                        "PL-17 (V10 after the independent retest, finding V10-B1): pole-on from 10 R for the tide shots 45 and 46 (the visible cap "
                        "reaches about 6 N, so the rim is nearly the equator, the plane the Moon's flat ring is drawn in), disc the size of PL-6's. "
                        "The camera is turned about its axis so that the coast at the head of the Gulf of Saint-Malo (48.65 N 1.6 W) lies at 184.6 "
                        "degrees on screen, where the coast marker stands; Sun as PL-6's (subsolar latitude 23.44 N) at about 36 W, on screen at "
                        "about 10 o'clock, so the marker's ocean and both its shores are in daylight and the night is an arc at the lower right. "
                        "Europe is on the left, North America at the top, Asia at the bottom: a different distance, turn and light from PL-6b "
                        "(3.1 R, 0 E at 6 o'clock, Sun at 6 o'clock) and PL-16 (6 R, 100 W at 3 o'clock, Sun at 3 o'clock). PL-6's maps (June day map "
                        "with the MENDED sea-ice composite), surface values, atmosphere pass and grade; no clouds, lights or stars.",
                        89.9999, sun_lon + 180.0, 180.0, 10.0, clock_of_sun=0.0, place=(COAST17[0], COAST17[1], COAST_ANGLE))
    return out


def ring_tilt_deg(s):
    """Angle between the camera's view axis and the planet's axis: the tilt of the screen plane (in which the Moon's ring is drawn) from the
    equator, so the greatest latitude the drawn Moon reaches over this globe. 0 on a pole-on plate."""
    cam = geo.PlateCamera(s)
    loc = cam.R.T @ (cam.pos / np.linalg.norm(cam.pos))
    return 90.0 - abs(math.degrees(math.asin(max(-1.0, min(1.0, float(loc[2]))))))


def moon_sub_point(s, screen_deg):
    """(latitude, longitude) of the point under a Moon drawn in the screen plane at `screen_deg` (counter-clockwise from screen right, the
    compositor's convention), on this plate's planet."""
    cam = geo.PlateCamera(s)
    f = -cam.pos / np.linalg.norm(cam.pos)
    # two points one radius apart in the image plane give the plate's right and up directions in the world
    c0 = np.asarray(cam.project(np.zeros(3)), float)
    best = None
    basis = []
    for axis in np.eye(3):
        e = axis - (axis @ f) * f
        if np.linalg.norm(e) < 1e-6:
            continue
        e /= np.linalg.norm(e)
        d = np.asarray(cam.project(e * 0.01), float) - c0
        basis.append((e, np.array([d[0] * cam.aspect, -d[1]])))
    (e1, d1), (e2, d2) = basis[0], basis[1]
    M = np.array([d1, d2]).T                         # screen displacement (x right, y up) of unit moves along e1, e2
    want = np.array([math.cos(math.radians(screen_deg)), math.sin(math.radians(screen_deg))])
    k = np.linalg.solve(M, want)
    v = k[0] * e1 + k[1] * e2
    v /= np.linalg.norm(v)
    loc = cam.R.T @ v
    return math.degrees(math.asin(max(-1.0, min(1.0, float(loc[2]))))), math.degrees(math.atan2(loc[1], loc[0]))


def describe(s):
    cam = geo.PlateCamera(s)
    sun = np.asarray(s["sun"]["direction"], float)
    f = -cam.pos / np.linalg.norm(cam.pos)
    # sub-camera and subsolar points by search on the camera's own planet
    best = {}
    for nm, v in (("camera", -f), ("sun", sun / np.linalg.norm(sun))):
        loc = cam.R.T @ v
        best[nm] = (round(math.degrees(math.asin(loc[2])), 2), round(math.degrees(math.atan2(loc[1], loc[0])), 2))
    pu, pv, pvis = cam.geo(89.999, 0.0)
    su = cam.project(cam.pos * 0 + sun * 1.0)       # direction of the Sun's side on the plate: the projection of a point one radius sunward
    ang = math.degrees(math.atan2(su[0] - 0.5, -(su[1] - 0.5) / cam.aspect))
    return {"name": s["name"], "distance_R": round(float(np.linalg.norm(cam.pos)), 4), "lens_mm": s["camera"]["lens_mm"],
            "sub_camera_lat_lon": best["camera"], "subsolar_lat_lon": best["sun"],
            "sun_from_view_axis_deg": round(math.degrees(math.acos(float(-f @ sun / np.linalg.norm(sun)))), 2),
            "sun_side_clock_deg": round(ang % 360.0, 1),
            "pole_plate_uv": [round(pu, 4), round(pv, 4)], "pole_visible": bool(pvis),
            "limb_reach_deg_from_sub_camera": round(math.degrees(math.acos(1.0 / float(np.linalg.norm(cam.pos)))), 2),
            "roll_deg": s["camera"]["roll_deg"],
            "moon_ring_tilt_deg": round(ring_tilt_deg(s), 4),
            "coast_marker": coast_marker(s)}


def coast_marker(s):
    if s["name"] not in COASTS:
        return None
    cam = geo.PlateCamera(s)
    name, c = COASTS[s["name"]]
    ang, rad = screen_angle(s, *c)
    mlat, mlon = moon_sub_point(s, ang)
    return {"place": name, "lat": c[0], "lon": c[1], "screen_angle_deg": round(ang, 3), "radius_R": round(rad, 4),
            "plate_xy_4k": [round(cam.geo(*c)[0] * 3840, 1), round(cam.geo(*c)[1] * 2160, 1)],
            "moon_at_that_angle_is_over": {"lat": round(mlat, 2), "lon": round(mlon, 2)},
            "moon_longitude_minus_coast_deg": round(((mlon - c[1] + 180.0) % 360.0) - 180.0, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    ps = plates()
    for nm, s in ps.items():
        print(json.dumps(describe(s)))
        if a.write:
            OUT.mkdir(parents=True, exist_ok=True)
            dst, text = OUT / f"{nm}.json", json.dumps(s, indent=1) + "\n"
            if dst.exists() and dst.read_text(encoding="utf-8") != text:
                raise SystemExit(f"{dst.name} exists with other contents: a rendered plate's shot file is not rewritten")
            dst.write_text(text, encoding="utf-8")
            if nm in COASTS:
                m = coast_marker(s)
                cm = {"place": m["place"], "lat": m["lat"], "lon": m["lon"], "screen_angle_deg": round(m["screen_angle_deg"], 2), "radius_R": m["radius_R"],
                      "plate_xy": [int(round(m["plate_xy_4k"][0])), int(round(m["plate_xy_4k"][1]))], "plate": nm.upper().replace("PL-0", "PL-"),
                      "moon_ring_tilt_deg": round(ring_tilt_deg(s), 4), "moon_longitude_minus_coast_deg": m["moon_longitude_minus_coast_deg"],
                      "from": f"rev_v10_plates.py (geo.PlateCamera on shots-v7/v10/plates/{nm}.json)"}
                cdst = OUT / ("coast-marker.json" if nm == "pl-14" else f"coast-marker-{nm}.json")
                if not cdst.exists():
                    cdst.write_text(json.dumps(cm, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
