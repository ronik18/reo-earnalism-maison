"""Shot-spec loader, validator and pure-Python maths for the Earth scene (no Blender import).

Used by earth_scene.py (which needs bpy) and by tests/test_scene_spec.py (which must run without it).

Fail closed: an unknown key anywhere in a spec, a wrong type, an out-of-range number, a layer switched
on whose data file is not in the data directory, or a missing data directory when files are required,
raises SpecError. Nothing is silently defaulted past a typo.

Conventions (same as earth_spin.py):
  planet local +Z = north pole, local +X = longitude 0, local +Y = 90 deg east.
  World +Z is the ecliptic pole. The spin axis is tilted from it by axis.tilt_deg toward the world
  azimuth axis.azimuth_deg (0 = toward world +X). Spin about local +Z, positive = west to east.
  Sun direction is the unit vector from the planet toward the Sun, in world coordinates, fixed per shot.
"""
import json
import math
import os

# WGS 84 (NIMA TR8350.2 / EPSG:7030): flattening f = 1/298.257223563; polar/equatorial radius = 1 - f.
WGS84_INV_FLATTENING = 298.257223563
WGS84_FLATTENING = 1.0 / WGS84_INV_FLATTENING
WGS84_POLAR_OVER_EQUATORIAL = 1.0 - WGS84_FLATTENING   # 0.99664718933...
AXIAL_TILT_DEG = 23.44

# Data registry: logical name -> file name in the data directory (see fetch_earth_map.py, fetch_earth_data.py, assets.md).
# Round 6: the day map and the cloud map are NASA's own files, fetched from NASA hosts by fetch_earth_map.py. The round 1 to 5
# Commons-derived day map and the estimated cloud maps (clouds_map.png, clouds_map_r5.png) are history, not inputs: they are no
# longer in this registry, so a shot that names them is refused.
DATA_FILES = {
    "day_5k": "world.200401.3x5400x2700.jpg",      # NASA BMNG January 2004, 5400 x 2700, as fetched
    "day_8k": "day_8192.png",                       # derived: Lanczos downscale of the 21600 original (derive_day_8k.py)
    "day_21k": "world.200401.3x21600x10800.jpg",    # NASA BMNG January 2004, 21600 x 10800, as fetched
    "day_8k_june": "day_8192_june.png",             # round 7: derived like day_8k from the June 2004 map (PL-6 only; derive_day_8k.py)
    "day_21k_june": "world.200406.3x21600x10800.jpg",   # round 7: NASA BMNG June 2004, 21600 x 10800, as fetched
    "day_8k_june_ice": "day_8192_june_ice.png",     # round 8 part 2: day_8k_june with the 2002 Blue Marble sea ice over water (derive_sea_ice.py; PL-6)
    "day_8k_ice": "day_8192_ice.png",               # round 8e: day_8k (January 2004) with the same 2002 sea ice over water (derive_sea_ice.py; PL-13 opt-in)
    "clouds": "cloud_combined_2048.tif",            # NASA cloud_combined, 2048 x 1024 greyscale composite, as fetched
    "clouds_8k": "clouds_composite_8192.png",       # round 9 (ref-r04-close only): an 8192 x 4096 cloud composite DERIVED ON THE SECOND HOST
                                                    # (an estimate recovered from a public-domain Blue Marble source; NOT NASA's cloud
                                                    # layer). Equirectangular, longitude -180 at the left edge, north up, 8-bit, single
                                                    # channel (or RGB with equal channels), values used as stored, as cloud_combined_2048.
                                                    # Not in this container; a shot naming it needs the file in the data directory.
    "night": "night_lights.jpg",                    # Commons copy of NASA Earth Observatory's Black Marble 2012 (assets.md, 10)
    "night_soft": "night_soft.png",                 # derived locally from the night map, see derive_night_soft.py
    "water_mask": "water_mask.png",                 # derived locally from the 8k day map, see derive_water_mask.py
    "water_mask_capped": "water_mask_capped.png",   # round 8f: the same rule plus a brightness cap (largest channel <= 100), from the
                                                    # pinned day_8192.png (derive_water_mask.py --max-channel 100; assets.md 0.7)
}
DAY_MAPS = ("day_5k", "day_8k", "day_21k", "day_8k_june", "day_21k_june", "day_8k_june_ice", "day_8k_ice")

ENGINES = ("CYCLES",)
VIEW_TRANSFORMS = ("Standard", "AgX", "Khronos PBR Neutral", "Filmic")
LOOKS = ("None", "AgX - Medium High Contrast", "AgX - High Contrast", "AgX - Base Contrast", "AgX - Punchy")
BLOOM_TYPES = ("Fog Glow", "Bloom")
SUN_ANGULAR_RADIUS_RAD = math.radians(0.53) / 2.0

# Independently switchable layers (round 6): surface (the day map colour; off = a flat neutral grey sphere), clouds (the NASA
# cloud map as a separate shell), cloud_shadows (that shell casts shadows on the surface), night_lights, atmosphere (the Cycles
# volume; the analytic pass is switched by the atmosphere_pass block instead), specular (water glint), stars, lighting (the Sun:
# off = no direct sunlight anywhere, so only emission, i.e. night lights, remains).
LAYERS = ("surface", "clouds", "cloud_shadows", "night_lights", "atmosphere", "specular", "stars", "lighting")
FLAT_SURFACE_GREY = 0.3     # albedo of the sphere when layers.surface is off (a neutral stand-in, not data)


class SpecError(ValueError):
    """The shot spec is invalid. The message names the key path."""


# key -> (default or REQUIRED, checker description). Nested dicts are described by dicts.
REQUIRED = object()


def _num(path, v, lo=None, hi=None, integer=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SpecError(f"{path}: expected a number, got {type(v).__name__}")
    if integer and (not float(v).is_integer()):
        raise SpecError(f"{path}: expected an integer, got {v!r}")
    if not math.isfinite(v):
        raise SpecError(f"{path}: not finite")
    if lo is not None and v < lo:
        raise SpecError(f"{path}: {v} below minimum {lo}")
    if hi is not None and v > hi:
        raise SpecError(f"{path}: {v} above maximum {hi}")
    return int(v) if integer else float(v)


def _vec3(path, v, nonzero=False):
    if not isinstance(v, (list, tuple)) or len(v) != 3:
        raise SpecError(f"{path}: expected [x, y, z]")
    out = [_num(f"{path}[{i}]", x) for i, x in enumerate(v)]
    if nonzero and math.sqrt(sum(x * x for x in out)) < 1e-9:
        raise SpecError(f"{path}: zero vector")
    return out


def _bool(path, v):
    if not isinstance(v, bool):
        raise SpecError(f"{path}: expected true or false")
    return v


def _check_keys(path, d, allowed, required=()):
    if not isinstance(d, dict):
        raise SpecError(f"{path or 'spec'}: expected an object")
    unknown = sorted(set(d) - set(allowed))
    if unknown:
        raise SpecError(f"{path or 'spec'}: unknown key(s) {unknown}; allowed: {sorted(allowed)}")
    missing = [k for k in required if k not in d]
    if missing:
        raise SpecError(f"{path or 'spec'}: missing required key(s) {missing}")


def _keyframes(path, v, positive_t=True):
    """[[t_seconds, value], ...] strictly increasing in t, at least one pair."""
    if not isinstance(v, list) or not v:
        raise SpecError(f"{path}: expected a non-empty list of [t, value]")
    out, last = [], None
    for i, kv in enumerate(v):
        if not isinstance(kv, (list, tuple)) or len(kv) != 2:
            raise SpecError(f"{path}[{i}]: expected [t, value]")
        t = _num(f"{path}[{i}][0]", kv[0], lo=0.0)
        x = _num(f"{path}[{i}][1]", kv[1])
        if last is not None and t <= last:
            raise SpecError(f"{path}[{i}]: times must be strictly increasing")
        last = t
        out.append([t, x])
    return out


def validate(spec, data_dir=None, require_files=True):
    """Return a normalised copy of spec with every default filled in, or raise SpecError.

    data_dir: directory holding the files in DATA_FILES. With require_files=True (the render default)
    every map a spec refers to or a switched-on layer needs must exist there.
    """
    _check_keys("", spec, {"name", "seed", "camera", "sun", "axis", "start_lon_deg", "spin", "frames",
                           "render", "layers", "maps", "atmosphere", "night_lights", "clouds", "stars",
                           "flattening", "exposure", "notes", "view_transform", "sun_disc", "bloom", "surface",
                           "water", "atmosphere_pass", "look", "limb_atmosphere"},
                required=("name", "camera", "sun", "frames", "render"))
    out = {}
    if not isinstance(spec["name"], str) or not spec["name"] or not all(c.isalnum() or c in "-_" for c in spec["name"]):
        raise SpecError("name: expected a non-empty string of letters, digits, '-' and '_'")
    out["name"] = spec["name"]
    out["seed"] = _num("seed", spec.get("seed", 0), lo=0, hi=2 ** 31 - 1, integer=True)
    out["notes"] = spec.get("notes", "")
    if not isinstance(out["notes"], str):
        raise SpecError("notes: expected a string")
    out["exposure"] = _num("exposure", spec.get("exposure", 0.0), lo=-6, hi=6)
    vt = spec.get("view_transform", "Standard")
    if vt not in VIEW_TRANSFORMS:
        raise SpecError(f"view_transform: {vt!r} not in {VIEW_TRANSFORMS}")
    out["view_transform"] = vt
    lk = spec.get("look", "None")
    if lk not in LOOKS or (lk != "None" and vt != "AgX"):
        raise SpecError(f"look: {lk!r} not in {LOOKS} (AgX looks need the AgX view transform)")
    out["look"] = lk

    # camera
    c = spec["camera"]
    _check_keys("camera", c, {"position", "target", "lens_mm", "roll_deg", "ortho_scale", "sensor_mm", "up"},
                required=("position", "target"))
    cam = {"position": _vec3("camera.position", c["position"]), "target": _vec3("camera.target", c["target"]),
           "lens_mm": _num("camera.lens_mm", c.get("lens_mm", 85.0), lo=8, hi=400),
           "sensor_mm": _num("camera.sensor_mm", c.get("sensor_mm", 36.0), lo=8, hi=70),
           "roll_deg": _num("camera.roll_deg", c.get("roll_deg", 0.0), lo=-180, hi=180)}
    cam["up"] = _vec3("camera.up", c["up"], nonzero=True) if "up" in c else [0.0, 0.0, 1.0]
    if "ortho_scale" in c:
        cam["ortho_scale"] = _num("camera.ortho_scale", c["ortho_scale"], lo=0.1, hi=100)
    if cam["position"] == cam["target"]:
        raise SpecError("camera: position equals target")
    if math.sqrt(sum(x * x for x in cam["position"])) < 1.02:
        raise SpecError("camera.position: inside or on the planet (distance from the origin must exceed 1.02)")
    out["camera"] = cam

    # sun
    s = spec["sun"]
    _check_keys("sun", s, {"direction", "strength"}, required=("direction",))
    out["sun"] = {"direction": _unit(_vec3("sun.direction", s["direction"], nonzero=True)),
                  "strength": _num("sun.strength", s.get("strength", 5.0), lo=0, hi=100)}

    # axis and start longitude
    a = spec.get("axis", {})
    _check_keys("axis", a, {"tilt_deg", "azimuth_deg"})
    out["axis"] = {"tilt_deg": _num("axis.tilt_deg", a.get("tilt_deg", AXIAL_TILT_DEG), lo=0, hi=90),
                   "azimuth_deg": _num("axis.azimuth_deg", a.get("azimuth_deg", 0.0), lo=-360, hi=360)}
    out["start_lon_deg"] = _num("start_lon_deg", spec.get("start_lon_deg", 0.0), lo=-180, hi=180)

    # spin: piecewise-linear rate keyframes, deg/s about the planet's own +Z (positive = west to east)
    sp = spec.get("spin", {})
    _check_keys("spin", sp, {"rate_deg_per_s", "cloud_extra_deg_per_s", "cloud_rate_deg_per_s"})
    rate = _keyframes("spin.rate_deg_per_s", sp.get("rate_deg_per_s", [[0.0, 0.0]]))
    out["spin"] = {"rate_deg_per_s": rate,
                   "cloud_extra_deg_per_s": _num("spin.cloud_extra_deg_per_s", sp.get("cloud_extra_deg_per_s", 0.0), lo=-60, hi=60)}
    # round 6: the cloud shell's own rate as keyframes (deg/s, absolute), for a clip where the ground stops and the clouds keep
    # moving (MV-1). When present it replaces rate + cloud_extra for the shell.
    out["spin"]["cloud_rate_deg_per_s"] = _keyframes("spin.cloud_rate_deg_per_s", sp["cloud_rate_deg_per_s"]) if "cloud_rate_deg_per_s" in sp else None
    if out["spin"]["cloud_rate_deg_per_s"] is not None and out["spin"]["cloud_extra_deg_per_s"] != 0.0:
        raise SpecError("spin: give cloud_rate_deg_per_s or cloud_extra_deg_per_s, not both")

    # frames
    f = spec["frames"]
    _check_keys("frames", f, {"start", "end", "fps"}, required=("start", "end"))
    fr = {"start": _num("frames.start", f["start"], lo=1, integer=True),
          "end": _num("frames.end", f["end"], lo=1, integer=True),
          "fps": _num("frames.fps", f.get("fps", 24), lo=1, hi=120, integer=True)}
    if fr["end"] < fr["start"]:
        raise SpecError("frames: end before start")
    out["frames"] = fr

    # render
    r = spec["render"]
    _check_keys("render", r, {"width", "height", "samples", "engine", "denoise", "max_bounces", "volume_bounces",
                              "film_transparent", "adaptive_threshold", "volume_step_rate", "sphere_segments", "shadow_terminator_offset", "clamp_direct"}, required=("width", "height"))
    out["render"] = {"width": _num("render.width", r["width"], lo=64, hi=7680, integer=True),
                     "height": _num("render.height", r["height"], lo=64, hi=4320, integer=True),
                     "samples": _num("render.samples", r.get("samples", 32), lo=1, hi=4096, integer=True),
                     "engine": r.get("engine", "CYCLES"),
                     "denoise": _bool("render.denoise", r.get("denoise", True)),
                     "max_bounces": _num("render.max_bounces", r.get("max_bounces", 2), lo=0, hi=32, integer=True),
                     "volume_bounces": _num("render.volume_bounces", r.get("volume_bounces", 1), lo=0, hi=8, integer=True),
                     "film_transparent": _bool("render.film_transparent", r.get("film_transparent", False)),
                     "adaptive_threshold": _num("render.adaptive_threshold", r.get("adaptive_threshold", 0.01), lo=0.0, hi=0.2),
                     "volume_step_rate": _num("render.volume_step_rate", r.get("volume_step_rate", 1.0), lo=0.05, hi=4.0),
                     "shadow_terminator_offset": _num("render.shadow_terminator_offset", r.get("shadow_terminator_offset", 0.0), lo=0.0, hi=1.0),
                     "clamp_direct": _num("render.clamp_direct", r.get("clamp_direct", 0.0), lo=0.0, hi=1000.0),
                     "sphere_segments": _num("render.sphere_segments", r.get("sphere_segments", 512), lo=64, hi=4096, integer=True)}
    if out["render"]["engine"] not in ENGINES:
        raise SpecError(f"render.engine: {out['render']['engine']!r} not in {ENGINES}")

    # layers
    ly = spec.get("layers", {})
    _check_keys("layers", ly, set(LAYERS))
    layers = {k: _bool(f"layers.{k}", ly.get(k, d)) for k, d in
              (("surface", True), ("clouds", True), ("cloud_shadows", True), ("night_lights", True), ("atmosphere", True),
               ("specular", True), ("stars", False), ("lighting", True))}
    out["layers"] = layers

    # maps: which registry entry plays which role
    mp = spec.get("maps", {})
    _check_keys("maps", mp, {"day", "clouds", "night", "water_mask", "allow_procedural_clouds"})
    maps = {"day": mp.get("day", "day_8k"), "clouds": mp.get("clouds", "clouds"),
            "night": mp.get("night", "night"), "water_mask": mp.get("water_mask", "water_mask"),
            "allow_procedural_clouds": _bool("maps.allow_procedural_clouds", mp.get("allow_procedural_clouds", False))}
    if maps["day"] not in DAY_MAPS:
        raise SpecError(f"maps.day: must be one of {list(DAY_MAPS)}")
    for role, want in (("clouds", ("clouds", "clouds_8k")), ("night", ("night",)), ("water_mask", ("water_mask", "water_mask_capped"))):
        if maps[role] not in want:
            raise SpecError(f"maps.{role}: only {list(want)} registered")
    out["maps"] = maps

    # flattening (WGS 84 by default; a spec may only turn it off for a measurement)
    fl = spec.get("flattening", WGS84_FLATTENING)
    out["flattening"] = _num("flattening", fl, lo=0.0, hi=0.01)

    # atmosphere
    at = spec.get("atmosphere", {})
    _check_keys("atmosphere", at, {"shell_radius", "scale_height", "density", "rayleigh_rgb", "anisotropy", "warm_layer", "absorption"})
    rgb = _vec3("atmosphere.rayleigh_rgb", at.get("rayleigh_rgb", [0.17, 0.44, 1.0]))
    out["atmosphere"] = {"shell_radius": _num("atmosphere.shell_radius", at.get("shell_radius", 1.03), lo=1.005, hi=1.2),
                         "scale_height": _num("atmosphere.scale_height", at.get("scale_height", 0.0022), lo=0.0005, hi=0.05),
                         "density": _num("atmosphere.density", at.get("density", 22.0), lo=0, hi=5000),
                         "rayleigh_rgb": rgb,
                         "anisotropy": _num("atmosphere.anisotropy", at.get("anisotropy", 0.0), lo=-0.9, hi=0.9)}
    wl = at.get("warm_layer", {})
    _check_keys("atmosphere.warm_layer", wl, {"density", "scale_height", "rgb", "anisotropy"})
    out["atmosphere"]["warm_layer"] = {
        "density": _num("atmosphere.warm_layer.density", wl.get("density", 0.0), lo=0, hi=5000),
        "scale_height": _num("atmosphere.warm_layer.scale_height", wl.get("scale_height", 0.0012), lo=0.0002, hi=0.02),
        "rgb": _vec3("atmosphere.warm_layer.rgb", wl.get("rgb", [1.0, 0.42, 0.12])),
        "anisotropy": _num("atmosphere.warm_layer.anisotropy", wl.get("anisotropy", 0.6), lo=-0.9, hi=0.9)}
    ab = at.get("absorption", {})
    _check_keys("atmosphere.absorption", ab, {"density", "scale_height", "rgb_ratio"})
    out["atmosphere"]["absorption"] = {
        "density": _num("atmosphere.absorption.density", ab.get("density", 0.0), lo=0, hi=5000),
        "scale_height": _num("atmosphere.absorption.scale_height", ab.get("scale_height", 0.005), lo=0.0002, hi=0.05),
        "rgb_ratio": _vec3("atmosphere.absorption.rgb_ratio", ab.get("rgb_ratio", [0.17, 0.44, 1.0]))}
    ratio = out["atmosphere"]["absorption"]["rgb_ratio"]
    if any(x < 0 for x in ratio) or max(ratio) <= 0:
        raise SpecError("atmosphere.absorption.rgb_ratio: components must not be negative and one must be above zero")
    if any(x < 0 for x in out["atmosphere"]["warm_layer"]["rgb"]) or any(x < 0 for x in rgb):
        raise SpecError("atmosphere: colour components must not be negative")
    # night lights
    nl = spec.get("night_lights", {})
    _check_keys("night_lights", nl, {"strength", "terminator_cos_full", "terminator_cos_zero", "gamma", "floor", "ceiling", "ambient", "suppress_water", "soft"})
    out["night_lights"] = {"strength": _num("night_lights.strength", nl.get("strength", 0.8), lo=0, hi=50),
                           "terminator_cos_full": _num("night_lights.terminator_cos_full", nl.get("terminator_cos_full", -0.12), lo=-1, hi=1),
                           "terminator_cos_zero": _num("night_lights.terminator_cos_zero", nl.get("terminator_cos_zero", 0.03), lo=-1, hi=1),
                           "gamma": _num("night_lights.gamma", nl.get("gamma", 1.5), lo=0.2, hi=4),
                           "floor": _num("night_lights.floor", nl.get("floor", 0.02), lo=0, hi=1),
                           "ceiling": _num("night_lights.ceiling", nl.get("ceiling", 0.6), lo=0, hi=1),
                           "ambient": _num("night_lights.ambient", nl.get("ambient", 0.0), lo=0, hi=0.2),
                           "suppress_water": _bool("night_lights.suppress_water", nl.get("suppress_water", True)),
                           "soft": _bool("night_lights.soft", nl.get("soft", False))}
    if out["night_lights"]["floor"] >= out["night_lights"]["ceiling"]:
        raise SpecError("night_lights: floor must be below ceiling")
    if out["night_lights"]["terminator_cos_full"] >= out["night_lights"]["terminator_cos_zero"]:
        raise SpecError("night_lights: terminator_cos_full must be below terminator_cos_zero")
    # clouds
    cl = spec.get("clouds", {})
    _check_keys("clouds", cl, {"shell_radius", "opacity", "contrast_lo", "contrast_hi", "albedo", "gamma", "detail_scale", "detail_strength", "density", "interpolation",
                               "fade_north_deg"})
    out["clouds"] = {"shell_radius": _num("clouds.shell_radius", cl.get("shell_radius", 1.01), lo=1.0005, hi=1.05),
                     "opacity": _num("clouds.opacity", cl.get("opacity", 0.72), lo=0, hi=1),
                     "contrast_lo": _num("clouds.contrast_lo", cl.get("contrast_lo", 0.14), lo=0, hi=1),
                     "contrast_hi": _num("clouds.contrast_hi", cl.get("contrast_hi", 1.0), lo=0, hi=1),
                     "albedo": _num("clouds.albedo", cl.get("albedo", 0.8), lo=0.05, hi=1),
                     "gamma": _num("clouds.gamma", cl.get("gamma", 1.3), lo=0.3, hi=4),
                     "detail_scale": _num("clouds.detail_scale", cl.get("detail_scale", 90.0), lo=1, hi=2000),
                     "detail_strength": _num("clouds.detail_strength", cl.get("detail_strength", 0.45), lo=0, hi=1),
                     # round 4: density > 0 drives coverage as optical depth, alpha = 1 - exp(-density * c), instead of the
                     # linear opacity ramp (0 keeps the old opacity mode)
                     "density": _num("clouds.density", cl.get("density", 0.0), lo=0, hi=50),
                     # round 6: how the pass samples the 2048 px map. "linear" = bilinear (as the Cycles shader);
                     # "catmull_rom" = bicubic through the texel centres, clamped to the map's own range: a sharper edge
                     # for the same data, no invented detail
                     "interpolation": _interp(cl.get("interpolation", "linear")),
                     # round 8 part 2 (PL-13, amendment 3 item 3): [lo, hi] degrees north; cover is multiplied by a linear ramp
                     # from 1 at lo to 0 at hi and beyond (no cloud is moved or invented); null = no fade
                     "fade_north_deg": None}
    if out["clouds"]["contrast_lo"] >= out["clouds"]["contrast_hi"]:
        raise SpecError("clouds: contrast_lo must be below contrast_hi")
    if cl.get("fade_north_deg") is not None:
        fd = cl["fade_north_deg"]
        if not isinstance(fd, list) or len(fd) != 2:
            raise SpecError("clouds.fade_north_deg: expected [lo, hi] in degrees north")
        lo_, hi_ = (_num(f"clouds.fade_north_deg[{i}]", x, lo=0, hi=90) for i, x in enumerate(fd))
        if lo_ >= hi_:
            raise SpecError("clouds.fade_north_deg: lo must be below hi")
        out["clouds"]["fade_north_deg"] = [lo_, hi_]
    # stars
    st = spec.get("stars", {})
    _check_keys("stars", st, {"strength", "density"})
    out["stars"] = {"strength": _num("stars.strength", st.get("strength", 0.6), lo=0, hi=10),
                    "density": _num("stars.density", st.get("density", 0.885), lo=0.5, hi=0.99)}

    # sun disc and bloom (compositor), surface grade, water/specular
    sd = spec.get("sun_disc", {})
    _check_keys("sun_disc", sd, {"enabled", "distance", "scale", "radiance_scale", "flatten"})
    out["sun_disc"] = {"enabled": _bool("sun_disc.enabled", sd.get("enabled", False)),
                       "distance": _num("sun_disc.distance", sd.get("distance", 400.0), lo=50, hi=900),
                       "scale": _num("sun_disc.scale", sd.get("scale", 1.0), lo=0.1, hi=20),
                       # round 7 (ART-DIRECTED): emission multiplier (a photograph's Sun is a saturated red-orange glare, not a
                       # white disc) and vertical flattening along the image up direction (refraction squashes a low Sun)
                       "radiance_scale": _num("sun_disc.radiance_scale", sd.get("radiance_scale", 1.0), lo=1e-5, hi=1.0),
                       "flatten": _num("sun_disc.flatten", sd.get("flatten", 1.0), lo=0.3, hi=1.0)}
    bl = spec.get("bloom", {})
    _check_keys("bloom", bl, {"enabled", "type", "threshold", "strength", "size"})
    out["bloom"] = {"enabled": _bool("bloom.enabled", bl.get("enabled", False)),
                    "type": bl.get("type", "Fog Glow"),
                    "threshold": _num("bloom.threshold", bl.get("threshold", 2.0), lo=0, hi=1e6),
                    "strength": _num("bloom.strength", bl.get("strength", 0.2), lo=0, hi=1),
                    "size": _num("bloom.size", bl.get("size", 0.5), lo=0, hi=1)}
    if out["bloom"]["type"] not in BLOOM_TYPES:
        raise SpecError(f"bloom.type: {out['bloom']['type']!r} not in {BLOOM_TYPES}")
    sf = spec.get("surface", {})
    _check_keys("surface", sf, {"saturation", "value", "hue_limited", "desert_saturation", "desert_value",
                                "vegetation_saturation", "vegetation_value", "vegetation_hue_shift", "water_value",
                                "water_saturation"})
    out["surface"] = {"saturation": _num("surface.saturation", sf.get("saturation", 1.0), lo=0, hi=2),
                      "value": _num("surface.value", sf.get("value", 1.0), lo=0.1, hi=2),
                      "hue_limited": _bool("surface.hue_limited", sf.get("hue_limited", False)),
                      "desert_saturation": _num("surface.desert_saturation", sf.get("desert_saturation", 1.0), lo=0, hi=2),
                      "desert_value": _num("surface.desert_value", sf.get("desert_value", 1.0), lo=0.5, hi=2),
                      "vegetation_saturation": _num("surface.vegetation_saturation", sf.get("vegetation_saturation", 1.0), lo=0, hi=2),
                      "vegetation_value": _num("surface.vegetation_value", sf.get("vegetation_value", 1.0), lo=0.5, hi=3),
                      "vegetation_hue_shift": _num("surface.vegetation_hue_shift", sf.get("vegetation_hue_shift", 0.0), lo=-0.05, hi=0.05),
                      "water_value": _num("surface.water_value", sf.get("water_value", 1.0), lo=0.5, hi=10),
                      "water_saturation": _num("surface.water_saturation", sf.get("water_saturation", 1.0), lo=0, hi=1)}
    if not out["surface"]["hue_limited"] and any(k in sf for k in HUE_GRADE_KEYS):
        raise SpecError("surface: the desert/vegetation/water keys need surface.hue_limited true")
    wt = spec.get("water", {})
    _check_keys("water", wt, {"roughness_water", "roughness_land", "level_water", "level_land"})
    out["water"] = {"roughness_water": _num("water.roughness_water", wt.get("roughness_water", 0.30), lo=0.02, hi=1),
                    "roughness_land": _num("water.roughness_land", wt.get("roughness_land", 0.75), lo=0.02, hi=1),
                    "level_water": _num("water.level_water", wt.get("level_water", 0.12), lo=0, hi=1),
                    "level_land": _num("water.level_land", wt.get("level_land", 0.2), lo=0, hi=1)}
    out["atmosphere_pass"] = None
    if "atmosphere_pass" in spec:
        out["atmosphere_pass"] = validate_atmosphere_pass(spec["atmosphere_pass"])
        if layers["atmosphere"]:
            raise SpecError("atmosphere_pass: switch layers.atmosphere off; the analytic pass replaces the Cycles volume")
        if "ortho_scale" in cam:
            raise SpecError("atmosphere_pass: needs a perspective camera")
        if out["view_transform"] != "AgX":
            raise SpecError("atmosphere_pass: the composite is graded with one view transform, AgX")
        if out["atmosphere_pass"]["clouds_in_pass"] and layers["clouds"] and (
                out["clouds"]["detail_strength"] != 0.0 or maps["allow_procedural_clouds"]):
            raise SpecError("atmosphere_pass.clouds_in_pass: the pass reproduces the cloud map only; set clouds.detail_strength 0 and no procedural clouds")
    out["limb_atmosphere"] = None             # round 8: absent or null = the analytic pass as before (limb_spec.py)
    if spec.get("limb_atmosphere") is not None:
        import limb_spec
        try:
            out["limb_atmosphere"] = limb_spec.validate_limb_atmosphere(spec["limb_atmosphere"], out["atmosphere_pass"])
        except limb_spec.LimbSpecError as exc:
            raise SpecError(str(exc)) from None
    if layers["cloud_shadows"] and not layers["clouds"]:
        raise SpecError("layers: cloud_shadows needs clouds")
    if layers["specular"] and not layers["surface"]:
        raise SpecError("layers.specular: needs layers.surface (glint is a property of the day-map surface)")

    if require_files:
        needed = required_files(out)
        if data_dir is None:
            raise SpecError("data_dir is required to check the data files (pass require_files=False to skip)")
        if not os.path.isdir(data_dir):
            raise SpecError(f"data_dir {data_dir!r} is not a directory")
        missing = [DATA_FILES[k] for k in needed if not os.path.isfile(os.path.join(data_dir, DATA_FILES[k]))]
        if missing:
            raise SpecError(f"missing data file(s) in {data_dir}: {missing}. Fetch them with fetch_earth_data.py, "
                            "or switch the layer off in the spec; no silent fallback.")
    return out


# Analytic atmosphere pass (atmosphere_pass.py). Every parameter is REQUIRED: a missing one is refused, nothing defaults.
# name -> (kind, lo, hi); kind 'n' number, 'i' integer, 'v' three non-negative numbers (R, G, B).
ATMOSPHERE_PASS_KEYS = {
    "planet_radius_km": ("n", 6300.0, 6400.0),         # scene unit (equatorial radius 1) in km
    "top_km": ("n", 60.0, 200.0),                      # atmosphere top; density tapers to zero below it
    "taper_km": ("n", 1.0, 60.0),                      # width of the smooth taper that ends at top_km
    "rayleigh_scattering_per_m": ("v", 0.0, 1e-3),     # sea-level coefficients for R, G, B
    "rayleigh_scale_height_km": ("n", 1.0, 20.0),
    "mie_scattering_per_m": ("n", 0.0, 1e-3),
    "mie_extinction_ratio": ("n", 1.0, 2.0),
    "mie_scale_height_km": ("n", 0.2, 10.0),
    "mie_g": ("n", 0.0, 0.99),
    "ozone_absorption_per_m": ("v", 0.0, 1e-4),        # peak absorption coefficients for R, G, B
    "ozone_centre_km": ("n", 10.0, 50.0),
    "ozone_half_width_km": ("n", 1.0, 30.0),           # tent profile: zero at centre +- half width
    "view_samples": ("i", 8, 256),
    "lut_r": ("i", 16, 1024),                          # transmittance table: altitude rows
    "lut_mu": ("i", 32, 4096),                         # transmittance table: Sun-angle columns
    "lut_samples": ("i", 8, 4096),                     # light samples per table entry (path to the top of the atmosphere)
    "edge_supersample": ("i", 1, 8),                   # k x k rays for pixels at the limb
    "sky_irradiance": ("b", None, None),               # sky light on the surface (needs the albedo pass)
    # round 5
    "spectral": ("b", None, None),                     # integrate per wavelength (400 to 700 nm), CIE 1931 -> Rec. 709
    "n_wavelengths": ("i", 3, 64),                     # at least 15 when spectral is on
    "solar_temperature_k": ("n", 4000.0, 8000.0),      # black-body Sun for the spectral weights (5772 K, IAU 2015 B3)
    "multiple_scattering": ("b", None, None),          # Hillaire 2020 multiple-scattering table
    "ms_ground_albedo": ("n", 0.0, 1.0),
    "ms_lut_r": ("i", 4, 256),
    "ms_lut_mu": ("i", 8, 512),
    "ms_dirs": ("i", 16, 4096),
    "strat_aerosol_optical_depth": ("n", 0.0, 0.2),    # background stratospheric aerosol (Junge layer), at 550 nm
    "strat_aerosol_centre_km": ("n", 10.0, 40.0),
    "strat_aerosol_width_km": ("n", 1.0, 20.0),        # Gaussian sigma
    "strat_aerosol_angstrom": ("n", 0.0, 4.0),
    "strat_aerosol_g": ("n", 0.0, 0.99),
    # round 6 (ART-DIRECTED, listed in the README): scale the in-scatter on rays that end on the ground or cloud shell,
    # weighted by cos(view-to-normal)^power, so the lit disc centre loses veil and the limb keeps all of it
    "disc_inscatter_scale": ("n", 0.0, 1.0),
    "disc_inscatter_power": ("n", 0.5, 8.0),
    "night_side_floor": ("n", 0.0, 0.5),               # STATED night-side lightening: albedo x this on the dark side
    "lens_blur_px": ("n", 0.0, 3.0),                   # ART-DIRECTED lens softness (Gaussian sigma, pixels)
    "clouds_in_pass": ("b", None, None),               # end cloud-covered rays at the cloud shell, light clouds there
    # round 7 (ART-DIRECTED, listed in the README; each default leaves the round-6 behaviour unchanged)
    "disc_inscatter_limb_cos": ("n", 0.0, 0.9),        # > 0: the disc scale holds all the way to this cos(view, normal), then blends to 1 at grazing
    "star_ray_extinction_power": ("n", 1.0, 12.0),     # > 1: radiance of rays that miss the planet (stars) is multiplied by T^power, not T
    "night_side_cloud_floor_scale": ("n", 0.0, 1.0),   # the night-side floor is multiplied by this on cloud pixels
    # round 8 part 2
    "dither_8bit": ("b", None, None),                  # deterministic ordered (8 x 8 Bayer) dither at the 8-bit step of the PNG (PL-6-2)
    "dither_blue_noise": ("b", None, None),            # round 12 (PL-7 L2): with dither_8bit, a 64 x 64 blue-noise threshold instead of Bayer
    "trace_cache": ("b", None, None),                  # reuse the frame-invariant ray traces across frames (fixed camera and Sun only)
}

# keys added after round 5 may be left out of a shot: the default is "no change" (scale 1 = the round-5 in-scatter)
ATMOSPHERE_PASS_DEFAULTS = {"disc_inscatter_scale": 1.0, "disc_inscatter_power": 2.0, "disc_inscatter_limb_cos": 0.0,
                            "star_ray_extinction_power": 1.0, "night_side_cloud_floor_scale": 1.0,
                            "dither_8bit": False, "dither_blue_noise": False, "trace_cache": False}


def _interp(x):
    if x not in ("linear", "catmull_rom"):
        raise SpecError(f"clouds.interpolation: {x!r} is not linear or catmull_rom")
    return x


def validate_atmosphere_pass(ap):
    path = "atmosphere_pass"
    _check_keys(path, ap, set(ATMOSPHERE_PASS_KEYS),
                required=tuple(sorted(set(ATMOSPHERE_PASS_KEYS) - set(ATMOSPHERE_PASS_DEFAULTS))))
    ap = {**ATMOSPHERE_PASS_DEFAULTS, **ap}
    out = {}
    for k, (kind, lo, hi) in ATMOSPHERE_PASS_KEYS.items():
        if kind == "b":
            out[k] = _bool(f"{path}.{k}", ap[k])
        elif kind == "v":
            vec = _vec3(f"{path}.{k}", ap[k])
            for i, x in enumerate(vec):
                _num(f"{path}.{k}[{i}]", x, lo=lo, hi=hi)
            out[k] = vec
        else:
            out[k] = _num(f"{path}.{k}", ap[k], lo=lo, hi=hi, integer=(kind == "i"))
    if out["dither_blue_noise"] and not out["dither_8bit"]:
        raise SpecError(f"{path}.dither_blue_noise: needs dither_8bit")
    if out["taper_km"] >= out["top_km"]:
        raise SpecError(f"{path}: taper_km must be below top_km")
    if out["ozone_centre_km"] + out["ozone_half_width_km"] > out["top_km"]:
        raise SpecError(f"{path}: the ozone layer must end below top_km")
    if out["strat_aerosol_centre_km"] + 3.0 * out["strat_aerosol_width_km"] > out["top_km"]:
        raise SpecError(f"{path}: the stratospheric aerosol layer must end (centre + 3 sigma) below top_km")
    if out["spectral"]:
        if out["n_wavelengths"] < 15:
            raise SpecError(f"{path}.n_wavelengths: spectral integration needs at least 15 wavelengths")
        # one source of truth: the R, G, B values must follow the laws the spectral mode extends them with
        r, g, b = out["rayleigh_scattering_per_m"]
        for val, lam in ((r, 680.0), (g, 550.0)):
            if b > 0 and abs(val / (b * (440.0 / lam) ** 4) - 1.0) > 0.02:
                raise SpecError(f"{path}.rayleigh_scattering_per_m: not lambda^-4 consistent (spectral mode scales the 440 nm value)")
    return out


def required_files(v):
    """Registry keys a validated spec needs on disk."""
    need = [v["maps"]["day"]] if v["layers"]["surface"] else []
    if v["layers"]["clouds"] and not v["maps"]["allow_procedural_clouds"]:
        need.append(v["maps"]["clouds"])
    if v["layers"]["night_lights"]:
        need.append("night_soft" if v["night_lights"]["soft"] else "night")
    if (v["layers"]["specular"] or (v["layers"]["night_lights"] and v["night_lights"]["suppress_water"])
            or (v["layers"]["surface"] and v["surface"]["hue_limited"]
                and (v["surface"]["water_value"] != 1.0 or v["surface"]["water_saturation"] != 1.0))):
        need.append(v["maps"]["water_mask"])
    return need


# ---------------- round 8 part 2: the hue-limited surface grade (ART-DIRECTED; README "Earth scene, round 8: disc views") ----------------
# The day map's colour (scene-linear, after the sRGB decode) is split into Blender's HSV (hue 0..1, red 0, yellow 1/6, green 1/3).
# Two hue bands get their own saturation and value: ARID (orange-tan, hue about 0.03 to 0.11 in linear light: Sahara 0.084,
# Australia 0.04) and VEGETATION (olive to green, about 0.14 to 0.43: Europe's olive 0.157, Congo 0.25); every other hue keeps
# `saturation` and `value`. Water (the water mask) gets `water_value` on top. Band weights are smoothsteps over the edges below,
# so nothing is cut at a hue boundary. earth_scene.py builds this as shader nodes; hue_grade_hsv is its numpy form (tested).
HUE_GRADE_KEYS = ("desert_saturation", "desert_value", "vegetation_saturation", "vegetation_value", "vegetation_hue_shift",
                  "water_value", "water_saturation")
ARID_HUE_EDGES = (0.0, 0.03, 0.105, 0.13)          # weight rises 0 -> 1 over the first pair, falls 1 -> 0 over the second
VEGETATION_HUE_EDGES = (0.13, 0.155, 0.40, 0.46)   # starts where ARID ends: the weights never sum past 1


def _smoothstep(e0, e1, x):
    import numpy as _np
    t = _np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hue_band_weights(h):
    """(arid, vegetation) weights in 0..1 for Blender HSV hue h (array)."""
    a = _smoothstep(ARID_HUE_EDGES[0], ARID_HUE_EDGES[1], h) * (1.0 - _smoothstep(ARID_HUE_EDGES[2], ARID_HUE_EDGES[3], h))
    g = _smoothstep(VEGETATION_HUE_EDGES[0], VEGETATION_HUE_EDGES[1], h) * (1.0 - _smoothstep(VEGETATION_HUE_EDGES[2], VEGETATION_HUE_EDGES[3], h))
    return a, g


def hue_grade_hsv(h, s, val, water, sf):
    """numpy form of the shader: returns graded (h, s, v). sf is the validated `surface` block; water is the mask 0..1."""
    import numpy as _np
    a, g = hue_band_weights(h)
    other = _np.clip(1.0 - a - g, 0.0, 1.0)
    smul = other * sf["saturation"] + a * sf["desert_saturation"] + g * sf["vegetation_saturation"]
    vmul = other * sf["value"] + a * sf["desert_value"] + g * sf["vegetation_value"]
    vmul = vmul * (1.0 + water * (sf["water_value"] - 1.0))
    smul = smul * (1.0 + water * (sf["water_saturation"] - 1.0))
    h2 = _np.mod(h + g * sf["vegetation_hue_shift"], 1.0)
    return h2, _np.clip(s * smul, 0.0, 1.0), val * vmul


def effective_sun_strength(v):
    """Sun strength (W/m2 scene units) the render and the atmosphere pass actually use: zero when layers.lighting is off."""
    return v["sun"]["strength"] if v["layers"]["lighting"] else 0.0


def cloud_fade_north(lat_deg, c):
    """Round 8 part 2: the factor on cloud cover at latitude lat_deg (degrees north) for the clouds block c: 1 below
    fade_north_deg[0], 0 at and above fade_north_deg[1], linear between; 1 everywhere when the fade is off."""
    import numpy as _np
    fd = c.get("fade_north_deg")
    if not fd:
        return _np.ones_like(_np.asarray(lat_deg, dtype=float))
    return _np.clip((fd[1] - _np.asarray(lat_deg, dtype=float)) / (fd[1] - fd[0]), 0.0, 1.0)


def cloud_alpha_from_grey(grey, c):
    """The documented transfer curve from the NASA cloud map's grey value (0..1) to the shell's coverage alpha.
    c is the validated spec's "clouds" block: x = grey ** gamma; r = clamp((x - contrast_lo) / (contrast_hi - contrast_lo), 0, 1);
    alpha = r * opacity when density is 0, else 1 - exp(-density * r). Scalar form of what earth_scene.py builds as shader
    nodes and atmosphere_pass.CloudCover evaluates per ray (a test keeps the three equal)."""
    x = max(grey, 0.0) ** c["gamma"]
    r = min(1.0, max(0.0, (x - c["contrast_lo"]) / (c["contrast_hi"] - c["contrast_lo"])))
    return 1.0 - math.exp(-c["density"] * r) if c["density"] > 0 else r * c["opacity"]


def load(path, data_dir=None, require_files=True):
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return validate(raw, data_dir=data_dir, require_files=require_files)


# ---------- pure maths ----------

def _unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mv(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def _tr(m):
    return [[m[j][i] for j in range(3)] for i in range(3)]


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def spin_angle_deg(rate_keys, t):
    """Integral of the piecewise-linear rate (deg/s) from 0 to t. Rate before the first key is the first
    key's value (constant), after the last key it stays at the last key's value."""
    keys = [list(k) for k in rate_keys]
    if keys[0][0] > 0:
        keys.insert(0, [0.0, keys[0][1]])
    ang, prev_t, prev_r = 0.0, keys[0][0], keys[0][1]
    for kt, kr in keys[1:]:
        if t <= kt:
            r_t = prev_r + (kr - prev_r) * (t - prev_t) / (kt - prev_t)
            return ang + 0.5 * (prev_r + r_t) * (t - prev_t)
        ang += 0.5 * (prev_r + kr) * (kt - prev_t)
        prev_t, prev_r = kt, kr
    return ang + prev_r * (t - prev_t)


def axis_matrix(axis):
    """Local->world rotation of the spin axis frame at spin angle 0: Rz(azimuth) * Ry(tilt)."""
    return _mm(rot_z(math.radians(axis["azimuth_deg"])), rot_y(math.radians(axis["tilt_deg"])))


def _dir_to_camera(cam):
    """Unit vector from the planet centre (the world origin) to the camera."""
    return _unit(list(cam["position"]))


def initial_spin_offset_rad(v):
    """psi0 so that the longitude facing the camera at t = 0 equals start_lon_deg."""
    loc = _mv(_tr(axis_matrix(v["axis"])), _dir_to_camera(v["camera"]))
    lon0 = math.atan2(loc[1], loc[0])
    return lon0 - math.radians(v["start_lon_deg"])


def planet_matrix(v, t):
    """Local->world 3x3 rotation of the planet at time t seconds: Rz(az) Ry(tilt) Rz(psi0 + spin(t))."""
    psi = initial_spin_offset_rad(v) + math.radians(spin_angle_deg(v["spin"]["rate_deg_per_s"], t))
    return _mm(axis_matrix(v["axis"]), rot_z(psi))


def cloud_matrix(v, t):
    own = v["spin"].get("cloud_rate_deg_per_s")
    if own is not None:      # the shell has its own rate keyframes (absolute deg/s)
        ang = spin_angle_deg(own, t)
    else:
        ang = spin_angle_deg(v["spin"]["rate_deg_per_s"], t) + v["spin"]["cloud_extra_deg_per_s"] * t
    psi = initial_spin_offset_rad(v) + math.radians(ang)
    return _mm(axis_matrix(v["axis"]), rot_z(psi))


def lonlat_of_world_dir(v, t, d):
    """Geographic (lon_deg_east, lat_deg_north) of the surface point whose outward world direction is d."""
    loc = _mv(_tr(planet_matrix(v, t)), _unit(d))
    return math.degrees(math.atan2(loc[1], loc[0])), math.degrees(math.asin(max(-1.0, min(1.0, loc[2]))))


def facing_longitude_deg(v, t):
    """Longitude of the surface point facing the camera (direction to the camera from the planet centre)."""
    return lonlat_of_world_dir(v, t, _dir_to_camera(v["camera"]))[0]


def subsolar_point(v, t=0.0):
    return lonlat_of_world_dir(v, t, v["sun"]["direction"])


def frame_time_s(v, frame):
    """Absolute time of a frame: frame 1 is t = 0 (so a still at frame 73 is 3.0 s at 24 fps)."""
    return (frame - 1) / v["frames"]["fps"]


def wgs84_scale_z(flattening):
    """Object scale along the polar axis for a unit equatorial radius."""
    return 1.0 - flattening


def geo_to_local(lon_deg, lat_deg, radius=1.0):
    la, lo = math.radians(lat_deg), math.radians(lon_deg)
    return [radius * math.cos(la) * math.cos(lo), radius * math.cos(la) * math.sin(lo), radius * math.sin(la)]


def world_point(v, lon_deg, lat_deg, radius=1.0, t=0.0):
    """World position of a geographic point (spherical, ignores flattening) at time t seconds."""
    return _mv(planet_matrix(v, t), geo_to_local(lon_deg, lat_deg, radius))


def apparent_polar_over_equatorial(flattening):
    return 1.0 - flattening


def camera_basis(cam):
    """3x3 row-major matrix whose columns are the camera's right, up and backward (-view) axes in world
    coordinates. The camera looks along -Z of its own frame. 'up' is orthogonalised against the view
    direction; roll_deg turns the camera about the view axis (positive = counter-clockwise seen from behind)."""
    f = _unit([cam["target"][i] - cam["position"][i] for i in range(3)])
    u = cam["up"]
    d = sum(u[i] * f[i] for i in range(3))
    u = [u[i] - d * f[i] for i in range(3)]
    if math.sqrt(sum(x * x for x in u)) < 1e-9:
        raise SpecError("camera.up is parallel to the view direction")
    u = _unit(u)
    r = _unit([f[1] * u[2] - f[2] * u[1], f[2] * u[0] - f[0] * u[2], f[0] * u[1] - f[1] * u[0]])
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    a = math.radians(cam.get("roll_deg", 0.0))
    ca, sa = math.cos(a), math.sin(a)
    r2 = [ca * r[i] + sa * u[i] for i in range(3)]
    u2 = [-sa * r[i] + ca * u[i] for i in range(3)]
    b = [-x for x in f]
    return [[r2[i], u2[i], b[i]] for i in range(3)]


def sun_disc_radiance(strength):
    """Emission strength that makes a disc of the Sun's angular size deliver `strength` W/m2: L = E / Omega."""
    omega = math.pi * math.sin(SUN_ANGULAR_RADIUS_RAD) ** 2
    return strength / omega


def sun_disc_world(v):
    d = v["sun_disc"]["distance"]
    return [x * d for x in v["sun"]["direction"]]


def sun_disc_radius(v):
    """World radius of the disc so that it subtends the Sun's angular radius (x scale) at its distance."""
    return v["sun_disc"]["distance"] * math.tan(SUN_ANGULAR_RADIUS_RAD) * v["sun_disc"]["scale"]
