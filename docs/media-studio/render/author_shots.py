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

SOFT_LIGHTS = {"soft": True, "ambient": 0.0}
COMMON = {"surface": {"saturation": 0.85}, "night_lights": dict(SOFT_LIGHTS),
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
SHOTS.append(make("ref-r01", 101, (45.0, 12.0, 10.3), None, (68.0, 14.0), 85, extra={**COMMON, "surface": {"saturation": 0.85, "value": 0.9}},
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
# clouds from the cleaned map (clean_cloud_map.py) and lit inside the pass at the cloud shell (clouds_in_pass).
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
    spec["maps"] = {**spec.get("maps", {}), "clouds": "clouds_r5"}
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


# ---------------- film plates, cloud-free (direction manifest v4, "Distinct Earth plates and moving clips") ----------------
# Each entry is the plan's written view. Only the plates whose cloud layer is "none" are authored here (PL-3, PL-4, PL-5,
# PL-6, PL-12); the cloud-dependent plates wait for a real cloud layer. Figures the plan does not give are marked CHOSEN
# and listed in the README for the principal. The plan's stills are 3840 x 2160; this lane renders 1920 x 1080 as asked.
PLATE_SPEC = {
    # name: centre (lon, lat), camera distance R, vertical field of view deg, subsolar (lon, lat), image-up rule
    "pl-03": {"centre": (20.0, 45.0), "distance": 3.0, "vfov": 41.0, "sun": (20.0, 20.0), "up": "north",
              "plan_fill_pct": 39.5, "plan_height_pct": 95.0,
              "notes": "PL-3 graticule view: centred 45 N 20 E, 3.0 R, vertical FOV 41 deg, Sun behind the camera and high "
                       "(subsolar 20 N 20 E). Day map, atmosphere, WGS 84; no clouds, lights, glint or stars."},
    "pl-04": {"centre": (0.0, 0.0), "distance": 3.0, "vfov": 41.0, "sun": (-40.0, 0.0), "up": "north",
              "plan_fill_pct": 39.5, "plan_height_pct": 95.0,
              "notes": "PL-4 equatorial-plane view: centred 0 N 0 E, 3.0 R in the equatorial plane, vertical FOV 41 deg, Sun "
                       "40 deg to the left of the view axis in the equatorial plane (subsolar 0 N 40 W). Layers as PL-3."},
    "pl-05": {"centre": (90.0, 0.0), "distance": 3.0, "vfov": 41.0, "sun": (180.0, 0.0), "up": "north",
              "plan_fill_pct": 39.5, "plan_height_pct": 95.0, "night_side_floor": 0.03,
              "notes": "PL-5: as PL-4, centred 0 N 90 E, Sun 90 deg to the right of the view axis (subsolar 0 N 180 E), half "
                       "lit, vertical terminator. NIGHT SIDE LIGHTENED (stated floor, night_side_floor 0.03), to be stated in the credit."},
    "pl-06": {"centre": (0.0, 90.0), "distance": 3.1, "vfov": 41.0, "sun": (0.0, 23.44), "up": "meridian0_down",
              "plan_fill_pct": 36.7, "plan_height_pct": 91.0,
              "notes": "PL-6 pole-on: 3.1 R over the north pole, vertical FOV 41 deg, 0 deg meridian at 6 o'clock; Sun 90 deg "
                       "from the view axis rotated 23.44 deg toward the camera (subsolar latitude 23.44 N); subsolar LONGITUDE 0 "
                       "is CHOSEN (the plan does not give it): the lit side faces 6 o'clock, the terminator arcs beyond the pole."},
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
        "camera": {"position": [round(x, 9) for x in pos], "target": [0.0, 0.0, 0.0],
                   "lens_mm": round(lens_for_vfov(p["vfov"]), 6), "up": [round(x, 9) for x in up], "roll_deg": 0.0},
        "sun": {"direction": [round(x, 9) for x in ES._unit(ES._mv(A, ES.geo_to_local(*p["sun"])))], "strength": 5.0},
        "axis": axis, "start_lon_deg": start_lon,
        "spin": {"rate_deg_per_s": [[0.0, 0.0]]},
        "frames": {"start": 1, "end": 1, "fps": 24},
        "render": {"width": 1920, "height": 1080, "samples": 48, "adaptive_threshold": 0.005},
        "layers": {"clouds": False, "cloud_shadows": False, "night_lights": False, "specular": False, "stars": False,
                   "atmosphere": False},
        "surface": {"saturation": 0.85, "value": 0.9},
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


def main():
    os.makedirs(OUT, exist_ok=True)
    for s in SHOTS + PLATES:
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
