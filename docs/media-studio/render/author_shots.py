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
                   "sky_irradiance": True}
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


def main():
    os.makedirs(OUT, exist_ok=True)
    for s in SHOTS:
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
