"""Pure-Python tests for earth_spec.py (no Blender). Run:
  python -m pytest -p no:cacheprovider --basetemp=<scratch dir> docs/media-studio/render/tests/test_scene_spec.py
"""
import copy
import glob
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import earth_spec as ES  # noqa: E402

ALL_SHOTS = sorted(glob.glob(os.path.join(os.path.dirname(HERE), "shots", "*.json")))
SHOTS = [p for p in ALL_SHOTS if os.path.basename(p).startswith("ref-r0")]


def base():
    return {"name": "unit", "camera": {"position": [0, -11, 0], "target": [0, 0, 0]},
            "sun": {"direction": [0.5, -0.8, 0.3]}, "frames": {"start": 1, "end": 144},
            "render": {"width": 1920, "height": 1080},
            "layers": {"clouds": False, "cloud_shadows": False, "night_lights": False, "specular": False}}


def ok(spec=None):
    return ES.validate(spec or base(), require_files=False)


# ---- validation: fail closed ----
def test_minimal_spec_gets_defaults():
    v = ok()
    assert v["axis"]["tilt_deg"] == 23.44 and v["flattening"] == ES.WGS84_FLATTENING
    assert v["render"]["engine"] == "CYCLES" and v["layers"]["stars"] is False and v["layers"]["atmosphere"] is True


@pytest.mark.parametrize("path", [(), ("camera",), ("sun",), ("render",), ("layers",), ("atmosphere",), ("spin",), ("maps",)])
def test_unknown_key_refused_everywhere(path):
    s = base()
    d = s
    for k in path:
        d = d.setdefault(k, {})
    d["surprise"] = 1
    with pytest.raises(ES.SpecError, match="unknown key"):
        ES.validate(s, require_files=False)


@pytest.mark.parametrize("key", ["camera", "sun", "frames", "render", "name"])
def test_missing_required_key_refused(key):
    s = base(); del s[key]
    with pytest.raises(ES.SpecError, match="missing required"):
        ES.validate(s, require_files=False)


@pytest.mark.parametrize("mut", [
    lambda s: s["render"].update(width="1920"),
    lambda s: s["render"].update(samples=0),
    lambda s: s["render"].update(engine="EEVEE"),
    lambda s: s["sun"].update(direction=[0, 0, 0]),
    lambda s: s["camera"].update(position=[0, 0, 0.5]),
    lambda s: s["camera"].update(position=[0, 0, 0], target=[0, 0, 0]),
    lambda s: s["axis"].update(tilt_deg=120) if "axis" in s else s.update(axis={"tilt_deg": 120}),
    lambda s: s["frames"].update(end=0),
    lambda s: s.update(name="bad name!"),
    lambda s: s.update(seed=-1),
    lambda s: s["layers"].update(clouds=1),
    lambda s: s.update(spin={"rate_deg_per_s": [[1.0, 5], [0.5, 0]]}),
    lambda s: s["layers"].update(clouds=False, cloud_shadows=True),
    lambda s: s["camera"].update(lens_mm=float("nan")),
])
def test_bad_values_refused(mut):
    s = base(); mut(s)
    with pytest.raises(ES.SpecError):
        ES.validate(s, require_files=False)


def test_missing_data_files_refused(tmp_path):
    s = base(); s["layers"]["clouds"] = True; s["layers"]["cloud_shadows"] = True
    with pytest.raises(ES.SpecError, match="missing data file"):
        ES.validate(s, data_dir=str(tmp_path))
    with pytest.raises(ES.SpecError, match="data_dir is required"):
        ES.validate(s)
    (tmp_path / ES.DATA_FILES["day_4k"]).write_bytes(b"x")
    (tmp_path / ES.DATA_FILES["clouds"]).write_bytes(b"x")
    ES.validate(s, data_dir=str(tmp_path))       # now present


def test_procedural_clouds_need_explicit_opt_in(tmp_path):
    s = base(); s["layers"]["clouds"] = True; s["layers"]["cloud_shadows"] = False
    (tmp_path / ES.DATA_FILES["day_4k"]).write_bytes(b"x")
    with pytest.raises(ES.SpecError, match="clouds"):
        ES.validate(s, data_dir=str(tmp_path))
    s["maps"] = {"allow_procedural_clouds": True}
    ES.validate(s, data_dir=str(tmp_path))


# ---- WGS 84 and tilt ----
def test_flattening_is_wgs84():
    assert ES.WGS84_INV_FLATTENING == 298.257223563
    assert abs(ES.WGS84_FLATTENING - 0.0033528106647474805) < 1e-15
    assert abs(ES.wgs84_scale_z(ES.WGS84_FLATTENING) - 0.99664718933525) < 1e-12
    assert ok()["flattening"] == ES.WGS84_FLATTENING
    assert ES.AXIAL_TILT_DEG == 23.44


# ---- spin curve ----
def stop_spec():
    s = base()
    s["spin"] = {"rate_deg_per_s": [[0.0, 60.0], [2.0, 60.0], [4.0, 0.0]]}
    return ok(s)


def test_spin_integral_matches_hand_calculation():
    k = stop_spec()["spin"]["rate_deg_per_s"]
    assert ES.spin_angle_deg(k, 2.0) == pytest.approx(120.0)
    assert ES.spin_angle_deg(k, 3.0) == pytest.approx(120.0 + 45.0)          # rate 60 -> 30 over 1 s
    assert ES.spin_angle_deg(k, 4.0) == pytest.approx(120.0 + 60.0)          # triangle: 0.5 * 2 s * 60


def test_spin_stops_where_the_spec_says():
    k = stop_spec()["spin"]["rate_deg_per_s"]
    a4 = ES.spin_angle_deg(k, 4.0)
    for t in (4.0, 4.5, 6.0, 100.0):
        assert ES.spin_angle_deg(k, t) == pytest.approx(a4)
    # monotone non-decreasing up to the stop
    prev = -1
    for i in range(0, 41):
        a = ES.spin_angle_deg(k, i / 10)
        assert a >= prev - 1e-12
        prev = a


def test_rotation_is_west_to_east():
    """Surface moves west to east: the longitude facing a fixed camera DEcreases as time passes, and a
    surface point at a fixed longitude drifts to the east of the camera meridian."""
    s = base(); s["spin"] = {"rate_deg_per_s": [[0.0, 15.0]]}
    v = ok(s)
    l0, l1, l2 = (ES.facing_longitude_deg(v, t) for t in (0.0, 1.0, 2.0))
    d1 = (l1 - l0 + 540) % 360 - 180
    d2 = (l2 - l1 + 540) % 360 - 180
    assert d1 == pytest.approx(-15.0, abs=1e-6) and d2 == pytest.approx(-15.0, abs=1e-6)
    # counter-clockwise seen from above the north pole: the rotation axis points to north (z_local) and
    # the planet matrix turns local +X toward local +Y about the axis
    m0, m1 = ES.planet_matrix(v, 0.0), ES.planet_matrix(v, 1.0)
    x0 = [m0[i][0] for i in range(3)]; x1 = [m1[i][0] for i in range(3)]
    axis = [m0[i][2] for i in range(3)]
    cross = [x0[1] * x1[2] - x0[2] * x1[1], x0[2] * x1[0] - x0[0] * x1[2], x0[0] * x1[1] - x0[1] * x1[0]]
    assert sum(cross[i] * axis[i] for i in range(3)) > 0          # positive rotation about the north axis


def test_start_longitude_faces_camera():
    s = base(); s["start_lon_deg"] = -30.0
    v = ok(s)
    assert ES.facing_longitude_deg(v, 0.0) == pytest.approx(-30.0, abs=1e-9)


def test_tilt_and_axis_direction():
    v = ok()
    m = ES.planet_matrix(v, 0.0)
    axis = [m[i][2] for i in range(3)]
    assert math.degrees(math.acos(axis[2])) == pytest.approx(23.44, abs=1e-9)    # from ecliptic pole (world +Z)
    assert axis[0] > 0                                                           # azimuth 0 leans toward +X
    # axis is the spin axis: unchanged by spinning
    m2 = ES.planet_matrix(v, 5.0)
    assert [m2[i][2] for i in range(3)] == pytest.approx(axis, abs=1e-12)


def test_planet_matrix_is_a_rotation():
    s = base(); s["spin"] = {"rate_deg_per_s": [[0.0, 33.0], [3.0, 7.0]]}
    m = ES.planet_matrix(ok(s), 2.2)
    for i in range(3):
        for j in range(3):
            dot = sum(m[k][i] * m[k][j] for k in range(3))
            assert dot == pytest.approx(1.0 if i == j else 0.0, abs=1e-12)


def test_subsolar_point_is_consistent_with_sun_direction():
    s = base(); s["sun"]["direction"] = [0.0, -1.0, 0.0]     # Sun behind the camera
    v = ok(s)
    lon, lat = ES.subsolar_point(v)
    cam_lon, cam_lat = ES.lonlat_of_world_dir(v, 0.0, [0.0, -1.0, 0.0])
    assert (lon, lat) == pytest.approx((cam_lon, cam_lat), abs=1e-9)    # Sun in the camera direction
    assert lon == pytest.approx(ES.facing_longitude_deg(v, 0.0), abs=1e-9)


def test_camera_basis_orthonormal_and_looks_at_target():
    v = ok()
    b = ES.camera_basis(v["camera"])
    cols = [[b[i][j] for i in range(3)] for j in range(3)]
    for i in range(3):
        for j in range(3):
            assert sum(a * c for a, c in zip(cols[i], cols[j])) == pytest.approx(1.0 if i == j else 0.0, abs=1e-12)
    assert cols[2] == pytest.approx([0, -1, 0], abs=1e-12)       # backward axis = -view; camera at -Y looks along +Y


# ---- shipped shot files ----
def test_shot_files_exist_and_are_the_six_references():
    names = sorted(os.path.basename(p) for p in SHOTS)
    assert [n for n in names if n.startswith("ref-r0")] == [f"ref-r0{i}.json" for i in range(1, 7)]


@pytest.mark.parametrize("path", SHOTS, ids=[os.path.basename(p) for p in SHOTS])
def test_each_shot_validates_without_data(path):
    v = ES.load(path, require_files=False)
    assert v["render"]["width"] == 1920 and v["render"]["height"] == 1080
    assert v["axis"]["tilt_deg"] == 23.44 and v["flattening"] == ES.WGS84_FLATTENING
    # one Sun direction per shot: a single unit vector
    assert sum(x * x for x in v["sun"]["direction"]) == pytest.approx(1.0)
    assert v["layers"]["clouds"] and v["layers"]["atmosphere"]


@pytest.mark.parametrize("path", SHOTS, ids=[os.path.basename(p) for p in SHOTS])
def test_each_shot_refuses_an_injected_unknown_key(path):
    raw = json.load(open(path))
    raw2 = copy.deepcopy(raw); raw2["camera"]["fov"] = 40
    with pytest.raises(ES.SpecError):
        ES.validate(raw2, require_files=False)


@pytest.mark.parametrize("path", ALL_SHOTS, ids=[os.path.basename(p) for p in ALL_SHOTS])
def test_every_shot_file_validates(path):
    ES.load(path, require_files=False)


def test_measurement_shot_has_no_tilt_and_keeps_wgs84():
    v = ES.load(os.path.join(os.path.dirname(HERE), "shots", "measure-flattening.json"), require_files=False)
    assert v["axis"]["tilt_deg"] == 0.0 and v["flattening"] == ES.WGS84_FLATTENING and "ortho_scale" in v["camera"]
