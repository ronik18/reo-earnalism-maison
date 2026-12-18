"""Round 8 limb atmosphere: a spectral, multiply scattering model for the four limb views (R02, R03, PL-7, PL-8) only.

Selected per shot by the spec block `limb_atmosphere` (limb_spec.py); without it the round-4..7 analytic pass in
atmosphere_pass.py runs unchanged (the disc views never carry the block). numpy only in the core, no randomness.

What it adds to the analytic pass (sources and values in README "Earth scene, round 8: limb views"):
  * Spectral: n_wavelengths samples over lambda_min..lambda_max (24 over 380 to 700 nm in the shots), integrated through the
    CIE 1931 2-degree functions to XYZ and to scene-linear Rec. 709, white-balanced on a 5772 K black-body Sun
    (atmosphere_pass.spectral_weights).
  * Rayleigh: the pass's 440 nm sea-level coefficient scaled as lambda^-4, scale height as the pass.
  * Ozone: Gaussian number-density profile (peak ozone_peak_km, sigma ozone_sigma_km) normalised to a column of
    ozone_column_du Dobson units, times the absorption cross-section table (Chappuis band) at each wavelength; in the
    sunlight table, the view rays and the multiple-scattering table alike.
  * Lower aerosol: optical depth aerosol_tau_550 at 550 nm, exponential profile with aerosol_scale_height_km, Angstrom
    exponent aerosol_angstrom (tau ~ lambda^-alpha), single-scattering albedo aerosol_ssa, Cornette-Shanks phase with
    aerosol_g. A thin stratospheric aerosol layer (Gaussian) with its own optical depth and Angstrom exponent.
  * Multiple scattering: Hillaire 2020 isotropic multiple-scattering table, built with THIS model's coefficients and its
    refracted, finite-disc sunlight (the table of atmosphere_pass.Atmosphere.ms_table, inherited).
  * Sunlight with the Sun's finite angular size and first-order refraction: the sunlight that reaches a point is averaged
    over sun_disc_samples chords of the solar disc; each chord is visible when its refracted elevation is above the local
    horizon, and its optical depth is that of the apparent (lifted) ray. Lift = half the grazing bending for the ray's own
    tangent height, growing to the full bending once the ray has crossed its tangent layer; elevations above the horizon get
    Bennett's (1982) fall-off. This gives the soft shadow edge and the light that refraction carries into the geometric
    shadow (the lower air at twilight).
  * The Sun (R02, draw_sun): a disc of the true angular radius, linear limb darkening, behind the air: each sample ray's own
    spectral transmittance colours and dims it (so the base reddens and fades by itself), and refraction displaces each ray
    by the bending of its tangent height (so the disc is flattened). Rays that hit the planet show no Sun.
  * Camera glare (ART-DIRECTED, documented kernel): the Sun layer alone convolved with a Gaussian core plus a Moffat halo, in
    Sun radii; the air band is not bloomed. Stars (PL-8) are multiplied by the view ray's transmittance and by star_gain, and
    faded out where the air is brighter than a stated luminance (a contrast rule, ART-DIRECTED). The round-7 key
    atmosphere_pass.star_ray_extinction_power is not read by this model (the physical transmittance replaces it).
NOT modelled: polarisation; the view rays' own refraction (the limb is not lifted, about 1 km); higher scattering orders
with a non-isotropic phase or a Sun-azimuth dependence (Hillaire's approximation); clouds as volumes (a lit shell); airglow
as emission; regional aerosol types.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atmosphere_pass as AP  # noqa: E402
import earth_spec as ES  # noqa: E402

VERSION = "limb-v8.2"
DU_MOLECULES_M2 = 2.6867e20          # one Dobson unit: 2.6867e20 molecules per m2 (definition)
SUN_RADIUS_RAD = ES.SUN_ANGULAR_RADIUS_RAD
CHORD_BAND_RAD = math.radians(2.0)       # see sun_transmittance


def bennett_refraction_arcmin(elev_deg):
    """Astronomical refraction for an apparent elevation in degrees (Bennett 1982, J. Navigation 35, 255): cot(h + 7.31/(h + 4.4))
    arcminutes; 34.5' at the horizon."""
    h = np.maximum(np.asarray(elev_deg, dtype=np.float64), -1.0)
    return 1.0 / np.tan(np.radians(h + 7.31 / (h + 4.4)))


class LimbAtmosphere(AP.Atmosphere):
    """Coefficients per km per wavelength; heights in km. Inherits the march, the multiple-scattering table, the sky
    irradiance table and the RGB conversion of atmosphere_pass.Atmosphere, with this model's extinction, scattering,
    phase and sunlight."""

    def __init__(self, ap, la):
        super().__init__(ap)
        self.la = la
        lam = np.linspace(la["lambda_min_nm"], la["lambda_max_nm"], la["n_wavelengths"])
        self.lam = lam
        bR440 = float(ap["rayleigh_scattering_per_m"][2]) * 1000.0
        self.bR = bR440 * (AP.REF_RGB_NM[2] / lam) ** 4
        # ozone: n(h) = n0 exp(-(h - zc)^2 / (2 s^2)), column = n0 s sqrt(2 pi) (km -> m) = DU x 2.6867e20
        self.Oc, self.Os = la["ozone_peak_km"], la["ozone_sigma_km"]
        n0 = la["ozone_column_du"] * DU_MOLECULES_M2 / (self.Os * 1000.0 * math.sqrt(2.0 * math.pi))   # per m3
        self.bO = n0 * AP.ozone_cross_section(lam) * 1000.0                                              # per km at the peak
        # lower aerosol: vertical optical depth tau(lambda) = tau550 (550/lambda)^alpha = beta0 H
        self.HM = la["aerosol_scale_height_km"]
        ext = la["aerosol_tau_550"] / self.HM * (550.0 / lam) ** la["aerosol_angstrom"]
        self.bMe = ext
        self.bMs = ext * la["aerosol_ssa"]
        self.g = la["aerosol_g"]
        # stratospheric aerosol, non-absorbing
        self.Sc, self.Sw, self.gS = la["strat_centre_km"], la["strat_sigma_km"], la["strat_g"]
        # round 11 (optional strat_sigma_upper_km): a two-sided Gaussian, strat_sigma_km below the centre and this above it, normalised
        # so the vertical optical depth is still strat_tau_550 (README "Earth scene, round 11"). Absent = the symmetric layer, unchanged.
        self.Su = la.get("strat_sigma_upper_km")
        if self.Su is None:
            self.bS = (la["strat_tau_550"] / (self.Sw * math.sqrt(2.0 * math.pi))) * (550.0 / lam) ** la["strat_angstrom"]
        else:
            self.bS = ((la["strat_tau_550"] / (0.5 * (self.Sw + self.Su) * math.sqrt(2.0 * math.pi)))
                       * (550.0 / lam) ** la["strat_angstrom"])
        self.W = AP.spectral_weights(lam, float(ap["solar_temperature_k"]))
        self.delta0 = la["refraction_bending_rad"]
        self.Hn = la["refraction_scale_height_km"]
        k = la["sun_disc_samples"]
        y = (2.0 * np.arange(k) + 1.0 - k) / k                     # chord centres across the disc, in Sun radii
        self.chord_y = y * SUN_RADIUS_RAD
        w = np.sqrt(np.maximum(1.0 - y * y, 0.0))
        self.chord_w = w / w.sum()
        self.ms_on = True
        self._lut = None
        self._ms = None
        self._sky = None
        # limb structure (optional; README "Earth scene, round 8: limb structure"): thin decks and a forward peak
        dk = la.get("decks") or []
        self.n_decks = len(dk)
        if dk:
            self.dC = np.array([d["centre_km"] for d in dk]); self.dS = np.array([d["sigma_km"] for d in dk])
            # peak extinction per km: vertical optical depth = peak x sigma x sqrt(2 pi)
            self.dBe = np.stack([d["tau_550"] / (d["sigma_km"] * math.sqrt(2.0 * math.pi)) * (550.0 / lam) ** d["angstrom"]
                                 for d in dk])                                        # (decks, C)
            self.dBs = self.dBe * np.array([d["ssa"] for d in dk])[:, None]
            self.dG = [d["g"] for d in dk]
        self.fpk = la.get("forward_peak") or {}

    # ---- limb structure ----
    def deck(self, h):
        """Relative density of each deck (1 at its centre), shape h.shape + (decks,), tapered like the others."""
        hc = np.maximum(h, 0.0)
        return np.exp(-0.5 * ((hc[..., None] - self.dC) / self.dS) ** 2) * self.taper_fn(hc)[..., None]

    def phase_a(self, nu, g, comp):
        """Aerosol / deck phase: Cornette-Shanks(g), plus, when forward_peak names this component, a narrow Henyey-Greenstein
        forward lobe: (1 - w) CS(g) + w HG(g_peak). Both lobes are normalised over the sphere, so the sum is too."""
        p = self.phase_m(nu, g)
        fp = self.fpk.get(comp)
        if not fp or fp["weight"] <= 0:
            return p
        gp, w = fp["g_peak"], fp["weight"]
        hg = (1.0 - gp * gp) / (4.0 * math.pi * np.power(1.0 + gp * gp - 2.0 * gp * np.asarray(nu), 1.5))
        return (1.0 - w) * p + w * hg

    def _march(self, o, d, n_view, r_ground=1.0):
        mk = super()._march(o, d, n_view, r_ground)
        if mk is not None and self.n_decks:
            mk["rS"] = (mk["rS"], self.deck(mk["h"]))     # the decks ride with the stratospheric density (see scattering)
        return mk

    # ---- cloud tops with height (optional `cloud_tops`; README "Earth scene, round 8: limb structure") ----
    def attach_clouds(self, cover, to_cloud):
        """cover: atmosphere_pass.CloudCover (the lane's cloud map and its cover formula); to_cloud: scaled frame -> cloud
        object frame. Attached after the frame-independent tables are built, so those stay cloud-free (as stated)."""
        self.cloud_cover, self.to_cloud = cover, to_cloud

    def top_height(self, q):
        """Cloud-top height (km) over the points q (n, 3; scaled frame, any radius), -inf where the cover is below cover_min.
        Documented curve: top = base + (top_max - base) x ((c - c_min) / (1 - c_min))^power, c the lane's cloud cover."""
        ct = self.la["cloud_tops"]
        c = self.cloud_cover.alpha(q @ self.to_cloud.T)
        x = np.clip((c - ct["cover_min"]) / (1.0 - ct["cover_min"]), 0.0, 1.0)
        z = ct["base_km"] + (ct["top_max_km"] - ct["base_km"]) * np.power(x, ct["cover_power"])
        return np.where(c > ct["cover_min"], z, -np.inf)

    def cloud_hit(self, o, d):
        """First crossing of each ray below the cloud-top surface: t (equatorial radii; inf = none) and the hit points."""
        ct = self.la["cloud_tops"]
        n = d.shape[0]
        thit = np.full(n, np.inf)
        rmax = 1.0 + ct["top_max_km"] / self.R
        a = np.einsum('ij,ij->i', d, d); b = d @ o; c0 = float(o @ o)
        dq = b * b - a * (c0 - rmax * rmax)
        ok = dq > 0
        if not ok.any():
            return thit
        sq = np.sqrt(np.maximum(dq, 0.0))
        ta = np.maximum((-b - sq) / a, 0.0); tb = (-b + sq) / a
        dg = b * b - a * (c0 - 1.0)
        tg = np.where(dg >= 0, (-b - np.sqrt(np.maximum(dg, 0.0))) / a, np.inf)
        tb = np.minimum(tb, np.where(tg > 0, tg, np.inf))
        ok &= tb > ta
        idx = np.nonzero(ok)[0]
        if idx.size == 0:
            return thit
        ta, tb = ta[idx], tb[idx]
        L = (tb - ta) * self.R
        N = int(min(ct["max_steps"], max(2, math.ceil(float(L.max()) / ct["step_km"]))))
        u = np.arange(N + 1) / N
        t = ta[:, None] + (tb - ta)[:, None] * u[None, :]                      # (m, N+1)
        p = o[None, None, :] + t[..., None] * d[idx][:, None, :]
        h = (np.linalg.norm(p, axis=-1) - 1.0) * self.R
        z = self.top_height(p.reshape(-1, 3)).reshape(h.shape)
        f = h - z                                                              # > 0 above the tops
        below = f <= 0
        first = np.argmax(below, axis=1)
        has = below.any(axis=1)
        j = np.clip(first, 1, N)
        f0 = f[np.arange(idx.size), j - 1]; f1 = f[np.arange(idx.size), j]
        with np.errstate(invalid='ignore', divide='ignore'):
            w = np.where(np.isfinite(f0) & np.isfinite(f1) & (f0 > f1), f0 / np.maximum(f0 - f1, 1e-12), 1.0)
        w = np.clip(np.where(first == 0, 0.0, w), 0.0, 1.0)
        tt = t[np.arange(idx.size), j - 1] + w * (t[np.arange(idx.size), j] - t[np.arange(idx.size), j - 1])
        tt = np.where(first == 0, t[:, 0], tt)
        thit[idx[has]] = tt[has]
        return thit

    def cloud_radiance(self, p, s, e_sun):
        """Radiance (per wavelength) leaving cloud-top points p (n, 3) toward the camera: Lambert albedo on the heightfield's own
        normal, lit by the model's refracted, transmitted sunlight (the table) times a self-shadow march toward the Sun over
        the heightfield, plus albedo x the multiple-scattering field Psi as the diffuse (sky) light."""
        ct = self.la["cloud_tops"]
        rr = np.linalg.norm(p, axis=1); up = p / rr[:, None]
        h = (rr - 1.0) * self.R
        mu_s = up @ s
        tsun = self.sun_transmittance(rr * self.R, mu_s)
        # heightfield normal from finite differences over dx km along two tangent directions
        dx = ct["normal_dx_km"] / self.R
        e1 = np.cross(up, np.array([0.0, 0.0, 1.0])); e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-12)
        e2 = np.cross(up, e1)
        z0 = self.top_height(p)
        z1 = self.top_height(p + dx * e1); z2 = self.top_height(p + dx * e2)
        g1 = np.where(np.isfinite(z1), (z1 - z0) / ct["normal_dx_km"], 0.0)
        g2 = np.where(np.isfinite(z2), (z2 - z0) / ct["normal_dx_km"], 0.0)
        nrm = up - g1[:, None] * e1 - g2[:, None] * e2
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        cosi = np.maximum(nrm @ s, 0.0)
        # self-shadow: soft occlusion by the heightfield along the Sun direction
        sh = np.ones(p.shape[0])
        for k in range(1, ct["shadow_steps"] + 1):
            q = p + (k * ct["shadow_step_km"] / self.R) * s[None, :]
            hq = (np.linalg.norm(q, axis=1) - 1.0) * self.R
            zq = self.top_height(q)
            sh *= 1.0 - np.clip((zq - hq) / ct["edge_km"], 0.0, 1.0)
        alb = ct["albedo"]
        direct = tsun * (alb / math.pi * cosi * sh)[:, None]
        amb = alb * self.ms_lookup(h, mu_s)
        return e_sun * (direct + amb)

    def _march_end(self, o, d, n_view, t_end):
        """The base march (same sample placement) for rays that end at t_end (equatorial radii) on a cloud top."""
        R, Rt = self.R, self.Rt
        a = np.einsum('ij,ij->i', d, d); b = d @ o; c0 = float(o @ o)
        sq = np.sqrt(np.maximum(b * b - a * (c0 - (Rt / R) ** 2), 0.0))
        t0 = np.maximum((-b - sq) / a, 0.0)
        t1 = np.maximum(np.minimum(t_end, (-b + sq) / a), t0 + 1e-12)
        tm = np.clip(-b / a, t0, t1)
        Lt = t1 - t0
        um = (tm - t0) / Lt
        U = (np.arange(n_view + 1) / n_view)[None, :]
        umc = um[:, None]
        with np.errstate(divide='ignore', invalid='ignore'):
            tl = tm[:, None] - (tm - t0)[:, None] * np.where(umc > 0, ((umc - U) / umc) ** 2, 0.0)
            tr = tm[:, None] + (t1 - tm)[:, None] * np.where(umc < 1, ((U - umc) / (1.0 - umc)) ** 2, 0.0)
        edges = np.where(U <= umc, tl, tr); edges[:, 0] = t0; edges[:, -1] = t1
        mid = 0.5 * (edges[:, 1:] + edges[:, :-1]); ds = (edges[:, 1:] - edges[:, :-1]) * R
        p = o[None, None, :] + mid[..., None] * d[:, None, :]
        rr = np.linalg.norm(p, axis=-1); h = (rr - 1.0) * R
        dtau = self.extinction(h) * ds[..., None]
        cum = np.cumsum(dtau, axis=1)
        rR, rM, _ = self.densities(h)
        rS = self.strat(h)
        if self.n_decks:
            rS = (rS, self.deck(h))
        return {"idx": np.arange(d.shape[0]), "p": p, "rr": rr, "h": h, "ds": ds, "tv": np.exp(-(cum - 0.5 * dtau)),
                "Ttot": np.exp(-cum[:, -1]), "dn": d / np.linalg.norm(d, axis=1, keepdims=True), "rR": rR, "rM": rM, "rS": rS}

    # ---- profiles ----
    def strat(self, h):
        """Relative density of the stratospheric aerosol layer (1 at its centre). Symmetric (the pass's own) unless
        strat_sigma_upper_km is set: then sigma strat_sigma_km below the centre and strat_sigma_upper_km above it."""
        if self.Su is None:
            return super().strat(h)
        hc = np.maximum(h, 0.0)
        sg = np.where(hc > self.Sc, self.Su, self.Sw)
        return np.exp(-0.5 * ((hc - self.Sc) / sg) ** 2) * self.taper_fn(hc)

    def densities(self, h):
        hc = np.maximum(h, 0.0)
        tp = self.taper_fn(hc)
        rR = np.exp(-hc / self.HR) * tp
        rM = np.exp(-hc / self.HM) * tp
        rO = np.exp(-0.5 * ((hc - self.Oc) / self.Os) ** 2) * tp
        return rR, rM, rO

    def extinction(self, h):
        rR, rM, rO = self.densities(h)
        out = (rR[..., None] * self.bR + rM[..., None] * self.bMe + rO[..., None] * self.bO
               + self.strat(h)[..., None] * self.bS)
        if self.n_decks:
            out = out + self.deck(h) @ self.dBe
        return out

    def scattering(self, rR, rM, rS):
        rL = None
        if isinstance(rS, tuple):                         # (stratospheric density, deck densities) from _march
            rS, rL = rS
        out = rR[..., None] * self.bR + rM[..., None] * self.bMs + rS[..., None] * self.bS
        if rL is not None:
            out = out + rL @ self.dBs
        return out

    def vertical_optical_depth(self, n=4000):
        """Optical depth of the whole column (sea level to top) per wavelength, by the midpoint rule."""
        e = np.linspace(0.0, self.top, n + 1)
        h = 0.5 * (e[1:] + e[:-1])
        return self.extinction(h).sum(0) * (self.top / n)

    # ---- sunlight: finite disc, refraction ----
    def _tau(self, rc, mu_app):
        tau = self.lut()
        nr, nmu, _ = tau.shape
        mh = self._mu_h(rc)
        y = np.sqrt(np.clip((rc - self.R) / self.top, 0.0, 1.0)) * (nr - 1)
        x = np.sqrt(np.clip((mu_app - mh) / (1.0 - mh), 0.0, 1.0)) * (nmu - 1)
        y0 = np.clip(np.floor(y).astype(np.int64), 0, nr - 2); x0 = np.clip(np.floor(x).astype(np.int64), 0, nmu - 2)
        fy = (y - y0)[..., None]; fx = (x - x0)[..., None]
        return (tau[y0, x0] * (1 - fy) * (1 - fx) + tau[y0 + 1, x0] * fy * (1 - fx)
                + tau[y0, x0 + 1] * (1 - fy) * fx + tau[y0 + 1, x0 + 1] * fy * fx)

    def refraction_lift(self, h, elev, ht):
        """Lift (rad) of the apparent Sun for a point at height h (km), geometric elevation elev above its own horizon
        direction (rad), whose sunward ray has tangent height ht (km; = h when the ray rises)."""
        htc = np.maximum(ht, 0.0)
        grazing = 0.5 * self.delta0 * np.exp(-htc / self.Hn) * (2.0 - np.exp(-np.maximum(h - htc, 0.0) / self.Hn))
        fall = bennett_refraction_arcmin(np.degrees(np.maximum(elev, 0.0))) / bennett_refraction_arcmin(0.0)
        return grazing * np.where(elev > 0.0, fall, 1.0)

    def sun_transmittance(self, r, mu):
        r = np.asarray(r, dtype=np.float64); mu = np.clip(np.asarray(mu, dtype=np.float64), -1.0, 1.0)
        rc = np.clip(r, self.R, self.Rt)
        h = rc - self.R
        mh = self._mu_h(rc)
        a_h = np.arcsin(mh)                                     # elevation of the geometric horizon (dip, <= 0)
        a_s = np.arcsin(mu)
        elev = a_s - a_h
        ht = np.where(mu < 0.0, rc * np.sqrt(np.maximum(1.0 - mu * mu, 0.0)) - self.R, h)
        lift = self.refraction_lift(h, elev, ht)
        e_app = elev + lift
        out = np.zeros(r.shape + (self.lam.size,))
        reach = SUN_RADIUS_RAD
        # one ray through the disc centre only where the whole disc is more than CHORD_BAND_RAD above the horizon; below that the
        # chord average (the transmittance changes fast across the disc there), so the two branches meet without a step
        full = e_app > reach + CHORD_BAND_RAD
        if full.any():
            mu_a = np.sin(a_h[full] + e_app[full])
            out[full] = np.exp(-self._tau(rc[full], mu_a))
        part = (e_app > -reach) & ~full
        if part.any():
            ep, ahp, rcp = e_app[part], a_h[part], rc[part]
            ek = ep[None, :] + self.chord_y[:, None]                 # (chords, points): one table lookup for all chords
            vis = ek > 0.0
            t = np.zeros(ek.shape + (self.lam.size,))
            if vis.any():
                rk = np.broadcast_to(rcp[None, :], ek.shape)
                ak = np.broadcast_to(ahp[None, :], ek.shape)
                t[vis] = np.exp(-self._tau(rk[vis], np.sin(ak[vis] + ek[vis])))
            out[part] = np.einsum('k,kpc->pc', self.chord_w, t)
        return out

    # ---- view rays (per-wavelength aerosol) ----
    def integrate_ch(self, o, d, s, e_sun, n_view, ms=True, r_ground=1.0):
        if getattr(self, "cloud_cover", None) is None or r_ground != 1.0:
            return self._integrate_plain(o, d, s, e_sun, n_view, ms, r_ground)
        # cloud_tops: rays that meet the cloud-top surface end there (opaque cloud, T = 0); the others as before
        thit = self.cloud_hit(o, d)
        hc = np.isfinite(thit)
        T, S, Ts, hit, mus = self._integrate_plain(o, d, s, e_sun, n_view, ms, r_ground) if (~hc).any() else (
            np.ones((d.shape[0], self.lam.size)), np.zeros((d.shape[0], self.lam.size)), np.ones((d.shape[0], self.lam.size)),
            np.zeros(d.shape[0], dtype=bool), np.full(d.shape[0], np.nan))
        if hc.any():
            dc = d[hc]
            mk = self._march_end(o, dc, n_view, thit[hc])
            Sa = e_sun * np.einsum('mkc,mk->mc', mk["tv"] * self._inscatter(mk, s, ms), mk["ds"])
            pc = o[None, :] + thit[hc][:, None] * dc
            S[hc] = Sa + mk["Ttot"] * self.cloud_radiance(pc, s, e_sun)
            T[hc] = 0.0; Ts[hc] = 0.0; hit[hc] = True
            mus[hc] = (pc @ s) / np.linalg.norm(pc, axis=1)
        return T, S, Ts, hit, mus

    def _inscatter(self, mk, s, ms):
        p, rr, h = mk["p"], mk["rr"], mk["h"]
        mu_s = (p @ s) / rr
        tsun = self.sun_transmittance(rr * self.R, mu_s)
        nu = mk["dn"] @ s
        rR, rM, rS = mk["rR"], mk["rM"], mk["rS"]
        rS0 = rS[0] if isinstance(rS, tuple) else rS
        if self.fpk:
            pm, ps = self.phase_a(nu, self.g, "aerosol"), self.phase_a(nu, self.gS, "strat")
        else:
            pm, ps = self.phase_m(nu), self.phase_m(nu, self.gS)
        lit = (rR[..., None] * self.bR * self.phase_r(nu)[:, None, None]
               + rM[..., None] * self.bMs * pm[:, None, None]
               + rS0[..., None] * self.bS * ps[:, None, None])
        if self.n_decks:
            for i in range(self.n_decks):
                lit = lit + rS[1][..., i:i + 1] * self.dBs[i] * self.phase_a(nu, self.dG[i], "decks")[:, None, None]
        inc = tsun * lit
        if ms:
            inc = inc + self.ms_lookup(h, mu_s) * self.scattering(rR, rM, rS)
        return inc

    def _integrate_plain(self, o, d, s, e_sun, n_view, ms=True, r_ground=1.0):
        n = d.shape[0]
        C = self.lam.size
        T = np.ones((n, C)); S = np.zeros((n, C)); Ts = np.ones((n, C)); hit = np.zeros(n, dtype=bool)
        mus = np.full(n, np.nan)
        if r_ground > 1.0:
            # the cloud-shell trace: atmosphere_pass mixes it in with the cloud alpha, which is 0 off the shell, so only rays
            # that end on the shell are integrated (the others return the no-atmosphere values, which carry zero weight)
            a_ = np.einsum('ij,ij->i', d, d); b_ = d @ o
            disc = b_ * b_ - a_ * (float(o @ o) - r_ground * r_ground)
            on = (disc >= 0) & ((-b_ - np.sqrt(np.maximum(disc, 0.0))) / a_ > 0)
            if not on.all():
                if on.any():
                    sub = self.integrate_ch(o, d[on], s, e_sun, n_view, ms=ms, r_ground=r_ground)
                    T[on], S[on], Ts[on], hit[on], mus[on] = sub
                return T, S, Ts, hit, mus
        mk = self._march(o, d, n_view, r_ground)
        if mk is None:
            return T, S, Ts, hit, mus
        idx, ds, tv = mk["idx"], mk["ds"], mk["tv"]
        S[idx] = e_sun * np.einsum('mkc,mk->mc', tv * self._inscatter(mk, s, ms), ds)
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

    # ---- tables on disk ----
    def cache_key(self):
        # the tables are cloud-free (attach_clouds) and do not depend on the Sun's image-only roll-off shape (round 8d key)
        la = {k: x for k, x in self.la.items() if k not in ("cloud_tops", "sun_bloom_across_limb_sigma_sun_radii",
                                                                "glare_core_colour_from_disc", "sun_column",
                                                                "glare_halo_colour_from_disc", "sun_cloud_occlusion")}
        blob = json.dumps({"v": VERSION, "ap": {k: self.ap[k] for k in sorted(self.ap) if k != "dither_blue_noise"}, "la": la}, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:20]

    def load_or_build(self, cache_dir):
        path = None
        if cache_dir and self.la["table_cache"]:
            os.makedirs(cache_dir, exist_ok=True)
            path = os.path.join(cache_dir, f"limb_tables_{self.cache_key()}.npz")
            if os.path.exists(path):
                z = np.load(path)
                self._lut = z["lut"]
                self._ms = (z["ms_h"], z["ms_mu"], z["ms_psi"])
                self._sky = (z["sky_mu"], z["sky_tab"])
                return path, True
        self.lut(); self.ms_table(); self.sky_irradiance(np.array([0.5]))
        if path:
            tmp = path + ".tmp.npz"
            np.savez(tmp, lut=self._lut, ms_h=self._ms[0], ms_mu=self._ms[1], ms_psi=self._ms[2],
                     sky_mu=self._sky[0], sky_tab=self._sky[1])
            os.replace(tmp, path)
        return path, False


_CACHE = {}


def atmosphere(v, data_dir=None):
    """The limb model for a validated spec carrying `limb_atmosphere`, tables built or read from
    <data_dir or EARTH_DATA_DIR>/limb_tables/ (keyed by a hash of every coefficient and the model version)."""
    ap, la = v["atmosphere_pass"], v["limb_atmosphere"]
    key = json.dumps({"ap": ap, "la": la}, sort_keys=True)
    atm = _CACHE.get(key)
    if atm is None:
        atm = LimbAtmosphere(ap, la)
        base = data_dir or os.environ.get("EARTH_DATA_DIR")
        atm.load_or_build(os.path.join(base, "limb_tables") if base else None)
        if la.get("cloud_tops"):
            if not base:
                raise ValueError("cloud_tops needs the data directory (the cloud map)")
            atm.attach_clouds(AP.CloudCover(v, base), cloud_frame(v))
        _CACHE[key] = atm
    return atm


def cloud_frame(v, frame=1):
    """Scaled planet frame -> cloud object frame, as atmosphere_pass.compute builds it (no trace cache: limb shots are stills)."""
    t = ES.frame_time_s(v, frame)
    Cl = np.array(ES.cloud_matrix(v, t), dtype=np.float64)
    Pl = np.array(ES.planet_matrix(v, t), dtype=np.float64)
    Sm = np.diag([1.0, 1.0, 1.0 / ES.wgs84_scale_z(v["flattening"])])
    return Sm @ Cl.T @ Pl @ np.linalg.inv(Sm)


# ---------------- the Sun (behind the air, refracted) ----------------
def _bending(atm, ht):
    return atm.delta0 * np.exp(-np.maximum(ht, 0.0) / atm.Hn)


def sun_geometry(v, atm, xs, ys):
    """For pixel coordinates: (theta / Sun radius, ground-hit mask, scaled-frame directions, camera position o).
    theta is the angle between the Sun's centre and the TRUE direction of the light arriving along the pixel's ray (the
    apparent ray turned toward the planet by the bending of its tangent height)."""
    t = ES.frame_time_s(v, 1)
    M = AP.scaled_frame(v, t)
    Minv = np.linalg.inv(M)
    o = M @ np.array(v["camera"]["position"], dtype=np.float64)
    s_w = np.array(v["sun"]["direction"], dtype=np.float64); s_w /= np.linalg.norm(s_w)
    dw = AP.pixel_dirs(v, xs, ys).reshape(-1, 3)
    d = dw @ M.T
    a = np.einsum('ij,ij->i', d, d)
    tc = -(d @ o) / a
    pt = o[None, :] + tc[:, None] * d
    rt = np.linalg.norm(pt, axis=1)
    ht = (rt - 1.0) * atm.R
    c0 = float(o @ o)
    ground = (tc > 0) & (rt < 1.0)
    ground |= (c0 < 1.0)
    in_air = (tc > 0) & (ht < atm.top)
    delta = np.where(in_air, _bending(atm, ht), 0.0)
    n_w = (pt / rt[:, None]) @ Minv.T
    n_w /= np.linalg.norm(n_w, axis=1, keepdims=True)
    d_true = dw * np.cos(delta)[:, None] - n_w * np.sin(delta)[:, None]
    d_true /= np.linalg.norm(d_true, axis=1, keepdims=True)
    theta = np.arccos(np.clip(d_true @ s_w, -1.0, 1.0)) / SUN_RADIUS_RAD
    return theta, ground, d, o


def sun_layer(v, atm, log=None, ss=4):
    """Scene-linear RGB image of the Sun alone (zeros elsewhere): L = E / Omega x limb darkening x the ray's own
    transmittance, k x k samples per pixel near the disc."""
    W, H = v["render"]["width"], v["render"]["height"]
    img = np.zeros((H, W, 3))
    u = v["limb_atmosphere"]["sun_limb_darkening_u"]
    e_sun = float(ES.effective_sun_strength(v))
    L0 = e_sun / (math.pi * math.sin(SUN_RADIUS_RAD) ** 2) / (1.0 - u / 3.0)    # disc mean = E / Omega
    # candidate pixels: one ray per pixel over the frame, coarse (every 4th pixel), then a box around any hit
    xs = np.arange(0, W, 4) + 0.5; ys = np.arange(0, H, 4) + 0.5
    X, Y = np.meshgrid(xs, ys)
    th, gr, _, _ = sun_geometry(v, atm, X.ravel(), Y.ravel())
    near = (th < 1.0 + 4.0 * 4.0 * AP_pixel_angle(v) / SUN_RADIUS_RAD) & ~gr
    if not near.any():
        return img, 0
    px, py = X.ravel()[near], Y.ravel()[near]
    x0, x1 = int(max(0, px.min() - 8)), int(min(W, px.max() + 8))
    y0, y1 = int(max(0, py.min() - 8)), int(min(H, py.max() + 8))
    offs = (np.arange(ss) + 0.5) / ss
    occl = sun_cloud_occluder(v) if v["limb_atmosphere"].get("sun_cloud_occlusion") else None
    bx, by = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    bx, by = bx.ravel(), by.ravel()
    acc = np.zeros((bx.size, 3))
    o_ = None
    for oy in offs:
        for ox in offs:
            th, gr, d, o_ = sun_geometry(v, atm, bx + ox, by + oy)
            on = (th < 1.0) & ~gr
            if not on.any():
                continue
            mu_c = np.sqrt(np.maximum(1.0 - th[on] ** 2, 0.0))
            ld = 1.0 - u * (1.0 - mu_c)
            T, _, _, _, _ = atm.integrate_ch(o_, d[on], np.array([0.0, 0.0, 1.0]), 0.0, int(v["atmosphere_pass"]["view_samples"]), ms=False)
            add = (L0 * ld)[:, None] * np.maximum(T @ atm.W, 0.0)
            if occl is not None:          # round 12 (optional): the cloud shell crossed by the Sun's own ray
                add = add * occl(o_, d[on], atm)[:, None]
            acc[on] += add
    img[by, bx] = acc / (ss * ss)
    if log:
        log(f"sun layer: box x {x0}..{x1} y {y0}..{y1}, peak {img.max():.1f}")
    return img, int((img.sum(-1) > 0).sum())


def sun_cloud_occluder(v):
    """Round 12 (optional key sun_cloud_occlusion, PL-7 M2): the Sun's light reaches the camera along the pixel's straight ray
    (the ray sun_layer integrates). When that ray's tangent point lies below the cloud shell (clouds.shell_radius) it crosses the
    shell twice, once on the camera's side of the tangent point and once beyond it; the cloud there passes (1 - alpha) of the
    light at each crossing, alpha being the pass's own coverage (atmosphere_pass.CloudCover, the same map and formula that end
    the view rays at the shell elsewhere in the frame). Returns f(o, d, atm) -> transmitted fraction per ray. Needs the data
    directory (EARTH_DATA_DIR) for the cloud map."""
    base = os.environ.get("EARTH_DATA_DIR")
    if not base:
        raise ValueError("sun_cloud_occlusion needs EARTH_DATA_DIR (the cloud map)")
    cc = AP.CloudCover(v, base)
    rc = float(v["clouds"]["shell_radius"])
    to_cloud = cloud_frame(v, 1)

    def f(o, d, atm):
        dn = d / np.linalg.norm(d, axis=1, keepdims=True)
        tc = -(dn @ o)
        pt = o[None, :] + tc[:, None] * dn
        rt = np.linalg.norm(pt, axis=1)
        out = np.ones(dn.shape[0])
        below = (tc > 0) & (rt < rc)
        if below.any():
            half = np.sqrt(rc * rc - rt[below] ** 2)
            for sgn in (-1.0, 1.0):
                q = pt[below] + (sgn * half)[:, None] * dn[below]
                out[below] *= 1.0 - cc.alpha(q @ to_cloud.T)
        return out
    return f


def AP_pixel_angle(v):
    c, r = v["camera"], v["render"]
    return c["sensor_mm"] / c["lens_mm"] / max(r["width"], r["height"])


def glare_kernel_fft(H, W, sun_r_px, la):
    """FFT of the ART-DIRECTED camera glare kernel on a 2H x 2W grid: (1 - wh) Gaussian(sigma = core x Sun radius) +
    wh Moffat(r0 = halo_r0 x Sun radius, beta), each normalised to unit sum, times glare_strength."""
    yy = np.fft.fftfreq(2 * H) * 2 * H
    xx = np.fft.fftfreq(2 * W) * 2 * W
    r2 = yy[:, None] ** 2 + xx[None, :] ** 2
    sg = la["glare_core_sigma_sun_radii"] * sun_r_px
    g = np.exp(-0.5 * r2 / (sg * sg)); g /= g.sum()
    r0 = la["glare_halo_r0_sun_radii"] * sun_r_px
    m = (1.0 + r2 / (r0 * r0)) ** (-la["glare_halo_beta"]); m /= m.sum()
    wh = la["glare_halo_weight"]
    k = la["glare_strength"] * ((1.0 - wh) * g + wh * m)
    return np.fft.rfft2(k)


def glare(sun_img, v):
    la = v["limb_atmosphere"]
    if la["glare_strength"] <= 0 or not sun_img.any():
        return np.zeros_like(sun_img)
    H, W, _ = sun_img.shape
    sun_r_px = SUN_RADIUS_RAD / AP_pixel_angle(v)
    K = glare_kernel_fft(H, W, sun_r_px, la)
    out = np.zeros_like(sun_img)
    for c in range(3):
        pad = np.zeros((2 * H, 2 * W)); pad[:H, :W] = sun_img[..., c]
        out[..., c] = np.fft.irfft2(np.fft.rfft2(pad) * K, s=(2 * H, 2 * W))[:H, :W]
    return np.maximum(out, 0.0)


W709 = np.array([0.2126, 0.7152, 0.0722])


def gaussian_blur_fft(img, sigma):
    """Gaussian blur (sigma in px) of an (H, W, 3) image on a zero-padded grid: energy kept, no wrap. Deterministic."""
    if sigma <= 0:
        return img
    H, W, _ = img.shape
    fy = np.fft.fftfreq(2 * H)[:, None]; fx = np.fft.rfftfreq(2 * W)[None, :]
    G = np.exp(-2.0 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))
    out = np.zeros_like(img)
    for c in range(3):
        pad = np.zeros((2 * H, 2 * W)); pad[:H, :W] = img[..., c]
        out[..., c] = np.fft.irfft2(np.fft.rfft2(pad) * G, s=(2 * H, 2 * W))[:H, :W]
    return np.maximum(out, 0.0)


def anisotropic_blur_fft(img, sigma_along, sigma_across, tangent):
    """Gaussian blur of an (H, W, 3) image with sigma_along px along the unit image vector tangent = (tx, ty) (x right, y down)
    and sigma_across px perpendicular to it; zero-padded grid, energy kept, no wrap. Deterministic."""
    H, W, _ = img.shape
    tx, ty = float(tangent[0]), float(tangent[1])
    fy = np.fft.fftfreq(2 * H)[:, None]; fx = np.fft.rfftfreq(2 * W)[None, :]
    ft = fx * tx + fy * ty
    fn = -fx * ty + fy * tx
    G = np.exp(-2.0 * math.pi ** 2 * (sigma_along ** 2 * ft * ft + sigma_across ** 2 * fn * fn))
    out = np.zeros_like(img)
    for c in range(3):
        pad = np.zeros((2 * H, 2 * W)); pad[:H, :W] = img[..., c]
        out[..., c] = np.fft.irfft2(np.fft.rfft2(pad) * G, s=(2 * H, 2 * W))[:H, :W]
    return np.maximum(out, 0.0)


def limb_tangent_at(v, x, y, h=2.0):
    """Unit image vector (x right, y down) along the planet's limb at pixel (x, y): perpendicular to the image gradient of the
    view ray's closest-approach radius in the spheroid's scaled frame (its level lines run parallel to the limb). Pure
    geometry: the camera, the flattening and the frame time only."""
    t = ES.frame_time_s(v, 1)
    M = AP.scaled_frame(v, t)
    o = M @ np.array(v["camera"]["position"], dtype=np.float64)
    xs = np.array([x + h, x - h, x, x]); ys = np.array([y, y, y + h, y - h])
    d = AP.pixel_dirs(v, xs, ys).reshape(-1, 3) @ M.T
    tc = -(d @ o) / np.einsum('ij,ij->i', d, d)
    rt = np.linalg.norm(o[None, :] + tc[:, None] * d, axis=1)
    gx, gy = (rt[0] - rt[1]) / (2 * h), (rt[2] - rt[3]) / (2 * h)
    n = math.hypot(gx, gy)
    if n == 0.0:
        return np.array([1.0, 0.0])
    tvec = np.array([-gy, gx]) / n
    return tvec if tvec[0] >= 0 else -tvec


def sun_bloom(sun_img, v):
    """ART-DIRECTED narrow roll-off of the Sun layer only: (1 - w) sun + w blur(sun, sigma x Sun radius). Energy kept.
    Round 8d (optional key sun_bloom_across_limb_sigma_sun_radii): the blur is anisotropic, sigma along the local limb tangent at
    the Sun's image (its luminance-weighted centroid) and the stated smaller sigma across it, because forward-scattered sunlight
    comes from the thin limb air seen edge-on. Absent = the isotropic blur, unchanged."""
    la = v["limb_atmosphere"]
    w, sg = la["sun_bloom_weight"], la["sun_bloom_sigma_sun_radii"]
    if w <= 0 or sg <= 0 or not sun_img.any():
        return sun_img
    px_per_r = SUN_RADIUS_RAD / AP_pixel_angle(v)
    across = la.get("sun_bloom_across_limb_sigma_sun_radii")
    if across is None:
        return (1.0 - w) * sun_img + w * gaussian_blur_fft(sun_img, sg * px_per_r)
    lum = sun_img @ W709
    yy, xx = np.nonzero(lum > 0)
    wt = lum[yy, xx]
    cx, cy = float((xx * wt).sum() / wt.sum()) + 0.5, float((yy * wt).sum() / wt.sum()) + 0.5
    tvec = limb_tangent_at(v, cx, cy)
    return (1.0 - w) * sun_img + w * anisotropic_blur_fft(sun_img, sg * px_per_r, across * px_per_r, tvec)


def disc_chromaticity(sun_img):
    """RGB / luminance of the summed light of the whole drawn (refracted) Sun disc."""
    c = sun_img.reshape(-1, 3).sum(0)
    if not c.any():
        return np.ones(3)
    return c / max(float(c @ W709), 1e-30)


def base_chromaticity(sun_img):
    """RGB / luminance of the summed light through the lowest quarter of the Sun's lit rows (the most reddened)."""
    rows = np.nonzero(sun_img.sum(axis=(1, 2)) > 0)[0]
    if rows.size == 0:
        return np.ones(3)
    lo = rows[-max(1, rows.size // 4):]
    c = sun_img[lo].reshape(-1, 3).sum(0)
    return c / max(float(c @ W709), 1e-30)


def recolour(img, chroma):
    """Keep each pixel's luminance, give it the chromaticity chroma (RGB with luminance 1)."""
    return (img @ W709)[..., None] * chroma[None, None, :]


def sun_column_kernel_fft(H, W, sun_r_px, col, tangent):
    """FFT (2H x 2W grid) of the round 8f column kernel: across the local vertical (along the limb tangent t) a Gaussian of sigma
    across_sigma_sun_radii; along the local vertical, downward (toward the planet: the normal (-t_y, t_x), y down) an exponential of
    e-folding length length_sun_radii, and upward a half Gaussian of one Sun radius so the column starts smoothly at the Sun.
    Normalised to unit sum, times strength."""
    tx, ty = float(tangent[0]), float(tangent[1])
    yy = (np.fft.fftfreq(2 * H) * 2 * H)[:, None]
    xx = (np.fft.fftfreq(2 * W) * 2 * W)[None, :]
    u = xx * tx + yy * ty
    w = -xx * ty + yy * tx
    sg = col["across_sigma_sun_radii"] * sun_r_px
    lam = col["length_sun_radii"] * sun_r_px
    down = np.exp(-np.maximum(w, 0.0) / lam)
    up = np.exp(-0.5 * (np.minimum(w, 0.0) / sun_r_px) ** 2)
    k = np.exp(-0.5 * (u / sg) ** 2) * np.where(w >= 0.0, down, up)
    k /= k.sum()
    return np.fft.rfft2(col["strength"] * k)


def sun_column(sun_img, v):
    """Round 8f (optional key sun_column): the sunlight scattered forward in the air along the line of sight below the tangent
    point. Seen from beside the limb, the air between the camera and the planet below the Sun is lit by the Sun from behind; the
    forward-scattered light it sends to the camera comes from a narrow strip under the Sun (the scattering angle grows quickly
    across it) that runs down the local vertical, and it has crossed the most air, so it carries the base rows' reddened colour.
    ART-DIRECTED shape (a convolution of the unscaled Sun layer with an anisotropic kernel, sun_column_kernel_fft), aligned with the
    local vertical through the Sun (the normal to limb_tangent_at at the Sun's luminance centroid). Linear, energy = strength x the
    Sun's energy; returns RGB in the base chromaticity."""
    col = v["limb_atmosphere"].get("sun_column")
    if not col or col["strength"] <= 0 or not sun_img.any():
        return np.zeros_like(sun_img)
    H, W, _ = sun_img.shape
    sun_r_px = SUN_RADIUS_RAD / AP_pixel_angle(v)
    lum = sun_img @ W709
    yy, xx = np.nonzero(lum > 0)
    wt = lum[yy, xx]
    cx, cy = float((xx * wt).sum() / wt.sum()) + 0.5, float((yy * wt).sum() / wt.sum()) + 0.5
    K = sun_column_kernel_fft(H, W, sun_r_px, col, limb_tangent_at(v, cx, cy))
    pad = np.zeros((2 * H, 2 * W)); pad[:H, :W] = lum
    out = np.maximum(np.fft.irfft2(np.fft.rfft2(pad) * K, s=(2 * H, 2 * W))[:H, :W], 0.0)
    chroma = disc_chromaticity(sun_img) if v["limb_atmosphere"].get("glare_halo_colour_from_disc") else base_chromaticity(sun_img)
    return out[..., None] * chroma[None, None, :]


def sun_and_glare(v, sun_img):
    """Round 8 part 2: the drawn Sun (radiance x sun_radiance_scale, then the narrow bloom) plus its glare. The glare is
    computed from the unscaled Sun (glare_strength stays a fraction of the Sun's true energy) and optionally takes the
    chromaticity of the base light. With the round-8 values (scale 1, no bloom, core colour) this is sun_img + glare(sun_img).
    Round 8f: with the optional key sun_column the forward-scattered column (sun_column) is added; absent, nothing changes."""
    la = v["limb_atmosphere"]
    if la.get("sun_column"):
        rest = {k: x for k, x in la.items() if k != "sun_column"}
        return sun_and_glare({**v, "limb_atmosphere": rest}, sun_img) + sun_column(sun_img, v)
    if la.get("glare_core_colour_from_disc") and la["glare_colour_from_base"] and sun_img.any():
        # round 8e (optional): the Gaussian core in the disc's colour, the Moffat halo in the base rows' colour; the two parts
        # are the kernel's own two terms, so their sum is the same light as one glare() call
        s, wh = la["glare_strength"], la["glare_halo_weight"]
        core = glare(sun_img, {**v, "limb_atmosphere": {**la, "glare_strength": s * (1.0 - wh), "glare_halo_weight": 0.0}})
        halo = glare(sun_img, {**v, "limb_atmosphere": {**la, "glare_strength": s * wh, "glare_halo_weight": 1.0}})
        dc = disc_chromaticity(sun_img)
        hc = dc if la.get("glare_halo_colour_from_disc") else base_chromaticity(sun_img)   # round 12 (optional)
        g = recolour(core, dc) + recolour(halo, hc)
        return sun_bloom(sun_img * la["sun_radiance_scale"], v) + g
    g = glare(sun_img, v)
    if la["glare_colour_from_base"] and sun_img.any():
        g = recolour(g, base_chromaticity(sun_img))
    return sun_bloom(sun_img * la["sun_radiance_scale"], v) + g


def max_rgb_shoulder(img, exposure, la):
    """Hue- and saturation-keeping tone map (round 8 part 2, R03): x = img x 2^exposure; the max channel m goes through
    f(m) = white x m^toe / (1 + m^(2 toe))^(1/2) and every channel is scaled by f(m) / m, so channel ratios (hue and
    linear saturation) are kept and nothing passes `white` (0 clipped at 8 bits for white <= 0.955); blue-dominant pixels
    get saturation x tone_blue_saturation about their luminance, rescaled under the same ceiling. Returns linear display
    light 0..1 (the sRGB curve is applied by the caller)."""
    x = np.maximum(img, 0.0) * 2.0 ** exposure
    m = x.max(-1, keepdims=True)
    mk = np.power(m, la["tone_toe"])
    f = la["tone_white"] * mk / np.sqrt(1.0 + mk * mk)
    y = x * np.where(m > 0, f / np.maximum(m, 1e-30), 0.0)
    bs = la["tone_blue_saturation"]
    if bs != 1.0:
        lum = (y @ W709)[..., None]
        w = np.clip(2.0 * (y[..., 2:3] - y[..., 0:1]) / np.maximum(y.max(-1, keepdims=True), 1e-30), 0.0, 1.0)
        z = np.maximum(lum + (y - lum) * (1.0 + (bs - 1.0) * w), 0.0)
        mm = z.max(-1, keepdims=True)
        y = np.where(mm > f, z * f / np.maximum(mm, 1e-30), z)
    return y


def srgb_8bit(y):
    y = np.clip(y, 0.0, 1.0)
    e = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1.0 / 2.4) - 0.055)
    return np.clip(np.floor(e * 255.0 + 0.5), 0, 255).astype(np.uint8)


def star_visibility(S, la):
    """ART-DIRECTED: 1 where the air's luminance is below star_air_lum_lo, 0 above star_air_lum_hi, smoothstep between."""
    lum = S @ np.array([0.2126, 0.7152, 0.0722])
    x = np.clip((la["star_air_lum_hi"] - lum) / (la["star_air_lum_hi"] - la["star_air_lum_lo"]), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def composite(v, combined, emit, albedo, res, log=None):
    """Limb composite in scene-linear light: (sunlit x Ts + albedo x sky + emission) x T + S, where the background (rays
    that miss the planet: stars) is also faded by star_visibility and scaled by star_gain; then the Sun layer and its glare."""
    la = v["limb_atmosphere"]
    sunlit = np.maximum(combined - emit, 0.0)
    surf = sunlit * res["Ts"] + emit
    if albedo is not None:
        alb = albedo
        if la["night_floor_neutral"]:      # PL-7 (round 8 part 2): moonlight stand-in is near-grey, so the floor lights luminance only
            alb = np.repeat((albedo @ W709)[..., None], 3, axis=-1)
        surf = surf + alb * res["sky"]
    cov = np.maximum(res["coverage"], res.get("cloud_alpha", 0.0))[..., None]
    vis = star_visibility(res["S"], la)[..., None]
    img = surf * res["T"] * (cov + (1.0 - cov) * vis * la["star_gain"]) + res["S"]
    sun_img = None
    if la["draw_sun"]:
        atm = atmosphere(v)
        sun_img, n = sun_layer(v, atm, log=log)
        img = img + sun_and_glare(v, sun_img)
    return img, sun_img
