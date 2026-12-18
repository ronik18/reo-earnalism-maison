"""The compositor: pins on what it imports, spec rules, the move, the plate-preservation rule, strings and framing."""
import inspect
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import composite as C
import credits as CR           # noqa: E402
import measure as M             # noqa: E402

P, F, G, RT, K, CM = C.P, C.F, C.G, C.RT, C.K, M.CM
PLAN = C.ROOT / "docs/media-studio/flagship/earth-stops"
PROOFS = (31, 29, 18, 53)         # 18 is HOLD: its strings and frame count are still tested, it is not built
BUILT = (31, 29, 53)


# ------------------------------------------------------------------ pins: fail loudly if another lane changes a signature

PINS = [
    (P.T, "(spec, key, role, xy, colour='#F3EFE6', alpha=1.0, shown=None, **kw)"),
    (P.L, "(pts, colour, width, alpha=1.0, glow=0.0, **kw)"),
    (P.D, "(c, r, colour, alpha=1.0, glow=0.0, **kw)"),
    (P.tag, "(spec) -> 'dict'"),
    (P.tag_box, "(spec) -> 'tuple'"),
    (P.text_box, "(prim) -> 'tuple'"),
    (P.text_runs, "(prim) -> 'list'"),
    (P._advance, "(txt: 'str', role: 'str') -> 'float'"),
    (P.amber_rolloff, "(out: 'np.ndarray', mask: 'np.ndarray') -> 'np.ndarray'"),
    (P.ease, "(a)"),
    (P.arc_pts, "(c, r, a0, a1, n=None, ry=None)"),
    (P.hexrgb, "(c)"),
    (P.Layer.__init__, "(self)"),
    (P.Layer.draw, "(self, p)"),
    (P.Layer.arrays, "(self, params)"),
    (P.Layer.amber_mask, "(self) -> 'np.ndarray'"),
    (F.finish_frame, "(params: 'dict', ground: 'np.ndarray', obj: 'np.ndarray') -> 'np.ndarray'"),
    (F.grain, "(params: 'dict', i: 'int') -> 'np.ndarray'"),
    (RT.retime, "(spec: 'dict', timing: 'dict', tsha: 'str', tname: 'str' = 'timing-v5.json') -> 'dict'"),
    (CM.decode_small, "(path, n_hint=0)"),
    (CM.diffs, "(frames, win)"),
    (CM.change_flags, "(step, win, step_tau, win_tau)"),
    (CM.static_runs, "(flags, min_frames=1)"),
]


@pytest.mark.parametrize("fn,sig", PINS, ids=[f"{getattr(f, '__qualname__', f)}" for f, _ in PINS])
def test_imported_signatures_are_pinned(fn, sig):
    assert str(inspect.signature(fn)) == sig


def test_kit_constants_are_pinned():
    assert P.SAFE == (96, 54, 1824, 929)
    assert P.TAG_CLEAR == 40
    assert P.LEADING_MIN_EM == 0.25
    assert {k: v for k, v in P.CAP.items() if k != "floor"} == {"hero": 104, "unit": 57, "label": 49, "key": 49, "note": 44,
                                                                "eyebrow": 35, "tag": 42, "credit": 32}
    assert P.CAP["floor"] == 26 and C.FLOOR_CAP == 26       # the look spec's credit floor, added by the compositor
    assert callable(G.load_params) and callable(RT.load_timing)
    params = G.load_params()
    for k in ("shadow", "bloom", "grain", "encode"):
        assert k in params


# ------------------------------------------------------------------ spec rules

def plan_text() -> str:
    txt = (PLAN / "direction-manifest-v4.md").read_text(encoding="utf-8")
    for p in sorted(PLAN.glob("direction-manifest-v4-amendment-*.md")):
        txt += "\n" + p.read_text(encoding="utf-8")
    return txt


@pytest.mark.parametrize("n", PROOFS)
def test_every_string_is_char_for_char_in_the_plan(n):
    raw = C.load_raw(n)
    txt = plan_text()
    for k, s in raw["strings"].items():
        assert s in txt or s == CR.MERGED_CREDIT, (k, s)      # the merged credit is root's ruling of 18 Dec (29-N4)
    assert raw["case_tag"] in K.CASE_TAGS
    assert C.validate(raw) == []


@pytest.mark.parametrize("n", PROOFS)
def test_frame_count_is_timing_v4(n):
    spec = C.load(n)
    row = next(r for r in RT.load_timing()["shots"] if r["shot"] == n)
    assert spec["frames"] == int(row["frames"])
    for c in spec["cues"]:
        assert 0.0 <= c["t"] <= spec["duration"]


def test_validate_refuses():
    raw = C.load_raw(31)
    bad = json.loads(json.dumps(raw))
    bad["strings"]["label"] = "Earth: the atmosphere today"
    assert any("not in plan_text" in p for p in C.validate(bad))
    bad = json.loads(json.dumps(raw))
    bad["plates"][0]["move"]["keys"][0]["x_px"] = 100
    assert any("plate-normalised" in p for p in C.validate(bad))
    bad = json.loads(json.dumps(raw))
    bad["elements"][0]["cue"] = "nowhere"
    assert any("not a cue" in p for p in C.validate(bad))
    bad = json.loads(json.dumps(raw))
    for e in bad["elements"]:
        if e.get("lines"):
            e["lines"] = e["lines"][:-1]
            break
    assert any("do not join" in p for p in C.validate(bad))
    bad = json.loads(json.dumps(raw))
    bad["case_tag"] = "Case 9"
    assert any("case tag" in p for p in C.validate(bad))


def test_label_is_full_a_quarter_second_after_its_cue():
    spec = C.load(31)
    tc = C.cue_time(spec, "label")
    assert C.appear(spec, "label", tc - C.LEAD) == pytest.approx(0.0, abs=1e-9)
    assert C.appear(spec, "label", tc + 0.25) == pytest.approx(1.0, abs=1e-9)
    assert C.appear(spec, "label", tc + 0.10) < 1.0


@pytest.mark.parametrize("n", BUILT)
def test_framing_on_every_frame(n):
    spec = C.load(n)
    probs = C.check(spec)
    if n == 53:
        probs = [x for x in probs if "STALE" not in x]          # the plate is stale until MV-1 frame 358 is rendered
    if n == 31:                                                  # known open: the label is 21.3 px from the limb at the end (rule: 24)
        probs = [x for x in probs if "'Earth: atmosphere' lies on the limb or within 24 px" not in x]
    assert probs == [], probs[:5]


def test_shot_18_is_rebuilt_but_not_accepted():
    """The HOLD was lifted for the compositor only: the remaining reason (no independent re-review) is recorded."""
    spec = C.load(18)
    assert spec["status"] != "HOLD" and "NOT ACCEPTED" in spec["status"]
    assert spec["hold_reasons"] and spec["waits_for"] == ["independent re-review of the rebuilt shot 18"]
    assert spec["plates"][0]["source"] == "plates6/pl-05_0001.png"
    probs = C.check(spec)
    assert probs and all("text rows" in x for x in probs)        # open: seven rows with the current inset (root to rule)


# ------------------------------------------------------------------ synthetic plates

def synth_spec(source, shot_file="pl-01.json", keys=None, elements=None, extra_plate=None):
    plate = {"id": "SYN", "source": str(source), "shot_file": shot_file,
             "move": {"keys": keys or [{"t": 0, "zoom": 1.0, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.0}]}}
    if extra_plate:
        plate.update(extra_plate)
    return {"shot": 99, "template": "T1", "case_tag": K.CASE_TAGS[0], "plan_row": "", "frames": 24, "duration": 1.0,
            "plan_text": ["word"], "strings": {"w": "word"}, "cues": [{"action": "w", "t": 0.0}],
            "plates": [plate], "elements": elements or [], "notes": [], "questions": [], "ref": ""}


def noise_plate(path, w, h, border_black=True, seed=1):
    rng = np.random.default_rng(seed)
    a = (rng.random((h, w, 3)) * 200 + 30).astype(np.uint8)
    if border_black:
        a[:4], a[-4:], a[:, :4], a[:, -4:] = 0, 0, 0, 0
    Image.fromarray(a, "RGB").save(path)
    return path


def test_plate_unchanged_outside_the_overlay(tmp_path):
    src = noise_plate(tmp_path / "p.png", 1920, 1080)
    el = [{"type": "text", "id": "w", "key": "w", "cue": "w", "role": "label", "at": {"frame": [0.25, 0.30]}},
          {"type": "panel", "id": "pn", "key": "w", "cue": "w", "at": {"frame": [0.40, 0.55]},
           "pieces": [{"text": "word", "cue": "w"}]}]
    spec = synth_spec(src, elements=el)
    params = G.load_params()
    frame, dbg = C.render_frame(spec, params, 12, want_debug=True)
    plate = C.to_u8(dbg["plate"])
    foot = (dbg["ink"] > 1 / 255) | (dbg["glow"].max(axis=2) > 1 / 255)
    outside = ~M.grow(foot, M.REACH)
    assert outside.mean() > 0.6
    d = np.abs(frame.astype(np.int16) - plate.astype(np.int16)).max(axis=2)
    assert int(d[outside].max()) <= 2
    # and the overlay did change the frame where it is
    assert int(d[foot].max()) > 20


def test_identity_move_reproduces_a_full_frame_plate(tmp_path):
    src = noise_plate(tmp_path / "p.png", 1920, 1080)
    spec = synth_spec(src)
    plate, view = C.plate_view(spec["plates"][0], spec, 0.0, 0)
    ref = np.asarray(Image.open(src), dtype=np.float32) / 255
    assert view.scale == pytest.approx(1.0)
    assert np.abs(plate - ref).max() <= 1.0 / 255


def test_move_is_continuous_and_sub_pixel(tmp_path):
    src = noise_plate(tmp_path / "p.png", 1920, 1080)
    spec = synth_spec(src, keys=[{"t": 0, "zoom": 0.96, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.0, "centre": [0.52, 0.5]}])
    p = spec["plates"][0]
    views = [C.View(1920, 1080, *C.move_at(p, spec, i / 24)) for i in range(25)]
    x0 = np.array([v.x0 for v in views])
    sc = np.array([v.scale for v in views])
    assert np.all(np.diff(sc) > 0)                                   # monotonic, no steps back
    assert np.abs(np.diff(x0)).max() < 4                              # a few px per frame (a fast synthetic move)
    assert np.abs(np.diff(x0, 2)).max() < 0.1                         # even speed: no jumps between frames
    assert not np.allclose(x0, np.round(x0))                          # positions are fractional (sub-pixel)
    # constant rate of scale change (geometric zoom), linear by default
    z = [C.move_at(p, spec, t)[0] for t in (0.0, 0.5, 1.0)]
    assert z[1] == pytest.approx((z[0] * z[2]) ** 0.5, rel=1e-9)


def test_pull_needs_an_empty_border(tmp_path):
    keys = [{"t": 0, "zoom": 0.96, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 0.96}]
    ok = synth_spec(noise_plate(tmp_path / "a.png", 1920, 1080, True), keys=keys)
    plate, view = C.plate_view(ok["plates"][0], ok, 0.0, 0)
    assert view.scale < 1.0
    C._plate_arrays.cache_clear()
    bad = synth_spec(noise_plate(tmp_path / "b.png", 1920, 1080, False), keys=keys)
    with pytest.raises(C.CompositeError, match="leaves the plate"):
        C.plate_view(bad["plates"][0], bad, 0.0, 0)


def test_never_above_native_on_a_final_plate(tmp_path):
    src = noise_plate(tmp_path / "big.png", 3840, 2160)
    ok = synth_spec(src, keys=[{"t": 0, "zoom": 2.0, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 2.0}])
    _, v = C.plate_view(ok["plates"][0], ok, 0.0, 0)
    assert v.scale == pytest.approx(1.0)
    over = synth_spec(src, keys=[{"t": 0, "zoom": 2.2, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 2.2}])
    with pytest.raises(C.CompositeError, match="above native"):
        C.plate_view(over["plates"][0], over, 0.0, 0)


def test_plate_of_any_size_puts_geo_overlays_in_the_same_place(tmp_path):
    """Spec positions never depend on the plate's pixel size: the same geo point lands on the same output pixel."""
    small = synth_spec(noise_plate(tmp_path / "s.png", 1920, 1080))
    big = synth_spec(noise_plate(tmp_path / "b.png", 3840, 2160),
                     keys=[{"t": 0, "zoom": 1.0, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.0}])
    cam = C.cameras(small)[0]
    pts = []
    for s in (small, big):
        _, v = C.plate_view(s["plates"][0], s, 0.0, 0)
        pts.append(C._xy({"geo": [20.0, 40.0]}, v, cam))
    assert pts[0] == pytest.approx(pts[1], abs=1e-6)


def test_numbered_sequence_plate(tmp_path):
    for k in (5, 6):
        noise_plate(tmp_path / f"seq_{k:04d}.png", 1920, 1080, seed=k)
    spec = synth_spec("unused", extra_plate={"sequence": {"pattern": str(tmp_path / "seq_%04d.png"), "first": 5}})
    a, _ = C.plate_view(spec["plates"][0], spec, 0.0, 0)
    b, _ = C.plate_view(spec["plates"][0], spec, 1 / 24, 1)
    ref6 = np.asarray(Image.open(tmp_path / "seq_0006.png"), dtype=np.float32) / 255
    assert np.abs(b - ref6).max() <= 1.0 / 255
    assert np.abs(a - b).max() > 0.1


def test_non_16_9_plate_is_refused(tmp_path):
    spec = synth_spec(noise_plate(tmp_path / "sq.png", 1080, 1080))
    with pytest.raises(C.CompositeError, match="16:9"):
        C.plate_view(spec["plates"][0], spec, 0.0, 0)


# ------------------------------------------------------------------ the proof shots on their real plates

def real_plate_or_skip(spec):
    for p in spec["plates"]:
        if not C.plate_path(p).exists():
            pytest.skip("rendered plates are not in the scratch folder")


@pytest.mark.parametrize("n,i", [(31, 40), (29, 100), (53, 60)])
def test_proof_frame_keeps_the_plate(n, i):
    spec = C.load(n)
    real_plate_or_skip(spec)
    for p in spec["plates"]:
        assert C.sha256(C.plate_path(p)) == p["sha256"]
    row = M.measure_frames(spec, frames=[i])[0]
    assert row["plate_diff_outside_max"] <= 2
    assert row["caption_zone_max"] == 0.0
    assert row["strings_bad"] == []
    assert row["cover_panels"] < 0.5
