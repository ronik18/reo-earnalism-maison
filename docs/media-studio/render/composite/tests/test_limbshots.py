"""Shots 23 and 56 on the 4K plate PL-7: the plate is crop and Lanczos only, never enlarged (push 1.1 at most); the tag is 'Case 3: no spin left'
on both; frame counts come from timing v5; no overlay lies on or within 24 px of the plate's visible content; no 'east' label; the credit unit and
the viewpoint caption are exact; nothing overlaps."""
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limbshots as L   # noqa: E402

PLATE = L.ROOT / "production/audiovisual/earth-stops/media/limb-round12-4k/pl07-4k-r12.png"
pytestmark = pytest.mark.skipif(not PLATE.exists(), reason="the 4K plate is not in this checkout")
TIMING = L.ROOT / "production/audiovisual/earth-stops/timing/timing-v5.json"


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()                               # the kit's pinned type tables are left as they were


@pytest.fixture(scope="module", params=[23, 56])
def spec(request):
    return L.load(request.param)


def clone(s):
    return copy.deepcopy(s)


def test_frame_counts_come_from_timing_v5(spec):
    t = json.loads(TIMING.read_text())
    row = next(r for r in t["shots"] if r["shot"] == spec["shot"])
    assert int(spec["frames"]) == row["frames"] == {23: 75, 56: 159}[spec["shot"]]


def test_tag_is_case_3_on_both(spec):
    assert spec["case_tag"] == "Case 3: no spin left"
    tag = [p for p in L.text_prims(spec, 1.0) if p["part"] == "tag"]
    assert tag and tag[0]["alpha"] >= 0.999


def test_spec_and_legibility_and_timing_are_ok(spec):
    assert L.spec_problems(spec) == []
    assert L.legibility_problems(spec) == []
    assert L.timing_problems(spec) == []


def test_plate_hash_and_window_never_enlarge(spec):
    bad = clone(spec)
    bad["plate"]["sha256"] = "0" * 64
    assert any("sha256" in p for p in L.spec_problems(bad))
    bad = clone(spec)
    bad["plate"]["move"]["keys"][-1]["zoom"] = 1.3
    assert any("zoom" in p for p in L.spec_problems(bad))
    for i in (0, int(spec["frames"]) // 2, int(spec["frames"]) - 1):
        z, _, _ = L.window(spec, i)
        assert 1.0 <= z <= 1.1 + 1e-9 and 0.5 * z <= 1.0


def test_no_east_label_and_exact_words(spec):
    bad = clone(spec)
    bad["west"]["text"] = "east"
    assert any("east" in p for p in L.spec_problems(bad))
    bad = clone(spec)
    bad["viewcap"]["text"] = "view from a point 400 km above 5 N"
    assert any("viewpoint" in p for p in L.spec_problems(bad))
    bad = clone(spec)
    bad["unit"]["lines"] = bad["unit"]["lines"][:1] + ["stars invented"] + bad["unit"]["lines"][2:]
    assert L.spec_problems(bad)


def test_labels_clear_the_plate_and_overlap_nothing(spec):
    n = int(spec["frames"])
    assert L.placement_problems(spec, frames=[0, n // 3, n - 1]) == []
    bad = clone(spec)
    bad["west"]["baseline"] = 560                      # on the Sun's glow and the limb: 'west' is judged by contrast alone, and fails it
    assert any("contrast" in p for p in L.placement_problems(bad, frames=[n - 1]))
    bad = clone(spec)
    bad["sun_arrow"]["tail_above"] = 40                # the arrow starts inside the Sun's glow core
    assert any("glow core" in p for p in L.placement_problems(bad, frames=[0]))


def test_rows_by_convention(spec):
    assert L.rows(spec)["rows"] == {23: 3, 56: 5}[spec["shot"]]


def test_inset_is_text_free_on_23_and_words_only_on_56(spec):
    labels = spec["inset"].get("labels", [])
    assert spec["inset"]["heading"] == "schematic"
    assert (labels == []) if spec["shot"] == 23 else len(labels) == 4
    bad = clone(spec)
    bad["inset"]["heading"] = "diagram"
    assert any("schematic" in p for p in L.spec_problems(bad))
    if spec["shot"] == 23:
        bad = clone(spec)
        bad["inset"]["labels"] = [{"text": "x", "xy": [296, 288]}]
        assert L.spec_problems(bad)


def test_inset_and_unit_sizes_at_the_label_floor(spec):
    assert L.P.CAP["inset"] >= 34.6                    # 3.2 % of 1080
    assert spec["unit"]["role"] in ("floor", "credit")


def test_arrow_finishes_on_rise_and_clock_on_year(spec):
    done = spec["sun_arrow"]["done"]
    assert done == "rise"
    assert abs(L.arrow_progress(spec, L.word_time(spec, done)) - 1.0) < 1e-6
    assert L.arrow_progress(spec, L.word_time(spec, done) - 3 / 24) < 1.0          # not whole three frames earlier
    if spec["shot"] == 56:
        assert abs(L.clock_progress(spec, L.word_time(spec, "year")) - 1.0) < 1e-6
        assert L.clock_progress(spec, L.word_time(spec, "year") - 6 / 24) < 1.0


def _clip(share):
    y = np.full((2, 100, 100), 64, np.uint16)
    y[1].reshape(-1)[:int(round(share * 10000))] = 10          # below the EBU R 103 range
    return y


def test_encoded_clip_refused_above_one_percent_outside_20_to_984():
    assert L.legal_black_problems(_clip(0.011)) and "outside 20 to 984" in L.legal_black_problems(_clip(0.011))[0]
    assert L.legal_black_problems(_clip(0.009)) == []
    y = np.full((1, 100, 100), 64, np.uint16)
    y[0, 0, :50] = 60                                          # ringing under 64 but inside 20 to 984: not refused, still counted
    r = L.legal_black_report(y)
    assert L.legal_black_problems(y) == [] and r["below_64_total"] == 50 and r["min_luma"] == 60
    y[0, 1, :60] = 1000                                        # above 984 counts as outside too
    assert L.legal_black_report(y)["outside_20_984_worst_frame_percent"] == 0.6


def test_pre_encode_overlay_pixel_below_legal_black_is_refused():
    f = np.zeros((10, 10, 3), np.int16)
    assert L.pre_encode_black_problems(f) == []
    f[3, 3] = (-2, -2, -2)
    mask = np.zeros((10, 10), bool)
    assert L.pre_encode_black_problems(f) and L.pre_encode_black_problems(f, mask) == []
    mask[3, 3] = True
    assert L.pre_encode_black_problems(f, mask)


def test_encoder_is_prores_422_hq_with_the_finer_quantiser():
    e = L.C.ENCODERS[L.ENCODER]["args"]
    assert e[e.index("-profile:v") + 1] == "3" and e[e.index("-pix_fmt") + 1] == "yuv422p10le" and e[e.index("-bits_per_mb") + 1] == "8000"


def test_visible_floor_is_one_named_constant_at_8_bit_luma_6():
    assert L.VISIBLE_LUMA_8BIT == 6
    ph = np.zeros((20, 20, 3), np.uint8)
    ph[5, 5] = (6, 6, 6)
    ph[10, 10] = (5, 5, 5)
    v = L.visible_mask(ph)
    assert v[5, 5] and not v[10, 10]                      # 6 of 255 is visible, 5 is not
    assert L.box_distance(v, (5, 12, 8, 14), limit=50) == 7.0
    assert L.box_distance(v, (0, 0, 19, 19), limit=50) == 0.0


def test_panel_and_free_statements_clear_the_6_of_255_edge_on_the_worst_frame():
    spec = L.load(56)
    n = int(spec["frames"])
    assert L.placement_problems(spec, frames=[0, n // 2, n - 1]) == []
    bad = clone(spec)
    b = bad["inset"]["box"]
    bad["inset"]["box"] = [b[0], b[1], b[2], b[3] + 60]    # a taller panel runs into the faint top of the atmosphere
    assert any("inset panel" in p for p in L.placement_problems(bad, frames=[n - 1]))


def test_two_separate_statements_each_with_a_leader_from_the_globe():
    s = L.load(56)
    ins = s["inset"]
    assert {lb["s"] for lb in ins["labels"]} == {"A", "B"} == {ld["s"] for ld in ins["leaders"]}
    assert [lb["text"] for lb in ins["labels"]] == L.INSET_LABELS_56
    bad = clone(s)
    bad["inset"]["leaders"] = bad["inset"]["leaders"][:1]
    assert any("one leader" in p for p in L.placement_problems(bad, frames=[0]))
    bad = clone(s)
    bad["inset"]["leaders"][0]["from"] = [600, 600]
    assert any("does not start on the globe" in p for p in L.placement_problems(bad, frames=[0]))


def test_credit_unit_is_at_least_6_px_cap_at_390():
    s = L.load(56)
    assert s["unit"]["role"] == "credit" and L.P.cap_px("credit") * 390 / 1920 >= 6.0


# ------------------------------------------------------------------ the contrast gate is real, and 'west' is judged by it alone (root, 18 December 2026)

def test_label_contrast_known_answers():
    black, bright = np.zeros((20, 20), np.float32), np.full((20, 20), 0.8, np.float32)
    assert L.label_contrast("#FFFFFF", black) == pytest.approx(21.0, abs=0.01)          # white on black is the textbook 21:1
    assert L.label_contrast("#000000", bright) == pytest.approx((0.8 + 0.05) / 0.05, abs=0.01)
    assert L.label_contrast("#F3EFE6", bright) < L.C.CONTRAST_MIN                        # near-white ink on a bright patch must fail
    assert L.label_contrast("#101010", bright) >= L.C.CONTRAST_MIN                       # dark ink on the same patch must pass
    assert L.label_contrast("#F3EFE6", black) >= L.C.CONTRAST_MIN


def test_the_glare_exception_is_exactly_west_on_23_and_56():
    assert L.GLARE_EXCEPTION == {(23, "west"), (56, "west")}


def _frames_whole(spec):
    cue = L.cue(spec, spec["west"]["cue"])
    return [int(round(cue * L.FPS)) + 6, int(spec["frames"]) - 1]


def test_west_stands_under_the_sun_and_passes_45_on_its_worst_frame(spec):
    fr = _frames_whole(spec)
    assert spec["west"]["baseline"] == 780 and L.placement_problems(spec, frames=fr) == []
    for i in fr:
        lum = L.X.luminance(L.plate_layer(spec, i))
        p = next(q for q in L.text_prims(spec, i / L.FPS, i) if q.get("part") == "west")
        x0, y0, x1, y1 = [int(round(v)) for v in L.P.text_box(p)]
        assert L.label_contrast(p["colour"], lum[y0 - 6:y1 + 6, x0 - 6:x1 + 6]) >= L.C.CONTRAST_MIN


def test_the_same_label_in_dim_ink_fails_the_gate(spec):
    bad = clone(spec)
    bad["west"]["highlight"] = "west" if spec["west"]["cue"] != "west" else "inset"       # dim ink until its own word
    last_dim = int(L.word_time(spec, "west") * L.FPS) - 1                                    # the frame before its own word, ink still dim, label whole
    probs = L.placement_problems(bad, frames=[last_dim])
    assert any("west contrast" in p for p in probs)


def test_the_exception_does_not_reach_other_shots_or_parts(spec, monkeypatch):
    bad = clone(spec)
    bad["shot"] = 99                                   # not one of the two pairs: the 24 px clearance applies again
    assert any("west" in p and "visible content" in p for p in L.placement_problems(bad, frames=[_frames_whole(spec)[1]]))
    monkeypatch.setattr(L, "GLARE_EXCEPTION", set())
    assert any("west" in p and "visible content" in p for p in L.placement_problems(spec, frames=[_frames_whole(spec)[1]]))


def _west_figures(n, i):
    """(gate figure, figure measured on the rendered frame) for the 'west' label of shot n at frame i. The measured one reads the finished frame: the
    words are the pixels that differ from the same frame drawn without words; the background is the brightest 1 per cent of what stays, two pixels
    or more from any word pixel; the text luminance is the words' own 90th percentile."""
    s = L.load(n)
    ph = L.plate_layer(s, i)
    fr = L.render_frame(s, i)
    fr_nt, _ = L.X.composite_over(ph, L.canvas(s, i, text=False), 2)
    p = [q for q in L.text_prims(s, i / L.FPS, i) if q.get("part") == "west"][0]
    x0, y0, x1, y1 = [int(round(v)) for v in L.P.text_box(p)]
    m = L.UNDER_MARGIN
    sl = (slice(y0 - m, y1 + m), slice(x0 - m, x1 + m))
    gate = L.label_contrast(p["colour"], L.X.luminance(fr_nt)[sl])
    words = np.abs(fr.astype(np.int16) - fr_nt.astype(np.int16)).max(axis=2)[sl] > 0
    lf = L.X.luminance(fr)[sl]
    bg = float(np.percentile(lf[~L._dilate(words, 2)], 99))
    fg = float(np.percentile(lf[words], 90))
    return gate, (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)


@pytest.mark.parametrize("n,i", [(23, 74), (56, 158)])
def test_the_gates_contrast_figure_is_what_the_rendered_frame_shows_within_a_stated_tolerance(n, i):
    gate, measured = _west_figures(n, i)
    assert abs(gate - measured) <= 0.35            # tolerance: the gate reads the box plus 2 px; the frame measure excludes 2 px round each word
    assert 4.5 <= measured < 6.0                   # and neither is the 8.7 or 8.6 the stage-less figure suggested: the figure is about 5


def test_the_gate_reads_the_frame_without_words_and_a_shape_under_a_label_is_seen():
    s = L.load(23)
    i = 74
    ph = L.plate_layer(s, i)
    fr_nt, _ = L.X.composite_over(ph, L.canvas(s, i, text=False), 2)
    c0 = L.canvas(s, i)
    c1 = L.canvas(s, i, text=False)
    assert c0.getbbox() != c1.getbbox() or not np.array_equal(np.asarray(c0), np.asarray(c1))      # the words are what text=False removes
    # a bright shape moved under the label shows in the figure the gate reads
    p = [q for q in L.text_prims(s, i / L.FPS, i) if q.get("part") == "west"][0]
    x0, y0, x1, y1 = [int(round(v)) for v in L.P.text_box(p)]
    bright = fr_nt.copy()
    bright[y0:y1, x0:x1] = 255
    assert L.label_contrast(p["colour"], L.X.luminance(bright)[y0 - 2:y1 + 2, x0 - 2:x1 + 2]) < L.C.CONTRAST_MIN


def test_the_default_canvas_is_unchanged_by_the_text_switch():
    s = L.load(23)
    import hashlib
    expect = {0: "120e984310d54b60625a1f46e22d36f961372a298854b8e6a330f780a157ebce", 74: "a0099831912cf800e22949291eb95ebcb416f47d736fbae4533114d4aecdc280"}
    for i, h in expect.items():      # the pre-encode frame hashes the accepted clip's build recorded
        assert hashlib.sha256(L.render_frame(s, i).tobytes()).hexdigest() == h
