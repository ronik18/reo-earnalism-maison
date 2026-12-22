"""Shot 37, revision shot-37-v6r2 (timing v6, the sentence of 22 December 2026): the footage is one unbroken run of MV-3 files 70 to 260,
the printed line is the contract v5 draft's line word for word, the inset shows flow, then currents, then the label of the field in that
order and on their words, nothing says `all`, no field line is drawn, the last label has its reading time, and the accepted spec and its
timing are left as they were. Revision 2 (independent review, RV-01 and RV-02): the ring of current has its radius in the middle of the
outer core and its far arc is hidden by the inner core; the flow marks are fewer and at least 3 px wide in a 480 px wide picture; the
cut-away is larger with its caption under the panel; every cue time is revision 1's; revision 1's spec is kept and still draws as it did."""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import rev6 as R        # noqa: E402
import limbshots as L   # noqa: E402

M = R.M
SENTENCE = "Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our magnetic field"
ACCEPTED_SPEC_SHA256 = hashlib.sha256((HERE / "shots/shot-37.json").read_bytes()).hexdigest()
R1_FILE, R1_SPEC_SHA256 = "shot-37.json", "184c00fea46563827f2cdd33cef48ce320a266780f00c336f16f1bf1df93feae"   # as revision 1's manifest names it
MARK_MIN_480 = 3.0          # px: the least width of a flow mark in a 480 px wide picture (review finding RV-01)
MARK_CONTRAST_MIN = 0.35    # the least Weber contrast (luma) of a mark against the liquid at that size; the dark keyline is not counted
PHONE = 480 / R.W           # delivery px to px of a 480 px wide picture


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module")
def spec37():
    with R.v6():
        s = R.load(37)
        try:
            M.input_frame(s, 0)
        except Exception:
            pytest.skip("the rendered input frames are not in this checkout")
    return s


@pytest.fixture
def spec(spec37):
    """The revision's spec with moving.py bound to timing v6 for this one test; the binding is put back when the test ends."""
    with R.v6():
        yield spec37


def test_the_footage_is_one_unbroken_run_of_files_70_to_260(spec):
    nf = int(spec["frames"])
    assert nf == 191 and spec["source"]["clip"] == "MV-3"
    nums = [M.input_file(spec, i) for i in range(nf)]
    assert nums == list(range(70, 261))
    assert M.continuity_problems(spec) == []
    assert "zoom_end" not in spec["source"]["window"]


def test_the_window_is_the_accepted_builds(spec):
    acc = json.loads((HERE / "shots/shot-37.json").read_text(encoding="utf-8"))
    assert spec["source"]["window"] == acc["source"]["window"] and spec["source"]["size"] == acc["source"]["size"]
    assert spec["unit"] == acc["unit"] and spec["case_tag"] == acc["case_tag"] == "Today"


def test_the_lanes_own_checks_pass(spec):
    assert R.check(spec) == []


def test_the_printed_line_is_the_contract_v5_drafts_line_word_for_word(spec):
    c = json.loads(R.CONTRACT5.read_text(encoding="utf-8"))
    sc = next(x for x in c["scenes"] if x["scene"] == "es09")
    assert any(("'" + SENTENCE + "'") in m for m in sc["must_show"])
    sent = next(e for e in spec["elements"] if e.get("sentence"))
    assert " ".join(sent["lines"]) == SENTENCE == spec["required_sentence"]
    assert "cue" not in sent                         # it stands for the whole shot


def test_every_string_on_screen_is_listed_and_none_says_all(spec):
    seen = set()
    for i in range(int(spec["frames"])):
        seen |= {p["shown"] for p in M.text_prims(spec, i / R.FPS) if p["alpha"] > 0.02}
    want = {"Today", "rendered from", "satellite data,", "not a live view", "or a photograph", "Liquid iron flowing in",
            "Earth's outer core", "drives electric", "currents, and those", "currents make", "most of our", "magnetic field",
            "schematic,", "not to scale", "electric currents"}
    assert seen == want
    words = " ".join(sorted(seen)).lower().replace(",", " ").split()
    assert "all" not in words and "most" in words
    assert not any(ch.isdigit() for ch in "".join(seen))


def test_no_field_line_no_spin_arrow_and_no_label_on_the_empty_limb(spec):
    kinds = {e["type"] for e in spec["elements"]}
    assert kinds == {"text", "inset", "leader", "chain"}
    assert not any(e.get("to_limb") for e in spec["elements"])


def test_flow_then_currents_then_field_each_at_or_before_its_word(spec):
    rows = {r["element"]: r for r in R.cue_table(spec)}
    order = ["outer core drawn as liquid", "marks moving in the outer core", "ring of current", "text 'magnetic field'"]
    firsts = [rows[k]["first_shown_frame"] for k in order]
    assert firsts == sorted(firsts) and len(set(firsts)) == 4
    for r in rows.values():
        assert r["first_shown_frame"] <= r["word_frame"] + 1e-9, r
    assert rows["text 'electric currents'"]["first_shown_frame"] > rows["marks moving in the outer core"]["whole_from_frame"]
    assert rows["text 'magnetic field'"]["first_shown_frame"] > rows["text 'electric currents'"]["whole_from_frame"]


def test_the_last_label_is_whole_for_a_second_and_a_half_before_the_cut(spec):
    rows = {r["element"]: r for r in R.cue_table(spec)}
    assert rows["text 'magnetic field'"]["whole_frames_to_the_cut"] >= 36
    assert [m["cue"] for m in spec["forced_moves"]] == ["field"]          # moved early by the reading-tail rule, and only that one


def test_the_flow_and_the_currents_are_still_drawn_when_the_field_is_named(spec):
    card = next(e for e in spec["elements"] if e.get("dynamo"))
    st = R.dynamo_state(spec, card, (int(spec["frames"]) - 1) / R.FPS)
    assert st["fill"] == 1.0 and st["flow"] == 1.0 and st["ring"] == 1.0


def test_the_marks_move_on_every_frame_once_they_are_in(spec):
    card = next(e for e in spec["elements"] if e.get("dynamo"))
    ph = [R.dynamo_state(spec, card, i / R.FPS)["phase"] for i in range(int(spec["frames"]))]
    moving = [b - a for a, b in zip(ph, ph[1:]) if a > 0]
    assert min(moving) > 0 and max(moving) <= 1 / R.FPS + 1e-9


def _card(spec):
    return next(e for e in spec["elements"] if e.get("dynamo"))


def test_the_ring_of_current_lies_in_the_outer_core_and_has_no_arrowhead(spec):
    out_, in_ = R.core_shares()
    card = _card(spec)
    ra, rb = R.dyn(card)["ring"]
    assert in_ < ra < out_ and rb < ra
    pts = [p for seg in R.ring_points(card, 1.0) for p in seg]
    cx, cy = card["c"]
    assert max(abs(x - cx) for x, _ in pts) <= ra * card["r"] + 1e-6
    assert max(abs(y - cy) for _, y in pts) <= rb * card["r"] + 1e-6
    assert {e["type"] for e in spec["elements"]} == {"text", "inset", "leader", "chain"}       # the ring is the card's own drawing: no arrow element


# ---------------------------------------------------------------- revision 2: RV-02, the ring

def test_r2_the_rings_radius_is_the_middle_of_the_outer_core_band(spec):
    out_, in_ = R.core_shares()
    ra, rb = R.dyn(_card(spec))["ring"]
    assert in_ < ra < out_
    assert abs(ra - (in_ + out_) / 2) <= 0.01                        # the middle of the liquid layer, where the currents are
    assert ra - in_ > 0.15 and out_ - ra > 0.15                      # clear of the solid centre and of the mantle by 0.15 of the radius
    assert rb < in_                                                  # seen from just above its plane: the far arc passes behind the inner core


def _card_picture(spec, i):
    """The card alone on a clear 2x canvas at frame i, as delivery-size RGB over the lane's ground colour."""
    cv = Image.new("RGBA", (R.S2 * R.W, R.S2 * R.H), (0, 0, 0, 0))
    card = _card(spec)
    R.draw_card(cv, spec, card, i / R.FPS, 1.0)
    bg = Image.new("RGBA", cv.size, R.P.hexrgb(R.K.BG) + (255,))
    bg.alpha_composite(cv)
    return np.asarray(bg.convert("RGB").resize((R.W, R.H), Image.LANCZOS), dtype=np.float32)


def _is_teal(px):
    r, g, b = (float(v) for v in px)
    return g > r + 40 and b > r + 40


def _is_cream(px):
    r, g, b = (float(v) for v in px)
    return r > 200 and g > 190 and b > 130


def test_r2_the_far_arc_is_hidden_by_the_inner_core_and_the_near_arc_is_in_front(spec):
    card = _card(spec)
    assert R.dyn(card)["far_behind"] is True
    (cx, cy), r = card["c"], float(card["r"])
    ra, rb = R.dyn(card)["ring"]
    pic = _card_picture(spec, int(spec["frames"]) - 1)

    def at(x, y):
        return pic[int(round(y)), int(round(x))]
    assert _is_cream(at(cx, cy - rb * r)) and not _is_teal(at(cx, cy - rb * r))        # the far arc's middle: the inner core is seen, not the ring
    assert _is_teal(at(cx, cy + rb * r))                                               # the near arc's middle: the ring, over the inner core
    for sx in (-1, 1):
        th = math.radians(58)                                                          # between the inner core and the chord of marks: the far arc, seen in the liquid
        assert _is_teal(at(cx + sx * ra * r * math.cos(th), cy - rb * r * math.sin(th)))
        th = math.radians(20)                                                          # near the ring's end the near arc is in front of the marks
        assert _is_teal(at(cx + sx * ra * r * math.cos(th), cy + rb * r * math.sin(th)))
    far, near = R.ring_arcs(card, 1.0)
    assert all(y <= cy + 1e-6 for seg in far for _, y in seg) and all(y >= cy - 1e-6 for seg in near for _, y in seg)
    hidden = [p for seg in far for p in seg if math.hypot(p[0] - cx, p[1] - cy) < R.core_shares()[1] * r]
    assert len(hidden) >= 8                                                            # a real stretch of the far arc lies behind the core


def test_r2_the_flow_passes_through_the_ring(spec):
    """Each chord of marks lies inside the ring's span, so the marks run in front of the far arc and behind the near arc."""
    card = _card(spec)
    ra, _ = R.dyn(card)["ring"]
    for x, _ in R.dyn(card)["cols"]:
        assert abs(x) + 0.5 * R.dyn(card)["mark_w"] / card["r"] < ra + 0.5 * R.dyn(card)["ring_w"] / card["r"]


# ---------------------------------------------------------------- revision 2: RV-01, the marks and the cut-away at phone size

def _luma_480(pic):
    small = np.asarray(Image.fromarray(pic.astype(np.uint8)).resize((480, 270), Image.LANCZOS), dtype=np.float32)
    return 0.2126 * small[..., 0] + 0.7152 * small[..., 1] + 0.0722 * small[..., 2]


def mark_measure_480(luma, liquid, card, st):
    """For every flow mark drawn whole and clear of the ring: its width in px of a 480 px wide picture (the full width at half the peak
    of its luma excess over the liquid, across the mark's middle row, the half-height crossings interpolated) and its Weber contrast
    against the liquid (`liquid` is the same picture before the marks arrive). Returns (least width, least contrast, marks measured)."""
    v = R.dyn(card)
    dash = v["dash"][0] * card["r"]
    ra, rb = v["ring"]
    widths, contrasts = [], []
    for (x0, y0), (x1, y1) in R.flow_marks(card, st):
        ym = (y0 + y1) / 2
        xr = min(1.0, abs(x0 - card["c"][0]) / (ra * card["r"]))
        ring_y = (rb * card["r"] * math.sqrt(1 - xr * xr) + v["ring_w"] / 2 + v["ring_key"] + 4) if st["ring"] > 0 else 0.0
        if abs(y1 - y0) < 0.95 * dash or abs(ym - card["c"][1]) < ring_y:
            continue                                          # clipped by the end of its chord, or crossed by the ring at its middle row
        col, row = int(round(x0 * PHONE)), int(round(ym * PHONE))
        base = float(liquid[row - 1:row + 2, col - 1:col + 2].mean())
        exc = np.clip(luma[row, col - 6:col + 7] - base, 0, None)
        k = int(np.argmax(exc[4:9])) + 4                      # the peak, within 2 px of where the mark is drawn
        half = exc[k] / 2.0
        lo = k
        while lo > 0 and exc[lo - 1] >= half:
            lo -= 1
        hi = k
        while hi < len(exc) - 1 and exc[hi + 1] >= half:
            hi += 1
        left = (exc[lo] - half) / (exc[lo] - exc[lo - 1]) if lo > 0 else 0.0
        right = (exc[hi] - half) / (exc[hi] - exc[hi + 1]) if hi < len(exc) - 1 else 0.0
        widths.append(float(hi - lo + left + right))
        contrasts.append(float(exc[k] / base))
    return (min(widths), min(contrasts), len(widths)) if widths else (0.0, 0.0, 0)


def test_r2_a_flow_mark_is_at_least_3_px_wide_in_a_480_px_wide_picture(spec):
    card = _card(spec)
    v = R.dyn(card)
    assert v["mark_w"] * PHONE >= MARK_MIN_480                                   # as drawn: 18 px of 1920 is 4.5 px of 480
    assert v["dash"][0] * card["r"] * PHONE >= 2 * MARK_MIN_480                  # and at least twice as long as that
    liquid = _luma_480(_card_picture(spec, 20))                                 # the liquid whole, no mark yet
    seen = 0
    for i in range(40, 191, 10):
        w, c, n = mark_measure_480(_luma_480(_card_picture(spec, i)), liquid, card, R.dynamo_state(spec, card, i / R.FPS))
        seen += n
        assert n == 0 or (w >= MARK_MIN_480 and c >= MARK_CONTRAST_MIN), (i, w, c, n)     # as measured on the picture scaled to 480 wide
    assert seen >= 8                                                                      # marks that are whole and clear of the ring


def test_r2_the_marks_are_fewer_and_the_cutaway_is_larger_than_revision_1s(spec):
    card = _card(spec)
    with R.v6(R1_FILE):
        old = _card(R.load(37))
        n_old = len(R.flow_marks(old, {"phase": 1.0}))
        old_v = R.dyn(old)
    assert len(R.dyn(card)["cols"]) == 2 < len(old_v["cols"]) and len(R.flow_marks(card, {"phase": 1.0})) < n_old
    assert R.dyn(card)["mark_w"] == 18 >= 4 * old_v["mark_w"]
    assert card["r"] == 143 > old["r"] == 112
    assert 2 * card["r"] * PHONE > 70                                            # the cut-away across, px of 480 (revision 1: 56)
    x0, y0, x1, y1 = card["box"]
    assert x1 == 1820 and y1 - y0 == 2 * card["r"] + 16


def test_r2_the_marks_move_the_way_shot_38s_columns_do_on_their_sides(spec):
    import rollout2 as R38
    for x, sgn in R.dyn(_card(spec))["cols"]:
        j = min(range(len(R38.COLX38)), key=lambda k: abs(R38.COLX38[k] - x))
        assert sgn == R38.COLDIR38[j]
    out_, in_ = R.core_shares()
    card = _card(spec)
    hw = 0.5 * (R.dyn(card)["mark_w"] + 2 * R.dyn(card)["mark_key"]) / card["r"]
    for seg in R.flow_marks(card, {"phase": 2.0}):                               # every mark, keyline and round caps included, in the liquid
        for x, y in seg:
            dx, dy = abs(x - card["c"][0]) / card["r"], abs(y - card["c"][1]) / card["r"]
            assert math.hypot(dx, dy) + hw < out_ and dx - hw > in_              # round caps: the end's centre plus the half width


def test_r2_the_caption_is_under_the_panel_and_not_in_it(spec):
    card = _card(spec)
    cap = next(e for e in spec["elements"] if e["id"] == "cap")
    assert "in_card" not in cap and cap["lines"] == ["schematic,", "not to scale"] and cap["attached"] == "panel"
    boxes = [R.P.text_box(p) for p in M.element_prims(spec, cap, (int(spec["frames"]) - 1) / R.FPS)]
    x0, y0, x1, y1 = card["box"]
    assert all(y1 < b[1] < y1 + 70 and b[0] >= x0 - 2 and b[2] <= x1 for b in boxes)            # directly under the panel, within its width
    cur = next(e for e in spec["elements"] if e["id"] == "currents")
    cb = R.P.text_box(M.element_prims(spec, cur, (int(spec["frames"]) - 1) / R.FPS)[0])
    assert max(b[3] for b in boxes) < cb[1]                                                     # and above the first label
    lead = next(e for e in spec["elements"] if e["type"] == "leader")
    (ax, ay), (bx, by) = lead["from"], lead["to"]
    for b in boxes:                                                                             # the leader clears the caption's line boxes by 8 px (10.7 at the nearest corner)
        for k in range(101):
            x, y = ax + (bx - ax) * k / 100, ay + (by - ay) * k / 100
            assert not (b[0] - 8 < x < b[2] + 8 and b[1] - 2 < y < b[3] + 2)
    assert R.card_problems(spec) == []


def test_r2_every_cue_is_where_revision_1_had_it(spec):
    new = {r["element"]: (r["first_shown_frame"], r["whole_from_frame"], r["cue_frame"]) for r in R.cue_table(spec)}
    with R.v6(R1_FILE):
        old = {r["element"]: (r["first_shown_frame"], r["whole_from_frame"], r["cue_frame"]) for r in R.cue_table(R.load(37))}
    assert new == old
    assert new["outer core drawn as liquid"][:2] == (3, 13) and new["marks moving in the outer core"][:2] == (27, 36)
    assert new["ring of current"][:2] == (80, 95) and new["text 'magnetic field'"][:2] == (147, 155)
    assert int(spec["frames"]) == 191
    sent = next(e for e in spec["elements"] if e.get("sentence"))
    with R.v6(R1_FILE):
        s1 = R.load(37)
        assert next(e for e in s1["elements"] if e.get("sentence")) == sent and s1["unit"] == spec["unit"] and s1["source"] == spec["source"]


def test_revision_1_is_kept_and_still_draws_as_it_did():
    assert hashlib.sha256((HERE / "shots-v6" / R1_FILE).read_bytes()).hexdigest() == R1_SPEC_SHA256
    assert R.revision_of(37, R1_FILE) == "shot-37-v6r1" and R.revision_of(37) == "shot-37-v6r2"
    with R.v6(R1_FILE):
        s1 = R.load(37)
        card = _card(s1)
        v = R.dyn(card)
        assert v == {"cols": [(x, 1.0 if j % 2 == 0 else -1.0) for j, x in enumerate(R.COLS)], "dash": R.DASH, "dash_speed": R.DASH_SPEED,
                     "mark_w": 4.0, "mark_key": 2.0, "ring": R.RING, "ring_w": 5.5, "ring_key": 2.25, "far_behind": False}
        # the first revision's marks, by its own formula
        (cx, cy), r = card["c"], float(card["r"])
        out_, _ = R.core_shares()
        per = R.DASH[0] + R.DASH[1]
        want = []
        for j, xs in enumerate(R.COLS):
            half = math.sqrt(out_ * out_ - xs * xs) * 0.90
            sgn = 1.0 if j % 2 == 0 else -1.0
            s0 = (sgn * R.DASH_SPEED * 1.7 + 0.37 * j * per) % per
            k = -3
            while True:
                a = -half + s0 + k * per
                k += 1
                if a > half:
                    break
                lo, hi = max(a, -half), min(a + R.DASH[0], half)
                if hi - lo < 0.03:
                    continue
                want.append([(cx + xs * r, cy - lo * r), (cx + xs * r, cy - hi * r)])
        assert R.flow_marks(card, {"phase": 1.7}) == want
        assert R.check(s1) == []
    assert R._USE == {}


def test_the_accepted_spec_and_timing_are_as_they_were_after_a_v6_load():
    with R.v6():
        R.load(37)
    assert hashlib.sha256((HERE / "shots/shot-37.json").read_bytes()).hexdigest() == ACCEPTED_SPEC_SHA256
    assert M.C.TIMING.name == "timing-v5.json" and M.CONTRACT.name == "contract-v4.json"
    acc = M.load(37)
    assert int(acc["frames"]) == 140 and "revision" not in acc


def test_a_timing_file_that_is_not_the_pinned_one_is_refused(monkeypatch):
    monkeypatch.setattr(R, "TIMING6_SHA256", "0" * 64)
    with pytest.raises(RuntimeError):
        with R.v6():
            pass
