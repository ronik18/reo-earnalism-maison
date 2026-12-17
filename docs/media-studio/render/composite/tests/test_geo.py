"""geo.py against the Earth lane's own maths (earth_spec.py, read only) and against a rendered plate's coverage."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
RENDER = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(RENDER))
import geo                      # noqa: E402
import earth_spec as ES         # noqa: E402  (Earth lane, read only)

SCRATCH_RENDER = Path("/tmp/claude-0/s/225564268549/scratchpad/render")


def shot(name):
    return json.loads((RENDER / "shots" / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["pl-01.json", "pl-05.json", "pl-09.json", "pl-10.json"])
@pytest.mark.parametrize("t", [0.0, 1.5, 4.0])
def test_planet_matrix_matches_earth_lane(name, t):
    s = shot(name)
    cam = geo.PlateCamera(s, t)
    ref = np.array(ES.planet_matrix(s, t))
    assert np.allclose(cam.R, ref, atol=1e-12)


def test_spin_angle_matches_earth_lane():
    keys = [[0.0, 15.0], [2.0, 6.0], [5.0, 0.0]]
    for t in (0.0, 0.7, 2.0, 3.3, 5.0, 8.0):
        assert geo.spin_angle_deg(keys, t) == pytest.approx(ES.spin_angle_deg(keys, t), abs=1e-12)


def test_centre_and_geo_centre_of_pl1():
    cam = geo.PlateCamera.from_file("pl-01.json")
    u, v = cam.centre()
    assert (u, v) == (pytest.approx(0.5, abs=1e-6), pytest.approx(0.5, abs=1e-6))
    lon = shot("pl-01.json")["start_lon_deg"]
    # the facing longitude at t = 0 is start_lon_deg by construction (earth_spec.initial_spin_offset_rad)
    assert ES.facing_longitude_deg(shot("pl-01.json"), 0.0) == pytest.approx(lon, abs=1e-6)


def test_far_side_is_not_visible():
    cam = geo.PlateCamera.from_file("pl-01.json")
    lon = shot("pl-01.json")["start_lon_deg"]
    assert cam.geo(0.0, lon)[2]
    assert not cam.geo(0.0, lon + 180.0)[2]


@pytest.mark.parametrize("name,png", [("pl-01.json", "pl-01_0001"), ("pl-09.json", "pl-09_0001")])
def test_limb_matches_rendered_coverage(name, png):
    cov_path = SCRATCH_RENDER / "plates4" / f"{png}_coverage.npy"
    if not cov_path.exists():
        pytest.skip("rendered coverage pass not in the scratch folder")
    cov = np.load(cov_path).astype(np.float64)
    if cov.ndim == 3:
        cov = cov[..., 0]
    h, w = cov.shape
    cam = geo.PlateCamera.from_file(name)
    cu, cv = cam.centre()
    errs = []
    for a in range(0, 360, 30):
        u, v = cam.limb(a)
        # walk the coverage outward along the same direction and find its 0.5 crossing
        dx, dy = math.sin(math.radians(a)), -math.cos(math.radians(a))
        x0, y0 = cu * w, cv * h
        r_pred = math.hypot(u * w - x0, v * h - y0)
        rs = np.arange(r_pred - 20, r_pred + 20, 0.05)
        xs, ys = x0 + dx * rs - 0.5, y0 + dy * rs - 0.5        # coverage sample k sits at the pixel centre k + 0.5
        ok = (xs >= 1) & (xs < w - 2) & (ys >= 1) & (ys < h - 2)
        if not ok.all():
            continue
        xi, yi = np.floor(xs).astype(int), np.floor(ys).astype(int)
        fx, fy = xs - xi, ys - yi
        val = (cov[yi, xi] * (1 - fx) * (1 - fy) + cov[yi, xi + 1] * fx * (1 - fy)
               + cov[yi + 1, xi] * (1 - fx) * fy + cov[yi + 1, xi + 1] * fx * fy)
        k = np.nonzero(val < 0.5)[0]
        if len(k):
            errs.append(rs[k[0]] - r_pred)
    assert len(errs) >= 6
    assert max(abs(e) for e in errs) < 0.35, errs
