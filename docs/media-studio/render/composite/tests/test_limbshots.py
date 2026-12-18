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
    bad["west"]["xy"] = [1300, 560]                    # on the Sun's glow and the limb
    assert any("visible content" in p for p in L.placement_problems(bad, frames=[n - 1]))
    bad = clone(spec)
    bad["west"]["xy"] = [500, 300]                     # on the inset's labels
    assert any("overlaps" in p for p in L.placement_problems(bad, frames=[n - 1]))


def test_rows_by_convention(spec):
    assert L.rows(spec)["rows"] == 5


def test_picture_is_untouched_away_from_overlays(spec):
    r = L.integrity(spec, frames=[0, int(spec["frames"]) - 1])
    assert r["differing_pixels"] == 0 and r["max_diff"] == 0


def test_shot_56_has_dial_and_clock_and_23_has_neither():
    s23, s56 = L.load(23), L.load(56)
    assert "dial" not in s23 and "clock" not in s23 and "dial" in s56 and "clock" in s56
    assert L.cue(s56, "year") > L.cue(s56, "day")
