"""Cue sheet v2 stays reproducible from timing v1; cue sheet v3 is what timing v4 computes; the spec files are what their script writes."""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SOUND = Path(__file__).resolve().parent.parent
EARTH = SOUND.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SOUND / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_cue_sheet_v2_is_unchanged_by_the_v3_extension(capsys):
    assert _load("retime_cues").main(["--check"]) == 0


def test_cue_sheet_v3_matches_timing_v4(capsys):
    rc = _load("retime_cues").main(["--timing", str(EARTH / "timing/timing-v4.json"), "--sheet", str(SOUND / "cue-sheet-v3.md"),
                                    "--against", str(EARTH / "timing/timing-v1.json"), "--check"])
    assert rc == 0, capsys.readouterr().out


def test_v4_cue_times_are_inside_the_master_and_do_not_overlap():
    rt = _load("retime_cues")
    R = rt.compute(rt.Timing(EARTH / "timing/timing-v4.json"))
    assert abs(R["basis"]["master_s"] - 12738 / 24) < 1e-9
    cues = R["music"]
    assert all(a["end"] <= b["start"] + 1e-9 for a, b in zip(cues, cues[1:]))
    assert cues[0]["start"] == 0.0 and abs(cues[-1]["end"] - 12738 / 24) < 1e-9
    assert not [f for f in R["findings"] if f.startswith("HARD")]


def test_prepared_spec_and_plan_are_what_the_script_writes():
    assert _load("make_music_spec").main(["--check"]) == 0


def test_spec_has_the_21_items_in_the_shape_job_music_reads():
    import json
    items = json.loads((SOUND / "music-spec-v1.json").read_text(encoding="utf-8"))["items"]
    assert len(items) == 21 and len({i["key"] for i in items}) == 21 and len({i["seed"] for i in items}) == 21
    for i in items:
        assert set(i) == {"key", "prompt", "seed", "duration_s", "lyrics", "role"}
        assert i["lyrics"] == "[instrumental]" and i["role"] in ("drone", "solo", "phrase") and 0 < i["duration_s"] <= 240
        assert i["key"] == f"{i['key'].rsplit('-', 2)[0]}-{i['role']}-{i['seed']}" and "key of D" in i["prompt"]


def test_shot_60_ticks_follow_the_spoken_figure_from_timing_v6():
    rt = _load("retime_cues")
    assert rt.ticks_for("timing-v5.json") == rt.TICKS
    new = [t[3] for t in rt.ticks_for("timing-v7.json") if t[0] == 60]
    assert new == ["about 1.3 ms"]
    assert len(rt.ticks_for("timing-v6.json")) == len(rt.TICKS) - 1
