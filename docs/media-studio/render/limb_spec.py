"""Shot-spec block `limb_atmosphere` (round 8): selects the spectral multiple-scattering limb model of limb_atmosphere.py for one
shot. Pure Python (no numpy, no Blender), so earth_spec.py can validate it. Absent or null = the existing analytic pass
(atmosphere_pass.py) runs exactly as before; the disc views never carry the block.

Every key is REQUIRED (nothing defaults), so a shot file states every physical and art-directed value it uses. Units and the
source or reason of each value are in README "Earth scene, round 8: limb views".
"""

MODELS = ("spectral_ms_v8",)

# kind, lo, hi.  "n" number, "i" integer, "b" boolean, "s" string from MODELS
LIMB_KEYS = {
    "model": ("s", None, None),
    # spectral sampling (PHYSICAL method)
    "n_wavelengths": ("i", 8, 64),
    "lambda_min_nm": ("n", 360.0, 420.0),
    "lambda_max_nm": ("n", 650.0, 780.0),
    # ozone (PHYSICAL): column in Dobson units, Gaussian number-density profile
    "ozone_column_du": ("n", 0.0, 600.0),
    "ozone_peak_km": ("n", 15.0, 35.0),
    "ozone_sigma_km": ("n", 2.0, 15.0),
    # lower (boundary-layer and free-tropospheric) aerosol (PHYSICAL, stated climatological values)
    "aerosol_tau_550": ("n", 0.0, 1.0),
    "aerosol_scale_height_km": ("n", 0.5, 3.0),
    "aerosol_angstrom": ("n", 0.0, 2.5),
    "aerosol_ssa": ("n", 0.7, 1.0),
    "aerosol_g": ("n", 0.0, 0.95),
    # thin stratospheric aerosol (PHYSICAL, small)
    "strat_tau_550": ("n", 0.0, 0.05),
    "strat_centre_km": ("n", 12.0, 30.0),
    "strat_sigma_km": ("n", 1.0, 10.0),
    "strat_angstrom": ("n", 0.0, 2.5),
    "strat_g": ("n", 0.0, 0.95),
    # refraction (PHYSICAL, first-order model): total bending of a ray grazing sea level, and its scale height
    "refraction_bending_rad": ("n", 0.0, 0.03),
    "refraction_scale_height_km": ("n", 5.0, 10.0),
    # Sun's finite disc in the shadow edge (PHYSICAL): chord samples across the disc
    "sun_disc_samples": ("i", 1, 16),
    # Sun drawn by the pass (R02): limb darkening coefficient of the linear law (PHYSICAL, stated)
    "draw_sun": ("b", None, None),
    "sun_limb_darkening_u": ("n", 0.0, 1.0),
    # ART-DIRECTED camera glare on the Sun only (an optical kernel, not atmosphere)
    "glare_strength": ("n", 0.0, 1.0),
    "glare_core_sigma_sun_radii": ("n", 0.1, 5.0),
    "glare_halo_r0_sun_radii": ("n", 0.1, 10.0),
    "glare_halo_beta": ("n", 1.05, 4.0),
    "glare_halo_weight": ("n", 0.0, 1.0),
    # ART-DIRECTED star visibility: stars x T, faded to 0 where the air's luminance passes lo -> hi (absolute, scene-linear)
    "star_air_lum_lo": ("n", 0.0, 1.0),
    "star_air_lum_hi": ("n", 0.0, 1.0),
    "star_gain": ("n", 0.0, 1.0),                      # ART-DIRECTED: the background stars' brightness factor
    # cache the frame-independent tables on disk under the data directory
    "table_cache": ("b", None, None),
    # round 8 part 2 (ART-DIRECTED, README "Earth scene, round 8: disc views", item 7)
    "sun_radiance_scale": ("n", 1e-6, 1.0),            # R02: the drawn Sun's radiance x this, so its core stays below the 8-bit clip
    "sun_bloom_sigma_sun_radii": ("n", 0.0, 2.0),      # R02: narrow Gaussian roll-off of the Sun layer only (0 = off)
    "sun_bloom_weight": ("n", 0.0, 1.0),               # share of the Sun's energy moved into that roll-off (energy kept)
    "glare_colour_from_base": ("b", None, None),       # glare takes the chromaticity of the light through the Sun's lowest quarter
    "tone_map": ("t", None, None),                     # "agx" (Blender AgX, as round 8) or "max_rgb_shoulder" (hue and saturation kept)
    "tone_toe": ("n", 1.0, 2.0),                       # max_rgb_shoulder: power on the max channel below the shoulder (contrast)
    "tone_white": ("n", 0.5, 0.97),                    # max_rgb_shoulder: the curve's ceiling in linear display light (0.95: no 8-bit clip)
    "tone_blue_saturation": ("n", 1.0, 3.0),           # max_rgb_shoulder: saturation x this on blue-dominant pixels only
    "night_floor_neutral": ("b", None, None),          # PL-7: the night-side floor lights the albedo's luminance (grey), not its colour
}
TONE_MAPS = ("agx", "max_rgb_shoulder")


class LimbSpecError(ValueError):
    pass


def validate_limb_atmosphere(la, ap):
    """la: the raw block; ap: the validated atmosphere_pass block (must exist and be spectral with multiple scattering).
    Returns a normalised copy or raises LimbSpecError (a ValueError; earth_spec re-raises it as SpecError)."""
    path = "limb_atmosphere"
    if not isinstance(la, dict):
        raise LimbSpecError(f"{path}: expected an object")
    unknown = sorted(set(la) - set(LIMB_KEYS))
    if unknown:
        raise LimbSpecError(f"{path}: unknown key(s) {unknown}")
    missing = sorted(set(LIMB_KEYS) - set(la))
    if missing:
        raise LimbSpecError(f"{path}: missing required key(s) {missing}")
    if ap is None:
        raise LimbSpecError(f"{path}: needs atmosphere_pass (the limb model replaces its atmosphere, not its geometry)")
    if not (ap["spectral"] and ap["multiple_scattering"]):
        raise LimbSpecError(f"{path}: needs atmosphere_pass.spectral and multiple_scattering on")
    out = {}
    for k, (kind, lo, hi) in LIMB_KEYS.items():
        x = la[k]
        if kind == "s":
            if x not in MODELS:
                raise LimbSpecError(f"{path}.{k}: {x!r} not in {MODELS}")
        elif kind == "t":
            if x not in TONE_MAPS:
                raise LimbSpecError(f"{path}.{k}: {x!r} not in {TONE_MAPS}")
        elif kind == "b":
            if not isinstance(x, bool):
                raise LimbSpecError(f"{path}.{k}: expected true or false")
        else:
            if isinstance(x, bool) or not isinstance(x, (int, float)):
                raise LimbSpecError(f"{path}.{k}: expected a number")
            if kind == "i" and int(x) != x:
                raise LimbSpecError(f"{path}.{k}: expected an integer")
            if not (lo <= x <= hi):
                raise LimbSpecError(f"{path}.{k}: {x} outside [{lo}, {hi}]")
            x = int(x) if kind == "i" else float(x)
        out[k] = x
    if out["star_air_lum_hi"] <= out["star_air_lum_lo"]:
        raise LimbSpecError(f"{path}: star_air_lum_hi must be above star_air_lum_lo")
    if out["ozone_peak_km"] + 3.0 * out["ozone_sigma_km"] > ap["top_km"]:
        raise LimbSpecError(f"{path}: the ozone layer must end (peak + 3 sigma) below atmosphere_pass.top_km")
    return out
