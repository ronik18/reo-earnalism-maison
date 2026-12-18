"""Shot 23's panel-clearance exemption is bound to the exact accepted revision 2b identity and to nothing else (root, 18 December 2026).
Synthetic plates only: nothing is rendered."""
import copy
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limbshots as L   # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


def plate_with(box):
    """A black 1080 plate with a bright patch (visible content) on `box` (x0, y0, x1, y1)."""
    def fn(spec, i, size=(1920, 1080)):
        a = np.zeros((1080, 1920, 3), np.uint8)
        x0, y0, x1, y1 = [int(v) for v in box]
        a[y0:y1, x0:x1] = 200
        return a
    return fn


def under_panel(spec):
    b = spec["inset"]["box"]
    return (b[0] + 20, b[1] + 20, b[0] + 60, b[1] + 60)


def test_the_current_identity_is_reproduced_from_the_files_as_they_stand():
    s = L.load(23)
    a = L.ACCEPTED_PANEL[23]["current"]
    assert L.layout_identity(s) == a["layout_sha256"] and s["plate"]["sha256"] == a["plate_sha256"]
    assert L.C.sha256(L.spec_path(23)) == a["spec_file_sha256"]       # the spec file is as it was when the ruling was re-bound
    assert L.panel_exempt(s)
    assert a["clip_sha256"] == "54d6032d3394869b4dcf5401a82e0aa4006d21f7b36296306310e59bd75ba862"      # the clip the independent re-check accepted
    import datetime
    datetime.date.fromisoformat(a["ruled"])                           # a real calendar date


def test_the_superseded_revision_2b_identity_is_recorded_and_no_longer_accepted():
    rec = L.ACCEPTED_PANEL[23]
    old = rec["superseded"][0]
    assert old["layout_sha256"] != rec["current"]["layout_sha256"] and old["superseded_by"] == rec["current"]["layout_sha256"]
    s = copy.deepcopy(L.load(23))                                     # put the revision 2b unit and 'west' back: the record's old layout
    s["unit"] = {"role": "floor", "xy": [110, 770], "lines": s["unit"]["lines"]}
    s["west"]["baseline"], s["west"]["highlight"] = 318, "west"
    assert L.layout_identity(s) == old["layout_sha256"]               # the superseded record really is that layout
    assert not L.panel_exempt(s)                                      # and it differs from the current one, so it is no longer exempt


def test_d_the_exact_accepted_spec_still_validates_through_the_exemption(monkeypatch):
    s = L.load(23)
    monkeypatch.setattr(L, "plate_layer", plate_with(under_panel(s)))
    assert L.panel_problems(s, [0, 10]) == []


def test_a_changed_layout_or_input_with_a_panel_over_visible_content_is_refused(monkeypatch):
    s = L.load(23)
    for change in (lambda t: t["inset"]["box"].__setitem__(0, t["inset"]["box"][0] + 1),
                   lambda t: t["unit"]["xy"].__setitem__(1, t["unit"]["xy"][1] + 1),
                   lambda t: t["plate"].__setitem__("sha256", "1" * 64)):
        bad = copy.deepcopy(s)
        change(bad)
        assert not L.panel_exempt(bad)
        monkeypatch.setattr(L, "plate_layer", plate_with(under_panel(bad)))
        assert any("inset panel is within" in p for p in L.panel_problems(bad, [0]))


def test_b_the_identical_layout_tagged_as_another_shot_is_refused(monkeypatch):
    s = L.load(23)
    other = copy.deepcopy(s)
    other["shot"] = 56
    assert not L.panel_exempt(other)
    monkeypatch.setattr(L, "plate_layer", plate_with(under_panel(other)))
    assert any("inset panel is within" in p for p in L.panel_problems(other, [0]))


def test_c_a_non_overlapping_layout_passes(monkeypatch):
    s = copy.deepcopy(L.load(23))
    s["inset"]["box"][0] += 1                              # not the accepted identity, so the full check runs
    monkeypatch.setattr(L, "plate_layer", plate_with((1500, 800, 1600, 900)))
    assert not L.panel_exempt(s) and L.panel_problems(s, [0, 5]) == []


def test_the_spec_file_changed_since_the_build_removes_the_exemption(tmp_path, monkeypatch):
    s = L.load(23)
    f = tmp_path / "shot-23.json"
    f.write_text(L.spec_path(23).read_text() + " ")
    assert not L.panel_exempt(s, f)


def test_a_changed_inset_cue_loses_the_exemption(monkeypatch):
    s = L.load(23)
    bad = copy.deepcopy(s)
    next(c for c in bad["cues"] if c["action"] == "inset")["t"] = 0.0     # the panel would then be on screen from frame 0
    assert L.layout_identity(bad) != L.layout_identity(s) and not L.panel_exempt(bad)
    monkeypatch.setattr(L, "plate_layer", plate_with(under_panel(bad)))
    assert any("inset panel is within" in p for p in L.panel_problems(bad, [6]))
