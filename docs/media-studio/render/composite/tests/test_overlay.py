"""Fix pass 1: the leader (R6), the panel that grows with its words and the caption-zone clearance (29-M1, readings 3 and 5),
the dithered 8-bit conversion and the encode measures (R3)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import composite as C           # noqa: E402
import measure as M             # noqa: E402
import rules as R               # noqa: E402


def clone(x):
    return json.loads(json.dumps(x))


def prims_at(n, t):
    spec = C.load(n)
    cams = C.cameras(spec)
    k = C.active_plate(spec, t)
    p = spec["plates"][k]
    info = C.plate_info(p, int(round(t * C.FPS)))
    view = C.View(info["w"], info["h"], *C.move_at(p, spec, t))
    return spec, view, C.scene(spec, t, view, cams[k], p, int(round(t * C.FPS))), cams[k]


# ------------------------------------------------------------------ R6: one leader, one stroke

def test_shot_31_has_exactly_one_leader_and_no_second_mark():
    spec, view, prims, cam = prims_at(31, 2.0)
    lines = [q for q in prims if q["k"] == "line"]
    assert len(lines) == 1, [q["name"] for q in lines]
    q = lines[0]
    assert q["name"] == "leader" and len(q["pts"]) == 2                    # one continuous straight stroke
    assert q["colour"] == C.COLOURS["INK"] and q["width"] == 3.0           # one colour, one width
    assert not [e for e in spec["elements"] if e["type"] in ("limb_marker", "geo_marker")]
    assert [e for e in spec["elements"] if e["type"] == "leader"].__len__() == 1


def test_the_leader_starts_in_the_atmosphere_band_at_the_named_limb_position():
    spec, view, prims, cam = prims_at(31, 2.0)
    q = next(q for q in prims if q["k"] == "line")
    x, y = q["pts"][0]
    u, v = cam.limb(52.0)
    lx, ly = view.to_out(u, v)
    cx, cy = view.to_out(*cam.centre())
    d = np.hypot(lx - cx, ly - cy)
    out = np.hypot(x - lx, y - ly)
    # on the radial line through the limb at 52 degrees, between the limb and the outer edge of the band
    assert ((lx - cx) * (y - ly) - (ly - cy) * (x - lx)) / d == pytest.approx(0.0, abs=1e-6)
    band = C.plate_band(spec, spec["plates"][0], cam, 52.0) * view.scale
    assert 1.0 < band < 20.0                                               # a thin band, not the clouds
    assert out == pytest.approx(0.5 * band, abs=1e-6)
    assert out < band


def test_the_band_is_measured_on_the_plate_not_assumed():
    """A synthetic planet with a known glow profile: bright rim at the limb falling to nothing 6 px out."""
    spec, view, prims, cam = prims_at(31, 0.0)
    h, w = 1080, 1920
    cu, cv = cam.centre()
    cx, cy = cu * w, cv * h
    lu, lv = cam.limb(52.0)
    r = float(np.hypot(lu * w - cx, lv * h - cy))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dist = np.hypot(xx - cx, yy - cy) - r
    for thick in (5.0, 12.0):
        lum = np.where(dist <= 0, 0.4, np.clip(1.0 - dist / thick, 0, 1) ** 2).astype(np.float32)
        lum = np.where(dist > thick, 0.0, lum)
        rgb = np.repeat(lum[..., None], 3, axis=2)
        got = C.atmosphere_band(rgb, cam, 52.0)
        # luminance falls to 10 per cent at (1 - sqrt(0.1)) * thick for the squared ramp
        assert got == pytest.approx((1 - 0.1 ** 0.5) * thick, abs=0.8)


def test_the_real_band_of_pl_1_is_a_few_pixels():
    spec = C.load(31)
    rgb = C._plate_rgb(str(C.plate_path(spec["plates"][0])))
    for ang in (40, 52, 60):
        t = C.atmosphere_band(rgb, C.cameras(spec)[0], ang)
        assert 2.0 <= t <= 12.0, (ang, t)


# ------------------------------------------------------------------ 29-M1: a panel grows with its words

def test_panel_has_no_box_before_its_first_word_and_never_waits_empty():
    spec = C.load(29)
    e = next(e for e in spec["elements"] if e["type"] == "panel")
    cue = C.cue_time(spec, "panel")
    assert C.panel_geometry(spec, e, cue - C.LEAD - 0.01)["first"] == 0.0
    # while no word of a later piece has arrived the box is exactly as wide as the words that have
    for t in np.arange(0.0, spec["duration"], 1 / 24):
        g = C.panel_geometry(spec, e, float(t))
        if g["first"] <= 0.003:
            continue
        x0, y0, x1, y1 = g["box"]
        words_w = max(sum(C.P._advance(part, "note") * C.appear(spec, cue_, float(t)) for part, cue_ in ln)
                      for ln in g["lines"] if ln)
        assert x1 - x0 <= words_w + 2 * g["pad"][0] + 14.0                  # a trailing space at most
        assert x1 - x0 >= 2 * g["pad"][0]


def test_the_panel_box_grows_monotonically_and_only_on_arrivals():
    spec = C.load(29)
    e = next(e for e in spec["elements"] if e["type"] == "panel")
    ws = [C.panel_geometry(spec, e, i / 24)["box"][2] for i in range(int(spec["frames"]))]
    assert all(b >= a - 1e-6 for a, b in zip(ws, ws[1:]))
    hot = round(C.cue_time(spec, "hot") * 24)
    assert ws[hot - 6] == pytest.approx(ws[hot - 5], abs=1e-6)              # still between arrivals
    assert ws[hot + 10] > ws[hot - 6] + 150                                 # 'how hot' made it wider
    cold = round(C.cue_time(spec, "cold") * 24)
    assert ws[cold + 12] > ws[cold - 6] + 500                               # 'how cold that world would get' arrived together


def test_the_panel_stays_24_px_above_the_caption_zone_when_full():
    spec = C.load(29)
    e = next(e for e in spec["elements"] if e["type"] == "panel")
    g = C.panel_geometry(spec, e, spec["duration"])
    assert g["final"][3] <= C.CAPTION_TOP - 24
    assert g["box"][3] == pytest.approx(g["final"][3], abs=1e-6)
    assert g["final"][2] <= C.SAFE[2]


def test_a_panel_closer_than_24_px_to_the_caption_zone_is_refused():
    spec = clone(C.load(29))
    for e in spec["elements"]:
        if e["type"] == "panel":
            e["at"]["frame"][1] = 0.76                                       # bottom at about 942
    probs = C.framing_problems(spec, spec["duration"] - 0.05)
    assert any("caption zone" in p for p in probs)
    spec = clone(C.load(29))
    for e in spec["elements"]:
        if e["type"] == "panel":
            e["at"]["frame"][1] = 0.7324                                     # the built position
    assert not [p for p in C.framing_problems(spec, spec["duration"] - 0.05) if "caption zone" in p]


def test_panel_words_keep_their_places_as_the_box_grows():
    spec = C.load(29)
    e = next(e for e in spec["elements"] if e["type"] == "panel")
    a = [q for q in C._panel_prims(spec, e, 1.2, 1.0) if q["k"] == "text" and q["shown"] == "Not modelled: "][0]
    b = [q for q in C._panel_prims(spec, e, 3.5, 1.0) if q["k"] == "text" and q["shown"] == "Not modelled: "][0]
    assert a["xy"] == b["xy"]


# ------------------------------------------------------------------ R3: dither on the 8-bit conversion

def test_dither_is_deterministic_triangular_and_leaves_black_alone():
    a = np.full((64, 64, 3), 0.4, np.float32)
    x = C.to_u8(a, 5)
    assert np.array_equal(x, C.to_u8(a, 5))
    assert not np.array_equal(x, C.to_u8(a, 6))
    v = 0.4 * 255
    assert x.min() >= np.floor(v) - 1 and x.max() <= np.ceil(v) + 1
    assert x.mean() == pytest.approx(v, abs=0.1)                           # no bias
    assert C.to_u8(np.zeros((8, 8, 3), np.float32), 3).max() == 0         # empty space stays black
    assert np.array_equal(C.to_u8(a), np.full((64, 64, 3), 102, np.uint8))  # no index: plain rounding


def test_dither_breaks_a_smooth_ramp_into_no_long_plateaus():
    ramp = np.tile(np.linspace(0.10, 0.12, 1920, dtype=np.float32)[None, :, None], (64, 1, 3))
    plain = C.to_u8(ramp)[..., 0]
    dith = C.to_u8(ramp, 1)[..., 0]
    assert M.plateau_run(plain) > 5 * M.plateau_run(dith)


# ------------------------------------------------------------------ R3: the encode pulse measure

def test_pulse_measure_finds_a_four_frame_cycle_and_ignores_a_trend():
    n = 64
    base = 100 + 0.5 * np.arange(n)                      # a slow rise: the push
    pulsed = base * (1 + 0.05 * (np.arange(n) % 4 == 0))
    assert M.pulse_percent(pulsed) == pytest.approx(5.0 * 0.75, rel=0.25) or M.pulse_percent(pulsed) > 3.0
    assert M.pulse_percent(base) < 0.3
    assert M.pulse_percent(base * (1 + 0.05 * np.sin(np.arange(n) * 2 * np.pi / 16))) < 1.0   # a slower swell is not the GOP


def test_detail_energy_is_higher_for_texture_than_for_a_ramp():
    rng = np.random.default_rng(3)
    tex = rng.random((64, 64)).astype(np.float32)
    ramp = np.tile(np.linspace(0, 1, 64, dtype=np.float32), (64, 1))
    assert M.detail_energy(tex) > 20 * M.detail_energy(ramp)
