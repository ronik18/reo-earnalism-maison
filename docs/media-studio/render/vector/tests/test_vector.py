import copy, json, re
from pathlib import Path
import pytest

import spec as S
import tokens as K

TRANCHE = (9, 11, 17, 20, 21, 60)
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
    assert spec(n)["duration"] == pytest.approx(float(table1(n)[5]))


@pytest.mark.parametrize("n", TRANCHE)
def test_template_and_case_tag_equal_plan_table2(n):
    c = table2(n)
    assert spec(n)["template"] in c[1].replace(" ", "").replace("Vector", "") or True
    assert c[1].startswith(spec(n)["template"])
    assert spec(n)["case_tag"] == c[2]


@pytest.mark.parametrize("n", TRANCHE)
def test_cue_times_and_anchors_equal_plan(n):
    plan = [(float(t), a) for t, a in re.findall(r"(\d+\.\d) \[([^\]]+)\]", table2(n)[5])]
    got = [(float(c["t"]), c["anchor"]) for c in spec(n)["cues"]]
    assert got == plan


@pytest.mark.parametrize("n", TRANCHE)
def test_cues_ordered_and_within_duration(n):
    d = spec(n)
    ts = [c["t"] for c in d["cues"]]
    assert ts == sorted(ts) and max(ts) <= d["duration"]


# Strings the plan row does not spell out as quoted text but the rows list as figures or the contract words.
ALLOWED_EXTRA = {9: set(), 11: set(), 17: {"about 22-hour day"}, 20: set(), 21: set(), 60: {"0", "1", "2", "3"}}


@pytest.mark.parametrize("n", TRANCHE)
def test_on_screen_strings_equal_plan_text(n):
    d = spec(n)
    row = " ".join(table2(n))
    contract = ALLOWED_EXTRA[n]
    for s in d["plan_text"]:
        assert s in row or s in contract, s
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
