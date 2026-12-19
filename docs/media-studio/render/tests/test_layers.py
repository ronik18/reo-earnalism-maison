"""Independent layers (round 6): surface, clouds, cloud shadows, night lights, atmosphere, specular, stars and lighting each switch on
their own. Three levels: the validated spec (which files a switch needs, that it changes nothing else), the numpy pass (lighting), and
real tiny Cycles renders in a subprocess of the RENDER venv (set RENDER_PYTHON to its python; the test venv has no bpy), which check
that every switch changes the picture in the way it is named for. No NASA data is read: the maps are tiny synthetic files.
  RENDER_PYTHON=<render venv>/bin/python python -m pytest -p no:cacheprovider --basetemp=<scratch dir> docs/media-studio/render/tests
"""
import copy
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import earth_spec as ES  # noqa: E402

RENDER_PYTHON = os.environ.get("RENDER_PYTHON", "")
needs_render = pytest.mark.skipif(not (RENDER_PYTHON and os.path.exists(RENDER_PYTHON)),
                                  reason="RENDER_PYTHON (a python with bpy) not set: the render-level switch tests need it")


def base():
    return {"name": "unit", "camera": {"position": [0, -3, 0], "target": [0, 0, 0], "lens_mm": 50},
            "sun": {"direction": [0, -1, 0], "strength": 5.0}, "frames": {"start": 1, "end": 1},
            "render": {"width": 128, "height": 72, "samples": 4, "denoise": False},
            "layers": {k: False for k in ES.LAYERS}, "maps": {"day": "day_8k"}}


def on(spec, *names):
    s = copy.deepcopy(spec)
    for n in names:
        s["layers"][n] = True
    return s


# ---- the spec level: each switch needs its own files and changes nothing else ----
def test_every_layer_is_a_named_switch():
    assert set(ES.LAYERS) == {"surface", "clouds", "cloud_shadows", "night_lights", "atmosphere", "specular", "stars", "lighting"}
    v = ES.validate({k: v_ for k, v_ in base().items() if k != "layers"}, require_files=False)
    assert v["layers"] == {"surface": True, "clouds": True, "cloud_shadows": True, "night_lights": True, "atmosphere": True,
                           "specular": True, "stars": False, "lighting": True}               # defaults: everything but stars
    for k in ES.LAYERS:
        raw = base(); raw["layers"][k] = "yes"
        with pytest.raises(ES.SpecError):
            ES.validate(raw, require_files=False)


@pytest.mark.parametrize("layer", ES.LAYERS)
def test_a_switch_changes_only_its_own_layer(layer):
    start = on(base(), "surface")                       # baseline: only the surface layer on
    a = ES.validate(start, require_files=False)
    flipped = copy.deepcopy(start)
    flipped["layers"][layer] = not flipped["layers"][layer]
    if layer == "cloud_shadows":                        # a shadow needs its shell: the one stated prerequisite
        flipped["layers"]["clouds"] = True
    b = ES.validate(flipped, require_files=False)
    changed = {k for k in ES.LAYERS if a["layers"][k] != b["layers"][k]}
    assert changed == ({layer, "clouds"} if layer == "cloud_shadows" else {layer})


def test_required_files_follow_the_switches():
    rf = lambda **kw: ES.required_files(ES.validate({**base(), "layers": {k: kw.get(k, False) for k in ES.LAYERS}}, require_files=False))
    assert rf() == []
    assert rf(surface=True) == ["day_8k"]
    assert "clouds" in rf(clouds=True) and "clouds" not in rf(surface=True)
    assert "night" in rf(night_lights=True) and "water_mask" in rf(night_lights=True)      # lights are kept off open water
    assert "water_mask" in rf(surface=True, specular=True)
    assert rf(stars=True) == [] and rf(lighting=True) == [] and rf(atmosphere=True) == []   # these need no data file


def test_surface_off_needs_no_day_map_and_specular_needs_the_surface(tmp_path):
    (tmp_path / ES.DATA_FILES["clouds"]).write_bytes(b"x")                      # only the cloud map exists
    ES.validate(on(base(), "clouds"), data_dir=str(tmp_path))                   # surface off: no day map needed
    with pytest.raises(ES.SpecError, match="missing data file"):
        ES.validate(on(base(), "surface", "clouds"), data_dir=str(tmp_path))    # surface on: the day map is needed
    with pytest.raises(ES.SpecError, match="surface"):
        ES.validate(on(base(), "specular"), require_files=False)


def test_cloud_shadows_need_clouds():
    with pytest.raises(ES.SpecError, match="cloud_shadows"):
        ES.validate(on(base(), "cloud_shadows"), require_files=False)


def test_atmosphere_volume_and_the_analytic_pass_exclude_each_other():
    shot = json.load(open(os.path.join(RENDER, "shots", "ref-r01.json")))
    shot["layers"]["atmosphere"] = True
    with pytest.raises(ES.SpecError, match="atmosphere"):
        ES.validate(shot, require_files=False)
    del shot["atmosphere_pass"]                    # the Cycles volume alone is a valid atmosphere
    ES.validate(shot, require_files=False)


def test_lighting_off_is_zero_sun_in_the_scene_and_the_pass():
    v = ES.validate({k: x for k, x in base().items() if k != "layers"}, require_files=False)   # layers left at their defaults
    assert v["layers"]["lighting"] and ES.effective_sun_strength(v) == 5.0
    v["layers"]["lighting"] = False
    assert ES.effective_sun_strength(v) == 0.0
    np = pytest.importorskip("numpy")
    import atmosphere_pass as A
    shot = ES.load(os.path.join(RENDER, "shots", "ref-r01.json"), require_files=False)
    shot["render"]["width"], shot["render"]["height"] = 48, 27
    shot["atmosphere_pass"]["clouds_in_pass"] = False
    lit = A.compute(shot)
    shot["layers"]["lighting"] = False
    dark = A.compute(shot)
    assert lit["S"].max() > 0.01 and dark["S"].max() == 0.0 and np.isfinite(dark["T"]).all()


def test_scene_module_wires_every_layer():
    src = open(os.path.join(RENDER, "earth_scene.py"), encoding="utf-8").read()
    for k in ES.LAYERS:
        assert f"layers['{k}']" in src or f'layers["{k}"]' in src or (k == "lighting" and "effective_sun_strength" in src), k


# ---- the render level: tiny Cycles renders ----
def make_maps(d):
    from PIL import Image
    d.mkdir(exist_ok=True)
    Image.new("RGB", (64, 32), (200, 60, 60)).save(d / ES.DATA_FILES["day_8k"])                 # red land
    Image.new("L", (64, 32), 255).save(d / ES.DATA_FILES["clouds"], format="TIFF")               # cloud everywhere
    Image.new("L", (64, 32), 255).save(d / ES.DATA_FILES["water_mask"])                          # all water
    Image.new("RGB", (64, 32), (255, 255, 255)).save(d / ES.DATA_FILES["night"])                 # lit everywhere


def cases():
    b = base()
    c = {}
    c["surface_on"] = on(b, "surface", "lighting")
    c["surface_off"] = on(b, "lighting")
    c["lighting_off"] = on(b, "surface")
    c["clouds_off"] = on(b, "surface", "lighting")
    c["clouds_on"] = {**on(b, "surface", "lighting", "clouds"),
                      "clouds": {"shell_radius": 1.02, "opacity": 1.0, "gamma": 1.0, "contrast_lo": 0.03, "contrast_hi": 0.85,
                                 "density": 0.0, "detail_strength": 0.0}}
    c["shadows_on"] = {**c["clouds_on"], "layers": {**c["clouds_on"]["layers"], "cloud_shadows": True}}
    c["shadows_off"] = c["clouds_on"]
    night = {**b, "sun": {"direction": [0, 1, 0], "strength": 0.0}}                                # camera side is the night side
    c["lights_on"] = {**on(night, "surface", "night_lights"), "night_lights": {"suppress_water": False}}
    c["lights_off"] = on(night, "surface")
    far = {"position": [0, -4.0, 0], "target": [0, 0, 0], "lens_mm": 50}                         # the disc leaves room beside it
    big = {"render": {"width": 192, "height": 108, "samples": 4, "denoise": False},
           "atmosphere": {"shell_radius": 1.2, "scale_height": 0.05, "density": 100.0}}          # a wide, visible glow ring
    c["atmos_on"] = {**on(b, "surface", "lighting", "atmosphere"), "camera": far, **big}
    c["atmos_off"] = {**on(b, "surface", "lighting"), "camera": far, **big}
    sm = {"roughness_water": 0.05, "level_water": 1.0, "roughness_land": 0.75, "level_land": 0.2}
    c["spec_on"] = {**on(b, "surface", "lighting", "specular"), "water": sm}
    c["spec_off"] = {**on(b, "surface", "lighting"), "water": sm}
    c["stars_on"] = {**on(b, "surface", "lighting", "stars"), "stars": {"strength": 10.0, "density": 0.5},
                     "render": {"width": 192, "height": 108, "samples": 4, "denoise": False}}
    c["stars_off"] = {**on(b, "surface", "lighting"), "render": {"width": 192, "height": 108, "samples": 4, "denoise": False}}
    return c


@pytest.fixture(scope="module")
def renders(tmp_path_factory):
    if not (RENDER_PYTHON and os.path.exists(RENDER_PYTHON)):
        pytest.skip("RENDER_PYTHON (a python with bpy) not set")
    np = pytest.importorskip("numpy")
    from PIL import Image
    d = tmp_path_factory.mktemp("switch")
    data = d / "data"
    make_maps(data)
    out = d / "out"
    out.mkdir()
    cj = d / "cases.json"
    cj.write_text(json.dumps(cases()))
    r = subprocess.run([RENDER_PYTHON, "-I", os.path.join(HERE, "_switch_probe.py"), str(cj), str(data), str(out)],
                       capture_output=True, text=True, timeout=900)
    assert "PROBE DONE" in r.stdout, r.stderr[-2000:]
    imgs = {n: np.asarray(Image.open(out / f"{n}_0001.png").convert("RGB")).astype(float) for n in cases()}
    return imgs, json.load(open(out / "state.json"))


def centre(a):
    h, w = a.shape[:2]
    return a[h // 2 - 2:h // 2 + 3, w // 2 - 2:w // 2 + 3].reshape(-1, 3).mean(0)


@needs_render
def test_surface_switch(renders):
    imgs, _ = renders
    c_on, c_off = centre(imgs["surface_on"]), centre(imgs["surface_off"])
    assert c_on[0] > 2.0 * c_on[1]                         # the day map's red land
    assert abs(c_off[0] - c_off[1]) < 0.03 * max(c_off[1], 1) and c_off[1] > 20     # flat neutral grey, still lit


@needs_render
def test_lighting_switch(renders):
    imgs, state = renders
    assert centre(imgs["surface_on"]).mean() > 30 and centre(imgs["lighting_off"]).mean() < 2
    assert state["lighting_off"]["sun_energy"] == 0.0 and state["surface_on"]["sun_energy"] == 5.0


@needs_render
def test_clouds_switch(renders):
    imgs, state = renders
    on_, off = centre(imgs["clouds_on"]), centre(imgs["clouds_off"])
    assert off[0] > 2.0 * off[1] and on_[0] < 1.3 * on_[1] and on_.mean() > 100       # opaque white shell hides the red surface
    assert "Clouds" in state["clouds_on"]["objects"] and "Clouds" not in state["clouds_off"]["objects"]


@needs_render
def test_cloud_shadow_switch(renders):
    _, state = renders
    assert state["shadows_on"]["cloud_visible_shadow"] is True and state["shadows_off"]["cloud_visible_shadow"] is False


@needs_render
def test_night_lights_switch(renders):
    imgs, _ = renders
    assert centre(imgs["lights_on"]).mean() > 20 and centre(imgs["lights_off"]).mean() < 2


@needs_render
def test_atmosphere_switch(renders):
    imgs, _ = renders
    off, on_ = imgs["atmos_off"].sum(-1), imgs["atmos_on"].sum(-1)
    outside = off == 0                                     # background pixels of the render without an atmosphere
    assert (on_[outside] > 0).sum() > 8                    # the shell's glow lights pixels beyond the disc


@needs_render
def test_specular_switch(renders):
    imgs, _ = renders
    assert centre(imgs["spec_on"]).mean() > 1.1 * centre(imgs["spec_off"]).mean()


@needs_render
def test_stars_switch(renders):
    imgs, _ = renders
    on_, off = imgs["stars_on"].sum(-1), imgs["stars_off"].sum(-1)
    background = off == 0
    assert (off[background] > 0).sum() == 0 and (on_[background] > 0).sum() > 3
