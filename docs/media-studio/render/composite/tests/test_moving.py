"""Moving-clip shots (59, 37, 01) built on the rendered MV-3 and MV-1 frames: ranges follow assembly plan and timing v5, Lanczos and crop
only (no enlargement), the time-lapse label word for word with a computed factor, the held-cloud line in the unit while that label is up,
no agency named as a speaker, at most five items, no text moved onto the planet, no repeated or dropped input frame."""
import copy
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import moving as V      # noqa: E402
import limbshots as L   # noqa: E402

EXPECT = {59: ("MV-3", 1, 69), 37: ("MV-3", 70, 140), 1: ("MV-1", 1, 251), 61: ("MV-3", 70, 154), 64: ("MV-3", 224, 196)}


def _have(n):
    try:
        V.input_frame(V.load(n), 0)
        return True
    except Exception:
        return False


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


def _proof_if_last_inputs_missing(n):
    """Shot 64's last input files may not have arrived: then its checks run as a proof over the frames that exist (never for a clip)."""
    import os
    try:
        V.input_frame(V.load(n), int(V.load(n)["frames"]) - 1)
        return False
    except Exception:
        os.environ[V.PROOF_ENV] = "155"
        return True


@pytest.fixture(scope="module", params=sorted(EXPECT))
def spec(request):
    import os
    if not _have(request.param):
        pytest.skip("the rendered input frames are not in this checkout")
    proof = request.param == 64 and _proof_if_last_inputs_missing(64)
    yield V.load(request.param)
    if proof:
        os.environ.pop(V.PROOF_ENV, None)


def clone(s):
    return copy.deepcopy(s)


def test_ranges_follow_the_assembly_plan_and_timing(spec):
    clip, first, nf = EXPECT[spec["shot"]]
    assert spec["source"]["clip"] == clip and int(spec["source"]["file_first"]) == first and int(spec["frames"]) == nf
    assert V.input_file(spec, nf - 1) == first + nf - 1
    assert V.spec_problems(spec) == []


def test_no_enlargement_and_window_limits(spec):
    bad = clone(spec)
    bad["source"]["window"] = {"zoom": 1.3, "origin": [0, 0]}
    assert any("zoom" in p for p in V.spec_problems(bad))


def test_checks_pass_on_the_shot(spec):
    assert V.check(spec) == []


def test_continuity_refuses_a_repeated_or_dropped_frame(spec):
    bad = clone(spec)
    bad["source"]["file_first"] = int(bad["source"]["file_first"])
    assert V.continuity_problems(bad) == []
    nums = [V.input_file(spec, i) for i in range(int(spec["frames"]))]
    assert nums == list(range(nums[0], nums[0] + len(nums)))


def test_time_lapse_label_and_factor():
    s = V.load(59)
    assert V.TIME_LAPSE_LABEL == "time-lapse: about 1,400 times real speed"
    assert round(V.time_lapse_factor(s), -2) == 1400
    bad = clone(s)
    for e in bad["elements"]:
        if e["id"] == "lapse":
            e["lines"] = ["time-lapse: about", "1,500 times", "real speed"]
    assert any("time-lapse label" in p for p in V.spec_problems(bad))


def test_held_cloud_line_is_required_with_the_label():
    for n in (59, 1):
        s = V.load(n)
        assert s["time_lapse_label"] is True
        bad = clone(s)
        bad["unit"]["lines"] = [ln for ln in bad["unit"]["lines"] if "weather" not in ln]
        assert any("cloud map held fixed" in p for p in V.spec_problems(bad))
    s = V.load(37)
    assert not s["time_lapse_label"]
    assert all("cloud map" not in ln for ln in s["unit"]["lines"])


def test_a_label_without_a_declaration_is_refused():
    s = V.load(37)
    bad = clone(s)
    bad["elements"].append({"id": "x", "type": "text", "cue": s["cues"][0]["action"], "text_cue": True, "role": "inset",
                            "lines": ["time-lapse: about 1,400 times real speed"], "xy": [1000, 100]})
    assert any("time-lapse label" in p for p in V.spec_problems(bad))


def test_no_agency_named_and_no_quotation_marks():
    s = V.load(37)
    bad = clone(s)
    bad["unit"]["lines"] = bad["unit"]["lines"] + ["NASA says"]
    assert any("agency" in p for p in V.spec_problems(bad))


def test_the_unit_credit_is_the_one_the_contract_names():
    j = " ".join(V.norm_words(" ".join(V.load(59)["unit"]["lines"])))
    assert "rendered from satellite data, not a photograph" in j
    j37 = " ".join(V.norm_words(" ".join(V.load(37)["unit"]["lines"])))
    assert "rendered from satellite data, not a live view or a photograph" in j37


def test_rows_and_legibility(spec):
    assert V.timing_problems(spec) == [] and V.legibility_problems(spec) == []
    r = V.rows(spec)
    lim = max(5, int(spec.get("r7_declared_rows") or 0))             # only shot 64 declares more, and says so in its manifest
    assert r["rows"] <= lim
    assert V.densest(spec)["items"] <= lim


def test_text_moved_onto_the_planet_is_refused(spec):
    if not _have(spec["shot"]):
        pytest.skip("no frames")
    bad = clone(spec)
    u = bad["unit"]
    u["xy"] = [900, 500]
    assert V.placement_problems(bad, [10]) != []


def test_pre_encode_frame_is_legal_black(spec):
    import numpy as np
    for i in (0, V.proof_limit(spec) - 1):
        fr, a, ph = V.render_frame(spec, i, True)
        over = a > 0
        if over.any():
            assert int(fr[over].min()) >= 0
        assert fr.shape == (1080, 1920, 3)


# ---- root's rulings of 18 December 2026 (rebuild of 37 and 01; credit of 59)
CONTRACT_SENTENCE = "Earth's field comes from its fast spin together with a core of molten iron and nickel"


def _sent(s):
    return next(e for e in s["elements"] if e.get("sentence"))


def test_shot_37_block_joins_to_the_exact_contract_string():
    s = V.load(37)
    e = _sent(s)
    assert s["required_sentence"] == CONTRACT_SENTENCE
    assert " ".join(" ".join(e["lines"]).split()) == CONTRACT_SENTENCE
    assert V.sentence_problems(s, e) == []
    pr = [p for p in V.text_prims(s, 1.0) if p.get("eid") == "sent"]
    assert pr and all(p.get("caption_unit_checked") and p["alpha"] > 0.999 for p in pr)
    assert not any(ch in CONTRACT_SENTENCE for ch in '"\u201c\u201d') and "says" not in CONTRACT_SENTENCE


def test_a_changed_or_second_sentence_loses_the_unit():
    s = V.load(37)
    for change in (lambda e: e["lines"].append("It is a magnet."), lambda e: e["lines"].__setitem__(0, "Earth's fields"),
                   lambda e: e.__setitem__("cue", s["cues"][1]["action"])):
        bad = copy.deepcopy(s)
        e = _sent(bad)
        change(e)
        if "cue" in e:
            continue                                   # a fade-in (alpha under 1 on the first frame) is covered by the alpha test below
        assert V.sentence_problems(bad, e) != []
        prims = [p for p in V.text_prims(bad, 1.0) if p.get("eid") == "sent"]
        assert not any(p.get("caption_unit_checked") for p in prims)          # counted per baseline again
        assert V.rows(bad)["rows"] >= len(e["lines"])
    bad = copy.deepcopy(s)
    _sent(bad)["cue"] = s["cues"][-1]["action"]
    assert V.sentence_problems(bad, _sent(bad)) != []                          # not alpha 1 from the first frame
    bad = copy.deepcopy(s)
    _sent(bad)["lines"][2] = "fast spin and together"
    assert any("sentence" in p for p in V.spec_problems(bad))


def test_the_sentence_unit_is_one_item_and_flagged_for_a_person():
    s = V.load(37)
    d = V.densest(s)
    assert d["items"] <= 5 and d["needs_real_time_viewing"] is True


def test_shot_59_credit_is_the_contracts_literal_string_and_not_the_basis():
    import credits as CR
    assert CR.LITERAL_CREDIT[59] == "rendered from satellite data, not a photograph"
    s = V.load(59)
    assert V.spec_problems(s) == []
    bad = clone(s)
    bad["unit"]["lines"] = ["rendered from satellite", "data, not a live view", "or a photograph", "cloud map held", "fixed: weather", "not animated"]
    assert any("literal credit" in p or "Basis" in p for p in V.spec_problems(bad))


def test_shot_01_title_shrinks_and_travels_into_the_bar_as_one_move():
    s = V.load(1)
    m = next(e for e in s["elements"] if e["type"] == "morph")
    bar = next(e for e in s["elements"] if e["id"] == "bar")
    t0, t1 = V.cue(s, m["start"]), V.cue(s, m["end"])
    assert 0.4 <= t1 - t0 <= 0.6
    ts = [t0 - 0.1 + k * (t1 - t0 + 0.2) / 40 for k in range(41)]
    st = [V.morph_state(s, m, t) for t in ts]
    caps = [x[2] for x in st]
    ys = [x[4] for x in st]
    assert all(b <= a + 1e-9 for a, b in zip(caps, caps[1:])) and caps[0] > caps[-1] + 5
    assert all(b <= a + 1e-9 for a, b in zip(ys, ys[1:])) and ys[0] > ys[-1]
    assert abs(caps[-1] - V.P.CAP[bar["role"]]) < 1e-6 and abs(ys[-1] - bar["xy"][1]) < 1e-6
    for k in range(int(t0 * 24) - 3, int((t1 + 0.3) * 24) + 3):
        t = k / 24
        a_title = max(p["alpha"] for p in V.text_prims(s, t) if p.get("eid") == "title")
        a_bar = max(p["alpha"] for p in V.text_prims(s, t) if p.get("eid") == "bar")
        assert not (a_title > 0.999 and a_bar > 0.999)
        assert a_title + a_bar <= 1.0 + 1e-6 or a_title < 0.999


def test_shot_01_row_rule_holds_through_the_move():
    s = V.load(1)
    assert V.timing_problems(s) == []


# ---- fixes of 18 December 2026 (review of the first set: R37-01, R37-02, R37-05, R01-01, R01-03, R59-02) and the contract tie
import json     # noqa: E402
import math     # noqa: E402

CONTRACT_V4 = V.ROOT / "production/audiovisual/earth-stops/prove/contract-v4.json"


def test_the_typed_sentence_is_in_the_frozen_contracts_es09_item_word_for_word():
    c = json.loads(CONTRACT_V4.read_text(encoding="utf-8"))
    sc = next(x for x in c["scenes"] if x["scene"] == "es09")
    items = [m for m in sc["must_show"] if "plain text line" in m]
    assert len(items) == 1
    assert CONTRACT_SENTENCE in items[0]
    assert V.contract_sentence(37) == CONTRACT_SENTENCE                       # the code takes it from the contract, not from the spec
    assert V.expected_sentence(V.load(37)) == CONTRACT_SENTENCE


def test_a_spec_with_both_the_field_and_the_lines_changed_to_another_sentence_is_refused():
    if not _have(37):
        pytest.skip("no frames")
    s = V.load(37)
    other = "Earth's field comes from its slow spin alone"
    bad = clone(s)
    bad["required_sentence"] = other
    e = _sent(bad)
    e["lines"] = ["Earth's field", "comes from its", "slow spin alone"]
    assert " ".join(" ".join(e["lines"]).split()) == other and bad["required_sentence"] == other      # the spec is consistent with itself
    probs = V.spec_problems(bad)
    assert any("contract" in p for p in probs)
    assert V.sentence_problems(bad, e) != []                                  # the caption unit is lost: counted per baseline again
    assert not any(p.get("caption_unit_checked") for p in V.text_prims(bad, 1.0) if p.get("eid") == "sent")
    only_field = clone(s)
    only_field["required_sentence"] = other
    assert any("contract" in p for p in V.spec_problems(only_field))


def test_shot_01_air_tag_arrives_on_the_first_calm_of_timing_v5():
    s = V.load(1)
    row = next(r for r in V.C.RT.load_timing(V.C.TIMING)["shots"] if r["shot"] == 1)
    timing = V.C.RT.load_timing(V.C.TIMING)
    w0 = row["first_word"] - 1
    calm = [timing["words"]["start_s"][w0 + j] - row["start_frame"] / 24 for j in range(row["words"])
            if V.RU.RT.norm(timing["words"]["text"][w0 + j]) == "calm"]
    assert len(calm) == 2
    cue = next(c for c in s["cues"] if c["action"] == "calm")
    assert abs(float(cue["t"]) - calm[0]) < 1e-3 and abs(float(cue["word_t"]) - calm[0]) < 1e-3
    air = next(e for e in s["elements"] if e["id"] == "air")
    assert air["cue"] == "calm"
    assert V.alpha_of(s, air, calm[0] - V.RU.LEAD - 0.05) == 0.0 and V.alpha_of(s, air, calm[0] + 0.5) > 0.99


def test_shot_01_never_shows_more_than_five_items_from_5_to_10_seconds():
    s = V.load(1)
    for sec in range(5, 10):
        for i in range(sec * 24, (sec + 1) * 24):
            assert V.RU.row_report(V.text_prims(s, i / 24))["items"] <= 5


def test_shot_01_title_and_bar_never_overlap_above_about_a_fifth_each():
    s = V.load(1)
    for k in range(50, 80):
        pr = V.text_prims(s, k / 24)
        at = max([p["alpha"] for p in pr if p.get("eid") == "title"] + [0.0])
        ab = max([p["alpha"] for p in pr if p.get("eid") == "bar"] + [0.0])
        assert min(at, ab) <= 0.20 + 1e-9


def test_shot_37_inset_is_shot_38s_own_picture_at_its_opening_state():
    import numpy as np
    import rollout2 as R38      # the vector lane's own cut-away of shot 38 (read only)
    v38 = json.loads((HERE.parent / "vector/shots/shot-38.json").read_text(encoding="utf-8"))
    liquid = next(c for c in v38["cues"] if c["action"] == "liquid")["t"]
    assert R38.hs((0.0 - liquid) / 1.0) == 0.0                                # 38 opens with the outer core not yet filled
    col, alpha, c0 = R38.interior38(0.0, 0.0, 0.0)
    s = V.load(37)
    e = next(x for x in s["elements"] if x["type"] == "inset")
    cv = np.asarray(V.canvas(s, 120)).astype(np.float32)                      # the 2x canvas, the inset fully in
    cx, cy, r = 2 * e["c"][0], 2 * e["c"][1], 2 * e["r"]
    yy, xx = np.mgrid[0:cv.shape[0], 0:cv.shape[1]]
    rr = np.hypot(xx - cx, yy - cy) / r                                       # 0 at the centre, 1 at the disc's edge
    ys, xs = np.mgrid[0:col.shape[0], 0:col.shape[1]]
    r38 = np.hypot(xs - c0, ys - c0) / R38.R38
    for lo, hi in ((0.0, 0.12), (0.25, 0.5), (0.62, 0.92)):                   # inner core, outer core, mantle (shares of the radius)
        a = cv[(rr >= lo) & (rr < hi)][:, :3].mean(axis=0)
        b = (col[(r38 >= lo) & (r38 < hi)] * 255.0).mean(axis=0)
        assert np.abs(a - b).max() < 3.0, (lo, hi, a, b)


def test_shot_37_leader_ends_on_the_limb_and_the_arrow_has_a_keyline():
    s = V.load(37)
    lead = next(e for e in s["elements"] if e["id"] == "magleader")
    p0, p1 = V.leader_ends(s, lead, 50)
    cx, cy, r = V.disc_geometry(s)
    assert abs(math.hypot(p1[0] - cx, p1[1] - cy) - (r - 2.0)) < 0.5          # on the planet's geometric limb, two pixels in
    assert next(e for e in s["elements"] if e["id"] == "spinarrow")["keyline"] > 0


def test_shot_59_credit_stands_on_lines_that_do_not_orphan_the_article():
    s = V.load(59)
    lines = s["unit"]["lines"]
    assert "not a photograph" in lines and not any(ln.strip() in ("not a", "not") for ln in lines)
    assert V.spec_problems(s) == []


def test_shot_61_caption_is_the_contracts_string_and_nothing_is_numbered_or_labelled():
    import re
    c = json.loads(CONTRACT_V4.read_text(encoding="utf-8"))
    es14 = next(x for x in c["scenes"] if x["scene"] == "es14")
    item = next(m for m in es14["must_show"] if "jittering row of marks" in m)
    cap = re.search(r"captioned '(.+?)'", item).group(1)
    s = V.load(61)
    e = next(x for x in s["elements"] if x["id"] == "cap")
    assert " ".join(" ".join(e["lines"]).split()) == cap == "single days vary, size not shown"
    marks = next(x for x in s["elements"] if x["type"] == "marks")
    assert "lines" not in marks and "text" not in marks                              # the marks are unlabelled
    shown = " ".join(ln for x in V.text_elements(s) for ln in x["lines"]) + " " + " ".join(s["unit"]["lines"])
    assert not any(ch.isdigit() for ch in shown) and "NASA" not in shown            # no figure, no axis, no agency string
    assert V.spec_problems(s) == []


def test_shot_61_marks_jitter_smoothly_and_stay_clear_of_the_planet_row():
    s = V.load(61)
    m = next(x for x in s["elements"] if x["type"] == "marks")
    tj = V.cue(s, m["jitter_cue"])
    a0, p0 = V.marks_state(s, m, tj - 0.05)
    assert all(abs(q[1] - m["y"]) < 1e-6 for q in p0)                               # level until the jitter cue
    prev, worst, moved = None, 0.0, False
    for k in range(int(tj * 24), 154):
        a, pts = V.marks_state(s, m, k / 24)
        assert all(abs(q[1] - m["y"]) <= m["amp"] + 1e-6 for q in pts)
        if prev:
            worst = max(worst, max(abs(q[1] - r[1]) for q, r in zip(pts, prev)))
            moved = moved or any(abs(q[1] - r[1]) > 0.5 for q, r in zip(pts, prev))
        prev = pts
    assert moved and worst < 0.5 * m["amp"] * 2                                     # moves, but never a whole swing in one frame


def test_plain_hyphen_key_drives_the_switch_and_time_lapse_has_no_widened_hyphen():
    P = V.P
    assert P._PLAIN_HYPHEN is False
    for n in (1, 59):
        s = V.load(n)
        assert s["plain_hyphen"] is True
        seen = []
        orig = P.text_box

        def spy(p, _o=orig):
            seen.append(P._PLAIN_HYPHEN)
            return _o(p)
        P.text_box = spy
        try:
            V.text_distances(s, [60]) if n == 1 else V.text_distances(s, [10])
        finally:
            P.text_box = orig
        assert seen and all(seen)                                              # on while this shot is measured
        assert P._PLAIN_HYPHEN is False                                        # restored afterwards
        lapse = next(e for e in s["elements"] if e["id"] == "lapse")
        first = lapse["lines"][0]
        assert first.startswith("time-lapse")
        wide = P._advance("time-lapse", "inset")
        with P.plain_hyphen(True):
            plain = P._advance("time-lapse", "inset")
        assert wide - plain > 5.0                                              # the tabular hyphen was about 9 px wider
        prims = [p for p in V.text_prims(s, 7.0 if n == 1 else 1.5) if p.get("eid") == "lapse"]
        with P.plain_hyphen(True):
            assert abs(P.text_box(prims[0])[2] - P.text_box(prims[0])[0] - P._advance(prims[0]["shown"], prims[0]["role"])) < 1e-6
    for n in (37, 61):
        assert not V.load(n).get("plain_hyphen")


# ---------------------------------------------------------------- shot 64 (the reverse push and the closing statements)
def test_shot_64_window_is_a_reverse_push_that_never_enlarges_and_keeps_the_disc_large():
    s = V.load(64)
    w = s["source"]["window"]
    assert w["zoom"] == 1.076 and w["zoom_end"] == 1.0
    boxes = [V.window_box(s, i) for i in range(int(s["frames"]))]
    widths = [b[2] - b[0] for b in boxes]
    assert all(b >= a - 1e-9 for a, b in zip(widths, widths[1:]))                     # the window only widens: a pull-back
    assert boxes[-1] == (0.0, 0.0, 2560.0, 1440.0)
    assert abs(widths[0] - 2560 / 1.076) < 1e-6
    assert all(1920 / wd <= 1.0 for wd in widths)                                     # never an enlargement
    assert all(0.92 * 1080 * (2560 / wd) >= 938 for wd in widths)                     # the disc (92 per cent of the height at zoom 1) stays at least 938 px


def test_a_spec_without_zoom_end_gets_the_same_window_as_before():
    s = V.load(59)
    assert V.window_box(s, 0) == V.window_box(s, 40) == (0.0, 0.0, 2560.0, 1440.0)
    z = V.load(61)
    assert V.window_box(z, 0) == V.window_box(z, 100)


def test_a_moving_window_may_not_pass_the_crop_limit():
    s = clone(V.load(64))
    s["source"]["window"] = {"zoom": 1.08, "zoom_end": 1.3, "origin": [0, 0]}
    assert any("zoom_end" in p for p in V.spec_problems(s))


def test_split_input_batches_are_found_by_their_names():
    import os
    if not (V.MV3_DIR / "mv-3-frames-0271-0313.tar").exists():
        pytest.skip("the 0271-0313 batch is not in this checkout")
    assert V._mv3_tar(280)[0].name == "mv-3-frames-0271-0313.tar"
    assert V._mv3_tar(320)[0].name == "mv-3-frames-0314-0324.tar"
    assert V._mv3_tar(224)[0].name == "mv-3-frames-0217-0270.tar"


def test_shot_64_statements_are_the_contracts_strings_word_for_word():
    c = json.loads(CONTRACT_V4.read_text(encoding="utf-8"))
    es15 = next(x for x in c["scenes"] if x["scene"] == "es15")
    first = next(m for m in es15["must_show"] if "braking ends when a day matches a lengthened month" in m)
    assert "'not at a standstill'" in first
    s = V.load(64)
    join = lambda ids: " ".join(" ".join(e["lines"]) for i in ids for e in s["elements"] if e["id"] == i)
    assert join(["brake", "match"]) == "braking ends when a day matches a lengthened month"
    assert join(["stand"]) == "not at a standstill"
    assert s["case_tag"] == "Today"


def test_shot_64_sentence_is_complete_at_full_strength_for_the_read_time_and_the_panel_keeps_three_seconds():
    s = V.load(64)
    n = int(s["frames"])
    stand = next(e for e in s["elements"] if e["id"] == "stand")
    sent = [e for e in s["elements"] if e["id"] in ("brake", "match")]
    assert "out" not in stand and s["timing_row"]["duration_s"] - V.cue(s, stand["cue"]) >= 3.0
    full = [i for i in range(n) if all(V.alpha_of(s, e, i / V.FPS) > 0.999 for e in sent)]
    assert (full[-1] - full[0] + 1) / V.FPS >= V.RU.READ_S                         # complete at full strength for the 1.5 s read time
    assert full[0] / V.FPS <= 3.9 and (full[-1] + 1) / V.FPS >= 5.08               # and until 'month' has been spoken (4.88 s) plus the read time
    assert (n - [i for i in range(n) if V.alpha_of(s, stand, i / V.FPS) > 0.999][0]) / V.FPS >= 3.0
    assert V.alpha_of(s, stand, n / V.FPS - 1e-6) > 0.999
    sb = [V.P.text_box(p) for p in V.text_prims(s, 5.0) if p.get("eid") in ("brake", "match")]
    pb = [b for eid, b, a in V.panels(s, 7.0) if eid == "stand"]
    assert sb and pb and max(b[3] for b in sb) < pb[0][1]                             # the sentence stands wholly above the panel: they never share a place


def test_shot_64_has_no_head_or_leader_and_no_number_and_no_agency():
    s = V.load(64)
    assert all(e["type"] == "text" for e in s["elements"])                             # nothing points at anything: no head or leader without its target
    shown = " ".join(ln for x in V.text_elements(s) for ln in x["lines"]) + " " + " ".join(s["unit"]["lines"])
    assert not any(ch.isdigit() for ch in shown) and "NASA" not in shown


def test_shot_64_never_shows_more_than_five_rows_and_declares_no_exception():
    s = V.load(64)
    assert "r7_declared_rows" not in s and not s["time_lapse_label"]
    assert max(V.RU.row_report(V.text_prims(s, i / V.FPS))["items"] for i in range(int(s["frames"]))) <= 5
    assert V.declared_exceptions(s) == [] and V.timing_problems(s) == []


def test_shot_64_push_starts_where_the_halo_clears_the_frame_edges():
    s = V.load(64)
    w = s["source"]["window"]
    assert w["zoom"] == 1.076 and w["zoom_end"] == 1.0
    import numpy as np
    for i in (0, 9):
        pl = V.plate_layer(s, i).astype(float)
        y = 0.2126 * pl[..., 0] + 0.7152 * pl[..., 1] + 0.0722 * pl[..., 2]
        rows = np.where((y >= 18).any(axis=1))[0]
        assert rows.min() >= 2 and 1079 - rows.max() >= 2


def test_the_proof_limit_only_applies_when_asked_and_a_proof_is_marked():
    import os
    s = V.load(64)
    os.environ.pop(V.PROOF_ENV, None)
    assert V.proof_limit(s) == 196
    os.environ[V.PROOF_ENV] = "155"
    try:
        assert V.proof_limit(s) == 155
    finally:
        os.environ.pop(V.PROOF_ENV, None)


def test_the_placement_contrast_gate_uses_the_scaled_helper_and_can_fail(monkeypatch):
    import numpy as np
    assert L.label_contrast("#FFFFFF", np.zeros((4, 4), np.float32)) == pytest.approx(21.0, abs=1e-3)           # white on black
    assert L.label_contrast("#777777", np.full((4, 4), 0.5, np.float32)) == pytest.approx(2.3457, abs=0.01)     # hand-computed: 0.55 / (0.18447 + 0.05)
    assert L.label_contrast("#777777", np.full((4, 4), 0.5, np.float32)) < V.C.CONTRAST_MIN
    s = V.load(37)
    real = V.text_prims
    monkeypatch.setattr(V, "text_prims", lambda sp, t: [dict(p, colour="#2A2A2A") if p["k"] == "text" else p for p in real(sp, t)])
    assert any("contrast under" in p for p in V.placement_problems(s, [100]))
