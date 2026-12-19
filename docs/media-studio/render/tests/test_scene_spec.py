"""Pure-Python tests for earth_spec.py (no Blender). Run:
  python -m pytest -p no:cacheprovider --basetemp=<scratch dir> docs/media-studio/render/tests/test_scene_spec.py
"""
import copy
import glob
import importlib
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
    (tmp_path / ES.DATA_FILES["day_8k"]).write_bytes(b"x")
    (tmp_path / ES.DATA_FILES["clouds"]).write_bytes(b"x")
    ES.validate(s, data_dir=str(tmp_path))       # now present


def test_procedural_clouds_need_explicit_opt_in(tmp_path):
    s = base(); s["layers"]["clouds"] = True; s["layers"]["cloud_shadows"] = False
    (tmp_path / ES.DATA_FILES["day_8k"]).write_bytes(b"x")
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
    assert [n for n in names if n.startswith("ref-r0")] == sorted([f"ref-r0{i}.json" for i in range(1, 7)] + ["ref-r04-close.json"])   # round 9: R04's matched close view


@pytest.mark.parametrize("path", SHOTS, ids=[os.path.basename(p) for p in SHOTS])
def test_each_shot_validates_without_data(path):
    v = ES.load(path, require_files=False)
    assert v["render"]["width"] == 1920 and v["render"]["height"] == 1080
    assert v["axis"]["tilt_deg"] == 23.44 and v["flattening"] == ES.WGS84_FLATTENING
    # one Sun direction per shot: a single unit vector
    assert sum(x * x for x in v["sun"]["direction"]) == pytest.approx(1.0)
    # an atmosphere on every view: round 4 replaces the Cycles volume by the analytic pass (never neither, never both)
    assert v["layers"]["atmosphere"] != (v["atmosphere_pass"] is not None)
    if os.path.basename(path) not in ("ref-r02.json", "ref-r03.json"):   # edge-on limb views carry no cloud shell (round 3)
        assert v["layers"]["clouds"]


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


# ---- round 2 keys: each new key has a default, a valid value and refusals ----
def test_round2_defaults():
    v = ok()
    assert v["view_transform"] == "Standard"
    assert v["sun_disc"] == {"enabled": False, "distance": 400.0, "scale": 1.0, "radiance_scale": 1.0, "flatten": 1.0}   # round 7 added the last two
    assert v["bloom"]["enabled"] is False and v["bloom"]["type"] == "Fog Glow"
    assert v["surface"] == {"saturation": 1.0, "value": 1.0, "hue_limited": False,           # round 8 part 2 added the hue-limited
                            "desert_saturation": 1.0, "desert_value": 1.0, "vegetation_saturation": 1.0,   # keys, all at no change
                            "vegetation_value": 1.0, "vegetation_hue_shift": 0.0, "water_value": 1.0, "water_saturation": 1.0}
    assert v["atmosphere"]["warm_layer"]["density"] == 0.0           # warm band is off unless a shot asks for it
    assert v["night_lights"]["suppress_water"] is True
    assert v["render"]["adaptive_threshold"] == 0.01
    assert v["clouds"]["albedo"] == 0.8 and v["clouds"]["opacity"] == 0.72
    assert v["water"]["roughness_water"] == 0.30 and v["water"]["level_water"] == 0.12


def _set(path, value):
    s = base()
    d = s
    for k in path[:-1]:
        d = d.setdefault(k, {})
    d[path[-1]] = value
    return s


@pytest.mark.parametrize("path,value", [
    (("view_transform",), "Filmicc"),
    (("view_transform",), 3),
    (("sun_disc", "enabled"), "yes"),
    (("sun_disc", "distance"), 10),
    (("sun_disc", "scale"), 0),
    (("sun_disc", "radius"), 1),
    (("bloom", "type"), "Streaks"),
    (("bloom", "strength"), 1.5),
    (("bloom", "threshold"), -1),
    (("bloom", "colour"), 1),
    (("surface", "saturation"), 3),
    (("surface", "hue"), 0),
    (("water", "roughness_water"), 0.0),
    (("water", "level_water"), 2),
    (("water", "gloss"), 1),
    (("atmosphere", "warm_layer", "density"), -1),
    (("atmosphere", "warm_layer", "rgb"), [1, -0.2, 0]),
    (("atmosphere", "warm_layer", "rgb"), [1, 0]),
    (("atmosphere", "warm_layer", "extra"), 1),
    (("atmosphere", "warm_layer", "scale_height"), 0.0),
    (("atmosphere", "rayleigh_rgb"), [0.1, -0.1, 1.0]),
    (("clouds", "albedo"), 0.0),
    (("clouds", "gamma"), 0),
    (("clouds", "detail_strength"), 1.5),
    (("night_lights", "suppress_water"), 1),
    (("render", "adaptive_threshold"), -0.1),
])
def test_round2_keys_refuse_bad_values(path, value):
    with pytest.raises(ES.SpecError):
        ES.validate(_set(path, value), require_files=False)


@pytest.mark.parametrize("path,value", [
    (("view_transform",), "AgX"), (("view_transform",), "Khronos PBR Neutral"),
    (("sun_disc", "enabled"), True), (("bloom", "enabled"), True), (("bloom", "type"), "Bloom"),
    (("surface", "saturation"), 0.85), (("water", "roughness_water"), 0.4),
    (("atmosphere", "warm_layer", "density"), 120.0), (("atmosphere", "warm_layer", "rgb"), [1, 0.3, 0.05]),
    (("clouds", "albedo"), 0.7), (("night_lights", "suppress_water"), False),
])
def test_round2_keys_accept_good_values(path, value):
    v = ES.validate(_set(path, value), require_files=False)
    d = v
    for k in path:
        d = d[k]
    assert d == value


def test_water_mask_needed_for_suppressed_night_lights(tmp_path):
    s = base(); s["layers"]["night_lights"] = True
    (tmp_path / ES.DATA_FILES["day_8k"]).write_bytes(b"x"); (tmp_path / ES.DATA_FILES["night"]).write_bytes(b"x")
    with pytest.raises(ES.SpecError, match="water_mask"):
        ES.validate(s, data_dir=str(tmp_path))
    s["night_lights"] = {"suppress_water": False}
    ES.validate(s, data_dir=str(tmp_path))


def test_sun_disc_is_physical():
    # radiance x solid angle recovers the lamp's irradiance; the disc subtends the Sun's 0.53 deg diameter
    omega = math.pi * math.sin(ES.SUN_ANGULAR_RADIUS_RAD) ** 2
    assert ES.sun_disc_radiance(5.0) * omega == pytest.approx(5.0)
    s = base(); s["sun_disc"] = {"enabled": True, "distance": 400.0}
    v = ok(s)
    assert math.degrees(2 * math.atan(ES.sun_disc_radius(v) / 400.0)) == pytest.approx(0.53, abs=1e-3)
    p = ES.sun_disc_world(v)
    assert math.sqrt(sum(x * x for x in p)) == pytest.approx(400.0)
    assert [x / 400.0 for x in p] == pytest.approx(v["sun"]["direction"])


def _shot(name):
    return ES.load(os.path.join(os.path.dirname(HERE), "shots", name), require_files=False)


def test_r02_is_an_edge_on_sunrise_with_the_sun_at_the_limb():
    v = _shot("ref-r02.json")
    cam = v["camera"]
    r_cam = math.sqrt(sum(x * x for x in cam["position"]))
    dip = math.degrees(math.acos(1.0 / r_cam))                      # geometric horizon below the local horizontal
    up = [x / r_cam for x in cam["position"]]
    s = v["sun"]["direction"]
    elev = math.degrees(math.asin(sum(a * b for a, b in zip(up, s))))   # Sun elevation above the camera's local horizontal
    # changed in kind in round 8: the Sun is drawn by the limb model (behind the air, its own transmittance, refracted) with its
    # camera glare, not by the Cycles disc and the threshold bloom (round 7 asserted those two on here)
    assert v["limb_atmosphere"]["draw_sun"] and v["limb_atmosphere"]["glare_strength"] > 0
    assert not v["sun_disc"]["enabled"] and not v["bloom"]["enabled"]
    # changed in kind in round 8: the Sun's centre is geometrically just BELOW the limb (round 7: within 2 deg above it) and is
    # lifted into the lowest air by the limb model's refraction (tests/test_limb_round8.py proves the lift and the flattening)
    assert -dip - 1.0 < elev < -dip + 2.0, (elev, dip)
    assert v["limb_atmosphere"]["refraction_bending_rad"] > 0
    # round 3 asserted the art-directed warm volume layer here; round 4 gets the warm low band from physics: aerosol (Mie)
    # scattering and the reddened Sun path, plus ozone for the blue upper band; both must be present
    ap = v["atmosphere_pass"]
    assert ap["mie_scattering_per_m"] > 0 and min(ap["ozone_absorption_per_m"]) >= 0 and max(ap["ozone_absorption_per_m"]) > 0
    assert 1.05 < r_cam < 1.08                                      # ISS-like altitude, ~400 km


def test_r03_sun_is_just_below_the_limb():
    v = _shot("ref-r03.json")
    cam = v["camera"]; r_cam = math.sqrt(sum(x * x for x in cam["position"]))
    dip = math.degrees(math.acos(1.0 / r_cam))
    up = [x / r_cam for x in cam["position"]]
    elev = math.degrees(math.asin(sum(a * b for a, b in zip(up, v["sun"]["direction"]))))
    assert elev < -dip - 0.0 and elev > -dip - 2.0
    assert not v["sun_disc"]["enabled"]
    ap = v["atmosphere_pass"]                     # warm band from Mie scattering and the reddened Sun path (round 4)
    assert ap["mie_scattering_per_m"] > 0 and max(ap["ozone_absorption_per_m"]) > 0


def test_r01_disc_fills_80_to_85_percent_of_height():
    v = _shot("ref-r01.json")
    cam = v["camera"]; d = math.sqrt(sum(x * x for x in cam["position"]))
    sensor_h = cam["sensor_mm"] * 9.0 / 16.0
    half_v = math.atan(sensor_h / 2 / cam["lens_mm"])
    frac = math.asin(1.0 / d) / half_v
    assert 0.80 <= frac <= 0.85, frac


def test_glint_is_soft_in_every_shot():
    for p in SHOTS:
        v = ES.load(p, require_files=False)
        assert v["water"]["roughness_water"] >= 0.25 and v["water"]["level_water"] <= 0.15


def test_volume_step_rate_default_and_range():
    assert ok()["render"]["volume_step_rate"] == 1.0
    for bad in (0.0, 9.0, "fast"):
        s = base(); s["render"]["volume_step_rate"] = bad
        with pytest.raises(ES.SpecError):
            ES.validate(s, require_files=False)
    s = base(); s["render"]["volume_step_rate"] = 0.25
    assert ES.validate(s, require_files=False)["render"]["volume_step_rate"] == 0.25


def test_r06_uses_single_scattering_atmosphere():
    # round 2: one volume bounce made mottled noise over the terminator; R06 is authored with none
    assert _shot("ref-r06.json")["render"]["volume_bounces"] == 0


# ---- round 3 keys ----
def test_round3_defaults():
    v = ok()
    assert v["night_lights"]["soft"] is False and v["night_lights"]["ambient"] == 0.0   # no night-side fill unless asked
    assert v["atmosphere"]["absorption"] == {"density": 0.0, "scale_height": 0.005, "rgb_ratio": [0.17, 0.44, 1.0]}
    r = v["render"]
    assert r["sphere_segments"] == 512 and r["shadow_terminator_offset"] == 0.0 and r["clamp_direct"] == 0.0


@pytest.mark.parametrize("path,value", [
    (("night_lights", "soft"), 1),
    (("night_lights", "ambient"), -0.1),
    (("atmosphere", "absorption", "density"), -1),
    (("atmosphere", "absorption", "scale_height"), 0.0),
    (("atmosphere", "absorption", "rgb_ratio"), [0.1, -0.2, 1.0]),
    (("atmosphere", "absorption", "rgb_ratio"), [0, 0, 0]),
    (("atmosphere", "absorption", "rgb_ratio"), [1, 1]),
    (("atmosphere", "absorption", "colour"), [1, 1, 1]),
    (("render", "sphere_segments"), 8),
    (("render", "sphere_segments"), 100.5),
    (("render", "shadow_terminator_offset"), 2.0),
    (("render", "clamp_direct"), -1.0),
])
def test_round3_keys_refuse_bad_values(path, value):
    with pytest.raises(ES.SpecError):
        ES.validate(_set(path, value), require_files=False)


@pytest.mark.parametrize("path,value", [
    (("night_lights", "soft"), True),
    (("atmosphere", "absorption", "density"), 70.0),
    (("atmosphere", "absorption", "rgb_ratio"), [0.2, 0.5, 1.0]),
    (("render", "sphere_segments"), 1024),
    (("render", "shadow_terminator_offset"), 0.3),
    (("render", "clamp_direct"), 3.0),
])
def test_round3_keys_accept_good_values(path, value):
    v = ES.validate(_set(path, value), require_files=False)
    d = v
    for k in path:
        d = d[k]
    assert d == value


def test_soft_night_lights_need_the_derived_map(tmp_path):
    s = base(); s["layers"]["night_lights"] = True; s["night_lights"] = {"soft": True, "suppress_water": False}
    v = ES.validate(s, require_files=False)
    assert "night_soft" in ES.required_files(v) and "night" not in ES.required_files(v)
    (tmp_path / ES.DATA_FILES["day_8k"]).write_bytes(b"x"); (tmp_path / ES.DATA_FILES["night"]).write_bytes(b"x")
    with pytest.raises(ES.SpecError, match="night_soft.png"):
        ES.validate(s, data_dir=str(tmp_path))
    (tmp_path / ES.DATA_FILES["night_soft"]).write_bytes(b"x")
    ES.validate(s, data_dir=str(tmp_path))


def test_soft_map_has_falloff_and_no_floor_light():
    np = pytest.importorskip("numpy")
    DN = importlib.import_module("derive_night_soft")
    rgb = np.zeros((40, 80, 3), np.uint8)
    rgb[...] = (4, 5, 12)                       # dark-blue background of the NASA map: below the floor, must stay 0
    rgb[20, 40] = (255, 230, 200)               # one bright city pixel
    out = DN.soft_map(rgb)
    assert out[5, 5] == 0.0
    assert out[20, 40] == pytest.approx(1.0)
    assert 0.0 < out[20, 43] < out[20, 41] < out[20, 40]       # monotonic falloff, not a flat fill
    assert out[20, 70] == 0.0                                  # no light far from the source


def test_limb_views_have_reddening_and_no_cloud_sheet():
    # round 4: the reddening is computed (tests/test_atmosphere_pass.py measures it); here the coefficients that cause it
    for name in ("ref-r02.json", "ref-r03.json"):
        v = _shot(name)
        ap = v["atmosphere_pass"]
        r = ap["rayleigh_scattering_per_m"]
        assert r[0] < r[1] < r[2]                              # blue is removed from the Sun path most
        assert ap["mie_scattering_per_m"] > 0                  # aerosol layer (round 3: art-directed warm layer)
        # Rewritten in round 5 (the round-4 review asks for a low cloud shell in the limb views so cloud tops silhouette
        # against the warm layer). Round 3-4 check: no cloud layer (a 1.01 R shell rendered without the pass read as a
        # lid). Now: a cloud layer only as a low shell (at most 1.002 R, about 13 km) from NASA's cloud map, without
        # procedural detail, ended and lit inside the atmosphere pass.
        if v["layers"]["clouds"]:
            assert v["clouds"]["shell_radius"] <= 1.002 and v["clouds"]["detail_strength"] == 0.0
            assert ap["clouds_in_pass"] and v["maps"]["clouds"] == "clouds"


def test_night_views_have_no_ambient_fill_and_soft_lights():
    for name in ("ref-r05.json", "ref-r06.json"):
        v = _shot(name)
        assert v["night_lights"]["ambient"] == 0.0 and v["night_lights"]["soft"]


def test_r04_cloud_shell_is_thin_and_low():
    v = _shot("ref-r04.json")
    assert v["clouds"]["shell_radius"] <= 1.002               # small shadow offset: no extruded look (round 4: 1.0015)
    # round 3 capped the linear opacity at 0.65; round 6 drives coverage from NASA's grey value through the documented transfer curve, with no grain
    assert v["clouds"]["detail_strength"] == 0.0 and (v["clouds"]["density"] > 0 or v["clouds"]["opacity"] > 0)


def test_r01_exposed_below_clipping_and_rough_water():
    v = _shot("ref-r01.json")
    # Changed in kind in round 8 part 2 (review P2, P5, R01-2): the surface grade is hue-limited (desert, vegetation and water
    # each get their own saturation and value) in place of round 7's single saturation 1.25, value 1.0.
    assert v["exposure"] <= -0.4 and v["surface"]["hue_limited"]
    s = v["surface"]
    assert s["desert_saturation"] < 1.0 < s["vegetation_saturation"] and s["vegetation_value"] > 1.0 and s["water_value"] > 1.0
    assert v["water"]["roughness_water"] >= 0.5 and v["water"]["level_water"] <= 0.07
