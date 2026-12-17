"""Spec tests for the film's cloud-free plates (round 5): each shot file must match the written view in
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
    "PL-3": {"file": "pl-03", "centre": (20.0, 45.0), "distance": 3.0, "vfov": 41.0, "fill": 39.5, "height": 95,
             "subsolar": (20.0, 20.0)},
    "PL-4": {"file": "pl-04", "centre": (0.0, 0.0), "distance": 3.0, "vfov": 41.0, "fill": 39.5, "height": 95,
             "sun_angle": 40.0, "sun_side": "left", "subsolar_lat": 0.0},
    "PL-5": {"file": "pl-05", "centre": (90.0, 0.0), "distance": 3.0, "vfov": 41.0, "fill": 39.5, "height": 95,
             "sun_angle": 90.0, "sun_side": "right", "subsolar_lat": 0.0},
    "PL-6": {"file": "pl-06", "centre": None, "distance": 3.1, "vfov": 41.0, "fill": 36.7, "height": 91,
             "sun_angle": 90.0 - 23.44, "subsolar_lat": 23.44},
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


def test_cloud_dependent_plates_are_not_authored():
    for name in ("pl-01", "pl-02", "pl-07", "pl-08", "pl-09", "pl-10", "pl-11", "pl-13", "mv-1", "mv-2", "mv-3"):
        assert not os.path.exists(os.path.join(RENDER, "shots", f"{name}.json")), name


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
    sky over the centred point (elevation 65 deg there). It is not above the frame centre: 20 N is south of 45 N."""
    v = load("pl-03")
    B = ES.camera_basis(v["camera"])
    back = [B[i][2] for i in range(3)]
    s = v["sun"]["direction"]
    assert sum(a * b for a, b in zip(back, s)) > math.cos(math.radians(30))
    centre = ES.world_point(v, 20.0, 45.0)
    assert 90.0 - angle_deg(centre, s) == pytest.approx(65.0, abs=1e-3)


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
