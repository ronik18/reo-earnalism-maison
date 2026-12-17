"""Plate geometry: where a latitude and longitude, or the limb, of the rendered Earth falls on a plate.

Read only from the Earth lane's shot file (`docs/media-studio/render/shots/pl-NN.json`): camera position, target, up, roll,
lens and sensor, axis tilt, start longitude, spin keys and WGS 84 flattening. The maths follows `earth_spec.py` (camera
basis, planet matrix, object scale along the spin axis) and is re-implemented here in numpy so this lane does not depend on
the Earth lane's code; `tests/test_geo.py` pins the two against each other.

Every position this module returns is in PLATE-NORMALISED coordinates: u = x / plate width, v = y / plate height, both 0..1,
top-left origin. They do not depend on the plate's pixel size (a 1920 x 1080 and a 3840 x 2160 render of the same shot file
give the same u, v), which is what lets a shot spec name places on the globe instead of pixels.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

WGS84_F = 1.0 / 298.257223563
SHOTS_DIR = Path(__file__).resolve().parents[1] / "shots"


def _unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def spin_angle_deg(rate_keys, t):
    keys = [list(k) for k in rate_keys]
    if keys[0][0] > 0:
        keys.insert(0, [0.0, keys[0][1]])
    ang, pt, pr = 0.0, keys[0][0], keys[0][1]
    for kt, kr in keys[1:]:
        if t <= kt:
            rt = pr + (kr - pr) * (t - pt) / (kt - pt)
            return ang + 0.5 * (pr + rt) * (t - pt)
        ang += 0.5 * (pr + kr) * (kt - pt)
        pt, pr = kt, kr
    return ang + pr * (t - pt)


class PlateCamera:
    """One plate's camera and planet, from an Earth lane shot file."""

    def __init__(self, shot: dict, t: float = 0.0):
        self.shot = shot
        c = shot["camera"]
        if "ortho_scale" in c:
            raise ValueError("orthographic plate cameras are not supported")
        self.pos = np.asarray(c["position"], dtype=np.float64)
        self.lens = float(c["lens_mm"])
        self.sensor = float(c.get("sensor_mm", 36.0))
        rw, rh = shot["render"]["width"], shot["render"]["height"]
        self.aspect = rw / rh                      # sensor fit AUTO, landscape: the sensor width spans the image width
        self.flat = float(shot.get("flattening", WGS84_F))
        self.basis = self._basis(c)                # columns: right, up, back
        self.t = t
        self.R = self._planet(t)                   # local -> world rotation
        self.axis = self.R[:, 2]

    @classmethod
    def from_file(cls, name_or_path, t: float = 0.0):
        p = Path(name_or_path)
        if not p.is_absolute() and not p.exists():
            p = SHOTS_DIR / p
        return cls(json.loads(p.read_text(encoding="utf-8")), t)

    @staticmethod
    def _basis(cam):
        f = _unit(np.asarray(cam["target"], float) - np.asarray(cam["position"], float))
        u = np.asarray(cam["up"], float)
        u = _unit(u - (u @ f) * f)
        r = _unit(np.cross(f, u))
        u = np.cross(r, f)
        a = math.radians(cam.get("roll_deg", 0.0))
        r2 = math.cos(a) * r + math.sin(a) * u
        u2 = -math.sin(a) * r + math.cos(a) * u
        return np.stack([r2, u2, -f], axis=1)

    def _planet(self, t):
        ax = self.shot["axis"]
        A = rot_z(math.radians(ax["azimuth_deg"])) @ rot_y(math.radians(ax["tilt_deg"]))
        loc = A.T @ _unit(self.pos)
        psi0 = math.atan2(loc[1], loc[0]) - math.radians(self.shot["start_lon_deg"])
        psi = psi0 + math.radians(spin_angle_deg(self.shot["spin"]["rate_deg_per_s"], t))
        return A @ rot_z(psi)

    # ---- world <-> plate
    def world_of_geo(self, lat_deg, lon_deg, height=0.0):
        """World position of a surface point (map latitude and longitude on the unit sphere, then the object's polar scale)."""
        la, lo = math.radians(lat_deg), math.radians(lon_deg)
        k = 1.0 + height
        local = np.array([k * math.cos(la) * math.cos(lo), k * math.cos(la) * math.sin(lo), k * math.sin(la) * (1.0 - self.flat)])
        return self.R @ local

    def project(self, P):
        """Plate-normalised (u, v) of world point P and its depth (positive in front of the camera)."""
        d = np.asarray(P, float) - self.pos
        xc, yc, zc = d @ self.basis[:, 0], d @ self.basis[:, 1], d @ self.basis[:, 2]
        depth = -zc
        k = self.lens / self.sensor
        u = 0.5 + k * xc / depth
        v = 0.5 - k * self.aspect * yc / depth
        return float(u), float(v), float(depth)

    def ray(self, u, v):
        """World direction of the camera ray through plate-normalised (u, v) (arrays allowed)."""
        k = self.sensor / self.lens
        xc = (np.asarray(u, float) - 0.5) * k
        yc = -(np.asarray(v, float) - 0.5) * k / self.aspect
        d = (xc[..., None] * self.basis[:, 0] + yc[..., None] * self.basis[:, 1] - self.basis[:, 2])
        return d / np.linalg.norm(d, axis=-1, keepdims=True)

    def hit(self, u, v):
        """True where the camera ray through (u, v) meets the planet (the WGS 84 ellipsoid, radius 1)."""
        d = self.ray(u, v)
        q = 1.0 / (1.0 - self.flat) ** 2 - 1.0
        o = self.pos
        da, oa = d @ self.axis, o @ self.axis
        A = (d * d).sum(-1) + q * da * da
        B = 2 * ((d * o).sum(-1) + q * da * oa)
        C = o @ o + q * oa * oa - 1.0
        return B * B - 4 * A * C >= 0.0

    def visible(self, P):
        """A surface point faces the camera (the ellipsoid normal points toward it)."""
        P = np.asarray(P, float)
        n = P + ((1.0 / (1.0 - self.flat) ** 2) - 1.0) * (P @ self.axis) * self.axis
        return float(n @ (self.pos - P)) > 0.0

    def geo(self, lat_deg, lon_deg):
        """(u, v, visible) of a place."""
        P = self.world_of_geo(lat_deg, lon_deg)
        u, v, _ = self.project(P)
        return u, v, self.visible(P)

    def centre(self):
        """Plate-normalised projection of the planet centre."""
        u, v, _ = self.project(np.zeros(3))
        return u, v

    def limb(self, angle_deg, iters=40):
        """Plate-normalised point of the limb at a position angle (degrees clockwise from screen up, about the projected
        centre), found by bisection on the ray-ellipsoid test, so it holds for any flattening and perspective."""
        cu, cv = self.centre()
        a = math.radians(angle_deg)
        # s is a distance in units of the plate width; one pixel is 1/W in u and aspect/W in v, so equal pixel steps are
        # (sin a, -cos a * aspect) * s
        du, dv = math.sin(a), -math.cos(a) * self.aspect
        lo, hi = 0.0, 1.0
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if self.hit(cu + du * mid, cv + dv * mid):
                lo = mid
            else:
                hi = mid
        return cu + du * lo, cv + dv * lo

    def planet_mask(self, uu, vv):
        return self.hit(uu, vv)
