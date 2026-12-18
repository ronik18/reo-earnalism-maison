"""Package B: shots 26, 27, 46 and 57 on the round-8g plates at 4K. Crop and Lanczos only; the plates are the ones the independent 4K review
judged (window limits kept); the unit carries the required strings; every text 24 px from the visible edge at 8-bit luma 6; cap height at 390 px
at least 6 px; at most five items; the model is never called an observation."""
import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import pkgb as B        # noqa: E402
import limbshots as L   # noqa: E402

PLATES = B.ROOT / "production/audiovisual/earth-stops/media/plates-4k-second-host-20261218"
pytestmark = pytest.mark.skipif(not (PLATES / "pl-06.png").exists(), reason="the 4K plates are not in this checkout")
EXPECT = {26: ("PL-9", 91, 1.5), 27: ("PL-10", 41, 1.5), 46: ("PL-6", 115, 1.2), 57: ("PL-6", 82, 1.2)}


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module", params=sorted(EXPECT))
def spec(request):
    return B.load(request.param)


def clone(s):
    return copy.deepcopy(s)


def test_plate_frames_and_zoom_limit_follow_the_review(spec):
    pid, nf, zmax = EXPECT[spec["shot"]]
    assert spec["plate"]["id"] == pid and int(spec["frames"]) == nf and spec["plate"]["max_zoom"] == zmax
    assert B.spec_problems(spec) == []
    bad = clone(spec)
    bad["plate"]["move"]["keys"][1]["zoom"] = 1.3
    assert any("zoom" in p for p in B.spec_problems(bad))
    bad = clone(spec)
    bad["plate"]["sha256"] = "0" * 64
    assert any("sha256" in p for p in B.spec_problems(bad))


def test_unit_has_the_required_credit_strings_and_refuses_a_missing_one(spec):
    assert B.spec_problems(spec) == []
    bad = clone(spec)
    bad["unit"]["lines"] = [ln for ln in bad["unit"]["lines"] if "photograph" not in ln]
    assert any("required" in p for p in B.spec_problems(bad))


def test_timing_legibility_and_rows(spec):
    assert B.timing_problems(spec) == [] and B.legibility_problems(spec) == []
    r = B.rows(spec)
    assert r["rows"] <= 5 and not r["uses_exception_b"] and r["rows"] == r["baselines_plain"]    # plain baselines only
    d = B.densest(spec)
    assert d["items"] <= 5 and d["words"] >= 5


def test_placement_passes_on_the_sampled_frames_and_refuses_a_text_over_the_limb(spec):
    nf = int(spec["frames"])
    frames = [0, nf // 2, nf - 1]
    assert B.placement_problems(spec, frames) == []
    bad = clone(spec)
    bad["unit"]["xy"] = [700, 500]                       # on the globe
    assert any("within 24 px" in p for p in B.placement_problems(bad, frames))


def test_no_text_calls_the_model_an_observation():
    for n in (46, 57):
        s = B.load(n)
        for e in s["elements"]:
            if e["type"] == "text":
                assert not any(w in " ".join(e["lines"]).lower() for w in ("live", "observed", "photograph"))
    bad = B.load(46)
    next(e for e in bad["elements"] if e["type"] == "text")["lines"] = ["a live view"]
    assert any("observation" in p for p in B.spec_problems(bad))


def test_overlay_free_pixels_equal_the_plate_on_a_frame(spec):
    fr, a, ph = B.render_frame(spec, int(spec["frames"]) - 1, True)
    free = a <= 0
    assert (fr[free] == ph[free]).all()
