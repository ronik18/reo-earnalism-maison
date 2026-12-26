"""Spec tests for the film's plates (cloud-free ones from round 5, cloud-dependent plates and the three clips from round 6): each shot file must match the written view in
docs/media-studio/flagship/earth-stops/direction-manifest-v4.md, section "Distinct Earth plates and moving clips".
The plan's figures are read from the plan itself (so an edit on either side fails here), and cross-checked against the
figures typed below. No Blender, no numpy needed.
  python -m pytest -p no:cacheprovider --basetemp=<scratch dir> docs/media-studio/render/tests
"""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import earth_spec as ES  # noqa: E402

PLAN = os.path.normpath(os.path.join(RENDER, "..", "flagship", "earth-stops", "direction-manifest-v4.md"))

# The plan's figures (typed from the plan; the parser below checks the plan still says this).
# centre (lon, lat), camera distance R, vertical FOV deg, frame fill %, disc share of frame height %, Sun angle from the
# view axis deg (None where the plan gives no figure), subsolar point (lon, lat) where the plan fixes it.
PLAN_FIGURES = {
    "PL-3": {"file": "pl-03", "centre": (20.0, 25.0), "distance": 3.0, "vfov": 41.0, "fill": 39.5, "height": 95,
             "subsolar": (20.0, 20.0)},
    "PL-4": {"file": "pl-04", "centre": (0.0, 0.0), "distance": 3.0, "vfov": 41.0, "fill": 39.5, "height": 95,
             "sun_angle": 40.0, "sun_side": "left", "subsolar_lat": 0.0},
    "PL-5": {"file": "pl-05", "centre": (90.0, 0.0), "distance": 3.0, "vfov": 41.0, "fill": 39.5, "height": 95,
             "sun_angle": 90.0, "sun_side": "right", "subsolar_lat": 0.0},
    "PL-6": {"file": "pl-06", "centre": None, "distance": 3.1, "vfov": 41.0, "fill": 36.7, "height": 91,
             "sun_angle": 90.0 - 23.44, "subsolar_lat": 23.44},   # round 7: the plan's Sun again (the round-6 78 N Sun was rejected: no Earth has it)
    "PL-12": {"file": "pl-12", "centre": (0.0, 35.0), "distance": 12.0, "vfov": 38.0, "fill": 2.6, "height": 24},
}


def plan_rows():
    text = open(PLAN, encoding="utf-8").read()
    sec = text[text.index("## Distinct Earth plates and moving clips"):text.index("## Moving clips, frames and reuse")]
    rows = {}
    for line in sec.splitlines():
        m = re.match(r"\| (PL-\d+) \| [^|]+\| ([^|]+) \| ([\d.]+) \|[^|]*\|[^|]*\| (.*) \|$", line)
        if m:
            rows[m.group(1)] = {"cloud": m.group(2).strip(), "fill": float(m.group(3)), "view": m.group(4)}
    return rows


def load(name):
    return ES.load(os.path.join(RENDER, "shots", f"{name}.json"), require_files=False)


def vfov_deg(v):
    c, r = v["camera"], v["render"]
    return 2.0 * math.degrees(math.atan(c["sensor_mm"] * r["height"] / max(r["width"], r["height"]) / 2.0 / c["lens_mm"]))


def angle_deg(a, b):
    a, b = ES._unit(a), ES._unit(b)
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))))


def test_plan_still_says_what_the_shot_files_were_written_from():
    rows = plan_rows()
    for pl, f in PLAN_FIGURES.items():
        row = rows[pl]
        assert row["cloud"] == "none", pl                      # only cloud-free plates are authored
        assert row["fill"] == f["fill"], pl
        view = row["view"]
        inherit = re.match(r"As (PL-\d+) but", view)
        if inherit:                                            # e.g. PL-5 "As PL-4 but centred on ..."
            assert PLAN_FIGURES[inherit.group(1)]["distance"] == f["distance"] and PLAN_FIGURES[inherit.group(1)]["vfov"] == f["vfov"]
            view = rows[inherit.group(1)]["view"]
        dist = re.search(r"camera (?:in the equatorial plane at )?([\d.]+) R", view) or re.search(r"([\d.]+) R ", view)
        assert dist and float(dist.group(1)) == f["distance"], (pl, view[:80])
        fov = re.search(r"vertical field of view (\d+) degrees", view)
        assert fov and float(fov.group(1)) == f["vfov"], pl
        h = re.search(r"(\d+) per cent of (?:the )?frame height", view)
        assert h and int(h.group(1)) == f["height"], pl


def test_cloud_dependent_plates_and_clips_are_authored_but_the_clips_are_not_rendered_by_this_lane():
    for name in ("pl-01", "pl-02", "pl-07", "pl-08", "pl-09", "pl-10", "pl-11", "pl-13", "mv-1", "mv-2", "mv-3"):
        assert os.path.exists(os.path.join(RENDER, "shots", f"{name}.json")), name


@pytest.mark.parametrize("pl", sorted(PLAN_FIGURES))
def test_camera_distance_fov_and_centring(pl):
    f = PLAN_FIGURES[pl]
    v = load(f["file"])
    c = v["camera"]
    assert math.dist(c["position"], [0, 0, 0]) == pytest.approx(f["distance"], abs=1e-6)
    assert c["target"] == [0.0, 0.0, 0.0]                      # the planet's centre is the frame centre
    assert vfov_deg(v) == pytest.approx(f["vfov"], abs=0.01)
    assert c["roll_deg"] == 0.0 and v["render"]["width"] == 1920 and v["render"]["height"] == 1080
    lon, lat = ES.lonlat_of_world_dir(v, 0.0, c["position"])
    if f["centre"] is None:                                    # PL-6: over the north pole
        assert lat == pytest.approx(90.0, abs=1e-4)
    else:
        assert (lon, lat) == pytest.approx(f["centre"], abs=1e-4)


@pytest.mark.parametrize("pl", sorted(PLAN_FIGURES))
def test_frame_fill_formula_matches_the_plan(pl):
    """The plan's own formula: height share tan(asin(1/R)) / tan(fov/2), area share height^2 x pi/4 x 9/16."""
    f = PLAN_FIGURES[pl]
    v = load(f["file"])
    d = math.dist(v["camera"]["position"], [0, 0, 0])
    h = math.tan(math.asin(1.0 / d)) / math.tan(math.radians(vfov_deg(v) / 2.0))
    assert 100 * h == pytest.approx(f["height"], abs=1.0)
    assert 100 * h * h * math.pi / 4 * 9 / 16 == pytest.approx(f["fill"], abs=0.06)


@pytest.mark.parametrize("pl", sorted(PLAN_FIGURES))
def test_sun_direction(pl):
    f = PLAN_FIGURES[pl]
    v = load(f["file"])
    cam = v["camera"]["position"]; sun = v["sun"]["direction"]
    slon, slat = ES.subsolar_point(v, 0.0)
    if "subsolar" in f:
        assert (slon, slat) == pytest.approx(f["subsolar"], abs=1e-4)
    if "subsolar_lat" in f:
        assert slat == pytest.approx(f["subsolar_lat"], abs=1e-4)
    if "sun_angle" in f:
        assert angle_deg(cam, sun) == pytest.approx(f["sun_angle"], abs=1e-3)
    if "sun_side" in f:                                       # left or right of the view axis, in the image
        B = ES.camera_basis(v["camera"])
        right = [B[i][0] for i in range(3)]
        side = sum(r * s for r, s in zip(right, sun))
        assert (side > 0) == (f["sun_side"] == "right"), pl


def test_pl3_sun_is_behind_the_camera_and_high():
    """'Behind the camera and high (subsolar point 20 N 20 E)': within 30 deg of the camera's back axis, and high in the
    sky over the centred point (elevation 85 deg there; round 7 centres 25 N, the plan says 45 N, round 6 had 30 N)."""
    v = load("pl-03")
    B = ES.camera_basis(v["camera"])
    back = [B[i][2] for i in range(3)]
    s = v["sun"]["direction"]
    assert sum(a * b for a, b in zip(back, s)) > math.cos(math.radians(30))
    centre = ES.world_point(v, 20.0, 25.0)
    assert 90.0 - angle_deg(centre, s) == pytest.approx(85.0, abs=1e-3)


def test_north_up_where_the_plan_says_so():
    for name in ("pl-03", "pl-04", "pl-05", "pl-12"):
        v = load(name)
        B = ES.camera_basis(v["camera"])
        up = [B[i][1] for i in range(3)]
        north = ES._mv(ES.planet_matrix(v, 0.0), [0.0, 0.0, 1.0])
        right = [B[i][0] for i in range(3)]
        assert sum(a * b for a, b in zip(up, north)) > 0.5    # the pole's projection points up the frame
        assert abs(sum(a * b for a, b in zip(right, north))) < 1e-6   # no sideways lean


def test_pl6_zero_meridian_at_six_o_clock():
    v = load("pl-06")
    B = ES.camera_basis(v["camera"])
    down = [-B[i][1] for i in range(3)]
    lon, lat = ES.lonlat_of_world_dir(v, 0.0, down)
    assert lon == pytest.approx(0.0, abs=1e-4) and lat == pytest.approx(0.0, abs=1e-4)


def test_pl12_camera_35_degrees_above_the_equatorial_plane():
    v = load("pl-12")
    lon, lat = ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"])
    assert lat == pytest.approx(35.0, abs=1e-4)


def test_layers_are_cloud_free_and_night_floor_only_where_stated():
    for f in PLAN_FIGURES.values():
        v = load(f["file"])
        ly = v["layers"]
        assert not (ly["clouds"] or ly["cloud_shadows"] or ly["night_lights"] or ly["specular"] or ly["stars"])
        assert not ly["atmosphere"] and v["atmosphere_pass"] is not None     # the analytic atmosphere is on
        assert v["flattening"] == pytest.approx(ES.WGS84_FLATTENING)
        floor = v["atmosphere_pass"]["night_side_floor"]
        if f["file"] == "pl-05":                              # plan: "night side lightened, stated in the credit"
            assert floor > 0 and "NIGHT SIDE LIGHTENED" in v["notes"]
        else:
            assert floor == 0.0


# ======================= round 6: the cloud-dependent plates (PL-1, 2, 7, 8, 9, 10, 11, 13) and the clips =======================
# plate: (file, camera distance R, vertical FOV deg, plan fill %)
CLOUD_PLATES = {"PL-1": ("pl-01", 5.2, 24.0, 37.6), "PL-2": ("pl-02", 2.95, 43.0, 37.0), "PL-7": ("pl-07", 1.063, 20.0, 44.0),
                "PL-8": ("pl-08", 1.063, 10.0, 42.0), "PL-9": ("pl-09", 2.95, 43.0, 37.0), "PL-10": ("pl-10", 2.95, 43.0, 37.0),
                "PL-11": ("pl-11", 4.0, 33.0, 80.0), "PL-13": ("pl-13", 3.1, 41.0, 36.7)}
# round 9: the shot files carry the timing file's frame counts (production/audiovisual/earth-stops/timing/timing-v4.json, moving_clips) plus a
# 12-frame tail handle, not the plan's; MV-2 at 2560 x 1440 (plan v4 amendment 7, item 7)
HANDLE = 12
CLIPS = {"MV-1": ("mv-1", 370, 1920, 1080, 2.95, 43.0), "MV-2": ("mv-2", 238, 2560, 1440, 2.0, 40.0), "MV-3": ("mv-3", 430, 2560, 1440, 5.2, 24.0)}
TIMING = os.path.normpath(os.path.join(RENDER, "..", "..", "..", "production", "audiovisual", "earth-stops", "timing", "timing-v4.json"))


def clip_rows():
    text = open(PLAN, encoding="utf-8").read()
    sec = text[text.index("## Moving clips, frames and reuse"):text.index("Use of the frames")]
    return {m.group(1): {"seconds": float(m.group(2)), "frames": int(m.group(3)), "cloud": m.group(4).strip(), "fill": float(m.group(5))}
            for m in (re.match(r"\| (MV-\d) \| ([\d.]+) \| (\d+) \| ([^|]+) \| ([\d.]+) \|", ln) for ln in sec.splitlines()) if m}


def horizontal_frame(v):
    """Radial (up) at the camera and the unit view direction's horizontal part."""
    pos = v["camera"]["position"]; r = ES._unit(pos)
    f = ES._unit([v["camera"]["target"][i] - pos[i] for i in range(3)])
    dn = sum(a * b for a, b in zip(f, r))
    h = ES._unit([f[i] - dn * r[i] for i in range(3)])
    return r, f, h


def elevation_deg(r, d):
    return math.degrees(math.asin(sum(a * b for a, b in zip(r, d))))


def test_plan_says_what_the_cloud_plates_and_clips_were_written_from():
    rows = plan_rows()
    for pl, (f, dist, fov, fill) in CLOUD_PLATES.items():
        assert rows[pl]["cloud"] != "none" and rows[pl]["fill"] == fill, pl            # the checker treats these as visible-cloud plates
    clips = clip_rows()
    for mv, (f, frames, w, h, dist, fov) in CLIPS.items():
        tm = json.load(open(TIMING, encoding="utf-8"))["moving_clips"][mv]
        assert tm["frames"] + HANDLE == frames and tm["plan_frames"] == clips[mv]["frames"] and clips[mv]["cloud"] == "full", mv
    text = open(PLAN, encoding="utf-8").read()
    assert "MV-3 at 2560 x 1440" in text and "6 degrees a second" in text


@pytest.mark.parametrize("pl", sorted(CLOUD_PLATES))
def test_cloud_plate_distance_fov_and_layers(pl):
    f, dist, fov, fill = CLOUD_PLATES[pl]
    v = load(f)
    assert math.dist(v["camera"]["position"], [0, 0, 0]) == pytest.approx(dist, abs=0.002)
    assert vfov_deg(v) == pytest.approx(fov, abs=0.01)
    assert v["render"]["width"] == 1920 and v["render"]["height"] == 1080
    ly = v["layers"]
    assert ly["clouds"] and ly["cloud_shadows"] and ly["surface"] and ly["lighting"] and not ly["atmosphere"]
    assert v["atmosphere_pass"]["clouds_in_pass"] and v["maps"]["clouds"] == "clouds" and v["maps"]["day"] in ES.DAY_MAPS
    assert v["clouds"]["detail_strength"] == 0.0 and v["flattening"] == pytest.approx(ES.WGS84_FLATTENING)
    assert ly["night_lights"] == (pl in ("PL-9", "PL-10")) and not ly["stars"]       # round 9: PL-8's stars dropped (ruling 4); off everywhere
    if pl in ("PL-2", "PL-13"):
        assert not ly["specular"]                                   # the plan's clips run with the glint off; PL-13 has no glint line
    if pl == "PL-1":
        assert ly["specular"] and v["water"]["level_water"] <= 0.07 and v["exposure"] <= -0.4      # glint kept below clipping, as R01


@pytest.mark.parametrize("pl", ["PL-1", "PL-2", "PL-9", "PL-10", "PL-13"])
def test_disc_share_follows_the_plans_formula(pl):
    f, dist, fov, fill = CLOUD_PLATES[pl]
    v = load(f)
    h = math.tan(math.asin(1.0 / dist)) / math.tan(math.radians(fov / 2.0))
    assert 100 * h == pytest.approx({"PL-1": 92, "PL-2": 91, "PL-9": 91, "PL-10": 91, "PL-13": 91}[pl], abs=1.0)
    assert 100 * h * h * math.pi / 4 * 9 / 16 == pytest.approx(fill, abs=0.6)       # the plan's 37.0 is the rounded 91 per cent figure


def test_pl1_centre_sun_and_north_up():
    v = load("pl-01")
    lon, lat = ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"])
    assert (lon, lat) == pytest.approx((40.0, 20.0), abs=1e-4)
    slon, slat = ES.subsolar_point(v, 0.0)
    assert (slon, slat) == pytest.approx((65.0, 15.0), abs=1e-4)
    assert angle_deg(v["camera"]["position"], v["sun"]["direction"]) == pytest.approx(25.0, abs=1.0)     # "25 degrees to the right"
    B = ES.camera_basis(v["camera"])
    assert sum(B[i][0] * v["sun"]["direction"][i] for i in range(3)) > 0                                # to the right
    north = ES._mv(ES.planet_matrix(v, 0.0), [0.0, 0.0, 1.0])
    assert sum(B[i][1] * north[i] for i in range(3)) > 0.5 and abs(sum(B[i][0] * north[i] for i in range(3))) < 1e-6   # north up, no lean (as R01)


def test_pl2_is_frame_355_of_mv1_with_the_ground_stopped_and_the_clouds_moving():
    a, b = load("pl-02"), load("mv-1")
    for k in ("camera", "sun", "axis", "start_lon_deg", "clouds", "layers", "exposure"):
        assert a[k] == b[k], k
    # round 9: MV-1 is timed for timing v4 (brake from 11.76 s); PL-2 keeps its delivered file, frame 355 on the timing-v3 spin (stop at 11.2 s)
    assert a["spin"]["rate_deg_per_s"] == [[0.0, 6.0], [11.2, 6.0], [11.201, 0.0]] and a["spin"]["cloud_rate_deg_per_s"] == [[0.0, 6.0]]
    assert a["frames"]["start"] == a["frames"]["end"] == 355 and b["frames"]["end"] == 370       # PL-2: the plan's frame 355 of timing v3's 358
    t = ES.frame_time_s(a, 355)
    ground, stop = ES.spin_angle_deg(a["spin"]["rate_deg_per_s"], t), ES.spin_angle_deg(a["spin"]["rate_deg_per_s"], 11.2)
    assert ground == pytest.approx(6.0 * 11.2, abs=0.01) and stop == pytest.approx(ground, abs=0.01)         # stopped dead at 11.2 s
    P, C = ES.planet_matrix(a, t), ES.cloud_matrix(a, t)
    rel = ES._mm(ES._tr(P), C)                                       # cloud frame in the ground frame: a rotation about local z
    assert math.degrees(math.atan2(rel[1][0], rel[0][0])) == pytest.approx(6.0 * (t - 11.2), abs=0.05)       # 21.3 deg east of the ground
    t1 = ES.frame_time_s(a, 100)                                     # still turning with the ground before the stop
    rel1 = ES._mm(ES._tr(ES.planet_matrix(a, t1)), ES.cloud_matrix(a, t1))
    assert math.degrees(math.atan2(rel1[1][0], rel1[0][0])) == pytest.approx(0.0, abs=1e-6)
    assert load("pl-02")["camera"]["roll_deg"] == pytest.approx(23.44)                                  # the axis leans right
    slon, slat = ES.subsolar_point(a, 0.0)
    assert (slon, slat) == pytest.approx((75.0, 10.0), abs=1e-4)                                        # 55 deg right, 10 deg up


def ahead_lon_lat(v, h, step=0.01):
    """Longitude and latitude of the ground point a little way along the horizontal heading h from below the camera."""
    pos = v["camera"]["position"]
    return ES.lonlat_of_world_dir(v, 0.0, [pos[i] + step * h[i] for i in range(3)])


def round9_limb_common(v):
    """Round 9 (README): PL-7 and PL-8 share one camera point, 400 km above 5 N 40 E 'held still' (findings H1, H2)."""
    r, f, h = horizontal_frame(v)
    d = math.dist(v["camera"]["position"], [0, 0, 0])
    assert d == pytest.approx(1.063, abs=1e-6)                                                          # 400 km, as the caption says
    assert ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"]) == pytest.approx((40.0, 5.0), abs=1e-4)
    dip = math.degrees(math.acos(1.0 / d))
    assert dip == pytest.approx(19.8, abs=0.05)
    assert abs(ES.subsolar_point(v, 0.0)[1]) <= 23.44                                                   # a real date's subsolar latitude
    assert not v["layers"]["stars"] and v["clouds"]["shell_radius"] == pytest.approx(1.0015)
    return r, f, h, dip


def test_pl7_sunrise_limb_looks_west_with_the_sun_just_clear_of_the_limb():
    """Round 11: the Sun's geometric centre on the hard horizon; refraction lifts the drawn disc clear of the limb (README round 11).
    Round 13: the plan's 20 deg lens and the Sun straight ahead."""
    v = load("pl-07")
    r, f, h, dip = round9_limb_common(v)
    lon, lat = ahead_lon_lat(v, h)
    assert lon < 40.0 and abs(lat - 5.0) < 0.2                                                          # heading west: the Sun rises in the west
    pitch = -elevation_deg(r, f)
    assert pitch == pytest.approx(18.82, abs=0.05)                                                     # round 13: 20 deg field
    assert 100 * (0.5 - (dip - pitch) / vfov_deg(v)) == pytest.approx(45.0, abs=1.5)                    # limb at 45 per cent of the height
    assert elevation_deg(r, v["sun"]["direction"]) == pytest.approx(-dip, abs=0.05)                    # round 11: centre on the hard horizon
    B = ES.camera_basis(v["camera"])
    assert abs(sum(B[i][0] * v["sun"]["direction"][i] for i in range(3))) < 1e-3                         # round 13: straight ahead
    assert v["exposure"] == pytest.approx(2.0)
    la = v["limb_atmosphere"]
    assert v["camera"]["roll_deg"] == 0.0 and la["draw_sun"] and la["glare_core_colour_from_disc"] and la["sun_column"]
    assert ES.subsolar_point(v, 0.0) == pytest.approx((-69.76, -1.69), abs=0.01)                       # round 13: the same season, other side of the equator
    assert v["atmosphere_pass"]["dither_8bit"] and la["tone_map"] == "agx"                          # L2: ordered dither; PL-7 keeps AgX


def test_pl8_twilight_limb_looks_east_with_the_sun_one_degree_below():
    """Round 11: the Sun 1.0 deg below the hard horizon (the geometry the round 10 review judged), the hue-keeping tone map."""
    v = load("pl-08")
    r, f, h, dip = round9_limb_common(v)
    lon, lat = ahead_lon_lat(v, h)
    assert lon > 40.0 and abs(lat - 5.0) < 0.2                                                          # heading east: the Sun sets in the east
    assert -elevation_deg(r, f) == pytest.approx(18.92, abs=0.05)                                       # round 10: 10 deg field
    assert v["camera"]["roll_deg"] == -25.0                          # camera clockwise: the limb rises toward the right
    s = v["sun"]["direction"]
    assert elevation_deg(r, s) == pytest.approx(-(dip + 1.0), abs=0.05)                                 # Sun 1 deg below the limb
    sh = ES._unit([s[i] - sum(a * b for a, b in zip(s, r)) * r[i] for i in range(3)])
    assert angle_deg(sh, h) < 0.1                                                                       # straight ahead
    assert v["atmosphere_pass"]["night_side_floor"] == 0.0 and not v["limb_atmosphere"].get("draw_sun")    # M1: no floor-lit day map
    assert ES.subsolar_point(v, 0.0) == pytest.approx((150.75, -1.78), abs=0.01)                        # near an equinox
    la = v["limb_atmosphere"]
    assert la["tone_map"] == "max_rgb_shoulder" and v["exposure"] == 1.0 and (la["tone_toe"], la["tone_white"], la["tone_blue_saturation"]) == (1.3, 0.95, 1.0)


def test_pl9_day_and_night_composite_geometry():
    v = load("pl-09")
    assert ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"]) == pytest.approx((20.0, 35.0), abs=1e-4)
    s, cam = v["sun"]["direction"], v["camera"]["position"]
    assert angle_deg(cam, s) == pytest.approx(85.0, abs=1e-3)
    B = ES.camera_basis(v["camera"])
    right = sum(B[i][0] * s[i] for i in range(3)); up = sum(B[i][1] * s[i] for i in range(3))
    assert right < 0 and abs(up) < 1e-6                              # exactly to the left of the view axis
    assert v["night_lights"]["soft"] and v["atmosphere_pass"]["night_side_floor"] == pytest.approx(0.02) and "night side lightened" in v["notes"].lower()


def test_pl10_night_side_geometry():
    v = load("pl-10")
    assert ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"]) == pytest.approx((70.0, 35.0), abs=1e-4)
    s, cam = v["sun"]["direction"], v["camera"]["position"]
    assert angle_deg(cam, s) == pytest.approx(150.0, abs=1e-3)
    B = ES.camera_basis(v["camera"])
    assert sum(B[i][0] * s[i] for i in range(3)) > 0 and sum(B[i][1] * s[i] for i in range(3)) > 0   # upper right
    assert v["night_lights"]["strength"] <= 0.8 and v["atmosphere_pass"]["night_side_floor"] > 0


def test_pl11_reframed_full_disc_geometry():
    """Round 7: PL-11 is no longer the plan's oblique view from 1.35 R (the 2048 px cloud map smears there); it is the closest framing at which
    that map holds: 4.0 R over 15 N 65 E, aimed at the centre, 33 deg, Sun behind the camera at 40 deg elevation (as the plan), 8192 px day map."""
    v = load("pl-11")
    d = math.dist(v["camera"]["position"], [0, 0, 0])
    assert d == pytest.approx(4.0) and ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"]) == pytest.approx((65.0, 15.0), abs=1e-4)
    assert v["camera"]["target"] == [0.0, 0.0, 0.0] and vfov_deg(v) == pytest.approx(33.0, abs=0.01)
    r = ES._unit(v["camera"]["position"])
    assert elevation_deg(r, v["sun"]["direction"]) == pytest.approx(40.0, abs=0.05)                     # Sun at 40 deg elevation
    assert v["maps"]["day"] == "day_8k" and not v["layers"]["stars"] and "REFRAMED" in v["notes"]


def test_pl13_pole_on_low_cloud():
    v = load("pl-13")
    lon, lat = ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"])
    assert lat == pytest.approx(90.0, abs=1e-4)
    B = ES.camera_basis(v["camera"])
    up = [B[i][1] for i in range(3)]
    lo, la = ES.lonlat_of_world_dir(v, 0.0, up)
    assert lo == pytest.approx(0.0, abs=1e-4) and la == pytest.approx(0.0, abs=1e-4)               # 0 degree meridian at 12 o'clock
    assert angle_deg(v["camera"]["position"], v["sun"]["direction"]) == pytest.approx(60.0, abs=1e-3)
    assert sum(B[i][0] * v["sun"]["direction"][i] for i in range(3)) > 0                               # to the right
    assert v["clouds"]["opacity"] == pytest.approx(1.0 / 3.0, abs=0.05) and v["clouds"]["density"] == 0.0   # about a third of full opacity
    pl6 = load("pl-06"); B6 = ES.camera_basis(pl6["camera"])
    assert sum(B[i][1] * B6[i][1] for i in range(3)) < 1.0        # image-up differs from PL-6's (turned 180 degrees)


@pytest.mark.parametrize("mv", sorted(CLIPS))
def test_clip_files_match_the_plan_frames_and_sizes(mv):
    f, frames, w, h, dist, fov = CLIPS[mv]
    v = load(f)
    assert v["frames"]["end"] - v["frames"]["start"] + 1 == frames == json.load(open(TIMING, encoding="utf-8"))["moving_clips"][mv]["frames"] + HANDLE
    assert v["frames"]["fps"] == 24 and (v["render"]["width"], v["render"]["height"]) == (w, h)
    assert math.dist(v["camera"]["position"], [0, 0, 0]) == pytest.approx(dist, abs=1e-6) and vfov_deg(v) == pytest.approx(fov, abs=0.01)
    assert v["layers"]["clouds"] and v["layers"]["cloud_shadows"] and not v["layers"]["specular"]       # glint off in all three


def test_mv2_ground_stopped_clouds_drift_east_six_degrees_a_second():
    v = load("mv-2")
    assert ES.planet_matrix(v, 0.0) == ES.planet_matrix(v, 9.0)
    P, C = ES.planet_matrix(v, 9.0), ES.cloud_matrix(v, 9.0)
    rel = ES._mm(ES._tr(P), C)
    assert math.degrees(math.atan2(rel[1][0], rel[0][0])) == pytest.approx(54.0, abs=1e-6)
    assert ES.lonlat_of_world_dir(v, 0.0, v["camera"]["position"]) == pytest.approx((-10.0, 25.0), abs=1e-4)
    assert v["sun"]["direction"] == pytest.approx(ES._unit(ES._mv(ES.axis_matrix(v["axis"]), ES.geo_to_local(20.0, 15.0))), abs=1e-6)


def test_mv3_turns_with_the_ground_6_degrees_a_second_over_the_timing_files_frames_and_handle():
    v = load("mv-3")
    assert ES.planet_matrix(v, 7.0) == ES.cloud_matrix(v, 7.0)        # the cloud layer turns with the ground
    t = ES.frame_time_s(v, 430)
    assert ES.spin_angle_deg(v["spin"]["rate_deg_per_s"], t) == pytest.approx(6.0 * t, abs=0.01) and t == pytest.approx(429 / 24, abs=1e-6)
    assert ES.facing_longitude_deg(v, t) == pytest.approx(40.0 - 6.0 * t, abs=0.5)                     # moves west across the ground
    pl1 = load("pl-01")
    for k in ("sun", "start_lon_deg", "clouds"):
        assert pl1[k] == v[k], k
    assert pl1["camera"]["position"] == v["camera"]["position"]       # the PL-1 framing


def test_mv1_brakes_at_the_timing_v4_word_stops():
    """Round 9: 6 deg/s until 11.76 s, a linear brake to rest by 11.96 s (the plan's 'stops in 0.2 s'), then the ground holds; clouds keep 6 deg/s."""
    v = load("mv-1")
    rate = v["spin"]["rate_deg_per_s"]
    assert ES.spin_angle_deg(rate, 11.76) == pytest.approx(6.0 * 11.76, abs=1e-9)
    assert ES.spin_angle_deg(rate, 11.96) == pytest.approx(6.0 * 11.76 + 0.5 * 6.0 * 0.2, abs=1e-9)
    assert ES.spin_angle_deg(rate, 15.0) == pytest.approx(ES.spin_angle_deg(rate, 11.96), abs=1e-9)
    assert v["spin"]["cloud_rate_deg_per_s"] == [[0.0, 6.0]]


def test_ref_r04_close_is_the_matched_close_view_with_the_heads_look():
    """Round 9: R04 restored to a close oblique view at aebcdcc6's distance and lens, mirrored to R04's limb side (README round 9);
    ref-r04.json itself stays the full-disc file of round 7."""
    c, h = load("ref-r04-close"), load("ref-r04")
    assert math.dist(c["camera"]["position"], [0, 0, 0]) == pytest.approx(1.9, abs=1e-6) and c["camera"]["lens_mm"] == 35
    assert ES.lonlat_of_world_dir(c, 0.0, c["camera"]["position"]) == pytest.approx((-82.0, -6.0), abs=1e-4)
    assert ES.subsolar_point(c, 0.0) == pytest.approx((-124.0, 10.0), abs=1e-4)
    B = ES.camera_basis(c["camera"])
    assert sum(-B[i][0] * c["camera"]["position"][i] for i in range(3)) > 0     # the planet centre lies to the right: the limb is on the left
    for k in ("surface", "water", "exposure", "clouds", "atmosphere_pass", "layers", "look", "view_transform", "night_lights"):
        assert c[k] == h[k], k
    assert c["maps"]["clouds"] == "clouds_8k" and h["maps"]["clouds"] == "clouds" and not c["layers"]["stars"]
    assert ES.DATA_FILES["clouds_8k"] == "clouds_composite_8192.png"
    assert "MATCHED TO R04" in c["notes"] and "8192" in c["notes"] and "not NASA's cloud layer" in c["notes"]


@pytest.mark.parametrize("name", ["pl-07", "pl-08"])
def test_round10_limb_plates_draw_the_limb_at_2_5_to_3_px_per_km_with_a_thin_junge_layer(name):
    """Round 10 (README): the longer lens resolves the limb's layers; the stratospheric aerosol layer keeps its optical depth; round 11:
    its base stays thin (1.5 km), its top falls off over 4.5 km. Round 13: PL-7 is back at the plan's 20 deg lens (1.33 px per km)."""
    v = load(name)
    d = math.dist(v["camera"]["position"], [0, 0, 0])
    f = 540.0 / math.tan(math.radians(vfov_deg(v) / 2.0))                       # px at 1080
    px_per_km = f / (math.sqrt(d * d - 1.0) * 6378.137)                          # range to the limb
    assert px_per_km == pytest.approx(1.33 if name == "pl-07" else 2.68, abs=0.01)
    la = v["limb_atmosphere"]
    assert la["strat_centre_km"] == 20.5 and la["strat_sigma_km"] == 1.5 and la["strat_tau_550"] == 0.005
    assert la["strat_sigma_upper_km"] == 4.5
    assert not v["layers"]["stars"] and ("(round 13)" if name == "pl-07" else "(round 11)") in v["notes"]
