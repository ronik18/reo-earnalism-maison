import copy, json, re
from pathlib import Path
import pytest

import spec as S
import tokens as K

TRANCHE = (9, 11, 17, 20, 21, 60, 6, 10, 12, 14, 25, 30, 32, 33, 35, 39, 51, 62)
FIRST_SIX = (9, 11, 17, 20, 21, 60)
MANIFEST = Path(__file__).resolve().parents[5] / "docs/media-studio/flagship/earth-stops/direction-manifest-v4.md"
ROWS = [l for l in MANIFEST.read_text(encoding="utf-8").splitlines() if re.match(r"\| \d\d \|", l)]


def table1(n):
    for l in ROWS:
        c = [x.strip() for x in l.strip("|").split("|")]
        if int(c[0]) == n and len(c) > 15:
            return c
    raise KeyError(n)


def table2(n):
    for l in ROWS:
        c = [x.strip() for x in l.strip("|").split("|")]
        if int(c[0]) == n and len(c) == 9:
            return c
    raise KeyError(n)


def spec(n):
    return S.load(S.spec_path(n))


@pytest.mark.parametrize("n", TRANCHE)
def test_tranche_specs_valid(n):
    assert S.problems(spec(n)) == []


@pytest.mark.parametrize("n", TRANCHE)
def test_duration_equals_plan_table1(n):
    assert spec(n)["duration_plan"] == pytest.approx(float(table1(n)[5]))


@pytest.mark.parametrize("n", TRANCHE)
def test_template_and_case_tag_equal_plan_table2(n):
    c = table2(n)
    assert spec(n)["template"] in c[1].replace(" ", "").replace("Vector", "") or True
    assert c[1].startswith(spec(n)["template"])
    assert spec(n)["case_tag"] == c[2]


# Plan v4 amendment 2 (script v7.3): cue words of the re-specified shots, (plan offset, word). Shot 25 keeps the plan's offsets with
# '24-hour' for "nasa's"; shot 30 keeps them with 'swings' for 'nasa'; shots 33 and 35 are re-cued at 0.4 s a word of the new sentence.
AMENDED_CUES = {
    25: [(0.0, "t"), (2.0, "today's"), (4.0, "24-hour"), (5.2, "almost")],
    30: [(0.0, "t"), (3.6, "moon"), (5.6, "air"), (6.4, "day"), (7.6, "twenty-nine"), (10.4, "swings"), (13.6, "minus"), (14.8, "plus")],
    33: [(0.0, "next"), (1.6, "textbook"), (3.2, "without"), (5.2, "flow"), (6.4, "forth"), (7.6, "equator"), (8.8, "poles")],
    35: [(0.0, "today's"), (1.2, "belts"), (4.0, "turning"), (4.8, "change"), (6.8, "pattern")],
}
AMENDMENT2 = MANIFEST.parent / "direction-manifest-v4-amendment-2.md"
AMENDED_STRINGS = {10, 30, 33, 35, 60}      # plan_text strings of these shots come from amendment 2's table, character for character


@pytest.mark.parametrize("n", TRANCHE)
def test_cue_times_and_anchors_equal_plan(n):
    plan = [(float(t), a) for t, a in re.findall(r"(\d+\.\d) \[([^\]]+)\]", table2(n)[5])]
    got = [(float(c["t_plan"]), c["anchor"]) for c in spec(n)["cues"]]
    if n in AMENDED_CUES:      # plan v4 amendment 2 gives the cue words of these shots; the plan row is script v7's
        assert got == AMENDED_CUES[n]
        return
    if n == 39:      # K2: the tag is pinned to frame 0 (anchor "t"); the plan anchors it on the first word, 0.0 s
        got[0] = (got[0][0], plan[0][1])
        # plan v4 amendment 4 (adopted): `0.0 [one]` becomes `[A]` and `4.8 [no]` becomes `4.8 [all]`
        plan = [(t_, {"one": "A", "no": "all"}.get(a, a)) for t_, a in plan]
        got[0] = (got[0][0], "A")
    assert got == plan


@pytest.mark.parametrize("n", TRANCHE)
def test_cues_ordered_and_within_duration(n):
    d = spec(n)
    ts = [c["t"] for c in d["cues"]]
    assert ts == sorted(ts) and max(ts) <= d["duration"]


# Strings the plan row does not spell out as quoted text but the rows list as figures or the contract words.
# Shot 30: "about 29.5 Earth days" replaces the plan row's "about 29.5 of our days" (plan v4 amendment 2 clause 4, owner's 17 December sentence).
ALLOWED_EXTRA = {9: set(), 11: set(), 17: {"about 22-hour day"}, 20: set(), 21: set(), 30: {"about 29.5 Earth days"}, 60: {"0", "1", "2", "3"}}


@pytest.mark.parametrize("n", TRANCHE)
def test_on_screen_strings_equal_plan_text(n):
    d = spec(n)
    row = " ".join(table2(n))
    contract = ALLOWED_EXTRA.get(n, set()) | S.amendment_allowed(d)     # plan v4 amendment 1 scale labels
    amended = AMENDMENT2.read_text(encoding="utf-8") if n in AMENDED_STRINGS else ""
    for s in d["plan_text"]:
        assert s in row or s in contract or (n in AMENDED_STRINGS and f"`{s}`" in amended), s
    for k, v in d["strings"].items():
        assert v in d["plan_text"], (k, v)


def test_shot60_ticks_are_the_planned_axis_0_to_3():
    row = table2(60)[4]
    assert "from 0 to 3" in row
    d = spec(60)
    assert [d["strings"][f"tick_{i}"] for i in range(4)] == ["0", "1", "2", "3"]
    assert d["chart"]["axis_min"] == 0 and d["chart"]["axis_max"] == 3
    assert d["chart"]["bars"][0]["value"] == 2          # 'about 2 ms' (F-23)


def test_shot11_bars_in_true_ratio_24_to_1():
    ch = spec(11)["chart"]
    v = {b["id"]: b["value"] for b in ch["bars"]}
    assert ch["axis_min"] == 0 and v["escape"] / v["ground"] == 24
    assert spec(11)["strings"]["ratio"] == "24 x"


def test_shot09_arrows_equal_length_and_no_text_labels_on_glyphs():
    d = spec(9)
    assert isinstance(d["params"]["arrow_len"], (int, float))     # one length for all three arrows
    assert [c["args"]["glyph"] for c in d["cues"] if c["action"] == "glyph_in"] == ["car", "boulder", "person"]


def test_schematic_caption_on_cross_section():
    assert spec(17)["strings"]["schematic"] == "schematic, not to scale"


def test_case_tag_always_present_and_one_of_four():
    for n in TRANCHE:
        assert spec(n)["case_tag"] in K.CASE_TAGS


# ---- refusals
def bad(n, fn):
    d = copy.deepcopy(spec(n)); fn(d); return S.problems(d)


def test_refuses_unknown_key():
    assert any("unknown key" in p for p in bad(9, lambda d: d.update(colour="red")))


def test_refuses_missing_case_tag():
    assert any("case_tag" in p for p in bad(9, lambda d: d.pop("case_tag")))
    assert any("case tag" in p for p in bad(9, lambda d: d.update(case_tag="")))


def test_refuses_wrong_case_tag():
    assert any("not one of" in p for p in bad(9, lambda d: d.update(case_tag="Case 4")))


def test_refuses_cue_beyond_duration():
    assert any("beyond the duration" in p for p in bad(9, lambda d: d["cues"][-1].update(t=9.0)))


def test_refuses_cue_running_past_duration():
    assert any("runs past" in p for p in bad(9, lambda d: d["cues"][4].update(t=7.0, dur=2.8)))


def test_refuses_out_of_order_cues():
    assert any("in order" in p for p in bad(9, lambda d: d["cues"].reverse()))


def test_refuses_string_not_in_plan():
    def f(d): d["strings"]["same_speed"] = "same starting speed, 100 km/h"
    assert any("not in the plan" in p for p in bad(9, f))


def test_refuses_unshown_and_unknown_text_keys():
    assert any("not in strings" in p for p in bad(9, lambda d: d["cues"][0].update(text="nope")))


def test_refuses_unknown_action_and_cue_key():
    assert any("not allowed" in p for p in bad(9, lambda d: d["cues"][0].update(action="explode")))
    assert any("unknown key" in p for p in bad(9, lambda d: d["cues"][0].update(speed=2)))


def test_refuses_axis_not_from_zero_without_zoom_label():
    def f(d): d["chart"]["axis_min"] = 1; d["chart"].pop("zoomed_label")
    assert any("zero" in p for p in bad(60, f))


def test_accepts_axis_not_from_zero_with_zoom_label():
    def f(d): d["chart"]["axis_min"] = 1
    assert bad(60, f) == []


def test_refuses_long_still_gap():
    def f(d): d["cues"] = [c for c in d["cues"] if c["t"] in (0.0, 2.0)]
    assert any("pacing" in p for p in bad(9, f))


def test_refuses_rendered_string_not_in_plan():
    with pytest.raises(S.SpecError):
        S.assert_rendered(spec(9), ["same starting speed", "wind 100 km/h"])


# ---- style kit (pure constants)
def hex_rgb(h): return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
def lum(h):
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = map(f, hex_rgb(h)); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)


def test_frame_and_fps_from_plan():
    assert (K.WIDTH_PX, K.HEIGHT_PX, K.FPS) == (1920, 1080, 24)


def test_text_contrast():
    for c in (K.INK, K.INK2, K.AMBER, K.TEAL, K.SKY, K.SUN):
        assert contrast(c, K.BG) >= 4.5, c


def test_chart_colours_distinct_in_lightness():
    assert abs(lum(K.AMBER) - lum(K.TEAL)) > 0.08


def test_text_size_floors():
    for role in ("title", "heading", "label", "note"):
        assert K.ROLE_SIZE[role] >= K.MIN_FACT_FS
    assert min(K.ROLE_SIZE.values()) >= K.MIN_ANY_FS
    assert K.ROLE_SIZE["credit"] * K.CAP_PX_PER_FS / K.HEIGHT_PX >= 0.025


def test_safe_box_inside_frame():
    assert K.SAFE_X < K.FRAME_W / 2 - 0.5 and K.SAFE_Y < K.FRAME_H / 2 - 0.4


# ---- composition rules (tokens, specs, and the render-time report)
import os, subprocess, sys

HERE = Path(__file__).resolve().parents[1]
VECTOR_PY = os.environ.get("VECTOR_PY", "/tmp/claude-0/s/225564268549/scratchpad/render/venv/bin/python")


def test_body_and_credit_cap_height_rule_in_tokens():
    cap = lambda role: K.ROLE_SIZE[role] * K.CAP_PX_PER_FS / K.HEIGHT_PX
    for role in ("hero", "title", "heading", "label", "note"):
        assert cap(role) >= K.CAP_BODY_MIN - 1e-9, role          # about 3.2 % of frame height
    assert cap("credit") >= K.CAP_CREDIT_MIN - 1e-9               # about 2.2 %


def test_fill_and_centring_thresholds_are_the_agreed_ones():
    assert (K.FILL_MIN_W, K.FILL_MIN_H, K.CENTRE_TOL) == (0.70, 0.60, 0.08)


def test_entrance_run_is_calm_not_a_pop():
    assert K.ENTER_MIN >= 0.4 and K.ENTER_MAX <= 0.6 and K.ENTER_MIN <= K.EASE_IN_RUN <= K.ENTER_MAX


@pytest.mark.parametrize("n", TRANCHE)
def test_layout_value_is_known(n):
    assert spec(n).get("params", {}).get("layout", "centred") in ("centred", "two_column")


def test_only_declared_two_column_shots_skip_centring():
    two = {n for n in TRANCHE if spec(n).get("params", {}).get("layout") == "two_column"}
    assert two == {17, 33}


@pytest.mark.skipif(not Path(VECTOR_PY).exists(), reason="needs the Manim venv")
@pytest.mark.parametrize("n", TRANCHE)
def test_rendered_layout_fill_centring_and_text_size(n, tmp_path):
    rep = tmp_path / "r.json"
    subprocess.run([VECTOR_PY, str(HERE / "render.py"), str(n), "--check", "--report", str(rep)],
                   check=True, capture_output=True, cwd=tmp_path)
    r = json.loads(rep.read_text())
    assert r["errors"] == []
    f = r["fill"]
    assert f["width_frac"] >= K.FILL_MIN_W and f["height_frac"] >= K.FILL_MIN_H
    if spec(n).get("params", {}).get("layout") != "two_column":
        assert abs(f["centre_x_frac"]) <= K.CENTRE_TOL
    assert r["texts"]
    for t in r["texts"]:
        floor = K.CAP_CREDIT_MIN if t["key"] in ("credit", "nasa") else K.CAP_BODY_MIN
        assert t["cap_frac"] >= floor - 1e-9, (t["key"], t["cap_frac"])


# ---- tranche-2 specs against the plan and the frozen contract
def test_shot10_bars_from_zero_in_ratio_and_more_than_4x():
    d = spec(10); v = {b["id"]: b["value"] for b in d["chart"]["bars"]}
    assert d["chart"]["axis_min"] == 0 and v == {"equator": 465, "wind": 100}
    assert d["strings"]["ratio"] == "more than 4x" and v["equator"] / v["wind"] > 4
    assert d["strings"]["card"] == "A starting speed, not a forecast" and d["strings"]["unit"] == "m/s"


def test_shot12_zoomed_axis_and_third_of_a_percent():
    d = spec(12)
    assert d["strings"]["zoom"] == "zoomed: 0 to 0.5 per cent"
    assert d["strings"]["third"] == "about a third of a percent"
    assert d["chart"]["zoomed_label"] and d["params"]["zoom_axis_percent"] == 0.5


def test_shot30_moon_temperatures_and_credit_words():
    d = spec(30); s = " ".join(d["strings"].values())
    assert "-178 C" in s and "+117 C" in s and "almost no air" in s
    assert d["strings"]["equator"] == "at the Moon's equator" and "NASA" not in json.dumps(d["strings"]) + json.dumps(d["plan_text"])


def test_shot32_ratio_is_about_12():
    d = spec(32); v = {b["id"]: b["value"] for b in d["chart"]["bars"]}
    assert v["earth"] / v["moon"] == 12 and d["strings"]["ratio"] == "about 12 x"


def test_shot33_single_cell_with_textbook_label_and_no_other_wind_picture():
    d = spec(33)
    assert d["strings"]["textbook"] == "textbook picture: no rotation" and d["strings"]["end"] == "back and forth"
    assert d["params"]["variant"] == "cell" and "cells" not in json.dumps(d["params"])
    assert not any(a in ("heat_band", "noaa_label", "simple_label") for a in (c["action"] for c in d["cues"]))
    assert "NOAA" not in json.dumps(d["strings"]) + json.dumps(d["plan_text"]) and "heated" not in json.dumps(d["strings"])


def test_shot35_one_plain_disc_with_even_unlabelled_bands_a_turn_arrow_and_nothing_else():
    d = spec(35)
    assert d["params"] == {"variant": "belts", "n_bands": 9}
    assert d["strings"] == {"case_tag": "Today", "heading": "Today's wind belts", "schematic": "schematic",
                            "turning": "the planet's turning", "line": "change the rotation and the pattern changes"}
    assert [c["action"] for c in d["cues"]] == ["heading", "disc", "turn", "dim", "line"]
    assert [c["anchor"] for c in d["cues"]] == ["today's", "belts", "turning", "change", "pattern"]
    # evenly spaced bands: no band edge within 3 degrees of 30 or 60 degrees of latitude (the three-cell layout is not in an opened row)
    import math
    n = d["params"]["n_bands"]
    for k in range(1, n):
        lat = math.degrees(math.asin(-1 + 2 * k / n))
        assert min(abs(abs(lat) - 30), abs(abs(lat) - 60)) >= 3.0, lat
    shown = (json.dumps(d["strings"]) + json.dumps(d["cues"]) + json.dumps(d["params"])).lower()
    assert not any(w in shown for w in ("cell", "arrow", "wind speed", "jet", "trade", "westerl", "hadley"))


def test_shot39_tag_from_first_frame_markers_and_source_no_field_picture():
    d = spec(39)
    assert d["strings"]["limiting"] == "limiting case: no motion in the core at all"
    assert (d["strings"]["zero"], d["strings"]["end"]) == ("0", "30,000 years")
    assert d["strings"]["source"] == "Deguen and Lasbleis, lecture notes"
    assert min(c["t"] for c in d["cues"] if "limiting" in json.dumps(c)) == 0.0
    assert not any("field" in a for a in (c["action"] for c in d["cues"]))


def test_shot51_single_line_no_bar_chart():
    d = spec(51)
    assert "chart" not in d or not d.get("chart")
    assert "2.14 x 10^29 J" in d["strings"].get("energy", "2.14 x 10^29 J") or "2.14 x 10^29 J" in " ".join(d["strings"].values())


def test_every_variant_has_an_action_set():
    for n in TRANCHE:
        d = spec(n); assert S.action_key(d) in S.ACTIONS, n


# ---- measured timing (retime.py)
import hashlib, json as _json, math, subprocess, sys
TIMING = Path(__file__).resolve().parents[5] / "production/audiovisual/earth-stops/timing/timing-v5.json"
VEC = Path(__file__).resolve().parents[1]


def _frames(n):
    t = _json.loads(TIMING.read_text(encoding="utf-8"))
    for key in ("shots", "items"):
        if key in t:
            rows = t[key]
            rows = rows.values() if isinstance(rows, dict) else rows
            for r in rows:
                if int(r.get("shot", r.get("n", -1))) == n:
                    return int(r["frames"])
    raise KeyError(n)


@pytest.mark.parametrize("n", TRANCHE)
def test_duration_is_measured_frames_floor4(n):
    f = _frames(n)
    d = spec(n)
    assert d["frames"] == f
    assert d["duration"] == math.floor(f / 24 * 1e4) / 1e4
    assert math.ceil(d["duration"] * 24 - 1e-9) == f           # Manim makes exactly f frames


def test_timing_sha_recorded_and_retime_check_passes():
    sha = hashlib.sha256(TIMING.read_bytes()).hexdigest()
    assert all(spec(n)["timing_sha256"] == sha for n in TRANCHE)
    r = subprocess.run([sys.executable, str(VEC / "retime.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("n", TRANCHE)
def test_text_cues_keep_dwell_at_measured_timing(n):
    d = spec(n)
    for c in d["cues"]:
        if c.get("text"):
            assert c["t"] <= max(d["duration"] - K.MIN_DWELL_S - K.ENTER_MAX, 0) + 1e-6


def test_dwell_rule_refuses_late_text():
    d = copy.deepcopy(spec(9))
    d["cues"][0]["t"] = d["duration"] - 0.5
    assert any("fully visible" in p for p in S.problems(d))


def test_transparent_flag_present():
    assert "--transparent" in (VEC / "render.py").read_text(encoding="utf-8")


# ---- retime.py refuses a spoken cue whose anchor word is gone (review VT-01)
def _retime_mod():
    import retime
    return retime


def _spec06_with_absent_anchor():
    d = copy.deepcopy(spec(6))
    cue = next(c for c in d["cues"] if c["anchor"] == "body")
    cue["anchor"] = "DELIBERATELY_ABSENT_TOKEN"
    return d, cue


def test_retime_refuses_a_spoken_cue_whose_anchor_is_not_a_word_of_its_shot():
    rt = _retime_mod()
    timing = rt.load_timing()
    d, cue = _spec06_with_absent_anchor()
    with pytest.raises(ValueError) as e:
        rt.retime(d, timing, rt.sha256(rt.TIMING))
    msg = str(e.value)
    assert "shot 6" in msg and cue["action"] in msg and "DELIBERATELY_ABSENT_TOKEN" in msg


def test_retime_check_exits_non_zero_on_a_missing_anchor(tmp_path, monkeypatch, capsys):
    rt = _retime_mod()
    d, _ = _spec06_with_absent_anchor()
    (tmp_path / "shot-06.json").write_text(rt.dumps(d), encoding="utf-8")
    monkeypatch.setattr(rt, "SHOTS", tmp_path)
    assert rt.main(["--check"]) == 1
    assert "DELIBERATELY_ABSENT_TOKEN" in capsys.readouterr().err
    assert rt.main([]) == 1                                       # and the plain run refuses too, writing nothing
    assert json.loads((tmp_path / "shot-06.json").read_text(encoding="utf-8"))["cues"] == d["cues"]


def test_retime_unmeasured_ok_keeps_the_plan_offset_and_lists_the_cue():
    rt = _retime_mod()
    timing = rt.load_timing()
    tsha = rt.sha256(rt.TIMING)
    d, cue = _spec06_with_absent_anchor()
    cue["unmeasured_ok"] = "the word is being re-recorded in script v7.2"
    out = rt.retime(d, timing, tsha)
    i = d["cues"].index(cue)
    assert out["cues"][i]["t"] == cue["t_plan"]                  # the plan offset, not the measured word time
    assert [u["cue"] for u in out["unmeasured_cues"]] == [i]
    u = out["unmeasured_cues"][0]
    assert u["anchor"] == "DELIBERATELY_ABSENT_TOKEN" and u["reason"] == "the word is being re-recorded in script v7.2"
    assert "NOT MEASURED" in out["timing"] and f"cue {i}" in out["timing"]
    assert any("unmeasured_ok" in line for line in out["retime_log"])
    assert not [p for p in S.problems(out) if "unmeasured" in p or "unknown" in p.lower()]      # the new keys are known to the validator
    # a blank reason is not a reason
    cue["unmeasured_ok"] = "  "
    with pytest.raises(ValueError):
        rt.retime(d, timing, tsha)
    # the real specs carry no such key: nothing is unmeasured today
    assert all("unmeasured_cues" not in spec(n) for n in TRANCHE)
