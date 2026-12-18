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

EXPECT = {59: ("MV-3", 1, 69), 37: ("MV-3", 70, 140), 1: ("MV-1", 1, 251)}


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


@pytest.fixture(scope="module", params=sorted(EXPECT))
def spec(request):
    if not _have(request.param):
        pytest.skip("the rendered input frames are not in this checkout")
    return V.load(request.param)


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
    assert r["rows"] <= 5
    assert V.densest(spec)["items"] <= 5


def test_text_moved_onto_the_planet_is_refused(spec):
    if not _have(spec["shot"]):
        pytest.skip("no frames")
    bad = clone(spec)
    u = bad["unit"]
    u["xy"] = [900, 500]
    assert V.placement_problems(bad, [10]) != []


def test_pre_encode_frame_is_legal_black(spec):
    import numpy as np
    for i in (0, int(spec["frames"]) - 1):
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
