"""R7 as ruled on 18 December 2026 (finding R56-06): items, three exceptions, one implementation (rules.row_report)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rules as R


def T(key, y, **kw):
    return {"k": "text", "key": key, "shown": kw.pop("shown", key), "xy": (100.0, float(y)), "alpha": 1.0, **kw}


def test_plain_baselines_are_items():
    prims = [T("a", 100), T("b", 150), T("c", 200)]
    assert len(R.text_rows(prims)) == 3 and R.row_report(prims)["items"] == 3


def test_exception_a_the_unit_is_one_item_over_any_number_of_baselines():
    prims = [T(f"u{j}", 600 + 50 * j, unit=True) for j in range(9)] + [T("a", 100)]
    r = R.row_report(prims)
    assert r["items"] == 2 and r["baselines_plain"] == 2 and R.row_problems(prims, 1.0) == []


def test_exception_b_two_baseline_statement_with_leader_or_panel_is_one_item_at_most_two():
    s1 = [T("a1", 200, statement="A", attached="leader"), T("a2", 240, statement="A", attached="leader")]
    s2 = [T("b1", 300, statement="B", attached="panel"), T("b2", 340, statement="B", attached="panel")]
    r = R.row_report(s1 + s2)
    assert r["items"] == 2 and r["baselines_plain"] == 4 and sorted(r["exception_b"]) == ["A", "B"]
    assert R.row_problems(s1 + s2 + [T("c", 500), T("d", 550), T("e", 600)], 1.0) == []


def test_a_third_wrapped_statement_is_refused():
    st = []
    for k, y in (("A", 100), ("B", 200), ("C", 300)):
        st += [T(k + "1", y, statement=k, attached="leader"), T(k + "2", y + 40, statement=k, attached="leader")]
    probs = R.row_problems(st, 2.0)
    assert any("more than two wrapped statements" in p for p in probs)
    assert R.row_report(st)["items"] == 4          # two statements as one item each, the third's two baselines plain


def test_a_wrapped_statement_without_a_leader_or_panel_is_plain_baselines():
    st = [T("a1", 100, statement="A"), T("a2", 140, statement="A")]
    assert R.row_report(st)["items"] == 2 and R.row_report(st)["exception_b"] == []
    three = [T("x1", 100, statement="A", attached="leader"), T("x2", 140, statement="A", attached="leader"), T("x3", 180, statement="A", attached="leader")]
    assert R.row_report(three)["exception_b"] == []      # two baselines exactly


def test_exception_c_a_one_word_schematic_label_is_a_tag_but_a_longer_label_is_not():
    assert R.row_report([T("h", 100, shown="schematic", tag_label=True)])["items"] == 0
    assert R.row_report([T("h", 100, shown="a schematic panel", tag_label=True)])["items"] == 1


def test_more_than_five_items_is_refused_and_the_message_prints_both_counts():
    prims = [T(f"p{j}", 100 + 60 * j, shown="one two") for j in range(6)]
    p = R.row_problems(prims, 3.0)
    assert p and "6 text items" in p[0] and "6 plain baselines" in p[0] and "12 words" in p[0]


def test_limbshots_rows_use_the_same_implementation():
    import limbshots as L
    spec = L.load(56)
    r = L.rows(spec)
    assert r["rows"] == 5 and r["baselines_plain"] == 8 and r["uses_exception_b"] is True and r["needs_real_time_viewing_and_three_size_review"]
    assert L.rows(L.load(23))["rows"] == 3 and not L.rows(L.load(23))["uses_exception_b"]


# ---- exception (d): the standing source caption of a photograph or composite shot (root, 18 December 2026)
REQ34 = "NASA composite of satellite observations, 4 January 2012 \u2014 today's rotating Earth."


def _photo():
    import photo as PH
    return PH


def _frames34(spec):
    PH = _photo()
    return [PH.frame34_prims(spec, i) for i in range(int(spec["frames"]))]


def _flag_statements(prims, spec):
    out = []
    for p in prims:
        if p.get("part") == "inset" and p.get("key") in {s["key"] for s in spec["inset"]["statements"]}:
            p = dict(p, statement=p["key"], attached="panel")
        out.append(p)
    return out


def test_shot_34_counts_four_items_with_the_flag_set():
    PH = _photo()
    spec = PH.load34()
    frames = _frames34(spec)
    last, probs = R.mark_caption_unit(frames, REQ34, frames[-1])
    assert probs == []
    last = _flag_statements(last, spec)
    r = R.row_report(last)
    assert r["items"] == 4 and r["baselines_plain"] == 9 and r["words"] + 5 >= 32
    assert r["caption_unit_baselines"] == 4 and r["needs_real_time_viewing"] is True
    assert sorted(r["exception_b"]) == ["day", "lower"]


def test_a_caption_that_changes_or_has_a_second_sentence_is_counted_per_baseline():
    PH = _photo()
    spec = PH.load34()
    frames = _frames34(spec)
    changing = [list(f) for f in frames]
    for p in changing[3]:
        if p.get("part") == "caption":
            p["shown"] = p["shown"] + " now"
    prims, probs = R.mark_caption_unit(changing, REQ34, frames[-1])
    assert probs and not any(p.get("caption_unit_checked") for p in prims)
    assert R.row_report(_flag_statements(prims, spec))["items"] == 7        # the reviewer's count by the old letter
    second = [list(f) for f in frames]
    for fr in second:
        for p in fr:
            if p.get("part") == "caption" and p["shown"].endswith("Earth."):
                p["shown"] += " Another sentence."
    prims, probs = R.mark_caption_unit(second, REQ34, second[-1])
    assert probs and R.row_report(_flag_statements(prims, spec))["items"] == 7
    moved = [list(f) for f in frames]
    moved[-1] = [dict(p, alpha=0.5) if p.get("part") == "caption" else p for p in moved[-1]]
    assert R.mark_caption_unit(moved, REQ34, moved[-1])[1]
    loose = [[dict(p, xy=(p["xy"][0], p["xy"][1] + 40 * k)) if p.get("part") == "caption" else p for k, p in enumerate(fr)] for fr in frames]
    assert any("tight" in q or "leading" in q for q in R.mark_caption_unit(loose, REQ34, loose[-1])[1])


def test_a_short_caption_unit_does_not_need_the_viewing_flag():
    two = [[T("c0", 100, part="caption", shown="one two", role="credit"), T("c1", 144, part="caption", shown="three", role="credit")]] * 2
    for fr in two:
        for p in fr:
            p["xy"] = (100.0, p["xy"][1])
    prims, probs = R.mark_caption_unit(two, "one two three", two[-1])
    assert probs == [] and R.row_report(prims)["items"] == 1 and R.row_report(prims)["needs_real_time_viewing"] is False
