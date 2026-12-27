import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from direction_check import check  # noqa: E402

GOOD = {
    "shots": [{"id": 1, "seconds": 8, "source": "footage", "assets": ["a"],
               "texts": [{"words": 3, "cap_px": 40, "seconds": 2.0}]}],
    "score_asset": "a",
    "assets": {"a": {"licence": "public-domain", "commercial_use": "yes", "source_url": "https://x", "sha256": "0" * 64}},
    "cue_sheet": [{"kind": "hook", "at": 0}] + [{"kind": "lift", "at": i} for i in (60, 120, 180)],
    "look_proof": {"maker": "m", "reviewer": "r",
                   "verdicts": {k: "COMPARABLE" for k in ("realism", "depth", "motion", "finish", "sound")}},
}


def broken(change):
    plan = copy.deepcopy(GOOD)
    change(plan)
    return " | ".join(check(plan))


def test_good_plan_passes():
    assert check(GOOD) == []


def test_flat_2d_film_fails():
    assert "at least 70%" in broken(lambda p: p["shots"][0].update(source="2d"))


def test_unsafe_licence_fails():
    assert "not allowed" in broken(lambda p: p["assets"]["a"].update(licence="cc-by-nc"))


def test_short_or_small_text_fails():
    out = broken(lambda p: p["shots"][0]["texts"][0].update(cap_px=20, seconds=1))
    assert "30 px" in out and "needs" in out


def test_self_reviewed_proof_fails():
    assert "independent" in broken(lambda p: p["look_proof"].update(reviewer="m"))


def test_missing_score_fails():
    assert "no registered score" in broken(lambda p: p.pop("score_asset"))


def test_clip_reused_too_often_fails():
    assert "at most 2" in broken(lambda p: p["shots"].extend([dict(p["shots"][0], id=i) for i in (2, 3)]))


def test_film_over_nine_minutes_fails():
    assert "at most 540" in broken(lambda p: p["shots"][0].update(seconds=522))
    assert "at most 540" not in broken(lambda p: p["shots"][0].update(seconds=521))


def test_ocean_exemption_has_its_own_limit():
    def ocean(seconds):
        return broken(lambda p: (p.update(length_exemption="DQ"), p["shots"][0].update(seconds=seconds)))
    assert "at most" not in ocean(500)
    assert "at most 570" in ocean(560)


def test_full_story_exemption_has_its_own_limit():
    def story(seconds):
        return broken(lambda p: (p.update(length_exemption="DT"), p["shots"][0].update(seconds=seconds)))
    assert "at most" not in story(1800)
    assert "at most 1980" in story(1970)


def test_empty_plan_fails():
    assert check({}) == ["no shots"]
