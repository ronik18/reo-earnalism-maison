import pytest

from eav import scenevoice, shotplan

ROWS = [{"start": 0.0, "end": 4.0, "text": "alpha beta"}, {"start": 4.08, "end": 8.0, "text": "gamma delta"}]
TEXT = "alpha beta gamma delta"


def test_a_short_unpunctuated_pause_merges_unless_the_scene_records_a_lower_floor():
    assert len(shotplan.beats(TEXT, ROWS)) == 1                       # 0.08 s < 0.15 s: one beat, no legal cut
    two = shotplan.beats(TEXT, ROWS, 0.07)
    assert len(two) == 2 and two[0]["kind"] == "breath"
    assert len(shotplan.beats(TEXT, ROWS, 0.09)) == 1                 # the floor is the scene's own number


def test_cut_candidates_read_the_scene_floor():
    doc = {"timing": ROWS, "length_s": 8.0, "speech_end": 8.0}
    assert scenevoice.cut_candidates(doc) == [0.0, 8.0]
    assert 4.04 in scenevoice.cut_candidates({**doc, "breath_min_s": 0.07})


def scene(bm):
    return {"scene_id": "s1", "text": TEXT, "spine": "x", "fidelity": "f", "motifs": ["m"], "breath_min": bm,
            "shots": [{"beats": [0, 1], "subject": "s", "framing": "wide", "motion": "glide", "layer": "present",
                       "transition_in": "cut", "bible_refs": [], "sound": {"sfx": [], "music": "drone"},
                       "camera": {"move": "drift", "zoom": 0.03, "pan_x": 0.0, "ease": "both"}}],
            "peak": {"shot": 1, "at": 6.0}}


@pytest.mark.parametrize("bm", [{"seconds": 0.04, "reason": "r"}, {"seconds": 0.2, "reason": "r"},
                                {"seconds": 0.07}, {"seconds": 0.07, "reason": " "}, {"seconds": True, "reason": "r"},
                                0.07])
def test_a_bad_floor_is_refused(bm):
    with pytest.raises(ValueError, match="breath_min"):
        shotplan.plan(scene(bm), ROWS, {})


def test_a_valid_floor_is_recorded_in_the_plan():
    sp = shotplan.plan(scene({"seconds": 0.07, "reason": " owner said so "}), ROWS, {})
    assert sp["breath_min"] == {"seconds": 0.07, "reason": "owner said so"}
    plain = {k: v for k, v in scene(None).items() if k != "breath_min"}
    plain["shots"][0]["beats"] = [0, 0]   # without a recorded floor the 0.08 s pause is no cut: one beat
    assert "breath_min" not in shotplan.plan(plain, ROWS, {})
