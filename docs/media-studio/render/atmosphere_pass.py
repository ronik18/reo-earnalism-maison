"""Deterministic analytic atmosphere pass for the Earth scene (round 4). numpy only in the core; no randomness.

The Cycles surface pass (earth_scene.py, no atmosphere volume) is rendered to a linear multilayer OpenEXR
(Combined and Emit). This module then computes, for every pixel, from the shot spec's own geometry (camera
position, target, up, roll, lens and sensor; Sun direction; planet orientation and WGS 84 flattening):

  T  RGB transmittance of the view ray between the camera and the surface (or through the whole atmosphere)
  S  RGB single-scattered radiance added along the view ray (Rayleigh + Mie, Sun light attenuated on its way in,
     zero where the Sun is behind the planet: the planet's shadow)
  Ts RGB transmittance of sunlight down to the surface point the pixel sees (reddens and dims sunlight near the
     terminator; applied to the sunlit part of the surface only, not to emission)

and composites  final = (max(Combined - Emit, 0) * Ts + Emit) * T + S  in scene-linear light. One view transform
(AgX, Blender's own colour management) is applied afterwards by grade_png() (bpy), so every view has one pipeline.

Model (single scattering only; see README "Earth scene, round 4" for the sources of every coefficient):
  spherical shell around the planet; the WGS 84 ellipsoid is handled by scaling planet-local z by 1/(1 - f), so the
  surface is the unit sphere and heights are stretched by at most f (0.34 percent) toward the poles.
  Rayleigh: beta_R(h) = beta_R0 exp(-h / H_R), phase 3/(16 pi) (1 + cos^2).
  Mie: beta_M(h) = beta_M0 exp(-h / H_M), extinction = ratio x scattering, Cornette-Shanks phase with g.
  Ozone: absorption only, tent profile peaking at ozone_centre_km, zero at +- ozone_half_width_km.
  All densities are multiplied by a smoothstep taper to zero over the top taper_km below top_km (no hard top).
  Sunlight transmittance comes from a precomputed table of optical depth over (altitude, Sun angle) (the
  transmittance table of Bruneton and Neyret 2008), integrated with lut_samples steps to the top of the atmosphere.
  View rays use view_samples steps, spaced quadratically toward the lowest point of the ray inside the atmosphere
  (ground hit or tangent point), where the density changes fastest.
NOT modelled: multiple scattering (the night side of the terminator gets no sky light), refraction (no flattened
Sun, no lifted horizon), regional or seasonal aerosols, clouds inside the atmosphere integral (clouds are a surface
layer 1.0015 R up), polar mesospheric clouds, airglow, the Sun's angular size in the shadow edge.

CLI (render venv, needs OpenEXR and bpy):
  python atmosphere_pass.py SPEC.json SURFACE.exr OUT_DIR [--frame N]
re-runs the pass and the grade on an existing surface EXR (the Cycles pass is not repeated).
"""
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth_spec as ES  # noqa: E402

E_SUN_DEFAULT = 5.0

# Round 7 switch, OFF by default: reuse the transmittance table, the multiple-scattering table and the sky-irradiance table between frames
# of one process. They depend only on the atmosphere coefficients, never on the camera, the Sun or the frame, so the result is bit-identical
# (tests/test_atmosphere_pass.py); only the set-up time per frame is saved. Switch on with EARTH_ATMOSPHERE_CACHE=1 or cache_tables=True.
CACHE_TABLES = os.environ.get("EARTH_ATMOSPHERE_CACHE") == "1"
_ATM_CACHE = {}


# Round 8 part 2 switch, OFF by default (atmosphere_pass.trace_cache): keep the frame-invariant traces of one process's
# last view (camera, Sun, spin-free planet frame, render size, every atmosphere and cloud-shell setting, this file's own
# code) and recompute only the cloud alpha per frame. Keyed on all of those, so a moving camera or Sun simply misses.
_TRACE_CACHE = {}


def _trace_cache_key(v, ap, o, s, M, e_sun, W, H, rows_per_chunk, clouds_on):
    import hashlib
    h = hashlib.sha256()
    for a in (o, s, M):
        h.update(np.ascontiguousarray(a, dtype=np.float64).tobytes())
    meta = {"e_sun": e_sun, "W": W, "H": H, "rows": rows_per_chunk, "clouds": clouds_on, "ap": ap,
            "camera": v["camera"], "flattening": v["flattening"], "clouds_spec": v.get("clouds"),
            "limb": v.get("limb_atmosphere"), "layers": v.get("layers")}
    h.update(json.dumps(meta, sort_keys=True, default=str).encode())
    with open(os.path.abspath(__file__), "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def _atmosphere(ap, cache):
    if not cache:
        return Atmosphere(ap)
    key = json.dumps(ap, sort_keys=True)
    atm = _ATM_CACHE.get(key)
    if atm is None:
        atm = _ATM_CACHE[key] = Atmosphere(ap)
    return atm


# ---------------- spectral data (round 5) ----------------
# Wavelengths of the three-channel mode (rounds 4 and earlier): the R, G, B coefficients in the spec are for these.
REF_RGB_NM = (680.0, 550.0, 440.0)
SPECTRAL_RANGE_NM = (400.0, 700.0)


def _lobe(lam, mu, s1, s2):
    s = np.where(lam < mu, s1, s2)
    return np.exp(-0.5 * ((lam - mu) / s) ** 2)


def cie1931_cmf(lam_nm):
    """CIE 1931 2-degree colour matching functions x, y, z (shape lam.shape + (3,)), from the multi-lobe piecewise
    Gaussian fit of Wyman, Sloan and Shirley 2013, "Simple Analytic Approximations to the CIE XYZ Color Matching
    Functions", JCGT 2(2). TYPED FROM MEMORY (no network here): tests/test_atmosphere_pass.py checks it against
    CIE 1931 table values, the equal-energy white point (1/3, 1/3) and the Planckian locus at 6500 K."""
    lam = np.asarray(lam_nm, dtype=np.float64)
    x = 1.056 * _lobe(lam, 599.8, 37.9, 31.0) + 0.362 * _lobe(lam, 442.0, 16.0, 26.7) - 0.065 * _lobe(lam, 501.1, 20.4, 26.2)
    y = 0.821 * _lobe(lam, 568.8, 46.9, 40.5) + 0.286 * _lobe(lam, 530.9, 16.3, 31.1)
    z = 1.217 * _lobe(lam, 437.0, 11.8, 36.0) + 0.681 * _lobe(lam, 459.0, 26.0, 13.8)
    return np.stack([x, y, z], -1)


def planck(lam_nm, temp_k):
    """Black-body spectral radiance (W m-2 sr-1 m-1). The Sun's spectrum is taken as a black body at the IAU 2015
    Resolution B3 nominal solar effective temperature, 5772 K (an approximation of the extraterrestrial spectrum;
    the measured ASTM E-490 / G-173 table could not be fetched here). After white balance only its shape inside
    each colour channel matters."""
    lam = np.asarray(lam_nm, dtype=np.float64) * 1e-9
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    return 2.0 * h * c * c / lam ** 5 / np.expm1(h * c / (lam * k * temp_k))


# Rec. 709 / sRGB primaries and D65 white (ITU-R BT.709-6; IEC 61966-2-1): the matrix is computed from these
# definitional chromaticities, not typed.
REC709_PRIMARIES = ((0.64, 0.33), (0.30, 0.60), (0.15, 0.06))
D65_XY = (0.3127, 0.3290)


def rec709_to_xyz_matrix():
    P = np.array([[x / y, 1.0, (1.0 - x - y) / y] for x, y in REC709_PRIMARIES]).T
    wx, wy = D65_XY
    W = np.array([wx / wy, 1.0, (1.0 - wx - wy) / wy])
    return P * np.linalg.solve(P, W)[None, :]


def xyz_to_rec709_matrix():
    return np.linalg.inv(rec709_to_xyz_matrix())


# Ozone absorption cross-section (m2 per molecule), 360 to 830 nm in 10 nm steps, as in Bruneton's 2017 reference
# implementation (kOzoneCrossSection, after the Serdyuchenko et al. 2014 / IUP Bremen measurements). TYPED FROM MEMORY;
# a test checks that, scaled by one number density, it reproduces the round-4 R, G, B ozone coefficients at 680, 550,
# 440 nm (which came from the same source).
OZONE_CROSS_SECTION_M2 = np.array([
    1.18e-27, 2.182e-28, 2.818e-28, 6.636e-28, 1.527e-27, 2.763e-27, 5.52e-27, 8.451e-27, 1.582e-26, 2.316e-26,
    3.669e-26, 4.924e-26, 7.752e-26, 9.016e-26, 1.48e-25, 1.602e-25, 2.139e-25, 2.755e-25, 3.091e-25, 3.5e-25,
    4.266e-25, 4.672e-25, 4.398e-25, 4.701e-25, 5.019e-25, 4.305e-25, 3.74e-25, 3.215e-25, 2.662e-25, 2.238e-25,
    1.852e-25, 1.473e-25, 1.209e-25, 9.423e-26, 7.455e-26, 6.566e-26, 5.105e-26, 4.15e-26, 4.228e-26, 3.237e-26,
    2.451e-26, 2.801e-26, 2.534e-26, 1.624e-26, 1.465e-26, 2.078e-26, 1.383e-26, 7.105e-27])
OZONE_TABLE_NM = 360.0 + 10.0 * np.arange(OZONE_CROSS_SECTION_M2.size)


def ozone_cross_section(lam_nm):
    return np.interp(np.asarray(lam_nm, dtype=np.float64), OZONE_TABLE_NM, OZONE_CROSS_SECTION_M2)


def spectral_weights(lam_nm, temp_k):
    """(n, 3) weights that turn a quantity sampled at lam_nm into white-balanced linear Rec. 709: the Sun's own
    spectrum maps to (1, 1, 1). A transmittance T(lam) becomes the RGB of transmitted sunlight relative to the
    unattenuated Sun; a radiance per unit solar irradiance becomes RGB radiance per unit (white) solar irradiance.
    Equal-width bins (Riemann sum). Columns sum to 1. Some weights are negative (the colour matching functions in
    Rec. 709 have negative lobes), so the RGB of a saturated spectrum can go slightly out of gamut; callers clip."""
    lam = np.asarray(lam_nm, dtype=np.float64)
    rgb = cie1931_cmf(lam) @ xyz_to_rec709_matrix().T
    w = rgb * planck(lam, temp_k)[:, None]
    return w / w.sum(0, keepdims=True)


# ---------------- atmosphere model ----------------
class Atmosphere:
    """Coefficients in per-km units, heights in km."""

    def __init__(self, ap):
        self.ap = ap
        self.R = float(ap["planet_radius_km"])
        self.top = float(ap["top_km"])
        self.Rt = self.R + self.top
        self.taper = float(ap["taper_km"])
        self.HR = float(ap["rayleigh_scale_height_km"])
        self.bM = float(ap["mie_scattering_per_m"]) * 1000.0      # wavelength-independent (Angstrom exponent 0)
        self.bMe = self.bM * float(ap["mie_extinction_ratio"])
        self.HM = float(ap["mie_scale_height_km"])
        self.g = float(ap["mie_g"])
        self.Oc = float(ap["ozone_centre_km"])
        self.Ow = float(ap["ozone_half_width_km"])
        bR3 = np.array(ap["rayleigh_scattering_per_m"], dtype=np.float64) * 1000.0
        bO3 = np.array(ap["ozone_absorption_per_m"], dtype=np.float64) * 1000.0
        self.spectral = bool(ap.get("spectral", False))
        if self.spectral:
            # channels are wavelengths: Rayleigh scales as lambda^-4 from the spec's 440 nm coefficient, ozone follows
            # the cross-section table scaled so that 550 nm equals the spec's G coefficient (tests check that the spec's
            # other two values agree with both laws)
            self.lam = np.linspace(SPECTRAL_RANGE_NM[0], SPECTRAL_RANGE_NM[1], int(ap["n_wavelengths"]))
            self.bR = bR3[2] * (REF_RGB_NM[2] / self.lam) ** 4
            self.bO = ozone_cross_section(self.lam) * (bO3[1] / ozone_cross_section(REF_RGB_NM[1]))
            self.W = spectral_weights(self.lam, float(ap["solar_temperature_k"]))
        else:
            # three-channel mode (round 4): the channels ARE R, G, B
            self.lam = np.array(REF_RGB_NM)
            self.bR, self.bO, self.W = bR3, bO3, np.eye(3)
        # background stratospheric aerosol (Junge layer), round 5: Gaussian profile, non-absorbing, its own anisotropy;
        # optical depth at 550 nm and Angstrom exponent from the spec (0 optical depth switches it off)
        self.tS = float(ap.get("strat_aerosol_optical_depth", 0.0))
        self.Sc = float(ap.get("strat_aerosol_centre_km", 20.0))
        self.Sw = float(ap.get("strat_aerosol_width_km", 6.0))
        self.gS = float(ap.get("strat_aerosol_g", 0.7))
        peak = self.tS / (self.Sw * math.sqrt(2.0 * math.pi))                  # per km at 550 nm
        self.bS = peak * (550.0 / self.lam) ** float(ap.get("strat_aerosol_angstrom", 1.5))
        self.ms_on = bool(ap.get("multiple_scattering", False))
        self._lut = None
        self._ms = None

    def taper_fn(self, h):
        x = np.clip((self.top - h) / self.taper, 0.0, 1.0)
        return x * x * (3.0 - 2.0 * x)

    def densities(self, h):
        """h in km (array). Returns (rho_R, rho_M, rho_O), each tapered to zero at the top; h below 0 counts as 0."""
        hc = np.maximum(h, 0.0)
        tp = self.taper_fn(hc)
        rR = np.exp(-hc / self.HR) * tp
        rM = np.exp(-hc / self.HM) * tp
        rO = np.maximum(0.0, 1.0 - np.abs(hc - self.Oc) / self.Ow) * tp
        return rR, rM, rO

    def strat(self, h):
        """Relative density of the stratospheric aerosol layer (1 at its centre), tapered like the others."""
        hc = np.maximum(h, 0.0)
        return np.exp(-0.5 * ((hc - self.Sc) / self.Sw) ** 2) * self.taper_fn(hc)

    def extinction(self, h):
        """Extinction per km for every channel (wavelength, or R G B in three-channel mode), shape h.shape + (C,)."""
        rR, rM, rO = self.densities(h)
        return (rR[..., None] * self.bR + (rM * self.bMe)[..., None] + rO[..., None] * self.bO
                + self.strat(h)[..., None] * self.bS)

    # ---- sunlight transmittance table ----
    def lut(self):
        if self._lut is None:
            self._lut = self._build_lut(int(self.ap["lut_r"]), int(self.ap["lut_mu"]), int(self.ap["lut_samples"]))
        return self._lut

    def _mu_h(self, r):
        return -np.sqrt(np.clip(1.0 - (self.R / r) ** 2, 0.0, 1.0))

    def _build_lut(self, nr, nmu, ns):
        y = np.linspace(0.0, 1.0, nr)
        r = self.R + self.top * y * y                        # denser rows near the ground
        x = np.linspace(0.0, 1.0, nmu)
        tau = np.zeros((nr, nmu, self.lam.size))
        k = np.arange(ns + 1) / ns
        e = k * k                                            # quadratic step edges, dense at the start point
        mid = 0.5 * (e[1:] + e[:-1]); w = e[1:] - e[:-1]
        for i in range(nr):
            mh = self._mu_h(r[i])
            mu = mh + (1.0 - mh) * x * x                     # denser columns near the horizon
            d = -r[i] * mu + np.sqrt(np.maximum(r[i] ** 2 * (mu ** 2 - 1.0) + self.Rt ** 2, 0.0))
            s = d[:, None] * mid[None, :]
            h = np.sqrt(r[i] ** 2 + s * s + 2.0 * r[i] * mu[:, None] * s) - self.R
            tau[i] = np.einsum('mkc,mk->mc', self.extinction(h), d[:, None] * w[None, :])
        return tau

    def sun_transmittance(self, r, mu):
        """RGB transmittance of sunlight to a point at radius r (km) whose Sun direction makes cos mu with the local
        vertical; zero where the Sun is below the planet's horizon (shadow). Bilinear in the table."""
        tau = self.lut()
        nr, nmu, _ = tau.shape
        r = np.asarray(r, dtype=np.float64); mu = np.asarray(mu, dtype=np.float64)
        rc = np.clip(r, self.R, self.Rt)
        mh = self._mu_h(rc)
        shadow = mu < mh
        y = np.sqrt(np.clip((rc - self.R) / self.top, 0.0, 1.0)) * (nr - 1)
        x = np.sqrt(np.clip((mu - mh) / (1.0 - mh), 0.0, 1.0)) * (nmu - 1)
        y0 = np.clip(np.floor(y).astype(np.int64), 0, nr - 2); x0 = np.clip(np.floor(x).astype(np.int64), 0, nmu - 2)
        fy = (y - y0)[..., None]; fx = (x - x0)[..., None]
        t = (tau[y0, x0] * (1 - fy) * (1 - fx) + tau[y0 + 1, x0] * fy * (1 - fx)
             + tau[y0, x0 + 1] * (1 - fy) * fx + tau[y0 + 1, x0 + 1] * fy * fx)
        out = np.exp(-t)
        out[shadow] = 0.0
        return out

    def phase_r(self, nu):
        return 3.0 / (16.0 * math.pi) * (1.0 + nu * nu)

    def phase_m(self, nu, g=None):
        g = self.g if g is None else g
        return (3.0 / (8.0 * math.pi) * (1.0 - g * g) * (1.0 + nu * nu)
                / ((2.0 + g * g) * np.power(1.0 + g * g - 2.0 * g * nu, 1.5)))

    # ---- conversion to linear Rec. 709 ----
    def to_rgb(self, x):
        """Radiance per unit solar irradiance (channels) -> white-balanced linear Rec. 709, negatives clipped."""
        return np.maximum(x @ self.W, 0.0)

    def to_rgb_t(self, x):
        """Transmittance (channels) -> RGB of transmitted sunlight relative to the white Sun, clipped to [0, 1]."""
        return np.clip(x @ self.W, 0.0, 1.0)

    # ---- view rays ----
    def _march(self, o, d, n_view, r_ground=1.0):
        """Sample points of each ray inside the atmosphere. o (3,), d (n, 3) in the scaled frame (surface = unit
        sphere; t in equatorial radii). Returns None when no ray enters the atmosphere, else a dict with idx (rays
        inside), p (m, k, 3), rr, h (km), ds (km), dtau (m, k, C), tv (transmittance from o to each sample), Ttot,
        g_hit, tg, dn (unit directions), rR, rM."""
        R, Rt = self.R, self.Rt
        rt = Rt / R
        a = np.einsum('ij,ij->i', d, d)
        b = d @ o
        c0 = float(o @ o)
        disc_t = b * b - a * (c0 - rt * rt)
        inside = disc_t > 0
        if not inside.any():
            return None
        idx = np.nonzero(inside)[0]
        a_, b_ = a[idx], b[idx]
        sq = np.sqrt(disc_t[idx])
        t_in = np.maximum((-b_ - sq) / a_, 0.0)
        t_out = (-b_ + sq) / a_
        disc_g = b_ * b_ - a_ * (c0 - r_ground * r_ground)    # r_ground > 1: the ray ends on the cloud shell
        tg = np.where(disc_g >= 0, (-b_ - np.sqrt(np.maximum(disc_g, 0.0))) / a_, np.inf)
        g_hit = (disc_g >= 0) & (tg > 0)
        t1 = np.where(g_hit, tg, t_out)
        valid = t1 > t_in
        t0 = t_in
        tc = -b_ / a_
        tm = np.clip(tc, t0, t1)
        L = np.maximum(t1 - t0, 1e-12)
        um = (tm - t0) / L
        k = np.arange(n_view + 1) / n_view
        U = k[None, :]
        umc = um[:, None]
        left = U <= umc
        with np.errstate(divide='ignore', invalid='ignore'):
            tl = tm[:, None] - (tm - t0)[:, None] * np.where(umc > 0, ((umc - U) / umc) ** 2, 0.0)
            tr = tm[:, None] + (t1 - tm)[:, None] * np.where(umc < 1, ((U - umc) / (1.0 - umc)) ** 2, 0.0)
        edges = np.where(left, tl, tr)
        edges[:, 0] = t0; edges[:, -1] = t1
        mid = 0.5 * (edges[:, 1:] + edges[:, :-1])
        ds = (edges[:, 1:] - edges[:, :-1]) * R                # km (t is in equatorial radii)
        ds = np.where(valid[:, None], ds, 0.0)
        dd = d[idx]
        p = o[None, None, :] + mid[..., None] * dd[:, None, :]  # scaled frame
        rr = np.linalg.norm(p, axis=-1)
        h = (rr - 1.0) * R
        dtau = self.extinction(h) * ds[..., None]              # (m, k, C)
        cum = np.cumsum(dtau, axis=1)
        tv = np.exp(-(cum - 0.5 * dtau))
        rR, rM, _ = self.densities(h)
        return {"idx": idx, "p": p, "rr": rr, "h": h, "ds": ds, "tv": tv, "Ttot": np.exp(-cum[:, -1]),
                "g_hit": g_hit, "tg": tg, "dn": dd / np.linalg.norm(dd, axis=1, keepdims=True), "rR": rR, "rM": rM,
                "rS": self.strat(h)}

    def scattering(self, rR, rM, rS):
        """Scattering coefficient per km (Rayleigh + Mie + stratospheric aerosol), shape rR.shape + (C,)."""
        return rR[..., None] * self.bR + (rM * self.bM)[..., None] + rS[..., None] * self.bS

    def integrate_ch(self, o, d, s, e_sun, n_view, ms=True, r_ground=1.0):
        """Per-channel T, S, Ts (n, C), hit (n,), mus (n,). S includes the multiple-scattering term when the pass
        has multiple_scattering on (and ms is True)."""
        n = d.shape[0]
        C = self.lam.size
        T = np.ones((n, C)); S = np.zeros((n, C)); Ts = np.ones((n, C)); hit = np.zeros(n, dtype=bool)
        mus = np.full(n, np.nan)
        mk = self._march(o, d, n_view, r_ground)
        if mk is None:
            return T, S, Ts, hit, mus
        idx, p, rr, h, ds, tv = mk["idx"], mk["p"], mk["rr"], mk["h"], mk["ds"], mk["tv"]
        mu_s = (p @ s) / rr
        tsun = self.sun_transmittance(rr * self.R, mu_s)
        nu = mk["dn"] @ s                                      # cos of the scattering angle (view direction vs Sun)
        rR, rM, rS = mk["rR"], mk["rM"], mk["rS"]
        inc = tsun * (rR[..., None] * self.bR * self.phase_r(nu)[:, None, None]
                      + (rM * self.bM)[..., None] * self.phase_m(nu)[:, None, None]
                      + rS[..., None] * self.bS * self.phase_m(nu, self.gS)[:, None, None])
        if ms and self.ms_on:
            inc = inc + self.ms_lookup(h, mu_s) * self.scattering(rR, rM, rS)
        S[idx] = e_sun * np.einsum('mkc,mk->mc', tv * inc, ds)
        T[idx] = mk["Ttot"]
        g_hit, tg = mk["g_hit"], mk["tg"]
        gi = idx[g_hit]
        if gi.size:
            pg = o[None, :] + tg[g_hit][:, None] * d[gi]
            rg = np.linalg.norm(pg, axis=1)
            mus[gi] = (pg @ s) / rg
            Ts[gi] = self.sun_transmittance(np.full(gi.size, self.R * r_ground), mus[gi])
            hit[gi] = True
        return T, S, Ts, hit, mus

    def integrate(self, o, d, s, e_sun, n_view, ms=True, r_ground=1.0):
        """As integrate_ch, converted to linear Rec. 709 (white-balanced; identity in three-channel mode).
        o: (3,) camera position, d: (n,3) ray directions, s: (3,) unit Sun direction, all in the planet's scaled
        frame where the surface is the unit sphere. Returns T (n,3), S (n,3), Ts (n,3), hit (n,) and mus (n,), the
        cosine of the Sun's zenith angle at the ground point (nan where the ray does not hit the ground)."""
        T, S, Ts, hit, mus = self.integrate_ch(o, d, s, e_sun, n_view, ms=ms, r_ground=r_ground)
        return self.to_rgb_t(T), self.to_rgb(S), self.to_rgb_t(Ts), hit, mus

    # ---- multiple scattering (Hillaire 2020) ----
    def ms_table(self):
        """Multiple-scattering table Psi(h, mu_s) per channel, after Hillaire 2020, "A Scalable and Production Ready
        Sky and Atmosphere Rendering Technique" (EGSR), section 5.5. At a point x (altitude h, Sun zenith cosine mu_s):
          L2  = mean over ms_dirs directions w of  L'(x, w),  L' = int T(x,y) sigma_s(y) Ts(y) p_u dt
                + T(x, ground) Ts(ground) max(mu_ground, 0) ground_albedo / pi   (second order, isotropic phase p_u)
          fms = mean over w of int T(x,y) sigma_s(y) dt                         (fraction re-scattered)
          Psi = L2 / (1 - fms)                                                   (sum of all higher orders)
        and a view sample adds sigma_s(y) Psi(h(y), mu_s(y)). Left out (as in the paper): the higher orders are
        isotropic (no Rayleigh/Mie phase beyond the second order), the light at every point of the neighbourhood is
        taken as the light at x (fms uses x's surroundings, not each scattering point's), no dependence on the Sun's
        azimuth relative to the view, a uniform Lambert ground (albedo ms_ground_albedo) with no clouds."""
        if self._ms is not None:
            return self._ms
        ap = self.ap
        nr, nmu, ndir = int(ap["ms_lut_r"]), int(ap["ms_lut_mu"]), int(ap["ms_dirs"])
        alb = float(ap["ms_ground_albedo"])
        nph = 8
        nth = max(2, ndir // nph)
        ct = -1.0 + (np.arange(nth) + 0.5) * 2.0 / nth
        ph = (np.arange(nph) + 0.5) / nph * 2.0 * math.pi
        CT, PH = np.meshgrid(ct, ph, indexing="ij")
        st = np.sqrt(1.0 - CT ** 2)
        D = np.stack([st * np.cos(PH), st * np.sin(PH), CT], -1).reshape(-1, 3)
        nd = D.shape[0]
        y = np.linspace(0.0, 1.0, nr)
        hs = np.minimum(self.top * y * y, self.top - 1e-3)
        mus = np.linspace(-1.0, 1.0, nmu)
        psi = np.zeros((nr, nmu, self.lam.size))
        pu = 1.0 / (4.0 * math.pi)
        nv = int(ap["view_samples"])
        for i, hk in enumerate(hs):
            o = np.array([0.0, 0.0, 1.0 + hk / self.R])
            mk = self._march(o, D, nv)
            sig = self.scattering(mk["rR"], mk["rM"], mk["rS"])
            w = mk["tv"] * sig * mk["ds"][..., None]               # (m, k, C)
            fms = w.sum(axis=(0, 1)) / nd
            p, rr = mk["p"], mk["rr"]
            gsel = mk["g_hit"]
            pg = o[None, :] + mk["tg"][gsel][:, None] * D[mk["idx"][gsel]]
            pg /= np.linalg.norm(pg, axis=1, keepdims=True)
            for j, mu in enumerate(mus):
                s = np.array([math.sqrt(max(0.0, 1.0 - mu * mu)), 0.0, mu])
                tsun = self.sun_transmittance(rr * self.R, (p @ s) / rr)
                L = pu * np.einsum('mkc,mkc->c', w, tsun)
                if gsel.any():
                    mug = pg @ s
                    Lg = (mk["Ttot"][gsel] * self.sun_transmittance(np.full(mug.size, self.R), mug)
                          * (np.maximum(mug, 0.0) * alb / math.pi)[:, None])
                    L = L + Lg.sum(0)
                psi[i, j] = (L / nd) / (1.0 - fms)
        # cut-off: entries below 1e-6 of the table maximum (20 stops down: light that crossed an optical depth above
        # about 14, the Sun far below the horizon) are set to exactly zero, so the planet's shadow stays dark
        psi[psi < 1e-6 * psi.max()] = 0.0
        self._ms = (hs, mus, psi)
        return self._ms

    def ms_lookup(self, h, mu):
        """Bilinear lookup of Psi at altitude h (km) and Sun zenith cosine mu; shape h.shape + (C,)."""
        _, mus, psi = self.ms_table()
        nr, nmu, _ = psi.shape
        y = np.sqrt(np.clip(np.asarray(h, dtype=np.float64) / self.top, 0.0, 1.0)) * (nr - 1)
        x = (np.clip(np.asarray(mu, dtype=np.float64), -1.0, 1.0) + 1.0) * 0.5 * (nmu - 1)
        y0 = np.clip(np.floor(y).astype(np.int64), 0, nr - 2); x0 = np.clip(np.floor(x).astype(np.int64), 0, nmu - 2)
        fy = (y - y0)[..., None]; fx = (x - x0)[..., None]
        return (psi[y0, x0] * (1 - fy) * (1 - fx) + psi[y0 + 1, x0] * fy * (1 - fx)
                + psi[y0, x0 + 1] * (1 - fy) * fx + psi[y0 + 1, x0 + 1] * fy * fx)

    # ---- first-order sky irradiance on the ground ----
    def sky_irradiance(self, mu_s):
        """RGB irradiance on a horizontal surface at sea level from the sky, per unit solar irradiance, for Sun
        zenith cosine mu_s (array). Table over mu_s in [-0.4, 1] (the sky stays lit for a while after sunset),
        hemisphere integral with 24 zenith x 32 azimuth directions (Bruneton and Neyret 2008, the irradiance table).
        First order in round 4; from round 5 the sky radiance includes the multiple-scattering term when it is on,
        so this is the total sky light (still without light reflected by clouds)."""
        if getattr(self, "_sky", None) is None:
            mu_t = np.linspace(-0.4, 1.0, 71)
            n_th, n_ph = 24, 32
            cz = (np.arange(n_th) + 0.5) / n_th                     # cos zenith, uniform: d omega = d cz d phi
            ph = (np.arange(n_ph) + 0.5) / n_ph * 2 * math.pi
            CZ, PH = np.meshgrid(cz, ph, indexing="ij")
            sz = np.sqrt(1 - CZ ** 2)
            d = np.stack([sz * np.cos(PH), sz * np.sin(PH), CZ], -1).reshape(-1, 3)
            o = np.array([0.0, 0.0, 1.0 + 1e-6])
            w = (CZ * (1.0 / n_th) * (2 * math.pi / n_ph)).reshape(-1)
            tab = np.zeros((mu_t.size, 3))
            for i, m in enumerate(mu_t):
                sun = np.array([math.sqrt(max(0.0, 1 - m * m)), 0.0, m])
                _, S_, _, _, _ = self.integrate_ch(o, d, sun, 1.0, int(self.ap["view_samples"]))
                tab[i] = self.to_rgb((S_ * w[:, None]).sum(0))
            self._sky = (mu_t, tab)
        mu_t, tab = self._sky
        mu_s = np.asarray(mu_s, dtype=np.float64)
        return np.stack([np.interp(mu_s, mu_t, tab[:, c], left=0.0) for c in range(3)], -1)


# ---------------- geometry from the shot spec ----------------
def scaled_frame(v, t=0.0):
    """3x3 map world -> planet-local frame with z scaled by 1/(1 - f), so the WGS 84 surface is the unit sphere."""
    Rm = np.array(ES.planet_matrix(v, t), dtype=np.float64)
    Sm = np.diag([1.0, 1.0, 1.0 / ES.wgs84_scale_z(v["flattening"])])
    return Sm @ Rm.T


def pixel_dirs(v, xs, ys):
    """World unit view directions for pixel coordinates xs, ys (pixel units from the top-left corner; a pixel
    centre is +0.5). Blender's camera with sensor fit AUTO: the sensor width spans the larger image side."""
    c = v["camera"]; r = v["render"]
    W, H = r["width"], r["height"]
    B = np.array(ES.camera_basis(c), dtype=np.float64)       # columns: right, up, backward
    right, up, back = B[:, 0], B[:, 1], B[:, 2]
    span = c["sensor_mm"] / c["lens_mm"]
    scale = span / max(W, H)
    px = (xs - W / 2.0) * scale
    py = (H / 2.0 - ys) * scale
    d = px[..., None] * right + py[..., None] * up - back
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


class CloudCover:
    """The cloud layer's coverage alpha, reproduced in numpy from the same NASA cloud map and the same formula as the
    Cycles cloud shader in earth_scene.py (greyscale -> ^gamma -> map range contrast_lo..contrast_hi -> alpha = opacity x c, or
    the optical-depth form 1 - exp(-density x c) when density > 0; earth_spec.cloud_alpha_from_grey is the scalar form), so the pass can end a cloud-covered ray at the shell and light the cloud there.
    The procedural detail noise cannot be reproduced, so clouds_in_pass needs detail_strength 0 (spec check)."""

    def __init__(self, v, data_dir):
        from PIL import Image
        path = os.path.join(data_dir, ES.DATA_FILES[v["maps"]["clouds"]])
        im = Image.open(path)
        a = np.asarray(im.convert("RGB"), dtype=np.float64) / 255.0
        self.img = a @ np.array([0.2126, 0.7152, 0.0722])     # Blender RGB to BW (Rec. 709 weights)
        self.c = v["clouds"]

    def alpha(self, q):
        """q: (n, 3) points in the cloud object's local frame (unscaled), any radius."""
        qn = q / np.linalg.norm(q, axis=1, keepdims=True)
        u = np.arctan2(qn[:, 1], qn[:, 0]) / (2 * math.pi) + 0.5
        vv = np.arcsin(np.clip(qn[:, 2], -1, 1)) / math.pi + 0.5
        Hh, Ww = self.img.shape
        x = u * Ww - 0.5
        y = (1.0 - vv) * Hh - 0.5                              # image rows run top to bottom, Blender's v bottom to top
        x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64)
        fx = x - x0; fy = y - y0
        if self.c.get("interpolation", "linear") == "catmull_rom":
            def wts(f):
                f2, f3 = f * f, f * f * f
                return [(-0.5 * f3 + f2 - 0.5 * f), (1.5 * f3 - 2.5 * f2 + 1.0), (-1.5 * f3 + 2.0 * f2 + 0.5 * f),
                        (0.5 * f3 - 0.5 * f2)]
            wx, wy = wts(fx), wts(fy)
            g = 0.0
            for j in range(4):
                ya = np.clip(y0 + j - 1, 0, Hh - 1)
                row = 0.0
                for i in range(4):
                    row = row + wx[i] * self.img[ya, (x0 + i - 1) % Ww]
                g = g + wy[j] * row
            g = np.clip(g, 0.0, 1.0)                           # no overshoot past the map's own range
        else:
            xa, xb = x0 % Ww, (x0 + 1) % Ww                    # REPEAT
            ya, yb = np.clip(y0, 0, Hh - 1), np.clip(y0 + 1, 0, Hh - 1)
            g = (self.img[ya, xa] * (1 - fx) * (1 - fy) + self.img[ya, xb] * fx * (1 - fy)
                 + self.img[yb, xa] * (1 - fx) * fy + self.img[yb, xb] * fx * fy)
        c = self.c
        g = np.power(np.maximum(g, 0.0), c["gamma"])
        r = np.clip((g - c["contrast_lo"]) / (c["contrast_hi"] - c["contrast_lo"]), 0.0, 1.0)
        if c.get("fade_north_deg"):         # round 8 part 2 (PL-13): cover ramped to zero toward the pole, as the shader
            r = r * ES.cloud_fade_north(np.degrees(np.arcsin(np.clip(qn[:, 2], -1, 1))), c)
        if c["density"] > 0:
            return 1.0 - np.exp(-c["density"] * r)
        return r * c["opacity"]


def use_sky_tables_early(ap):
    return bool(ap["sky_irradiance"])


def night_mask(mus):
    """1 on the night side, 0 on the day side: smoothstep from Sun zenith cosine 0.05 (day) to -0.10 (night)."""
    x = np.clip((0.05 - mus) / 0.15, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def compute(v, frame=1, rows_per_chunk=None, log=None, data_dir=None, cache_tables=None):
    """Return dict of (H, W, 3) arrays T, S, Ts, sky (Lambert factor of sky light plus the stated night-side floor),
    coverage (H, W) of the ground and cloud_alpha (H, W) for the spec's view."""
    ap = v["atmosphere_pass"]
    if ap is None:
        raise ES.SpecError("spec has no atmosphere_pass")
    if v.get("limb_atmosphere"):              # round 8 dispatch: the limb views select the spectral multiple-scattering limb model
        import limb_atmosphere as LA
        atm = LA.atmosphere(v, data_dir)
    else:
        use_tables = CACHE_TABLES if cache_tables is None else cache_tables
        atm = _atmosphere(ap, use_tables or bool(ap.get("trace_cache", False)))   # the trace cache keeps the tables too
    atm.lut()
    if atm.ms_on:
        atm.ms_table()
    if use_sky_tables_early(ap):
        atm.sky_irradiance(np.array([0.5]))                       # build the table now so a cache holds it (same values as lazily)
    if rows_per_chunk is None:                                 # keep the per-chunk arrays near the round-4 size
        rows_per_chunk = max(1, (24 * 3) // atm.lam.size)
    t = ES.frame_time_s(v, frame)
    M = scaled_frame(v, t)
    tcache = bool(ap.get("trace_cache", False))
    R_spin = np.eye(3)
    if tcache:
        # Round 8 part 2: trace in the planet's spin-free frame. The spin is a rotation about the local polar axis, which
        # commutes with the WGS 84 z scale, so M = Rz(-psi) M0 and the atmosphere (symmetric about that axis) is the same
        # problem in M0 for every frame; only the cloud lookup carries the spin (R_spin below).
        psi = ES.initial_spin_offset_rad(v) + math.radians(ES.spin_angle_deg(v["spin"]["rate_deg_per_s"], t))
        R_spin = np.array(ES.rot_z(psi), dtype=np.float64).T
        A = np.array(ES.axis_matrix(v["axis"]), dtype=np.float64)
        M = np.diag([1.0, 1.0, 1.0 / ES.wgs84_scale_z(v["flattening"])]) @ A.T
    o = M @ np.array(v["camera"]["position"], dtype=np.float64)
    s = M @ np.array(v["sun"]["direction"], dtype=np.float64); s /= np.linalg.norm(s)
    e_sun = float(ES.effective_sun_strength(v))
    W, H = v["render"]["width"], v["render"]["height"]
    nv = int(ap["view_samples"])
    use_sky = bool(ap["sky_irradiance"])
    floor = float(ap.get("night_side_floor", 0.0))
    clouds = None
    if ap.get("clouds_in_pass", False) and v["layers"]["clouds"]:
        if data_dir is None:
            raise ValueError("clouds_in_pass needs the data directory (the cloud map)")
        clouds = CloudCover(v, data_dir)
        rc = float(v["clouds"]["shell_radius"])
        # cloud object local frame (unscaled mesh coordinates) from the planet's scaled frame
        Cl = np.array(ES.cloud_matrix(v, t), dtype=np.float64)
        Pl = np.array(ES.planet_matrix(v, t), dtype=np.float64)
        Sm = np.diag([1.0, 1.0, 1.0 / ES.wgs84_scale_z(v["flattening"])])
        to_cloud = Sm @ Cl.T @ Pl @ np.linalg.inv(Sm)          # identity while the clouds turn with the ground
        if tcache:
            to_cloud = to_cloud @ R_spin                        # trace_cache: hit points are in the spin-free frame

    def sky_of(mus_, hit_, floor_scale=1.0):
        """Lambert radiance factor of the sky light (albedo x this = radiance, E_sun x E_sky / pi) plus the STATED
        night-side floor (albedo x night_side_floor on the dark side)."""
        out = np.zeros((mus_.size, 3))
        if hit_.any():
            m = mus_[hit_]
            add = np.zeros((m.size, 3))
            if use_sky:
                add += e_sun * atm.sky_irradiance(m) / math.pi
            if floor > 0:
                add += floor * floor_scale * night_mask(m)[:, None]
            out[hit_] = add
        return out

    dsc = float(ap["disc_inscatter_scale"]); dpw = float(ap["disc_inscatter_power"])
    dlc = float(ap.get("disc_inscatter_limb_cos", 0.0))
    cfs = float(ap.get("night_side_cloud_floor_scale", 1.0))

    def veil_scale(d_, r_):
        """Round 6 (art-directed): in-scatter factor 1 - (1 - scale) x cos^power, cos = view-to-normal at the surface hit
        (radius r_ in equatorial radii); rays that miss the surface keep the full in-scatter (the limb is untouched)."""
        if dsc >= 1.0:
            return None
        a_ = np.einsum('ij,ij->i', d_, d_); bq = d_ @ o; c0 = float(o @ o)
        disc = bq * bq - a_ * (c0 - r_ * r_)
        ok = disc >= 0
        t_ = (-bq - np.sqrt(np.maximum(disc, 0.0))) / a_
        q = o[None, :] + t_[:, None] * d_
        qn = q / np.linalg.norm(q, axis=1, keepdims=True)
        cosv = np.clip(-np.einsum('ij,ij->i', qn, d_) / np.sqrt(a_), 0.0, 1.0)
        if dlc > 0:           # round 7: the full disc scale out to cos = dlc, then a smooth blend to no scale at grazing incidence
            x_ = np.clip(cosv / dlc, 0.0, 1.0)
            w = np.where(ok & (t_ > 0), x_ * x_ * (3.0 - 2.0 * x_), 0.0)
        else:
            w = np.where(ok & (t_ > 0), cosv ** dpw, 0.0)
        return 1.0 - (1.0 - dsc) * w

    def trace_static(dw):
        """The frame-invariant part of a trace for world directions dw: ground integrals, and the cloud shell's integrals
        and hit points (everything but the cloud alpha)."""
        d = dw @ M.T
        Tg, Sg, Tsg, hg, mg = atm.integrate(o, d, s, e_sun, nv)
        vs = veil_scale(d, 1.0)
        if vs is not None:
            Sg = Sg * vs[:, None]
        skg = sky_of(mg, hg)
        if clouds is None:
            return (Tg, Sg, Tsg, skg, hg)
        Tc, Sc, Tsc, hc, mc = atm.integrate(o, d, s, e_sun, nv, r_ground=rc)
        vs = veil_scale(d, rc)
        if vs is not None:
            Sc = Sc * vs[:, None]
        q = np.zeros((0, 3))
        if hc.any():
            a_ = o @ o; bq = d[hc] @ o; aq = np.einsum('ij,ij->i', d[hc], d[hc])
            tq = (-bq - np.sqrt(np.maximum(bq * bq - aq * (a_ - rc * rc), 0.0))) / aq
            q = o[None, :] + tq[:, None] * d[hc]
        skc = sky_of(mc, hc, cfs)
        return (Tg, Sg, Tsg, skg, hg, Tc, Sc, Tsc, skc, hc, q)

    def blend(st):
        """T, S, Ts, sky (n, 3), ground hit (n,), shell hit (n,), cloud alpha (n,) from a static trace and this frame's clouds."""
        Tg, Sg, Tsg, skg, hg = st[:5]
        n = hg.shape[0]
        al = np.zeros(n); sh = np.zeros(n, dtype=bool)
        if clouds is None:
            return Tg, Sg, Tsg, skg, hg, sh, al
        Tc, Sc, Tsc, skc, hc, q = st[5:]
        sh = hc
        if hc.any():
            al[hc] = clouds.alpha(q @ to_cloud.T)
        A = al[:, None]
        return ((1 - A) * Tg + A * Tc, (1 - A) * Sg + A * Sc, (1 - A) * Tsg + A * Tsc, (1 - A) * skg + A * skc,
                hg, sh, al)

    entries = None
    if tcache:
        key = _trace_cache_key(v, ap, o, s, M, e_sun, W, H, rows_per_chunk, clouds is not None)
        hitc = _TRACE_CACHE.get("key") == key
        if not hitc:
            _TRACE_CACHE.clear(); _TRACE_CACHE["key"] = key; _TRACE_CACHE["entries"] = []
        entries = _TRACE_CACHE["entries"]
        if log:
            log(f"trace cache {'hit' if hitc else 'miss'} {key[:12]}")
    calls = [0]

    def trace(dw):
        if entries is None:
            return blend(trace_static(dw))
        i = calls[0]; calls[0] += 1
        if i == len(entries):
            entries.append(trace_static(dw))
        return blend(entries[i])

    T = np.empty((H, W, 3)); S = np.empty((H, W, 3)); Ts = np.empty((H, W, 3)); sky = np.zeros((H, W, 3))
    hit = np.empty((H, W), dtype=bool); shell = np.zeros((H, W), dtype=bool); calpha = np.zeros((H, W))
    xs = np.arange(W) + 0.5
    for y0 in range(0, H, rows_per_chunk):
        y1 = min(H, y0 + rows_per_chunk)
        X, Y = np.meshgrid(xs, np.arange(y0, y1) + 0.5)
        Tc, Sc, Tsc, skc, hc, shc, alc = trace(pixel_dirs(v, X, Y).reshape(-1, 3))
        n = y1 - y0
        T[y0:y1] = Tc.reshape(n, W, 3); S[y0:y1] = Sc.reshape(n, W, 3); Ts[y0:y1] = Tsc.reshape(n, W, 3)
        sky[y0:y1] = skc.reshape(n, W, 3)
        hit[y0:y1] = hc.reshape(n, W); shell[y0:y1] = shc.reshape(n, W); calpha[y0:y1] = alc.reshape(n, W)
    cov = hit.astype(np.float64)
    k = int(ap["edge_supersample"])
    if k > 1:
        edge = np.zeros_like(hit)
        for m_ in (hit, shell):
            edge[:, 1:] |= m_[:, 1:] != m_[:, :-1]; edge[:, :-1] |= m_[:, 1:] != m_[:, :-1]
            edge[1:, :] |= m_[1:, :] != m_[:-1, :]; edge[:-1, :] |= m_[1:, :] != m_[:-1, :]
        ey, ex = np.nonzero(edge)
        if ey.size:
            offs = (np.arange(k) + 0.5) / k
            Ta = np.zeros((ey.size, 3)); Sa = np.zeros((ey.size, 3)); Tsa = np.zeros((ey.size, 3)); ca = np.zeros(ey.size)
            ska = np.zeros((ey.size, 3)); wa = np.zeros(ey.size); ala = np.zeros(ey.size)
            for oy in offs:
                for ox in offs:
                    Tc, Sc, Tsc, skc, hc, shc, alc = trace(pixel_dirs(v, ex + ox, ey + oy))
                    wt = np.maximum(hc.astype(np.float64), alc)  # weight of a surface (ground or cloud) in the sample
                    Ta += Tc; Sa += Sc; ca += hc; wa += wt; ala += alc
                    ska += skc
                    Tsa += Tsc * wt[:, None]
            kk = k * k
            T[ey, ex] = Ta / kk; S[ey, ex] = Sa / kk; cov[ey, ex] = ca / kk; calpha[ey, ex] = ala / kk
            Ts[ey, ex] = np.where(wa[:, None] > 0, Tsa / np.maximum(wa, 1e-12)[:, None], 1.0)
            sky[ey, ex] = ska / kk
        if log:
            log(f"edge pixels supersampled {k}x{k}: {ey.size}")
    return {"T": T, "S": S, "Ts": Ts, "coverage": cov, "sky": sky, "cloud_alpha": calpha}


def composite(combined, emit, res, albedo=None, star_power=1.0):
    """Scene-linear composite of the surface pass with the atmosphere pass:
    (sunlit x Ts + albedo x sky + emission) x T + S. albedo is Cycles' diffuse colour pass; sky the Lambert factor
    of the sky irradiance plus the stated night-side floor (zero when both are off)."""
    sunlit = np.maximum(combined - emit, 0.0)
    surf = sunlit * res["Ts"] + emit
    if albedo is not None and "sky" in res:
        surf = surf + albedo * res["sky"]
    T = res["T"]
    if star_power > 1.0 and "coverage" in res:       # round 7 (ART-DIRECTED): background (star) radiance sees T^power, so air hides it
        c = np.maximum(res["coverage"], res.get("cloud_alpha", 0.0))[..., None]
        T = c * T + (1.0 - c) * T ** star_power
    return surf * T + res["S"]


def lens_blur(img, sigma):
    """ART-DIRECTED lens softness: separable Gaussian, sigma in pixels, edges reflected. 0 leaves the image alone."""
    if sigma <= 0:
        return img
    r = int(math.ceil(3.0 * sigma))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2); k /= k.sum()
    out = img
    for ax in (0, 1):
        pad = [(0, 0)] * img.ndim; pad[ax] = (r, r)
        p = np.pad(out, pad, mode="reflect")
        acc = np.zeros_like(out)
        n = out.shape[ax]
        for i, w in enumerate(k):
            acc += w * np.take(p, np.arange(i, i + n), axis=ax)
        out = acc
    return out


def bloom(img, threshold, strength, size):
    """Deterministic fog glow in linear light: energy above `threshold` spread by three Gaussians (sigma 0.5, 2 and
    8 percent of the image height times 2*size), added with weight `strength`. Art-directed; replaces the Cycles
    compositor Glare for the analytic pipeline so the glow sees the attenuated Sun."""
    if strength <= 0:
        return img
    H, W, _ = img.shape
    bright = np.maximum(img - threshold, 0.0)
    out = np.zeros_like(img)
    fy = np.fft.fftfreq(2 * H)[:, None]; fx = np.fft.fftfreq(2 * W)[None, :]
    pad = np.zeros((2 * H, 2 * W, 3)); pad[:H, :W] = bright
    F = np.fft.fft2(pad, axes=(0, 1))
    for frac, wgt in ((0.005, 0.5), (0.02, 0.3), (0.08, 0.2)):
        sig = max(0.5, frac * H * 2.0 * size)
        G = np.exp(-2.0 * (math.pi * sig) ** 2 * (fx * fx + fy * fy))
        blur = np.real(np.fft.ifft2(F * G[..., None], axes=(0, 1)))
        out += wgt * np.roll(blur, (0, 0), axis=(0, 1))[:H, :W]
    return img + strength * out


# ---------------- file I/O (render venv) ----------------
def read_surface_exr(path):
    """Combined and Emission passes from Blender's multilayer EXR (Blender 5 writes one part per pass)."""
    import OpenEXR
    ch = {}
    with OpenEXR.File(path) as f:
        for part in f.parts:
            for name, c in part.channels.items():
                ch[name] = np.asarray(c.pixels, dtype=np.float64)
    def get(*names):
        for n in names:
            if n in ch:
                return ch[n][..., :3]
        raise KeyError(f"{names} not in {path}: {sorted(ch)}")
    alb = None
    for n in ("ViewLayer.Diffuse Color", "ViewLayer.DiffCol"):
        if n in ch:
            alb = ch[n][..., :3]
    return get("ViewLayer.Combined", "Combined"), get("ViewLayer.Emission", "ViewLayer.Emit", "Emit"), alb


def write_linear_exr(path, img):
    import OpenEXR
    hdr = {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}
    with OpenEXR.File(hdr, {"RGB": img.astype(np.float32)}) as f:
        f.write(path)


def bayer_matrix(n=8):
    """n x n ordered-dither thresholds in (0, 1): ((Bayer index) + 0.5) / n^2. Deterministic."""
    m = np.zeros((1, 1), dtype=np.int64)
    while m.shape[0] < n:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return (m + 0.5) / float(n * n)


def dither_to_8bit(x):
    """x: (H, W, 3) display values 0..1 (after the view transform). Ordered dither at the 8-bit step: floor(255 x + t)
    with the 8 x 8 Bayer threshold t of each pixel. A smooth ramp narrower than one level becomes a fine pattern
    of the two neighbouring levels instead of a hard one-level contour (round 8 part 2, PL-6-2)."""
    H, W = x.shape[:2]
    t = np.tile(bayer_matrix(8), (H // 8 + 1, W // 8 + 1))[:H, :W, None]
    return np.clip(np.floor(np.clip(x, 0.0, 1.0) * 255.0 + t), 0, 255).astype(np.uint8)


_BLUE_NOISE = {}


def blue_noise_matrix(n=64, sigma=1.5, seed=20261218):
    """n x n blue-noise dither thresholds in (0, 1) by Ulichney's void-and-cluster method (1993) on a torus: a seeded
    random 10 % pattern is relaxed (tightest cluster moved to the largest void until stable), its points are ranked by
    removing the tightest cluster first, then the rest are ranked by filling the largest void. Every rank 0..n^2-1 is used
    once; thresholds are (rank + 0.5) / n^2. Deterministic (fixed seed), built once per process (round 12, PL-7 L2)."""
    key = (n, sigma, seed)
    if key in _BLUE_NOISE:
        return _BLUE_NOISE[key]
    d = np.minimum(np.arange(n), n - np.arange(n)).astype(np.float64)
    K = np.exp(-(d[:, None] ** 2 + d[None, :] ** 2) / (2.0 * sigma * sigma))

    def energy(p):
        return np.real(np.fft.ifft2(np.fft.fft2(p) * np.fft.fft2(K)))

    rng = np.random.default_rng(seed)
    pat = np.zeros((n, n), dtype=bool)
    pat.flat[rng.choice(n * n, size=max(1, n * n // 10), replace=False)] = True
    for _ in range(4 * n * n):                       # relax: tightest cluster -> largest void
        e = energy(pat.astype(np.float64))
        c = np.argmax(np.where(pat, e, -np.inf)); pat.flat[c] = False
        e = energy(pat.astype(np.float64))
        vd = np.argmin(np.where(pat, np.inf, e))
        if vd == c:
            pat.flat[c] = True
            break
        pat.flat[vd] = True
    rank = np.zeros(n * n, dtype=np.int64)
    ones = int(pat.sum())
    p = pat.astype(np.float64).ravel(); e = energy(p.reshape(n, n)).ravel()

    def kern_at(i):
        y, x = divmod(i, n)
        return np.roll(np.roll(K, y, 0), x, 1).ravel()

    q = p.copy(); eq = e.copy()
    for r in range(ones - 1, -1, -1):                # phase 1: remove tightest cluster
        c = int(np.argmax(np.where(q > 0, eq, -np.inf)))
        q[c] = 0.0; eq -= kern_at(c); rank[c] = r
    for r in range(ones, n * n):                     # phases 2 and 3: fill the largest void
        vd = int(np.argmin(np.where(p > 0, np.inf, e)))
        p[vd] = 1.0; e += kern_at(vd); rank[vd] = r
    m = ((rank.reshape(n, n) + 0.5) / float(n * n))
    _BLUE_NOISE[key] = m
    return m


def dither_to_8bit_blue(x):
    """As dither_to_8bit, with the 64 x 64 blue-noise threshold (blue_noise_matrix) tiled over the frame: no fixed
    crosshatch to beat under a scaled move (round 12, PL-7 L2). The same threshold for the three channels."""
    H, W = x.shape[:2]
    m = blue_noise_matrix()
    n = m.shape[0]
    t = np.tile(m, (H // n + 1, W // n + 1))[:H, :W, None]
    return np.clip(np.floor(np.clip(x, 0.0, 1.0) * 255.0 + t), 0, 255).astype(np.uint8)


def grade_png(img, path, exposure, look, dither=False, blue=False):
    """Blender colour management: scene-linear Rec.709 float image -> AgX view transform, exposure in stops,
    8-bit sRGB PNG. The same call grades every view. dither: the view transform is written at 16 bits and
    reduced to 8 bits by dither_to_8bit (round 8 part 2)."""
    import bpy
    H, W, _ = img.shape
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = 'sRGB'
    sc.render.image_settings.media_type = 'IMAGE'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '16' if dither else '8'
    im = bpy.data.images.new("atmos_composite", W, H, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Linear Rec.709'
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[..., :3] = img[::-1]                                   # Blender rows start at the bottom
    im.pixels.foreach_set(rgba.ravel())
    out16 = path + ".16bit.png" if dither else path
    im.save_render(out16, scene=sc)
    bpy.data.images.remove(im)
    if dither:
        from PIL import Image
        im2 = bpy.data.images.load(out16)
        im2.colorspace_settings.name = 'Non-Color'               # stored display values, no decode
        px = np.empty(W * H * im2.channels, dtype=np.float32); im2.pixels.foreach_get(px)
        disp = px.reshape(H, W, im2.channels)[::-1, :, :3].astype(np.float64)
        bpy.data.images.remove(im2)
        if blue:                                  # round 12: keep the 16-bit display master, blue-noise 8-bit export
            os.replace(out16, path[:-4] + "_display16.png")
            Image.fromarray(dither_to_8bit_blue(disp), "RGB").save(path)
        else:
            os.remove(out16)
            Image.fromarray(dither_to_8bit(disp), "RGB").save(path)


def finish(v, surface_exr, out_dir, frame=1, log=print, exposure=None, data_dir=None):
    """Atmosphere pass + composite + bloom + grade. Returns (png_path, seconds of the atmosphere pass)."""
    t0 = time.time()
    combined, emit, albedo = read_surface_exr(surface_exr)
    if v["atmosphere_pass"]["sky_irradiance"] and albedo is None:
        raise ValueError(f"{surface_exr}: sky_irradiance needs the diffuse colour pass (re-render the surface pass)")
    H, W = combined.shape[:2]
    if (W, H) != (v["render"]["width"], v["render"]["height"]):      # a test render at another size
        v = {**v, "render": {**v["render"], "width": W, "height": H}}
    res = compute(v, frame, log=log, data_dir=data_dir)
    if v.get("limb_atmosphere"):              # round 8 dispatch: limb composite (stars behind the air, the Sun and its glare)
        import limb_atmosphere as LA
        img, _ = LA.composite(v, combined, emit, albedo, res, log=log)
    else:
        img = composite(combined, emit, res, albedo, float(v["atmosphere_pass"].get("star_ray_extinction_power", 1.0)))
        if v["bloom"]["enabled"]:
            img = bloom(img, v["bloom"]["threshold"], v["bloom"]["strength"], v["bloom"]["size"])
    img = lens_blur(img, float(v["atmosphere_pass"].get("lens_blur_px", 0.0)))
    np.save(os.path.join(out_dir, f"{v['name']}_{frame:04d}_coverage.npy"), res["coverage"].astype(np.float32))
    dt = time.time() - t0
    base = os.path.join(out_dir, f"{v['name']}_{frame:04d}")
    write_linear_exr(base + "_linear.exr", img)
    ex = v["exposure"] if exposure is None else exposure
    la = v.get("limb_atmosphere")
    if la and la["tone_map"] == "max_rgb_shoulder":     # round 8 part 2 (R03): hue- and saturation-keeping tone map, no Blender
        import limb_atmosphere as LA
        from PIL import Image
        Image.fromarray(LA.srgb_8bit(LA.max_rgb_shoulder(img, ex, la)), "RGB").save(base + ".png")
    else:
        grade_png(img, base + ".png", ex, v["look"], dither=bool(v["atmosphere_pass"].get("dither_8bit", False)),
                  blue=bool(v["atmosphere_pass"].get("dither_blue_noise", False)))
    return base + ".png", dt


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("surface_exr"); ap.add_argument("out_dir")
    ap.add_argument("--frame", type=int, default=1)
    ap.add_argument("--data", help="data directory (needed when clouds_in_pass is on)")
    ap.add_argument("--exposure", type=float, help="override the spec's exposure (grading trials only)")
    args = ap.parse_args(argv)
    v = ES.load(args.spec, require_files=False)
    os.makedirs(args.out_dir, exist_ok=True)
    png, dt = finish(v, args.surface_exr, args.out_dir, args.frame, exposure=args.exposure, data_dir=args.data)
    rec = {"frame": args.frame, "atmosphere_seconds": round(dt, 2), "rerun_from": os.path.basename(args.surface_exr)}
    with open(os.path.join(args.out_dir, f"{v['name']}.timing.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(f"WROTE {png} atmosphere {dt:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
