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

# Limb structure (README "Earth scene, round 8: limb structure"). OPTIONAL: absent = off, and the normalised block then carries no
# such key, so the model, its table cache key and its output are exactly as before. Only R03's shot file sets them.
#   decks: thin layers in height seen edge-on (Gaussian number density), each with its own vertical optical depth at 550 nm,
#          Angstrom exponent, single-scattering albedo and Cornette-Shanks asymmetry g (PHYSICAL values, stated per deck).
#   forward_peak: a narrow forward (diffraction) lobe added to the aerosol and deck phase functions: p = (1 - w) CS(g) +
#          w HG(g_peak), both normalised, one (w, g_peak) pair per component; the Rayleigh phase is untouched.
DECK_KEYS = {
    "centre_km": ("n", 0.5, 40.0),
    "sigma_km": ("n", 0.1, 8.0),
    "tau_550": ("n", 0.0, 2.0),
    "angstrom": ("n", -0.5, 2.5),
    "ssa": ("n", 0.7, 1.0),
    "g": ("n", 0.0, 0.95),
}
PEAK_COMPONENTS = ("aerosol", "strat", "decks")
PEAK_KEYS = {"weight": ("n", 0.0, 0.9), "g_peak": ("n", 0.8, 0.999)}
MAX_DECKS = 8
#   cloud_tops: the lane's cloud cover as a heightfield of opaque cloud tops (cover -> top height by a documented power curve),
#          ray-marched in the cloud height range, Lambert on the heightfield's normal, self-shadowed toward the Sun, lit by the
#          model's sunlight and its multiple-scattering field. Needs atmosphere_pass.clouds_in_pass off (it replaces the shell).
CLOUD_TOP_KEYS = {
    "base_km": ("n", 0.0, 5.0), "top_max_km": ("n", 3.0, 18.0), "cover_min": ("n", 0.0, 0.9), "cover_power": ("n", 0.2, 4.0),
    "albedo": ("n", 0.1, 1.0), "step_km": ("n", 0.25, 10.0), "max_steps": ("n", 16, 2000),
    "normal_dx_km": ("n", 1.0, 50.0), "shadow_steps": ("n", 0, 64), "shadow_step_km": ("n", 0.5, 50.0), "edge_km": ("n", 0.05, 5.0),
}
#   sun_bloom_across_limb_sigma_sun_radii (round 8d, R02 Sun shape): the Sun-only roll-off becomes an anisotropic Gaussian aligned with
#          the local limb tangent at the Sun's image: sigma along the limb = sun_bloom_sigma_sun_radii, across the limb = this value
#          (in Sun radii; at most the along value). Forward-scattered sunlight comes from the thin limb air seen edge-on, so it spreads
#          along the band, not into a disc. Absent = the isotropic roll-off as before (bit for bit); needs draw_sun and a bloom.
SUN_ACROSS_KEY = "sun_bloom_across_limb_sigma_sun_radii"
#   glare_core_colour_from_disc (round 8e, R02 glow colour): true = the glare's Gaussian core (glare_core_sigma_sun_radii, the inner
#          0 to 3 r) takes the chromaticity of the whole refracted disc's summed light, while the Moffat halo keeps the base rows'
#          colour (glare_colour_from_base). The core is the camera's scatter of the whole disc, so it carries the disc's colour.
#          Measured (round 8e): the base quarter is G/R 0.047, the whole disc 0.148; through AgX at the glow's level the first
#          turns pink-white, the second orange. Absent or false = the glare as before (bit for bit); true needs draw_sun and
#          glare_colour_from_base.
GLARE_DISC_KEY = "glare_core_colour_from_disc"
#   sun_column (round 8f, R02 light under the Sun): the sunlight scattered forward in the air along the line of sight below the
#          tangent point, a narrow strip running down the local vertical through the Sun, in the base rows' reddened colour
#          (limb_atmosphere.sun_column). strength: fraction of the Sun's unscaled energy (as glare_strength); across_sigma_sun_radii:
#          Gaussian sigma across the vertical (along the limb); length_sun_radii: e-folding length downward. ART-DIRECTED shape.
#          Absent = nothing added (bit for bit); needs draw_sun and glare_colour_from_base (it takes the base colour).
SUN_COLUMN_KEY = "sun_column"
SUN_COLUMN_KEYS = {"strength": ("n", 0.0, 0.05), "across_sigma_sun_radii": ("n", 0.1, 5.0), "length_sun_radii": ("n", 0.2, 20.0)}
#   strat_sigma_upper_km (round 11, PL-7 and PL-8 step top): the stratospheric aerosol layer becomes a two-sided Gaussian, strat_sigma_km
#          below strat_centre_km (the sharp base at the tropopause) and this value above it (the gradual decrease of background aerosol
#          with height), normalised so the vertical optical depth stays strat_tau_550. PHYSICAL shape (README "Earth scene, round 11").
#          Absent = the symmetric layer (bit for bit).
STRAT_UPPER_KEY = "strat_sigma_upper_km"
#   glare_halo_colour_from_disc (round 12, PL-7 M1): true = the Moffat halo and the sun_column also take the whole refracted disc's
#          chromaticity (disc_chromaticity, flux-weighted over every drawn Sun pixel) instead of the lowest quarter's. A camera's
#          glare and the forward-scattered column carry the light of the whole disc. Absent or false = as before (bit for bit);
#          true needs glare_core_colour_from_disc.
GLARE_HALO_DISC_KEY = "glare_halo_colour_from_disc"
#   sun_cloud_occlusion (round 12, PL-7 M2): true = each Sun sample ray whose tangent point lies below the cloud shell is dimmed by
#          (1 - alpha) at both of its shell crossings, alpha from the pass's own cloud coverage (limb_atmosphere.sun_cloud_occluder),
#          before the bloom, glare and column are made from it. PHYSICAL (the shell the frame draws elsewhere). Absent or false =
#          as before (bit for bit); true needs draw_sun and atmosphere_pass.clouds_in_pass.
SUN_CLOUD_KEY = "sun_cloud_occlusion"
OPTIONAL_KEYS = ("decks", "forward_peak", "cloud_tops", SUN_ACROSS_KEY, GLARE_DISC_KEY, SUN_COLUMN_KEY, STRAT_UPPER_KEY,
                 GLARE_HALO_DISC_KEY, SUN_CLOUD_KEY)


def _num(path, x, lo, hi):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise LimbSpecError(f"{path}: expected a number")
    if not (lo <= x <= hi):
        raise LimbSpecError(f"{path}: {x} outside [{lo}, {hi}]")
    return float(x)


def _keys(path, d, keys):
    if not isinstance(d, dict):
        raise LimbSpecError(f"{path}: expected an object")
    if set(d) != set(keys):
        raise LimbSpecError(f"{path}: keys must be exactly {sorted(keys)}")
    return {k: _num(f"{path}.{k}", d[k], lo, hi) for k, (_, lo, hi) in keys.items()}


def validate_structure(la, top_km):
    """The optional limb-structure keys of a raw block; returns {} when none is set."""
    out = {}
    if la.get("decks") is not None:
        ds = la["decks"]
        if not isinstance(ds, list) or not (1 <= len(ds) <= MAX_DECKS):
            raise LimbSpecError(f"limb_atmosphere.decks: expected a list of 1 to {MAX_DECKS} decks")
        out["decks"] = []
        for i, d in enumerate(ds):
            dd = _keys(f"limb_atmosphere.decks[{i}]", d, DECK_KEYS)
            if dd["centre_km"] + 4.0 * dd["sigma_km"] > top_km:
                raise LimbSpecError(f"limb_atmosphere.decks[{i}]: the deck must end (centre + 4 sigma) below atmosphere_pass.top_km")
            out["decks"].append(dd)
    if la.get("forward_peak") is not None:
        fp = la["forward_peak"]
        if not isinstance(fp, dict) or not fp or not set(fp) <= set(PEAK_COMPONENTS):
            raise LimbSpecError(f"limb_atmosphere.forward_peak: an object with keys from {PEAK_COMPONENTS}")
        out["forward_peak"] = {c: _keys(f"limb_atmosphere.forward_peak.{c}", fp[c], PEAK_KEYS) for c in sorted(fp)}
    if la.get("cloud_tops") is not None:
        ct = _keys("limb_atmosphere.cloud_tops", la["cloud_tops"], CLOUD_TOP_KEYS)
        for k in ("max_steps", "shadow_steps"):
            if int(ct[k]) != ct[k]:
                raise LimbSpecError(f"limb_atmosphere.cloud_tops.{k}: expected an integer")
            ct[k] = int(ct[k])
        if ct["top_max_km"] <= ct["base_km"]:
            raise LimbSpecError("limb_atmosphere.cloud_tops: top_max_km must be above base_km")
        out["cloud_tops"] = ct
    if la.get(SUN_ACROSS_KEY) is not None:
        out[SUN_ACROSS_KEY] = _num(f"limb_atmosphere.{SUN_ACROSS_KEY}", la[SUN_ACROSS_KEY], 0.05, 2.0)
    if la.get(GLARE_DISC_KEY) is not None:
        if not isinstance(la[GLARE_DISC_KEY], bool):
            raise LimbSpecError(f"limb_atmosphere.{GLARE_DISC_KEY}: expected true or false")
        if la[GLARE_DISC_KEY]:
            out[GLARE_DISC_KEY] = True
    if la.get(SUN_CLOUD_KEY) is not None:
        if not isinstance(la[SUN_CLOUD_KEY], bool):
            raise LimbSpecError(f"limb_atmosphere.{SUN_CLOUD_KEY}: expected true or false")
        if la[SUN_CLOUD_KEY]:
            out[SUN_CLOUD_KEY] = True
    if la.get(GLARE_HALO_DISC_KEY) is not None:
        if not isinstance(la[GLARE_HALO_DISC_KEY], bool):
            raise LimbSpecError(f"limb_atmosphere.{GLARE_HALO_DISC_KEY}: expected true or false")
        if la[GLARE_HALO_DISC_KEY]:
            out[GLARE_HALO_DISC_KEY] = True
    if la.get(SUN_COLUMN_KEY) is not None:
        out[SUN_COLUMN_KEY] = _keys(f"limb_atmosphere.{SUN_COLUMN_KEY}", la[SUN_COLUMN_KEY], SUN_COLUMN_KEYS)
    if la.get(STRAT_UPPER_KEY) is not None:
        out[STRAT_UPPER_KEY] = _num(f"limb_atmosphere.{STRAT_UPPER_KEY}", la[STRAT_UPPER_KEY], 1.0, 10.0)
    return out


class LimbSpecError(ValueError):
    pass


def validate_limb_atmosphere(la, ap):
    """la: the raw block; ap: the validated atmosphere_pass block (must exist and be spectral with multiple scattering).
    Returns a normalised copy or raises LimbSpecError (a ValueError; earth_spec re-raises it as SpecError)."""
    path = "limb_atmosphere"
    if not isinstance(la, dict):
        raise LimbSpecError(f"{path}: expected an object")
    unknown = sorted(set(la) - set(LIMB_KEYS) - set(OPTIONAL_KEYS))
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
    out.update(validate_structure(la, ap["top_km"]))
    if SUN_ACROSS_KEY in out:
        if not (out["draw_sun"] and out["sun_bloom_weight"] > 0 and out["sun_bloom_sigma_sun_radii"] > 0):
            raise LimbSpecError(f"{path}.{SUN_ACROSS_KEY}: needs draw_sun and a Sun bloom (weight and sigma above 0)")
        if out[SUN_ACROSS_KEY] > out["sun_bloom_sigma_sun_radii"]:
            raise LimbSpecError(f"{path}.{SUN_ACROSS_KEY}: must not exceed sun_bloom_sigma_sun_radii (the along-limb sigma)")
    if out.get(GLARE_DISC_KEY) and not (out["draw_sun"] and out["glare_colour_from_base"] and out["glare_strength"] > 0):
        raise LimbSpecError(f"{path}.{GLARE_DISC_KEY}: needs draw_sun, glare_colour_from_base and a glare (glare_strength above 0)")
    if out.get(SUN_CLOUD_KEY) and not (out["draw_sun"] and ap.get("clouds_in_pass")):
        raise LimbSpecError(f"{path}.{SUN_CLOUD_KEY}: needs draw_sun and atmosphere_pass.clouds_in_pass")
    if out.get(GLARE_HALO_DISC_KEY) and not out.get(GLARE_DISC_KEY):
        raise LimbSpecError(f"{path}.{GLARE_HALO_DISC_KEY}: needs {GLARE_DISC_KEY}")
    if out.get(SUN_COLUMN_KEY) and not (out["draw_sun"] and out["glare_colour_from_base"]):
        raise LimbSpecError(f"{path}.{SUN_COLUMN_KEY}: needs draw_sun and glare_colour_from_base (the column takes the base colour)")
    if STRAT_UPPER_KEY in out and out["strat_centre_km"] + 4.0 * out[STRAT_UPPER_KEY] > ap["top_km"]:
        raise LimbSpecError(f"{path}.{STRAT_UPPER_KEY}: the layer must end (centre + 4 x upper sigma) below atmosphere_pass.top_km")
    if out.get("cloud_tops") and ap.get("clouds_in_pass"):
        raise LimbSpecError(f"{path}.cloud_tops: replaces the cloud shell; set atmosphere_pass.clouds_in_pass to false")
    return out
