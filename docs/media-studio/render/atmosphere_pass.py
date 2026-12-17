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


# ---------------- atmosphere model ----------------
class Atmosphere:
    """Coefficients in per-km units, heights in km."""

    def __init__(self, ap):
        self.ap = ap
        self.R = float(ap["planet_radius_km"])
        self.top = float(ap["top_km"])
        self.Rt = self.R + self.top
        self.taper = float(ap["taper_km"])
        self.bR = np.array(ap["rayleigh_scattering_per_m"], dtype=np.float64) * 1000.0
        self.HR = float(ap["rayleigh_scale_height_km"])
        self.bM = float(ap["mie_scattering_per_m"]) * 1000.0
        self.bMe = self.bM * float(ap["mie_extinction_ratio"])
        self.HM = float(ap["mie_scale_height_km"])
        self.g = float(ap["mie_g"])
        self.bO = np.array(ap["ozone_absorption_per_m"], dtype=np.float64) * 1000.0
        self.Oc = float(ap["ozone_centre_km"])
        self.Ow = float(ap["ozone_half_width_km"])
        self._lut = None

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

    def extinction(self, h):
        """RGB extinction per km, shape h.shape + (3,)."""
        rR, rM, rO = self.densities(h)
        return rR[..., None] * self.bR + (rM * self.bMe)[..., None] + rO[..., None] * self.bO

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
        tau = np.zeros((nr, nmu, 3))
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

    def phase_m(self, nu):
        g = self.g
        return (3.0 / (8.0 * math.pi) * (1.0 - g * g) * (1.0 + nu * nu)
                / ((2.0 + g * g) * np.power(1.0 + g * g - 2.0 * g * nu, 1.5)))

    # ---- view rays ----
    def integrate(self, o, d, s, e_sun, n_view):
        """o: (3,) camera position, d: (n,3) ray directions, s: (3,) unit Sun direction, all in the planet's scaled
        frame where the surface is the unit sphere; d need not be unit (its length converts t to scaled units, and t
        itself is in world units of one equatorial radius). Returns T (n,3), S (n,3), Ts (n,3), hit (n,) bool and
        mus (n,): cosine of the Sun's zenith angle at the ground point (nan where the ray does not hit the ground)."""
        n = d.shape[0]
        R, Rt = self.R, self.Rt
        rt = Rt / R
        a = np.einsum('ij,ij->i', d, d)
        b = d @ o
        c0 = float(o @ o)
        T = np.ones((n, 3)); S = np.zeros((n, 3)); Ts = np.ones((n, 3)); hit = np.zeros(n, dtype=bool)
        mus = np.full(n, np.nan)
        disc_t = b * b - a * (c0 - rt * rt)
        inside = disc_t > 0
        if not inside.any():
            return T, S, Ts, hit, mus
        idx = np.nonzero(inside)[0]
        a_, b_ = a[idx], b[idx]
        sq = np.sqrt(disc_t[idx])
        t_in = np.maximum((-b_ - sq) / a_, 0.0)
        t_out = (-b_ + sq) / a_
        disc_g = b_ * b_ - a_ * (c0 - 1.0)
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
        ext = self.extinction(h)                               # (m, n_view, 3)
        dtau = ext * ds[..., None]
        cum = np.cumsum(dtau, axis=1) - 0.5 * dtau
        tv = np.exp(-cum)
        mu_s = (p @ s) / rr
        tsun = self.sun_transmittance(rr * R, mu_s)
        dn = dd / np.linalg.norm(dd, axis=1, keepdims=True)
        nu = dn @ s                                            # cos of the scattering angle (view direction vs Sun)
        rR, rM, _ = self.densities(h)
        scat = (rR[..., None] * self.bR * self.phase_r(nu)[:, None, None]
                + (rM * self.bM)[..., None] * self.phase_m(nu)[:, None, None])
        S[idx] = e_sun * np.sum(tv * tsun * scat * ds[..., None], axis=1)
        T[idx] = np.exp(-np.sum(dtau, axis=1))
        gi = idx[g_hit]
        if gi.size:
            pg = o[None, :] + tg[g_hit][:, None] * d[gi]
            rg = np.linalg.norm(pg, axis=1)
            mus[gi] = (pg @ s) / rg
            Ts[gi] = self.sun_transmittance(np.full(gi.size, R), mus[gi])
            hit[gi] = True
        return T, S, Ts, hit, mus

    # ---- first-order sky irradiance on the ground ----
    def sky_irradiance(self, mu_s):
        """RGB irradiance on a horizontal surface at sea level from the single-scattered sky, per unit solar
        irradiance, for Sun zenith cosine mu_s (array). Table over mu_s in [-0.4, 1] (the sky stays lit for a while
        after sunset), hemisphere integral with 24 zenith x 32 azimuth directions (Bruneton and Neyret 2008, the
        irradiance table, first order only)."""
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
                _, S_, _, _, _ = self.integrate(o, d, sun, 1.0, int(self.ap["view_samples"]))
                tab[i] = (S_ * w[:, None]).sum(0)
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


def compute(v, frame=1, rows_per_chunk=24, log=None):
    """Return dict of (H, W, 3) arrays T, S, Ts and coverage (H, W) for the spec's view."""
    ap = v["atmosphere_pass"]
    if ap is None:
        raise ES.SpecError("spec has no atmosphere_pass")
    atm = Atmosphere(ap)
    atm.lut()
    t = ES.frame_time_s(v, frame)
    M = scaled_frame(v, t)
    o = M @ np.array(v["camera"]["position"], dtype=np.float64)
    s = M @ np.array(v["sun"]["direction"], dtype=np.float64); s /= np.linalg.norm(s)
    e_sun = float(v["sun"]["strength"])
    W, H = v["render"]["width"], v["render"]["height"]
    nv = int(ap["view_samples"])
    T = np.empty((H, W, 3)); S = np.empty((H, W, 3)); Ts = np.empty((H, W, 3)); hit = np.empty((H, W), dtype=bool)
    sky = np.zeros((H, W, 3))
    use_sky = bool(ap["sky_irradiance"])
    def sky_of(mus_, hit_):
        """Lambert radiance factor of the sky light: albedo x this = radiance (E_sun x E_sky / pi)."""
        out = np.zeros((mus_.size, 3))
        if use_sky and hit_.any():
            out[hit_] = e_sun * atm.sky_irradiance(mus_[hit_]) / math.pi
        return out
    xs = np.arange(W) + 0.5
    for y0 in range(0, H, rows_per_chunk):
        y1 = min(H, y0 + rows_per_chunk)
        X, Y = np.meshgrid(xs, np.arange(y0, y1) + 0.5)
        dw = pixel_dirs(v, X, Y).reshape(-1, 3)
        Tc, Sc, Tsc, hc, mc = atm.integrate(o, dw @ M.T, s, e_sun, nv)
        n = y1 - y0
        T[y0:y1] = Tc.reshape(n, W, 3); S[y0:y1] = Sc.reshape(n, W, 3); Ts[y0:y1] = Tsc.reshape(n, W, 3)
        sky[y0:y1] = sky_of(mc, hc).reshape(n, W, 3)
        hit[y0:y1] = hc.reshape(n, W)
    cov = hit.astype(np.float64)
    k = int(ap["edge_supersample"])
    if k > 1:
        edge = np.zeros_like(hit)
        edge[:, 1:] |= hit[:, 1:] != hit[:, :-1]; edge[:, :-1] |= hit[:, 1:] != hit[:, :-1]
        edge[1:, :] |= hit[1:, :] != hit[:-1, :]; edge[:-1, :] |= hit[1:, :] != hit[:-1, :]
        ey, ex = np.nonzero(edge)
        if ey.size:
            offs = (np.arange(k) + 0.5) / k
            Ta = np.zeros((ey.size, 3)); Sa = np.zeros((ey.size, 3)); Tsa = np.zeros((ey.size, 3)); ca = np.zeros(ey.size)
            ska = np.zeros((ey.size, 3))
            for oy in offs:
                for ox in offs:
                    dw = pixel_dirs(v, ex + ox, ey + oy)
                    Tc, Sc, Tsc, hc, mc = atm.integrate(o, dw @ M.T, s, e_sun, nv)
                    Ta += Tc; Sa += Sc; ca += hc
                    ska += sky_of(mc, hc)
                    Tsa += np.where(hc[:, None], Tsc, 0.0)
            kk = k * k
            T[ey, ex] = Ta / kk; S[ey, ex] = Sa / kk; cov[ey, ex] = ca / kk
            Ts[ey, ex] = np.where(ca[:, None] > 0, Tsa / np.maximum(ca, 1)[:, None], 1.0)
            sky[ey, ex] = np.where(ca[:, None] > 0, ska / np.maximum(ca, 1)[:, None], 0.0)
        if log:
            log(f"edge pixels supersampled {k}x{k}: {ey.size}")
    return {"T": T, "S": S, "Ts": Ts, "coverage": cov, "sky": sky}


def composite(combined, emit, res, albedo=None):
    """Scene-linear composite of the surface pass with the atmosphere pass:
    (sunlit x Ts + albedo x sky + emission) x T + S. albedo is Cycles' diffuse colour pass; sky the Lambert factor
    of the first-order sky irradiance (zero when the pass has sky_irradiance off)."""
    sunlit = np.maximum(combined - emit, 0.0)
    surf = sunlit * res["Ts"] + emit
    if albedo is not None and "sky" in res:
        surf = surf + albedo * res["sky"]
    return surf * res["T"] + res["S"]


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


def grade_png(img, path, exposure, look):
    """Blender colour management: scene-linear Rec.709 float image -> AgX view transform, exposure in stops,
    8-bit sRGB PNG. The same call grades every view."""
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
    sc.render.image_settings.color_depth = '8'
    im = bpy.data.images.new("atmos_composite", W, H, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Linear Rec.709'
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[..., :3] = img[::-1]                                   # Blender rows start at the bottom
    im.pixels.foreach_set(rgba.ravel())
    im.save_render(path, scene=sc)
    bpy.data.images.remove(im)


def finish(v, surface_exr, out_dir, frame=1, log=print, exposure=None):
    """Atmosphere pass + composite + bloom + grade. Returns (png_path, seconds of the atmosphere pass)."""
    t0 = time.time()
    combined, emit, albedo = read_surface_exr(surface_exr)
    if v["atmosphere_pass"]["sky_irradiance"] and albedo is None:
        raise ValueError(f"{surface_exr}: sky_irradiance needs the diffuse colour pass (re-render the surface pass)")
    H, W = combined.shape[:2]
    if (W, H) != (v["render"]["width"], v["render"]["height"]):      # a test render at another size
        v = {**v, "render": {**v["render"], "width": W, "height": H}}
    res = compute(v, frame, log=log)
    img = composite(combined, emit, res, albedo)
    if v["bloom"]["enabled"]:
        img = bloom(img, v["bloom"]["threshold"], v["bloom"]["strength"], v["bloom"]["size"])
    dt = time.time() - t0
    base = os.path.join(out_dir, f"{v['name']}_{frame:04d}")
    write_linear_exr(base + "_linear.exr", img)
    grade_png(img, base + ".png", v["exposure"] if exposure is None else exposure, v["look"])
    return base + ".png", dt


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("surface_exr"); ap.add_argument("out_dir")
    ap.add_argument("--frame", type=int, default=1)
    ap.add_argument("--exposure", type=float, help="override the spec's exposure (grading trials only)")
    args = ap.parse_args(argv)
    v = ES.load(args.spec, require_files=False)
    os.makedirs(args.out_dir, exist_ok=True)
    png, dt = finish(v, args.surface_exr, args.out_dir, args.frame, exposure=args.exposure)
    rec = {"frame": args.frame, "atmosphere_seconds": round(dt, 2), "rerun_from": os.path.basename(args.surface_exr)}
    with open(os.path.join(args.out_dir, f"{v['name']}.timing.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(f"WROTE {png} atmosphere {dt:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
