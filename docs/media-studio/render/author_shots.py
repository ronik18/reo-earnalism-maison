#!/usr/bin/env python3
"""Generate shots/ref-r01.json .. ref-r06.json from geographic intent (pure Python, no Blender).

The JSON files are the source of truth for rendering; this script only turns "camera over lon/lat at
distance d, looking at lon/lat, Sun over lon/lat" into the world-space vectors a spec holds. Re-run it to
regenerate. Each framing is an original composition showing the same attribute as the reference it is
named for; none copies a reference image's framing.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth_spec as ES  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")


def make(name, seed, cam_geo, target_geo, sun_geo, lens, up="north", roll=0.0, heading=None, pitch=0.0,
         layers=None, extra=None, notes=""):
    """cam_geo=(lon,lat,distance_from_centre); target_geo=(lon,lat,radius) or None for 'centre, shifted';
    sun_geo=(lon,lat) subsolar point at t=0; heading/pitch for horizon views (deg, heading from north)."""
    axis = {"tilt_deg": ES.AXIAL_TILT_DEG, "azimuth_deg": 0.0}
    A = ES.axis_matrix(axis)
    lon_c, lat_c, d = cam_geo
    u = ES._mv(A, ES.geo_to_local(lon_c, lat_c))
    pos = [x * d for x in u]
    spin_axis = ES._mv(A, [0, 0, 1])
    if heading is not None:   # horizon view: look along a heading, pitched down from the local horizontal
        lo, la = math.radians(lon_c), math.radians(lat_c)
        east = [-math.sin(lo), math.cos(lo), 0.0]
        north = [-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)]
        up_l = ES.geo_to_local(lon_c, lat_c)
        h = math.radians(heading); p = math.radians(pitch)
        horiz = [math.cos(h) * north[i] + math.sin(h) * east[i] for i in range(3)]
        dir_l = [math.cos(p) * horiz[i] - math.sin(p) * up_l[i] for i in range(3)]
        dir_w = ES._mv(A, dir_l)
        tgt = [pos[i] + 10.0 * dir_w[i] for i in range(3)]
        cam_up = u
    elif target_geo is None:
        tgt = [0.0, 0.0, 0.0]
        cam_up = spin_axis
    else:
        tgt = ES._mv(A, ES.geo_to_local(*target_geo[:2], radius=target_geo[2]))
        cam_up = spin_axis
    if up == "radial":
        cam_up = u
    spec = {
        "name": name, "seed": seed, "notes": notes,
        "camera": {"position": [round(x, 6) for x in pos], "target": [round(x, 6) for x in tgt],
                   "lens_mm": lens, "up": [round(x, 6) for x in cam_up], "roll_deg": roll},
        "sun": {"direction": [round(x, 6) for x in ES._unit(ES._mv(A, ES.geo_to_local(*sun_geo)))], "strength": 5.0},
        "axis": axis, "start_lon_deg": lon_c,
        "spin": {"rate_deg_per_s": [[0.0, 0.0]]},
        "frames": {"start": 1, "end": 1, "fps": 24},
        "render": {"width": 1920, "height": 1080, "samples": 48, "adaptive_threshold": 0.005},
        "layers": layers or {},
    }
    if extra:
        spec.update(extra)
    return spec


def shift_target_right(spec, amount):
    """Move the aim point sideways so the globe sits left of centre (composition)."""
    b = ES.camera_basis({**spec["camera"], "up": spec["camera"]["up"]})
    right = [b[i][0] for i in range(3)]
    spec["camera"]["target"] = [round(amount * right[i], 6) for i in range(3)]


SHOTS = []

# Round 7 (ART-DIRECTED, README): the day map's grade. Round 6 used saturation 0.85 / value 0.9 and land read blue-grey; AgX then flattens
# colour. 1.25 / 1.0 lets forest read green and desert tan (review N6). One value for every day view and plate.
SURF7 = {"saturation": 1.25, "value": 1.0}
SOFT_LIGHTS = {"soft": True, "ambient": 0.0}
COMMON = {"surface": dict(SURF7), "night_lights": dict(SOFT_LIGHTS),
          "water": {"roughness_water": 0.6, "level_water": 0.05}, "exposure": -0.5}
# Limb atmosphere (R02, R03). MODELLED: blue Rayleigh-like scatter layer plus an absorption volume whose per-channel ratio is the
# Rayleigh 1 : 2.6 : 5.9 (blue removed from the Sun path most). ART-DIRECTED: every density and scale height, the warm aerosol band.
ATM_LIMB = {"density": 25.0, "scale_height": 0.005, "anisotropy": 0.3,
            "warm_layer": {"density": 300.0, "scale_height": 0.001, "rgb": [1.0, 0.45, 0.1], "anisotropy": 0.4},
            "absorption": {"density": 70.0, "scale_height": 0.005}}

# Round 4: the Cycles atmosphere volume is replaced by the analytic single-scattering pass (atmosphere_pass.py) on every view.
# Coefficients: Rayleigh and Mie from Bruneton and Neyret 2008 (Rayleigh after Nishita et al. 1993), ozone from Bruneton's 2017
# reference implementation; sources and the art-directed list are in the README ("Earth scene, round 4").
ATMOSPHERE_PASS = {"planet_radius_km": 6378.137, "top_km": 100.0, "taper_km": 20.0,
                   "rayleigh_scattering_per_m": [5.8e-6, 13.5e-6, 33.1e-6], "rayleigh_scale_height_km": 8.0,
                   "mie_scattering_per_m": 21e-6, "mie_extinction_ratio": 1.1, "mie_scale_height_km": 1.2, "mie_g": 0.76,
                   "ozone_absorption_per_m": [0.650e-6, 1.881e-6, 0.085e-6], "ozone_centre_km": 25.0, "ozone_half_width_km": 15.0,
                   "view_samples": 32, "lut_r": 128, "lut_mu": 512, "lut_samples": 256, "edge_supersample": 4,
                   "sky_irradiance": True,
                   # round 5: spectral integration (16 wavelengths 400 to 700 nm, CIE 1931 -> Rec. 709, black-body Sun at the
                   # IAU 2015 nominal 5772 K) and the Hillaire 2020 multiple-scattering table (ground albedo 0.3, Earth's mean
                   # planetary albedo; 64 directions as in the paper). Per-view values below override the last three.
                   "spectral": True, "n_wavelengths": 16, "solar_temperature_k": 5772.0,
                   "multiple_scattering": True, "ms_ground_albedo": 0.3, "ms_lut_r": 32, "ms_lut_mu": 48, "ms_dirs": 64,
                   # background stratospheric aerosol (Junge layer, sulphate, volcanically quiet years): optical depth 0.005 at
                   # 550 nm, centred at 20 km, sigma 6 km, Angstrom exponent 1.5, asymmetry g 0.7. Order of magnitude of the SAGE II
                   # background climatology (Thomason et al. 2008); values typed from memory, not checked here.
                   "strat_aerosol_optical_depth": 0.005, "strat_aerosol_centre_km": 20.0, "strat_aerosol_width_km": 6.0,
                   "strat_aerosol_angstrom": 1.5, "strat_aerosol_g": 0.7,
                   # round 6 (art-directed): the lit disc centre keeps half of the in-scatter, the limb all of it (cos^2 weight);
                   # round 5 read as a milky veil over the day side (independent review of round 5)
                   "disc_inscatter_scale": 0.2, "disc_inscatter_power": 2.0,
                   # round 7 (ART-DIRECTED): the scale holds out to cos(view, normal) 0.12 (about 0.5 per cent of the radius from the limb), so there is no
                   # pale ring inside the limb (review N5); rays that miss the planet are untouched
                   "disc_inscatter_limb_cos": 0.12,
                   "night_side_floor": 0.0, "lens_blur_px": 0.0, "clouds_in_pass": False}
NO_VOLUME = {"atmosphere": False}
# Clouds (round 4): shell 1.0015 R (about 9.6 km, so shadows sit under their clouds), coverage as optical depth, no procedural grain.
CLOUDS4 = {"shell_radius": 1.0015, "density": 3.0, "detail_strength": 0.0}
R4 = {"atmosphere_pass": ATMOSPHERE_PASS, "view_transform": "AgX", "look": "AgX - Medium High Contrast"}


def r4(spec, exposure):
    """Switch a round-3 spec to the round-4 pipeline: no volume, analytic pass, AgX, the stated exposure."""
    spec.pop("atmosphere", None)
    spec["layers"] = {**spec.get("layers", {}), **NO_VOLUME}
    spec.update(R4)
    spec["exposure"] = exposure
    if spec["layers"].get("clouds", True):
        spec["clouds"] = {**spec.get("clouds", {}), **CLOUDS4}
        spec["clouds"].pop("opacity", None)      # unused when density drives coverage
    return spec


# R01: full disc, geometry, true geography, natural colour, real cloud cover. Africa / Arabia / India, disc centred and
# filling about 82 percent of the frame height, Sun from the right, glint kept below clipping.
SHOTS.append(make("ref-r01", 101, (45.0, 12.0, 10.3), None, (68.0, 14.0), 85, extra={**COMMON, "surface": dict(SURF7)},
                  notes="Full disc, Afro-Eurasia, centred, about 82 percent of frame height. Attribute: geometry, geography, colour, cloud cover (R01)."))

# R02: edge-on sunrise limb from orbital height (~400 km = 0.063 R), looking east; the Sun is placed 0.8 deg above the
# geometric limb, drawn as a disc with the Sun's real angular size, with a restrained compositor bloom.
# Round 4: 85 mm (was 35 mm) so the real-scale band (about 30 km, 0.45 km per pixel at the horizon) shows its strata; pitch 18.2 deg
# puts the geometric horizon (dip 19.8 deg) about 1.6 deg below the frame centre.
SHOTS.append(make("ref-r02", 102, (20.0, 0.0, 1.063), None, (20.0 + 90 + 18.8, 0.0), 85, up="radial",
                  heading=90.0, pitch=18.2,
                  extra={"atmosphere": ATM_LIMB, **COMMON,
                         "sun_disc": {"enabled": True}, "bloom": {"enabled": True, "threshold": 3.0, "strength": 0.00003, "size": 0.5},
                         "exposure": -0.6},
                  layers={"clouds": False, "cloud_shadows": False, "night_lights": False},
                  notes="Horizon view, looking east from 400 km, Sun disc 0.8 deg above the geometric limb. Attribute: thin layered atmosphere (R02)."))

# R03: sunset limb, rolled horizon, wider lens, Sun just below the limb (hidden), twilight gradient from the warm layer.
# Round 4: 50 mm (was 28 mm) and pitch 15.5 deg so the real-scale band is resolved (about 0.8 km per pixel at the horizon).
SHOTS.append(make("ref-r03", 103, (105.0, 8.0, 1.063), None, (105.0 - 90 - 20.2, -4.0), 50, up="radial",
                  roll=-8.0, heading=268.0, pitch=15.5,
                  extra={"atmosphere": ATM_LIMB, **COMMON,
                         "bloom": {"enabled": False}, "exposure": 0.3},
                  layers={"clouds": False, "cloud_shadows": False, "night_lights": False},
                  notes="Horizon view, looking west, Sun 0.4 deg below the geometric limb (not visible), 8 deg roll. Attribute: twilight gradient, no neon halo (R03)."))

# R04: oblique close view from 0.9 R above the surface, global cloud structure over real coastlines, stars on.
SHOTS.append(make("ref-r04", 104, (55.0, -6.0, 1.9), (88.0, 26.0, 1.0), (100.0, 10.0), 35,
                  layers={"stars": True},
                  extra={"stars": {"strength": 1.4, "density": 0.9}, **COMMON,
                         "clouds": {"shell_radius": 1.002, "detail_scale": 250.0, "detail_strength": 0.6, "opacity": 0.6}},
                  notes="Oblique view over the Arabian Sea toward South Asia. Attribute: cloud structure over coastlines (R04)."))

# R05: night side, restrained city lights; Sun behind the planet leaves a thin lit crescent at one limb.
SHOTS.append(make("ref-r05", 105, (75.0, 30.0, 3.9), None, (75.0 + 168.0, -8.0), 35,
                  extra={"night_lights": {"strength": 0.6, "gamma": 1.6, "ambient": 0.0, "soft": True}, "view_transform": "AgX",
                         "surface": COMMON["surface"], "water": COMMON["water"]},
                  notes="Night side over Eurasia, Sun behind the planet. Attribute: night lights, restrained brightness (R05)."))

# R06: terminator with city lights, oblique over the Mediterranean at dusk.
SHOTS.append(make("ref-r06", 106, (12.0, 4.0, 2.3), (10.0, 40.0, 1.0), (12.0 - 88.0, 8.0), 40,
                  extra={**COMMON, "atmosphere": {"density": 5.0}},
                  notes="Dusk terminator across Europe and North Africa. Attribute: day/night boundary with city lights (R06)."))
# Single scattering only: with one volume bounce the atmosphere gives mottled noise over the terminator (diagnosed round 2).
SHOTS[-1]["render"]["volume_bounces"] = 0

# Round 4 exposures (AgX), one view transform for all six; the differences are listed in the README.
R4_EXPOSURE = {"ref-r01": -0.4, "ref-r02": 3.5, "ref-r03": 3.5, "ref-r04": -0.3, "ref-r05": 0.0, "ref-r06": -0.3}
for _s in SHOTS:
    r4(_s, R4_EXPOSURE[_s["name"]])

# ---- Round 5 (review round 4, section 5) ----
# Every view: spectral + multiple scattering (in ATMOSPHERE_PASS), lens softness 0.6 px (ART-DIRECTED, one value for all),
# clouds lit inside the pass at the cloud shell (clouds_in_pass). Round 6 swaps the cloud data (r6 below).
# STATED night-side floors (albedo x floor on the dark side, see README): limb views 0.002 (airglow level), R05 and R06 0.02.
R5_FLOOR = {"ref-r01": 0.0, "ref-r02": 0.002, "ref-r03": 0.002, "ref-r04": 0.0, "ref-r05": 0.02, "ref-r06": 0.02}
R2_TANGENT_KM = 8.0            # R02: the Sun's centre is seen through the atmosphere at this tangent height
R2_HEADING = 86.0              # R02: look 4 deg north of the Sun's azimuth, so the Sun sits right of centre (no mirror symmetry)


def r5(spec):
    n = spec["name"]
    spec["atmosphere_pass"] = {**spec["atmosphere_pass"], "lens_blur_px": 0.6, "night_side_floor": R5_FLOOR[n],
                               "clouds_in_pass": True}
    lay = spec["layers"]
    if n in ("ref-r02", "ref-r03"):            # round 5: a low cloud shell in the limb views too, lit in the pass
        lay["clouds"] = True; lay["cloud_shadows"] = True
        spec["clouds"] = {**spec.get("clouds", {}), **CLOUDS4}
        spec["clouds"].pop("opacity", None)
    if n == "ref-r02":
        # round 5: at 1.0015 R the shell's grazing edge drew a thin line across R02's orange layer (seen at 100 per cent);
        # 1.0005 R (about 3 km, low cloud) puts that edge inside the warm layer's foot. ART-DIRECTED.
        spec["clouds"]["shell_radius"] = 1.0005
    return spec


for _s in SHOTS:
    r5(_s)

# R02: Sun on the horizon. Camera 400 km (1.063 R) over 20 E on the equator; the Sun in the equatorial plane, depressed
# below the camera's horizontal by d where (R + h) = 1.063 R cos d for the tangent height h above; the camera looks along
# heading R2_HEADING with the round-4 pitch.
_d2 = math.degrees(math.acos((1.0 + R2_TANGENT_KM / 6378.137) / 1.063))
SHOTS[1] = r5(r4(make("ref-r02", 102, (20.0, 0.0, 1.063), None, (20.0 + 90.0 + _d2, 0.0), 85, up="radial",
                      heading=R2_HEADING, pitch=18.2,
                      extra={**COMMON, "sun_disc": {"enabled": True},
                             # glare: ART-DIRECTED strength (was 3e-5, invisible); its colour is the attenuated disc's
                             "bloom": {"enabled": True, "threshold": 3.0, "strength": 0.001, "size": 0.5}},
                      layers={"clouds": True, "cloud_shadows": True, "night_lights": False},
                      notes=f"Horizon view from 400 km looking 4 deg north of east; the Sun's centre {_d2:.2f} deg below the "
                            f"camera's horizontal, seen through the atmosphere at {R2_TANGENT_KM:.0f} km tangent height, right "
                            "of centre. Attribute: edge-on sunrise, thin layered atmosphere (R02)."), 3.5))

# R04: a broader sun sheen on the sea (round-4 review: flat ocean): specular level 0.15 (was 0.05) and roughness 0.3 (was
# 0.6), inside the round-3 "soft glint" bound (level at most 0.15, roughness at least 0.25); art-directed values.
SHOTS[3]["water"] = {"roughness_water": 0.3, "level_water": 0.15}


# ---- Round 6: NASA's own maps ----
# Day map: NASA Blue Marble Next Generation, January 2004. Close or oblique views use the 21600 x 10800 original; the others the
# 8192 x 4096 Lanczos working copy of it (derive_day_8k.py). Cloud layer: NASA's cloud_combined_2048.tif, bilinear, no added
# detail, through ONE documented transfer curve, earth_spec.cloud_alpha_from_grey:
#   x = grey ** gamma; r = clamp((x - contrast_lo) / (contrast_hi - contrast_lo), 0, 1); alpha = r * opacity.
# ART-DIRECTED (stated): gamma 1.0 (the grey is used as it is), contrast_lo 0.03 (the map's own noise floor: 10 per cent of its
# texels are at or below 0.008), contrast_hi 0.85 (about its 99th percentile, 0.859, so the densest cloud is opaque), opacity 1.0.
CLOUDS6 = {"density": 0.0, "opacity": 1.0, "gamma": 1.0, "contrast_lo": 0.03, "contrast_hi": 0.85, "detail_strength": 0.0,
           "interpolation": "catmull_rom"}
DAY_21K = ("ref-r04", "ref-r06")           # the closest views


def r6(spec):
    n = spec["name"]
    if spec["layers"].get("clouds", True):
        spec["clouds"] = {**CLOUDS6, "shell_radius": spec.get("clouds", {}).get("shell_radius", 1.0015)}
    spec["maps"] = {"day": "day_21k" if n in DAY_21K else "day_8k", "clouds": "clouds"}
    return spec


for _s in SHOTS:
    r6(_s)


# ---------------- film plates, cloud-free (direction manifest v4, "Distinct Earth plates and moving clips") ----------------
# Each entry is the plan's written view. Only the plates whose cloud layer is "none" are authored here (PL-3, PL-4, PL-5,
# PL-6, PL-12); the cloud-dependent plates wait for a real cloud layer. Figures the plan does not give are marked CHOSEN
# and listed in the README for the principal. The plan's stills are 3840 x 2160; this lane renders 1920 x 1080 as asked.
PLATE_SPEC = {
    # name: centre (lon, lat), camera distance R, vertical field of view deg, subsolar (lon, lat), image-up rule
    "pl-03": {"centre": (20.0, 25.0), "distance": 3.0, "vfov": 41.0, "sun": (20.0, 20.0), "up": "north",
              "plan_fill_pct": 39.5, "plan_height_pct": 95.0,
              "notes": "PL-3 graticule view: centred 25 N 20 E (REFRAMED from the plan's 45 N: the round-5 review found the equator "
                       "inside the caption zone; round 6 used 30 N and the equator sat at y about 870, 55 px above the zone; round 7 "
                       "decision: 25 N, so it clears y 929 of 1080 by about 100 px), 3.0 R, vertical FOV 41 deg, Sun "
                       "behind the camera and high (subsolar 20 N 20 E). Day map, atmosphere, WGS 84; no clouds, lights, glint or stars."},
    "pl-04": {"centre": (0.0, 0.0), "distance": 3.0, "vfov": 41.0, "sun": (-40.0, 0.0), "up": "north",
              "plan_fill_pct": 39.5, "plan_height_pct": 95.0,
              "notes": "PL-4 equatorial-plane view: centred 0 N 0 E, 3.0 R in the equatorial plane, vertical FOV 41 deg, Sun "
                       "40 deg to the left of the view axis in the equatorial plane (subsolar 0 N 40 W). Layers as PL-3."},
    "pl-05": {"centre": (90.0, 0.0), "distance": 3.0, "vfov": 41.0, "sun": (180.0, 0.0), "up": "north",
              "plan_fill_pct": 39.5, "plan_height_pct": 95.0, "night_side_floor": 0.03,
              "notes": "PL-5: as PL-4, centred 0 N 90 E, Sun 90 deg to the right of the view axis (subsolar 0 N 180 E), half "
                       "lit, vertical terminator. NIGHT SIDE LIGHTENED (stated floor, night_side_floor 0.03), to be stated in the credit."},
    "pl-06": {"centre": (0.0, 90.0), "distance": 3.1, "vfov": 41.0, "sun": (0.0, 23.44), "up": "meridian0_down",
              "plan_fill_pct": 36.7, "plan_height_pct": 91.0, "maps": {"day": "day_8k_june", "clouds": "clouds"},
              "notes": "PL-6 pole-on: 3.1 R over the north pole, vertical FOV 41 deg, 0 deg meridian at 6 o'clock, the PLAN'S Sun (subsolar "
                       "23.44 N 0 E: 66.56 deg from the view axis, so the pole is lit at 23 deg elevation and the terminator is an arc across "
                       "the top). Round 6 had moved the Sun to 78 N, which the Earth cannot have; the principal rejected that. June day map "
                       "(NASA BMNG June 2004, the month in which the pole is lit), seam along the 180 degree meridian repaired in the derived "
                       "copy. No sea-ice layer: the NASA files in hand carry none. Any rim in night is left to the overlay."},
    "pl-12": {"centre": (0.0, 35.0), "distance": 12.0, "vfov": 38.0, "sun": (35.0, 10.0), "up": "north",
              "plan_fill_pct": 2.6, "plan_height_pct": 24.0,
              "notes": "PL-12 geostationary ring view: planet centred, camera 12 R from the centre and 35 deg above the "
                       "equatorial plane over 0 E, vertical FOV 38 deg. 'Sun behind and to the right': subsolar 10 N 35 E is "
                       "CHOSEN (the plan gives no figure; 40.5 deg from the view axis). Ring and satellite are overlay."},
}
PLATE_EXPOSURE = -0.4          # AgX, as R01 (a day full-disc view)
PLATE_LENS_BLUR = 0.6          # the same art-directed lens softness as the reference views


def lens_for_vfov(vfov_deg, sensor_mm=36.0, width=1920, height=1080):
    """Blender sensor fit AUTO: the sensor width spans the image width, so the vertical field of view is
    2 atan(sensor x H / W / 2 / lens)."""
    return sensor_mm * height / width / 2.0 / math.tan(math.radians(vfov_deg) / 2.0)


def make_plate(name, p):
    axis = {"tilt_deg": ES.AXIAL_TILT_DEG, "azimuth_deg": 0.0}
    A = ES.axis_matrix(axis)
    lon_c, lat_c = p["centre"]
    u = ES._mv(A, ES.geo_to_local(lon_c, lat_c))
    pos = [x * p["distance"] for x in u]
    if p["up"] == "north":
        up = ES._mv(A, [0.0, 0.0, 1.0])
        start_lon = lon_c
    elif p["up"] == "meridian0_down":       # pole-on: image up points along the 180 deg meridian, so 0 deg is at 6 o'clock
        up = ES._mv(A, ES.geo_to_local(180.0, 0.0))
        start_lon = 0.0
    else:
        raise ValueError(p["up"])
    ap = {**ATMOSPHERE_PASS, "lens_blur_px": PLATE_LENS_BLUR, "night_side_floor": p.get("night_side_floor", 0.0)}
    spec = {
        "name": name, "seed": 300 + int(name[-2:]), "notes": p["notes"],
        **({"maps": p["maps"]} if "maps" in p else {}),
        "camera": {"position": [round(x, 9) for x in pos], "target": [0.0, 0.0, 0.0],
                   "lens_mm": round(lens_for_vfov(p["vfov"]), 6), "up": [round(x, 9) for x in up], "roll_deg": 0.0},
        "sun": {"direction": [round(x, 9) for x in ES._unit(ES._mv(A, ES.geo_to_local(*p["sun"])))], "strength": 5.0},
        "axis": axis, "start_lon_deg": start_lon,
        "spin": {"rate_deg_per_s": [[0.0, 0.0]]},
        "frames": {"start": 1, "end": 1, "fps": 24},
        "render": {"width": 1920, "height": 1080, "samples": 48, "adaptive_threshold": 0.005},
        "layers": {"clouds": False, "cloud_shadows": False, "night_lights": False, "specular": False, "stars": False,
                   "atmosphere": False},
        "surface": dict(SURF7),
        "atmosphere_pass": ap, "view_transform": "AgX", "look": "AgX - Medium High Contrast", "exposure": PLATE_EXPOSURE,
    }
    if p["up"] == "meridian0_down":
        # Over the pole the 'longitude facing the camera' is atan2 of two rounding residues: pin start_lon_deg to that
        # value so the spin offset is zero and geographic longitudes are the axis frame's (checked by a spec test).
        v = ES.validate(spec, require_files=False)
        loc = ES._mv(ES._tr(ES.axis_matrix(v["axis"])), ES._unit(v["camera"]["position"]))
        spec["start_lon_deg"] = math.degrees(math.atan2(loc[1], loc[0]))
    return spec


PLATES = [make_plate(n, p) for n, p in PLATE_SPEC.items()]


# ---------------- round 6: the cloud-dependent plates and the three clips (direction manifest v4) ----------------
# Same table, same formula as above. Everything the plan leaves open is marked CHOSEN in `notes` and in the README.
def point_along(lon, lat, bearing, dist):
    """Great-circle point `dist` degrees from (lon, lat) on initial bearing `bearing` (degrees from north, east positive)."""
    la, lo, b, d = (math.radians(x) for x in (lat, lon, bearing, dist))
    la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(b))
    lo2 = lo + math.atan2(math.sin(b) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
    return ((math.degrees(lo2) + 540.0) % 360.0 - 180.0, math.degrees(la2))


def bearing_to(lon1, lat1, lon2, lat2):
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    return math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) % 360.0


def horizon_dip_deg(distance):
    return math.degrees(math.acos(1.0 / distance))


def r6_cloud_pass(floor, lens=PLATE_LENS_BLUR):
    return {**ATMOSPHERE_PASS, "lens_blur_px": lens, "night_side_floor": floor, "clouds_in_pass": True}


STARS6 = {"strength": 1.4, "density": 0.9}      # as R04: faint invented star points, no constellation
N_COMMON = {"surface": dict(SURF7), "water": {"roughness_water": 0.6, "level_water": 0.05}}


def centred6(name, seed, centre, distance, vfov, sun, notes, clouds, layers, exposure, floor=0.0, up="north", roll=0.0,
             extra=None, width=1920, height=1080, frames=(1, 1), spin=None, start_lon=None):
    """A planet-centred view (camera on the radial through `centre`, aimed at the planet's centre) with the round-6 layers."""
    axis = {"tilt_deg": ES.AXIAL_TILT_DEG, "azimuth_deg": 0.0}
    A = ES.axis_matrix(axis)
    lon_c, lat_c = centre
    u = ES._mv(A, ES.geo_to_local(lon_c, lat_c))
    if up == "north":
        upv = ES._mv(A, [0.0, 0.0, 1.0])
    elif up == "meridian0_up":                # pole-on: image up points along the 0 degree meridian (12 o'clock)
        upv = ES._mv(A, ES.geo_to_local(0.0, 0.0))
    else:
        raise ValueError(up)
    spec = {
        "name": name, "seed": seed, "notes": notes,
        "camera": {"position": [round(x * distance, 9) for x in u], "target": [0.0, 0.0, 0.0],
                   "lens_mm": round(lens_for_vfov(vfov, width=width, height=height), 6),
                   "up": [round(x, 9) for x in upv], "roll_deg": roll},
        "sun": {"direction": [round(x, 9) for x in ES._unit(ES._mv(A, ES.geo_to_local(*sun)))], "strength": 5.0},
        "axis": axis, "start_lon_deg": lon_c if start_lon is None else start_lon,
        "spin": spin or {"rate_deg_per_s": [[0.0, 0.0]]},
        "frames": {"start": frames[0], "end": frames[1], "fps": 24},
        "render": {"width": width, "height": height, "samples": 48, "adaptive_threshold": 0.005},
        "layers": layers,
        "maps": {"day": "day_8k", "clouds": "clouds"},
        "atmosphere_pass": r6_cloud_pass(floor), "view_transform": "AgX", "look": "AgX - Medium High Contrast",
        "exposure": exposure,
    }
    if clouds is not None:
        spec["clouds"] = {**CLOUDS6, "shell_radius": 1.0015, **clouds}
    if extra:
        spec.update(extra)
    if up == "meridian0_up":                  # pin the spin offset to zero over the pole (as make_plate does for PL-6)
        v = ES.validate(spec, require_files=False)
        loc = ES._mv(ES._tr(ES.axis_matrix(v["axis"])), ES._unit(v["camera"]["position"]))
        spec["start_lon_deg"] = math.degrees(math.atan2(loc[1], loc[0]))
    return spec


GLINT_OFF = {"specular": False}
FULL_CLOUDS = {"clouds": True, "cloud_shadows": True, "night_lights": False, "stars": False, "atmosphere": False}
PLATES6 = []

# PL-1: full disc, Afro-Eurasia, 20 N 40 E, 5.2 R, 24 deg, Sun 25 deg right of the axis (subsolar 15 N 65 E: 24.4 deg).
PLATES6.append(centred6(
    "pl-01", 401, (40.0, 20.0), 5.2, 24.0, (65.0, 15.0),
    "PL-1: full disc, centred 20 N 40 E, 5.2 R, vertical FOV 24 deg (disc 92 per cent of the height), north up (axis vertical in the image, as R01), "
    "subsolar 15 N 65 E (24.4 deg right of the view axis). NASA cloud layer with shadows, water glint kept soft, no night lights or stars. "
    "First frame of MV-3 at 1920 x 1080.", {}, FULL_CLOUDS, -0.4, extra=N_COMMON))

# MV-1 / PL-2: camera on the equator at 20 E, 2.95 R (disc 91 per cent of the height; the plan's slow push to 95 per cent is a camera
# animation this scene module does not have: the still and the measurement use the start distance), 43 deg, Sun 55 deg right of the
# axis and 10 deg above the equatorial plane (subsolar 75 E 10 N), the axis leaning right (roll +23.44 deg), spin 6 deg/s until 11.2 s,
# then the ground stops dead (a 1 ms ramp) while the shell keeps 6 deg/s.
MV1_SPIN = {"rate_deg_per_s": [[0.0, 6.0], [11.2, 6.0], [11.201, 0.0]], "cloud_rate_deg_per_s": [[0.0, 6.0]]}
MV1_NOTES = ("MV-1 hook, equator at 20 E at the start, 2.95 R, vertical FOV 43 deg, Sun 55 deg right of the axis and 10 deg above the "
             "equatorial plane (subsolar 75 E 10 N), axis tilt leaning right (roll 23.44 deg, CHOSEN reading of the plan's 'leaning right'), "
             "spin 6 deg/s west to east for 11.2 s then the ground stops, the cloud shell keeps 6 deg/s. The plan's push-in (disc 91 to 95 per "
             "cent) is not modelled: this scene module has a static camera, so the clip, if rendered, is pushed in compositing. Glint off.")
MV1 = centred6("mv-1", 411, (20.0, 0.0), 2.95, 43.0, (75.0, 10.0), MV1_NOTES, {}, {**FULL_CLOUDS, **GLINT_OFF}, -0.4, roll=23.44,
               extra=N_COMMON, frames=(1, 358), spin=MV1_SPIN)
PL2 = centred6("pl-02", 402, (20.0, 0.0), 2.95, 43.0, (75.0, 10.0),
               "PL-2 = frame 355 of MV-1 (t = 14.75 s; MV-1 is 358 frames in timing-v3.json): the ground has been stopped since 11.2 s, the cloud shell is 21.3 deg east of where it "
               "turned with the ground. " + MV1_NOTES, {}, {**FULL_CLOUDS, **GLINT_OFF}, -0.4, roll=23.44, extra=N_COMMON,
               frames=(355, 355), spin=MV1_SPIN)
PLATES6.append(PL2)

# PL-7: edge-on sunrise limb. 400 km (1.063 R) over 5 N 40 E, heading east, pitch 18.9 deg, 20 deg field of view; the Sun 3 deg below the
# limb, to the right (CHOSEN: 8 deg of azimuth to the right of the heading); faint stars; clouds with shadows; Sun not drawn (it is below the limb).
def limb_view(name, seed, cam_geo, lens, heading, pitch, roll, sun_az_offset, sun_below_limb, exposure, floor, notes, extra=None,
              stars=None, ap_extra=None):
    lon, lat, d = cam_geo
    dep = horizon_dip_deg(d) + sun_below_limb            # the Sun's depression below the camera's horizontal
    slon, slat = point_along(lon, lat, (heading + sun_az_offset) % 360.0, 90.0 + dep)
    s = make(name, seed, cam_geo, None, (slon, slat), lens, up="radial", roll=roll, heading=heading, pitch=pitch,
             layers={**FULL_CLOUDS, "stars": stars is not None},
             extra={**N_COMMON, **({"stars": stars} if stars else {}), "night_lights": {"soft": True, "ambient": 0.0}, **(extra or {})},
             notes=notes)
    s["render"]["samples"] = 48
    s.update({"atmosphere_pass": {**r6_cloud_pass(floor), **(ap_extra or {})}, "view_transform": "AgX", "look": "AgX - Medium High Contrast", "exposure": exposure,
              "maps": {"day": "day_8k", "clouds": "clouds"}, "clouds": {**CLOUDS6, "shell_radius": 1.0005}})
    s["spin"] = {"rate_deg_per_s": [[0.0, 0.0]]}
    return s


# Round 7: PL-7 has NO stars (the Sun is up; R02 and R03 show none at sunrise exposure; review N1). PL-8 keeps stars but faint, sparse and behind the
# air: strength 0.25, density 0.97 (about 3 per cent of the cells hold a star), and star radiance sees T^6 so the lit band hides them (ART-DIRECTED).
STARS8 = {"strength": 0.25, "density": 0.97}
PLATES6.append(limb_view(
    "pl-07", 407, (40.0, 5.0, 1.063), lens_for_vfov(20.0), 90.0, 18.9, 0.0, 8.0, 3.0, 3.5, 0.005,
    "PL-7: edge-on sunrise limb from 400 km over 5 N 40 E, heading east, pitch 18.9 deg (the horizon dips 19.8 deg), vertical FOV 20 deg, the "
    "Sun 3 deg below the limb and 8 deg to the right of the heading (CHOSEN azimuth), not drawn (below the limb); NASA cloud layer as a low "
    "shell (1.0005 R) with shadows; NO stars (round 7); night side floor 0.005 (earthshine and airglow level, ART-DIRECTED, raised from 0.002 so the "
    "day map and cloud layer under the dawn read faintly)."))
PLATES6.append(limb_view(
    "pl-08", 408, (60.0, 10.0, 1.094), lens_for_vfov(20.0), 268.0, 22.0, -25.0, 0.0, 8.0, 5.0, 0.0006,
    "PL-8: twilight limb from 600 km over 10 N 60 E, heading west (the dusk side, CHOSEN 268 deg), pitch 22 deg (the horizon dips 23.8 deg), roll -25 "
    "deg (camera clockwise: the limb rises to the right), vertical FOV 20 deg, the Sun 8 deg below the limb straight ahead; NASA cloud layer as a "
    "low shell with shadows; faint sparse invented stars hidden by the air (round 7); exposure +5.0 stops so the band reads, night floor 0.0006 so "
    "the surface under it stays dark.", stars=STARS8, ap_extra={"star_ray_extinction_power": 6.0}))

# PL-9: Mediterranean day and night composite. 35 N 20 E, 2.95 R, 43 deg, Sun exactly 85 deg to the left of the view axis (west).
_sl = point_along(20.0, 35.0, 270.0, 85.0)
PLATES6.append(centred6(
    "pl-09", 409, (20.0, 35.0), 2.95, 43.0, _sl,
    "PL-9: day and night composite, centred 35 N 20 E, 2.95 R, vertical FOV 43 deg, Sun 85 deg to the left of the view axis (subsolar "
    f"{_sl[1]:.2f} N {_sl[0]:.2f} E, due west of the centre by great circle), terminator in the right third. NASA cloud layer, night lights "
    "(soft map) only on the night side, night side lightened (floor 0.02, to be stated in the credit). Labels are overlay.",
    {}, {**FULL_CLOUDS, "night_lights": True}, -0.3, floor=0.02, extra={**N_COMMON, "night_lights": {"soft": True, "ambient": 0.0}}))

# PL-10: Eurasian night side, 35 N 70 E, 2.95 R, 43 deg, Sun 150 deg from the axis toward the upper right (CHOSEN bearing 45 deg).
_sl = point_along(70.0, 35.0, 45.0, 150.0)
PLATES6.append(centred6(
    "pl-10", 410, (70.0, 35.0), 2.95, 43.0, _sl,
    f"PL-10: night side, centred 35 N 70 E, 2.95 R, vertical FOV 43 deg, Sun 150 deg from the view axis on bearing 45 deg (CHOSEN, upper right; "
    f"subsolar {_sl[1]:.2f} N {_sl[0]:.2f} E): a thin lit crescent at the upper right limb. NASA cloud layer, restrained soft night lights, night side "
    "lightened (floor 0.02, to be stated in the credit).",
    {}, {**FULL_CLOUDS, "night_lights": True}, 0.0, floor=0.02,
    extra={**N_COMMON, "night_lights": {"strength": 0.6, "gamma": 1.6, "ambient": 0.0, "soft": True}}))

# PL-11: round 7 REFRAME (forced by the data): the plan's oblique view from 1.35 R put the near clouds at about 3 km per pixel, where the 2048 px
# cloud map (one texel about 20 km) smears into streaks (review N3). The closest framing at which the map holds is a camera 4.0 R over 15 N 65 E,
# vertical FOV 33 deg (disc about 88 per cent of the height; ground footprint median about 16 km per pixel, 5th percentile about 11), Sun behind
# the camera at 40 deg elevation, as the plan says. The camera aims at the planet's centre; the obliqueness is carried by the low Sun.
_h = bearing_to(65.0, 15.0, 57.0, 10.0)
_sl = point_along(65.0, 15.0, (_h + 180.0) % 360.0, 90.0 - 40.0)
_p11 = centred6("pl-11", 411, (65.0, 15.0), 4.0, 33.0, _sl,
                f"PL-11 (REFRAMED in round 7 by the cloud data's resolution, see the README): camera 4.0 R over 15 N 65 E aimed at the planet's centre, "
                f"vertical FOV 33 deg, Sun behind the camera at 40 deg elevation (subsolar {_sl[1]:.2f} N {_sl[0]:.2f} E, bearing {(_h + 180.0) % 360.0:.1f}). "
                "The plan's oblique view from 1.35 R needs a finer cloud map than the 2048 px NASA file; this is the closest framing at which that file holds. "
                "NASA cloud layer with shadows on the 8192 px day map; no stars.", {}, {**FULL_CLOUDS, **GLINT_OFF}, -0.3, extra=N_COMMON)
PLATES6.append(_p11)

# PL-13: pole-on at low cloud opacity. 3.1 R over the north pole, 41 deg, the 0 degree meridian at 12 o'clock, Sun 60 deg to the right
# (CHOSEN: subsolar longitude 90 W, because with 0 at the top the image's right is west), cloud opacity 0.33 ("about a third").
PLATES6.append(centred6(
    "pl-13", 413, (0.0, 90.0), 3.1, 41.0, (-90.0, 30.0),
    "PL-13: pole-on, 3.1 R over the north pole, vertical FOV 41 deg (disc 91 per cent of the height), the 0 degree meridian at 12 o'clock, "
    "Sun 60 deg right of the view axis (subsolar 30 N 90 W, CHOSEN because the image's right is west with 0 at the top). NASA cloud layer at "
    "opacity 0.33 ('about a third'). The plan says nothing poleward of 70 deg; NASA's map has cloud there (thermal infrared composite), "
    "shown as the data are.", {"opacity": 0.33}, {**FULL_CLOUDS, **GLINT_OFF}, -0.4, up="meridian0_up", extra=N_COMMON))

# MV-2: case one. 2.0 R, 25 deg north of the equatorial plane over 10 W, aimed 15 deg toward the equator, 40 deg, Sun behind and to the
# right (subsolar 15 N 20 E), ground stopped, the shell drifts east at 6 deg/s. The plan's 'equator across the lower third and the curved
# horizon across the upper fifth' cannot both hold with north up (README): the equator is placed in the lower third.
_a = 15.0
_mv2 = centred6("mv-2", 412, (-10.0, 25.0), 2.0, 40.0, (20.0, 15.0),
                "MV-2 case one: 2.0 R over 25 N 10 W, aimed 15 deg off the planet-centre direction toward the equator (north up), vertical FOV 40 deg, "
                "Sun behind and to the right (subsolar 15 N 20 E), ground stopped, the cloud shell drifts east at 6 deg/s. Glint off.",
                {}, {**FULL_CLOUDS, **GLINT_OFF}, -0.4, extra=N_COMMON, frames=(1, 226),
                spin={"rate_deg_per_s": [[0.0, 0.0]], "cloud_rate_deg_per_s": [[0.0, 6.0]]})
_cam = _mv2["camera"]
_up = ES._unit(_cam["up"]); _pos = _cam["position"]; _d = math.sqrt(sum(x * x for x in _pos))
_r = ES._unit(_pos)
_uperp = ES._unit([_up[i] - sum(_up[k] * _r[k] for k in range(3)) * _r[i] for i in range(3)])     # image-up, perpendicular to the view
# aim toward the equator: the target lies away from the pole, on the south side, so the planet's centre appears above the axis
_mv2["camera"]["target"] = [round(-_d * math.tan(math.radians(_a)) * _uperp[i], 6) for i in range(3)]
MV2 = _mv2

MV3 = centred6("mv-3", 414, (40.0, 20.0), 5.2, 24.0, (65.0, 15.0),
               "MV-3 today's Earth (419 frames, 17.46 s, timing-v3.json): the PL-1 framing (5.2 R, disc 92 per cent of the height), spin 6 deg/s west to east, the cloud shell turns with "
               "the ground (6 deg/s over the timing file's 419 frames, 17.46 s), 2560 x 1440 as the plan says, glint off.", {}, {**FULL_CLOUDS, **GLINT_OFF}, -0.4,
               extra=N_COMMON, width=2560, height=1440, frames=(1, 419), spin={"rate_deg_per_s": [[0.0, 6.0]]})
CLIPS = [MV1, MV2, MV3]


# ---------------- round 7 ----------------
# Reframing forced by the data: the 8192 px NASA cloud map is not available, the 2048 px map holds only down to a ground footprint of about 15 km
# per pixel (median over the disc; R01 and PL-9 at 19 and 15 km). R04 and R06 become full-disc views at R01's scale; PL-11 above. Every figure of
# this is measured by the footprint script and stated in the README.
R7_NOTE = ("REFRAMED in round 7 by the data: the 2048 px cloud map holds only to about 15 km per pixel, so the close views of rounds 1 to 6 "
           "(3 and 6.5 km per pixel) are now full discs at 85 mm / 9.4 R (median footprint about 15 km per pixel). ")
# R04: global cloud patterns, Indian Ocean and the monsoon, Sun 25 deg right of the axis (a long shadow side), glint on the sea, NO stars (review R04-4).
SHOTS[3] = r6(r5(r4(make("ref-r04", 104, (78.0, -4.0, 9.4), None, (103.0, 10.0), 85, layers={"stars": False},
                         extra={**COMMON, "clouds": {"shell_radius": 1.0015}},
                         notes=R7_NOTE + "Full disc over the Indian Ocean and South Asia, Sun 25 deg right of the view axis, no stars. Attribute: global cloud patterns (R04)."),
                    R4_EXPOSURE["ref-r04"])))
SHOTS[3]["water"] = {"roughness_water": 0.3, "level_water": 0.15}
_sl = point_along(12.0, 35.0, 270.0, 80.0)
SHOTS[5] = r6(r5(r4(make("ref-r06", 106, (12.0, 35.0, 9.4), None, _sl, 85, extra={**COMMON},
                         notes=R7_NOTE + "Full disc over the Mediterranean, Sun 80 deg to the left of the view axis (terminator about 10 deg right of centre), "
                                         "city lights on the night half. Attribute: day and night separation (R06)."),
                    R4_EXPOSURE["ref-r06"])))
SHOTS[5]["render"]["volume_bounces"] = 0      # the round-2 diagnosis (mottled terminator noise with a volume bounce) still holds
# R03: 120 mm (was 50) and pitch 17.8 deg (was 15.5, so the limb stays in frame): the same limb magnified 2.4 times, so the orange troposphere
# is resolved over about 35 rows instead of 11; the band is still thin (a restrained limb) and no halo is added.
SHOTS[2] = r6(r5(r4(make("ref-r03", 103, (105.0, 8.0, 1.063), None, (105.0 - 90 - 20.2, -4.0), 120, up="radial",
                         roll=-8.0, heading=268.0, pitch=17.8,
                         extra={"atmosphere": ATM_LIMB, **COMMON, "bloom": {"enabled": False}, "exposure": 0.3},
                         layers={"clouds": False, "cloud_shadows": False, "night_lights": False},
                         notes="Horizon view, looking west, Sun 0.4 deg below the geometric limb (not visible), 8 deg roll, 120 mm (round 7; was 50 mm). "
                               "Attribute: twilight gradient, no neon halo (R03)."),
                    3.5)))
# R02: round 7 Sun. ART-DIRECTED: emission x 2e-5 (a photograph's Sun is a saturated red-orange glare, not a white disc; through 8 km of tangent
# air the physical disc is red anyway but clips white at full radiance), flattened to 0.8 vertically (refraction), stronger glare (0.06).
SHOTS[1]["sun_disc"] = {"enabled": True, "radiance_scale": 2e-5, "flatten": 0.8}
SHOTS[1]["bloom"] = {"enabled": True, "threshold": 3.0, "strength": 0.06, "size": 0.5}
# R05, PL-9, PL-10: the night-side floor lights clouds at 0.35 of its value (a cloud top under moon- and airglow is not a white sheet; review R05-2).
SHOTS[4]["atmosphere_pass"] = {**SHOTS[4]["atmosphere_pass"], "night_side_cloud_floor_scale": 0.35}
for _s in PLATES6:
    if _s["name"] in ("pl-09", "pl-10"):
        _s["atmosphere_pass"] = {**_s["atmosphere_pass"], "night_side_cloud_floor_scale": 0.35}


# ---------------- round 8: the limb views select the spectral multiple-scattering limb model (limb_atmosphere.py) ----------------
# Only R02, R03, PL-7 and PL-8 carry `limb_atmosphere`; every other shot is written exactly as before. Values and sources: README
# "Earth scene, round 8: limb views". PHYSICAL block first, then the ART-DIRECTED camera glare and star rule.
LIMB8 = {"model": "spectral_ms_v8", "n_wavelengths": 24, "lambda_min_nm": 380.0, "lambda_max_nm": 700.0,
         "ozone_column_du": 300.0, "ozone_peak_km": 22.0, "ozone_sigma_km": 7.0,
         "aerosol_tau_550": 0.10, "aerosol_scale_height_km": 1.2, "aerosol_angstrom": 1.3, "aerosol_ssa": 0.95, "aerosol_g": 0.75,
         "strat_tau_550": 0.005, "strat_centre_km": 20.0, "strat_sigma_km": 4.0, "strat_angstrom": 1.5, "strat_g": 0.7,
         "refraction_bending_rad": 0.0201, "refraction_scale_height_km": 8.0, "sun_disc_samples": 4,
         "draw_sun": False, "sun_limb_darkening_u": 0.6,
         "glare_strength": 0.0, "glare_core_sigma_sun_radii": 1.0, "glare_halo_r0_sun_radii": 1.5, "glare_halo_beta": 2.0,
         "glare_halo_weight": 0.5, "star_air_lum_lo": 2e-5, "star_air_lum_hi": 1e-4, "star_gain": 1.0, "table_cache": True,
         # round 8 part 2 keys; these values are the round-8 behaviour (no change), the four views override below
         "sun_radiance_scale": 1.0, "sun_bloom_sigma_sun_radii": 0.0, "sun_bloom_weight": 0.0, "glare_colour_from_base": False,
         "tone_map": "agx", "tone_toe": 1.0, "tone_white": 0.95, "tone_blue_saturation": 1.0, "night_floor_neutral": False}
LIMB8_EXPOSURE = {"ref-r02": 3.25, "ref-r03": 0.8, "pl-07": 3.5, "pl-08": 6.0}
LIMB8_GLARE = {"draw_sun": True, "glare_strength": 0.008, "glare_core_sigma_sun_radii": 0.5, "glare_halo_r0_sun_radii": 1.0,
               "glare_halo_beta": 1.6, "glare_halo_weight": 0.95}
R3_LENS8, R3_PITCH8 = 360.0, 19.26
for _s in SHOTS + PLATES6:
    if _s["name"] in LIMB8_EXPOSURE:
        _s["limb_atmosphere"] = {**LIMB8, **(LIMB8_GLARE if _s["name"] == "ref-r02" else {})}
        _s["exposure"] = LIMB8_EXPOSURE[_s["name"]]
# PL-8: stars faint (0.35 of the sky map) and hidden where the air band reads (star_air_lum 2e-5 -> 1e-4); exposure 6.0 lets the twilight
# band reach about 90 of 255 (round 7: 19 to 38; 6 is the spec maximum). ART-DIRECTED.
for _s in PLATES6:
    if _s["name"] == "pl-08":
        _s["limb_atmosphere"]["star_gain"] = 0.35
# R02: the Sun is drawn by the limb model (behind the air, refracted, its own transmittance), not by Cycles; the old bloom is off.
SHOTS[1]["sun_disc"] = {"enabled": False}
SHOTS[1]["bloom"] = {"enabled": False}
# R02: the Sun geometrically 20 km BELOW the limb's tangent (round 7: 8 km above). Refraction lifts and flattens it into the lowest air
# (README round 8): the reference's Sun sits at the foot of the band, squashed and red. Same camera, heading and pitch as round 7.
R2_TANGENT8_KM = -20.0
_d8 = math.degrees(math.acos((1.0 + R2_TANGENT8_KM / 6378.137) / 1.063))
_r2 = make("ref-r02", 102, (20.0, 0.0, 1.063), None, (20.0 + 90.0 + _d8, 0.0), 85, up="radial", heading=R2_HEADING, pitch=18.2)
SHOTS[1]["sun"] = {**SHOTS[1]["sun"], "direction": _r2["sun"]["direction"]}
SHOTS[1]["notes"] = (f"Horizon view from 400 km looking 4 deg north of east; the Sun's centre {_d8:.2f} deg below the camera's horizontal, "
                     f"geometrically {-R2_TANGENT8_KM:.0f} km below the limb's tangent and lifted into the lowest air by refraction (round 8; "
                     "round 7: 8 km above). Limb model (round 8). Attribute: edge-on sunrise, thin layered atmosphere (R02).")
# R03: the framing of the reference is a much longer lens (README round 8, diagnosis a): 360 mm, the limb's foot about 190 rows below the centre.
_r3 = make("ref-r03", 103, (105.0, 8.0, 1.063), None, (105.0 - 90 - 20.2, -4.0), R3_LENS8, up="radial", roll=-8.0, heading=268.0,
           pitch=R3_PITCH8)
SHOTS[2]["camera"] = _r3["camera"]
SHOTS[2]["notes"] = ("Horizon view, looking west, Sun 0.4 deg below the geometric limb (not visible), 8 deg roll, 360 mm (round 8; round 7 120 mm, "
                     "round 6 50 mm), pitch 19.26 deg. Limb model (round 8). Attribute: twilight gradient, no neon halo (R03).")
# PL-7: the plan asks for the cloud layer to read under the dawn limb; the ground is 23 deg past the terminator (astronomical night), so it is
# lit only by the STATED night-side floor (moonlight and airglow stand-in, as PL-5 and R05): 0.02 (was 0.005). ART-DIRECTED, credit it.
for _s in PLATES6:
    if _s["name"] == "pl-07":
        _s["atmosphere_pass"] = {**_s["atmosphere_pass"], "night_side_floor": 0.02}


# ---------------- round 8 part 2: disc views (README "Earth scene, round 8: disc views") ----------------
# (1) Hue-limited surface grade on every view except the four limb views (whose ground is night or in shadow and keeps SURF7, so their
# round-8 surface passes stay valid). ART-DIRECTED values, measured on R01 against its reference (README): arid hues saturation 0.9 and value
# 1.05 (desert median and chroma to the reference), vegetation saturation 1.2, value 2.0 and a hue nudge of +0.04 toward green (vegetation
# above blue under the veil), other hues saturation 1.05, water value 3.5 and saturation 0.5 (ocean about 10 levels lighter, less navy).
SURF8 = {"saturation": 1.05, "value": 1.0, "hue_limited": True, "desert_saturation": 0.9, "desert_value": 1.05,
         "vegetation_saturation": 1.2, "vegetation_value": 2.0, "vegetation_hue_shift": 0.04, "water_value": 3.5, "water_saturation": 0.5}
LIMB_VIEWS = ("ref-r02", "ref-r03", "pl-07", "pl-08")
# R05 and R06 pass their reference (round 7 review) and are kept exactly as rendered in round 7 (owner directive, 20:20 UTC): no new grade.
KEEP_ROUND7 = ("ref-r05", "ref-r06")
for _s in SHOTS + PLATES + PLATES6 + CLIPS:
    if _s["name"] not in LIMB_VIEWS + KEEP_ROUND7 and _s.get("layers", {}).get("surface", True):
        _s["surface"] = dict(SURF8)
# (2) PL-6: sea ice from NASA's 2002 Blue Marble land_ocean_ice_2048 composited over water on the June 2004 day map (derive_sea_ice.py),
# and the ordered 8-bit dither (PL-6-2: one-level contours on the smooth dark sea were quantisation of the 8-bit PNG).
for _s in PLATES:
    if _s["name"] == "pl-06":
        _s["maps"] = {**_s["maps"], "day": "day_8k_june_ice"}
        _s["atmosphere_pass"] = {**_s["atmosphere_pass"], "dither_8bit": True}
        _s["notes"] = _s["notes"].replace(
            "No sea-ice layer: the NASA files in hand carry none.",
            "Sea ice (round 8): a COMPOSITE of the 2002 Blue Marble land_ocean_ice_2048 file's ice over water on the 2004 June base, at "
            "2048 px (about 20 km per pixel); it shows that composite's ice extent, not a measured June extent (assets.md 0.5).")
# (3) PL-13: the plan row (amendment 3 item 3) - nothing poleward of about 70 degrees: cloud cover ramped to zero from 68 to 72 N, this plate only.
for _s in PLATES6:
    if _s["name"] == "pl-13":
        _s["clouds"] = {**_s["clouds"], "fade_north_deg": [68.0, 72.0]}
        _s["notes"] = _s["notes"].replace(
            "The plan says nothing poleward of 70 deg; NASA's map has cloud there (thermal infrared composite), shown as the data are.",
            "The plan says nothing poleward of about 70 deg (amendment 3 item 3): the cloud cover is ramped to zero between 68 and 72 N on this "
            "plate only (round 8); no cloud is moved or invented.")
# (7) Limb views, after the round-8 review (evidence/earth-ref-stills-review-round8-20261217.md). ART-DIRECTED grade and compositing only;
# the limb model's physics is unchanged. R03 (Q3 a): the hue- and saturation-keeping tone map and a higher exposure, from the existing
# linear render. R02 (Q1, R02-1, R02-2): the drawn Sun's radiance x 1e-3 (core below the clip) with a narrow bloom (0.5 Sun radii, 60 per
# cent of its energy), the glare computed from the true Sun at 0.0035 of its energy with a pure Moffat halo (r0 3 radii, beta 1.1) coloured
# by the light through the Sun's lowest quarter (red, not the core's orange), exposure 3.35; the Sun's position is unchanged.
# PL-7 (Q4): the night floor lights the albedo's luminance (grey moonlight stand-in), at 0.006 (round 8: 0.02 in colour).
for _s in SHOTS + PLATES6:
    if _s["name"] == "ref-r03":
        _s["limb_atmosphere"].update({"tone_map": "max_rgb_shoulder", "tone_toe": 1.3, "tone_white": 0.95, "tone_blue_saturation": 2.0})
        _s["exposure"] = 2.6
        # Q3 b: the Sun 0.1 deg ABOVE the geometric limb (subsolar 109.7 deg of arc from the camera's subpoint; round 8 part one: 0.4 deg
        # below, 110.2) so the low air and cloud near the tangent point are directly lit; same azimuth, camera and lens. The Sun is not drawn.
        _r3s = make("ref-r03", 103, (105.0, 8.0, 1.063), None, (105.0 - 90 - 19.7, -4.0), R3_LENS8, up="radial", roll=-8.0, heading=268.0,
                    pitch=R3_PITCH8)
        _s["sun"] = {**_s["sun"], "direction": _r3s["sun"]["direction"]}
        _s["notes"] = _s["notes"].replace("Sun 0.4 deg below the geometric limb (not visible)",
                                          "Sun 0.1 deg above the geometric limb (round 8 part 2; part one 0.4 deg below), not drawn")
    elif _s["name"] == "ref-r02":
        _s["limb_atmosphere"].update({"sun_radiance_scale": 1e-3, "sun_bloom_sigma_sun_radii": 0.5, "sun_bloom_weight": 0.6,
                                      "glare_colour_from_base": True, "glare_strength": 0.0035, "glare_halo_beta": 1.1,
                                      "glare_halo_r0_sun_radii": 3.0, "glare_halo_weight": 1.0})
        _s["exposure"] = 3.35
    elif _s["name"] == "pl-07":
        _s["limb_atmosphere"]["night_floor_neutral"] = True
        _s["atmosphere_pass"] = {**_s["atmosphere_pass"], "night_side_floor": 0.006}
# (8) Round 8e (review S7), kept in round 8f: PL-10 takes SURF8 without the water lift (water value and saturation 1.0). The pinned water
# mask marks January snow as water, so the lift brightened the Siberian night side (box (12.3, 12.1, 10.9) against round 7's (7.2, 7.1, 6.3));
# the delivered plate (render/plates5/pl-10_0001.png, round 8e) is rendered with these values. The round 8f capped mask did not replace it
# (README "Earth scene, round 8f"). PL-13 keeps the plain January base (the round 8e sea-ice proof was not fit; README round 8f).
for _s in SHOTS + PLATES + PLATES6 + CLIPS:
    if _s["name"] == "pl-10":
        _s["surface"] = {**_s["surface"], "water_value": 1.0, "water_saturation": 1.0}
# (5) The moving clips: fixed camera and Sun, so the frame-invariant traces are cached across frames (atmosphere_pass trace cache).
for _s in CLIPS:
    _s["atmosphere_pass"] = {**_s["atmosphere_pass"], "trace_cache": True}


# ---------------- round 9: the two limb plates re-authored (README "Earth scene, round 9"; plan v4 amendment 7, draft) ----------------
# The independent attribute review (evidence/attr-review-r02-r03-20261218.md) found both plates BELOW and two faults of geometry: PL-8 was
# rendered from 600 km over 10 N 60 E while its caption says 400 km above 5 N (H1), and both plates had the Sun on the wrong side for the
# film's premise, a stopped Earth on which the Sun rises in the west and sets in the east (H2). Both plates now share ONE camera point,
# 400 km above 5 N 40 E 'held still', looking opposite ways. Values chosen by the round 9 proofs at 480 x 270 and 960 x 540 (README).
R9_CAM = (40.0, 5.0, 1.063)


def r9_limb(name, seed, heading, pitch, roll, sun_az_offset, sun_below_limb, exposure, floor, la, notes, shell=1.0005, vfov=20.0):
    """A round 9 limb plate: limb_view at the shared camera point, no stars, the given limb_atmosphere block (round 10: any vertical field)."""
    s = limb_view(name, seed, R9_CAM, lens_for_vfov(vfov), heading, pitch, roll, sun_az_offset, sun_below_limb, exposure, floor, notes)
    s["clouds"]["shell_radius"] = shell
    s["limb_atmosphere"] = la
    return s


def r9_geo(lon, lat):
    return f"{abs(lat):.2f} {'N' if lat >= 0 else 'S'} {abs(lon):.2f} {'E' if lon >= 0 else 'W'}"


def r9_subsolar(heading, sun_az_offset, sun_below_limb):
    lon, lat, d = R9_CAM
    return point_along(lon, lat, (heading + sun_az_offset) % 360.0, 90.0 + horizon_dip_deg(d) + sun_below_limb)


# PL-7 (shots 23, 56): looking WEST (heading 270), pitch 18.9 deg (limb at 45 per cent of the height, as the plan row), the Sun 8 deg of
# azimuth to the right of the heading (CHOSEN, as before, so the Sun is off centre and the drift to the left runs away from it) and its
# centre 0.3 deg above the hard horizon (the disc just clear of the limb; refraction lifts it further). The Sun is drawn by the limb model
# (behind the air, refracted, its own transmittance) with the round 8e/8f Sun layer: radiance x 0.03, along-limb roll-off 0.55 Sun radii
# and 0.25 across, glare core in the whole disc's colour (energy 0.003, sigma 1.4 radii), halo in the base colour (0.0035 x 0.95), and the
# forward-scattered column under the Sun. Night floor as round 8 part 2 (0.006, neutral). From the proofs: exposure 2.75 (3.5 clipped the
# band at the Sun), the forward-scattering peak of round 8c on the aerosol and stratospheric layers, halo fall-off beta 1.6 (1.1 lit the
# whole ground brown), and the cloud shell at 1.0015 R (about 9.6 km, the tropospheric deck the ruling asked to test; the band is unchanged).
R9_PL7 = {"heading": 270.0, "pitch": 18.9, "roll": 0.0, "sun_az_offset": 8.0, "sun_below_limb": -0.3, "exposure": 2.75, "floor": 0.006,
          "shell": 1.0015, "vfov": 20.0}
R9_FORWARD_PEAK = {"aerosol": {"weight": 0.2, "g_peak": 0.95}, "strat": {"weight": 0.1, "g_peak": 0.9}}
R9_PL7_LA = {**LIMB8, "draw_sun": True, "night_floor_neutral": True,
             "sun_radiance_scale": 0.03, "sun_bloom_sigma_sun_radii": 0.55, "sun_bloom_weight": 0.8,
             "sun_bloom_across_limb_sigma_sun_radii": 0.25,
             "glare_strength": 0.0035 * 0.95 + 0.003, "glare_halo_weight": 0.0035 * 0.95 / (0.0035 * 0.95 + 0.003),
             "glare_core_sigma_sun_radii": 1.4, "glare_halo_r0_sun_radii": 3.0, "glare_halo_beta": 1.6,
             "glare_colour_from_base": True, "glare_core_colour_from_disc": True, "forward_peak": R9_FORWARD_PEAK,
             "sun_column": {"strength": 0.0005, "across_sigma_sun_radii": 1.5, "length_sun_radii": 5.0}}
# PL-8 (shot 24): the same point looking EAST (heading 90), pitch 18.0 deg (horizon dip 19.8; the limb a little below the centre, as
# round 8's 1.8 deg), roll -25 deg (the limb diagonal, as the plan row), the Sun straight ahead 2 deg below the hard horizon (just set).
# No stars (a camera exposed for the bright limb records none), no night floor: the ground past the terminator is unlit (finding M1: the
# floor had lit the day map in colour). Forward-scattering peak as PL-7; cloud shell at 1.0015 R as PL-7 (no change to the band).
R9_PL8 = {"heading": 90.0, "pitch": 18.0, "roll": -25.0, "sun_az_offset": 0.0, "sun_below_limb": 2.0, "exposure": 4.0, "floor": 0.0,
          "shell": 1.0015, "vfov": 20.0}
R9_PL8_LA = {**LIMB8, "forward_peak": R9_FORWARD_PEAK}


def r9_pl07(p=None, la=None):
    p = {**R9_PL7, **(p or {})}
    slon, slat = r9_subsolar(p["heading"], p["sun_az_offset"], p["sun_below_limb"])
    notes = (f"PL-7 (round 9): sunrise limb from 400 km above 5 N 40 E 'held still', looking WEST (heading {p['heading']:.0f} deg), pitch "
             f"{p['pitch']} deg (the horizon dips 19.8 deg), vertical FOV {p['vfov']:g} deg; the Sun rising in the west (the film's stopped Earth), "
             f"{p['sun_az_offset']:.0f} deg of azimuth to the right of the heading (CHOSEN) with its centre {-p['sun_below_limb']:.1f} deg above "
             f"the hard horizon (subsolar {r9_geo(slon, slat)}), drawn by the limb model; NASA cloud layer as a shell at "
             f"{p['shell']} R with shadows; NO stars; night side floor {p['floor']} (neutral, earthshine and airglow stand-in, ART-DIRECTED).")
    return r9_limb("pl-07", 407, p["heading"], p["pitch"], p["roll"], p["sun_az_offset"], p["sun_below_limb"], p["exposure"], p["floor"],
                   {**R9_PL7_LA, **(la or {})}, notes, shell=p["shell"], vfov=p["vfov"])


def r9_pl08(p=None, la=None):
    p = {**R9_PL8, **(p or {})}
    slon, slat = r9_subsolar(p["heading"], p["sun_az_offset"], p["sun_below_limb"])
    notes = (f"PL-8 (round 9): twilight limb from the same point, 400 km above 5 N 40 E 'held still', looking EAST (heading "
             f"{p['heading']:.0f} deg), pitch {p['pitch']} deg (the horizon dips 19.8 deg), roll {p['roll']:.0f} deg (camera clockwise: the "
             f"limb rises to the right), vertical FOV {p['vfov']:g} deg; the Sun just set in the east (the film's stopped Earth), straight ahead, "
             f"{p['sun_below_limb']:.1f} deg below the hard horizon (subsolar {r9_geo(slon, slat)}), not drawn; NASA cloud layer as a "
             f"shell at {p['shell']} R with shadows; NO stars; night side floor {p['floor']} (the ground past the terminator is unlit; no city lights).")
    return r9_limb("pl-08", 408, p["heading"], p["pitch"], p["roll"], p["sun_az_offset"], p["sun_below_limb"], p["exposure"], p["floor"],
                   {**R9_PL8_LA, **(la or {})}, notes, shell=p["shell"], vfov=p["vfov"])


PLATES6 = [r9_pl07() if _s["name"] == "pl-07" else r9_pl08() if _s["name"] == "pl-08" else _s for _s in PLATES6]

# ---------------- round 10: PL-7 and PL-8 at a longer lens (README "Earth scene, round 10") ----------------
# Root cause of round 9 (measured): at a 20 deg vertical field the limb is drawn at about 1.3 px per km at 1080, so the lit air is about 50 px
# tall and no layer resolves. Round 10 changes the lens, not the model: vertical field 10 deg, 2.68 px per km at the limb at 1920 x 1080
# (range to the limb 2293 km). Same point, story and Sun geometry as round 9. PL-7: pitch so the limb stays at 45 per cent of the height
# (dip 19.82 - 0.05 x 10 = 19.32 deg), the Sun 4 deg of azimuth right of the heading (8 deg would sit at the frame edge of the narrower
# field), exposure 1.0 (no clipped pixel beyond 3 Sun radii at proof size). PL-8: pitch keeps the limb 0.9 deg below the centre (round 9's
# 1.8 deg scaled with the field), roll -25 as before, the Sun 2 deg below the limb as before, exposure 2.0 (no clipping).
# The one structural change, with a source (README): the stratospheric aerosol (Junge) layer made thin, centre 20.5 km, sigma 1.5 km (about
# 18 to 23 km between the e-folding points), optical depth kept at 0.005 at 550 nm (background, inside the published 0.002 to 0.01 range).
# Multiple scattering was already on (spectral_ms_v8); the tropospheric haze (tau 0.1, 1.2 km scale height) is unchanged.
R10_STRAT = {"strat_centre_km": 20.5, "strat_sigma_km": 1.5}
R10_PL7 = {"vfov": 10.0, "pitch": 19.32, "sun_az_offset": 4.0, "exposure": 1.0}
R10_PL8 = {"vfov": 10.0, "pitch": 18.92, "exposure": 2.0}
R10_NOTE = "Lens: 2.68 px per km at the limb at 1080; thin Junge layer (20.5 km, sigma 1.5 km, tau 0.005 at 550 nm)."


def r10_note(s):
    s["notes"] = s["notes"].replace("(round 9)", "(round 10)") + " " + R10_NOTE
    return s


PLATES6 = [r10_note(r9_pl07(R10_PL7, R10_STRAT)) if _s["name"] == "pl-07" else
           r10_note(r9_pl08(R10_PL8, R10_STRAT)) if _s["name"] == "pl-08" else _s for _s in PLATES6]

# ---------------- round 11: PL-7 and PL-8 after the round 10 attribute review (README "Earth scene, round 11") ----------------
# Measured causes (README): (1) the round 10 thin Junge layer was a symmetric Gaussian (sigma 1.5 km), so the forward-scattering slab at
# 18 to 23 km ended in a near-step top in both plates (scene-linear: x 6.6 in 5 km at PL-7; the tone curve only compresses it). It is now
# two-sided: sigma 1.5 km below its centre (the sharp base at the tropopause) and 4.5 km above it (the gradual decrease of background
# aerosol with height), the same 0.005 vertical optical depth. (2) PL-7's Sun is already dimmed and coloured per wavelength along its own
# line of sight; at 0.3 deg above the hard horizon it grazes 12 to 25 km, where the ozone Chappuis band (slant optical depth about 1.1 to 1.4
# at 550 to 620 nm) cancels the Rayleigh reddening, so the disc is pale. The Sun's geometric centre now sits ON the hard horizon (0.0 deg):
# refraction lifts the whole disc clear of the limb (lower rim about 7.5 km above it at 1080) and its light crosses 7.5 to 17 km. PL-7 is
# written with the ordered 8-bit dither (L2). (3) PL-8: the hue- and saturation-keeping tone map (the existing max_rgb_shoulder key, as R03)
# at exposure 1.0, and the Sun 1.0 deg below the hard horizon, the geometry the round 10 review judged (2.5 deg was tried: warm saturation
# and layering did not improve).
R11_STRAT = {**R10_STRAT, "strat_sigma_upper_km": 4.5}
R11_PL7 = {**R10_PL7, "sun_below_limb": 0.0}
R11_PL8 = {**R10_PL8, "sun_below_limb": 1.0, "exposure": 1.0}
R11_PL8_TONE = {"tone_map": "max_rgb_shoulder", "tone_toe": 1.3, "tone_white": 0.95, "tone_blue_saturation": 1.0}
R11_NOTE = ("Round 11: two-sided Junge layer (sigma 1.5 km below 20.5 km, 4.5 km above, tau 0.005 at 550 nm)")


def r11_note(s, extra):
    s["notes"] = s["notes"].replace("(round 9)", "(round 11)") + " " + R10_NOTE + " " + R11_NOTE + "; " + extra
    return s


def r11_pl07():
    s = r11_note(r9_pl07(R11_PL7, R11_STRAT), "Sun centre on the hard horizon, lifted clear by refraction; ordered 8-bit dither.")
    s["notes"] = s["notes"].replace("centre -0.0 deg above", "centre 0.0 deg above")
    s["atmosphere_pass"] = {**s["atmosphere_pass"], "dither_8bit": True}
    return s


def r11_pl08():
    return r11_note(r9_pl08(R11_PL8, {**R11_STRAT, **R11_PL8_TONE}), "hue- and saturation-keeping tone map (max_rgb_shoulder) at exposure 1.0.")


PLATES6 = [r11_pl07() if _s["name"] == "pl-07" else r11_pl08() if _s["name"] == "pl-08" else _s for _s in PLATES6]

# ---------------- round 12: PL-7 after the round 11 attribute review (README "Earth scene, round 12") ----------------
# Everything the round 11 review passed is kept. M1: the glare halo and the column under the Sun take the whole refracted disc's colour
# (glare_halo_colour_from_disc), as the glare core already did. M2: the cloud map has cover where the Sun's lowest rays cross the 9.6 km
# shell (measured, README), so the Sun is dimmed by the shell at both crossings of its own rays (sun_cloud_occlusion). L2: the 8-bit
# export uses a blue-noise threshold instead of the ordered Bayer one, and the 16-bit display master is kept (dither_blue_noise).
# L3 (the single 8 km Rayleigh scale height) is recorded and not changed, by the principal's ruling.
R12_PL7_LA = {"glare_halo_colour_from_disc": True, "sun_cloud_occlusion": True}


def r12_pl07():
    s = r11_pl07()
    s["limb_atmosphere"] = {**s["limb_atmosphere"], **R12_PL7_LA}
    s["atmosphere_pass"] = {**s["atmosphere_pass"], "dither_blue_noise": True}
    s["notes"] = (s["notes"].replace("(round 11)", "(round 12)").replace("; ordered 8-bit dither.", ".")
                  + " Round 12: glare halo and column in the whole disc's colour; the Sun dimmed by the cloud shell its rays cross; "
                  "blue-noise 8-bit dither with a 16-bit display master.")
    return s


PLATES6 = [r12_pl07() if _s["name"] == "pl-07" else _s for _s in PLATES6]

# ---------------- round 13: PL-7 at the plan row's lens (README "Earth scene, round 13") ----------------
# The reference check of master 0db88f85 found R-ref-R02 BELOW on shots 23 and 56: the plate had the 10 deg field of round 10, the plan's PL-7 row
# says 20 deg and the row is judged "through the plan's lens". Round 13 goes back to 20 deg (1.33 px per km at the limb at 1080) with the round 12
# model: pitch 18.82 keeps the limb at 45 per cent of the height. The first proof left the layers muted on the left, so, by the independent
# reviewer's suggestion, the exposure is up one stop and the Sun stands at the frame centre (azimuth 270: straight ahead, west).
R13_PL7 = {**R11_PL7, "vfov": 20.0, "pitch": 18.82, "sun_az_offset": 0.0, "exposure": 2.0}
R13_NOTE = ("Lens: the plan row's 20 deg, 1.33 px per km at the limb at 1080. Junge layer as round 11 (two-sided, 1.5 km below 20.5 km, 4.5 km above, "
            "tau 0.005 at 550 nm); glare, column, cloud occlusion of the Sun and blue-noise dither as round 12. Round 13: exposure 2.0 and the Sun "
            "straight ahead, by the independent reviewer's still checks of R-ref-R02.")


def r13_pl07():
    s = r12_pl07()
    t = r9_pl07(R13_PL7, R11_STRAT)
    for k in ("camera", "sun", "axis", "start_lon_deg", "exposure"):
        s[k] = t[k]
    head = t["notes"].replace("(round 9)", "(round 13)").replace(
        "0 deg of azimuth to the right of the heading (CHOSEN)", "straight ahead on the heading (CHOSEN)").replace("centre -0.0 deg above", "centre 0.0 deg above")
    s["notes"] = head + " " + R13_NOTE
    return s


PLATES6 = [r13_pl07() if _s["name"] == "pl-07" else _s for _s in PLATES6]

# ---------------- round 9: the three moving clips as timed for timing v4 (production/audiovisual/earth-stops/timing/timing-v4.json) ----------------
# Each clip is the timing file's frame count plus a 12-frame tail handle. MV-1: the ground turns at 6 deg/s until 11.76 s (the word 'stops' in
# timing v4) and brakes linearly to rest by 11.96 s (the plan: it stops in 0.2 s at that word); the cloud shell keeps 6 deg/s. MV-2 is rendered at
# 2560 x 1440 (plan v4 amendment 7, item 7). PL-2 keeps its own file as before (frame 355 on the timing-v3 spin; amendment 7 item 8 is root's).
MV_TAIL_HANDLE = 12
MV1.update({"spin": {"rate_deg_per_s": [[0.0, 6.0], [11.76, 6.0], [11.96, 0.0]], "cloud_rate_deg_per_s": [[0.0, 6.0]]},
            "frames": {**MV1["frames"], "end": 358 + MV_TAIL_HANDLE}})
MV1["notes"] = MV1["notes"].replace(
    "spin 6 deg/s west to east for 11.2 s then the ground stops,",
    "spin 6 deg/s west to east until 11.76 s (timing-v4 word 'stops'), then the ground brakes linearly to rest by 11.96 s (plan: stops in "
    "0.2 s at the word 'stops'),") + " Timing v4: 358 frames plus a 12-frame tail handle = 370."
MV2["frames"] = {**MV2["frames"], "end": 226 + MV_TAIL_HANDLE}
MV2["render"] = {**MV2["render"], "width": 2560, "height": 1440}
MV2["notes"] += " Timing v4: 226 frames plus a 12-frame tail handle = 238."
MV3["frames"] = {**MV3["frames"], "end": 418 + MV_TAIL_HANDLE}
MV3["notes"] = ("MV-3 today's Earth (418 frames, 17.42 s, timing-v4.json, plus a 12-frame tail handle = 430): the PL-1 framing (5.2 R, disc 92 "
                "per cent of the height), spin 6 deg/s west to east, the cloud shell turns with the ground (6 deg/s over the clip), 2560 x 1440 as "
                "the plan says, glint off.")

# ---------------- round 9: R04 restored to its matched close view (ref-r04-close; ref-r04.json stays as the pinned input of a receipt) ----------------
# The round 7 full-disc reframe of R04 was forced by the 2048 px cloud map (README "Earth scene, round 7"); R04 has no framing waiver, so its
# frozen procedure (side by side at matched view) stands. Distance, lens and latitude of the close oblique view of commit aebcdcc6 (0.9 R
# above 6 S, 35 mm); the aebcdcc6 aim (from 55 E toward 26 N 88 E) put the limb on the opposite side of the frame to R04's, so the view
# is mirrored about the target's meridian (the Sun mirrored with it, the same Sun-to-view relation) and the aim set by the planet-mask fit
# against R04 (IoU 0.83; 0.73 for the plain mirror, 0.13 for aebcdcc6 as it was; scale best at 1.9 R of 1.6 to 3.0), then the whole view
# turned 30 deg west about the spin axis (an exact symmetry: camera up is north): camera over 6 S 88 E, aim 14 N 64 E, Sun 10 N 46 E.
# Round 10: that ground lay under the heaviest cover of the 8192 composite, so the view is turned again about the spin axis by -170 deg,
# chosen by the cloud-map scan (README round 10; lowest opaque share): camera over 6 S 82 W, aim 14 N 106 W, Sun 10 N 124 W. Look,
# atmosphere, surface grade and layers as the head's ref-r04.
# The cloud map is the registry entry 'clouds_8k' (earth_spec.DATA_FILES): the 8192 composite derived on the second host, NOT NASA's cloud layer.
REF_R04_CLOSE = json.loads(json.dumps(SHOTS[3]))
R04_TURN = -170.0
_w = lambda x: ((x + 180.0) % 360.0) - 180.0
_c = make("ref-r04", 104, (_w(88.0 + R04_TURN), -6.0, 1.9), (_w(64.0 + R04_TURN), 14.0, 1.0), (_w(46.0 + R04_TURN), 10.0), 35)
REF_R04_CLOSE.update({"name": "ref-r04-close", "camera": _c["camera"], "sun": _c["sun"], "axis": _c["axis"], "start_lon_deg": _c["start_lon_deg"]})
REF_R04_CLOSE["maps"] = {**REF_R04_CLOSE["maps"], "clouds": "clouds_8k"}
REF_R04_CLOSE["notes"] = ("View MATCHED TO R04 (round 9): the close oblique view of rounds 1 to 6 (commit aebcdcc6: 0.9 R, 35 mm), mirrored so the "
                          "limb falls where R04 has it: 0.9 R above 6 S 82 W looking toward 14 N 106 W, over Mexico, the Gulf of Mexico, Cuba, "
                          "Central America and the eastern Pacific, subsolar 10 N 124 W, no stars; look, atmosphere and "
                          "layers as ref-r04. NEEDS THE 8192 CLOUD MAP: maps.clouds = clouds_8k (clouds_composite_8192.png, a composite "
                          "derived on the second host from a public-domain Blue Marble source, not NASA's cloud layer); with the 2048 map "
                          "this view is a framing proof only. Attribute: global cloud patterns (R04).")
SHOTS.append(REF_R04_CLOSE)


def main():
    os.makedirs(OUT, exist_ok=True)
    for s in SHOTS + PLATES + PLATES6 + CLIPS:
        v = ES.validate(s, require_files=False)
        path = os.path.join(OUT, s["name"] + ".json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(s, fh, indent=1, sort_keys=False)
            fh.write("\n")
        sub = ES.subsolar_point(v)
        print(f"{s['name']}: subsolar lon {sub[0]:.1f} lat {sub[1]:.1f}; facing lon {ES.facing_longitude_deg(v, 0):.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
