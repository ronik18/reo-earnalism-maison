import json

import pytest

from eav import orchestra as o


@pytest.fixture()
def routing():
    return o.load_routing()


def _still(tmp_path, name="s.png", data=b"png"):
    p = tmp_path / name
    p.write_bytes(data)
    return str(p)


def test_routing_file_is_valid_and_ranks_known_tools(routing):
    assert routing["schema"] == o.ROUTING_SCHEMA
    for row in routing["shot_kinds"].values():
        assert row["ranked"], "every kind ranks at least one tool"


def test_unknown_ranked_tool_is_refused(tmp_path):
    bad = {"schema": o.ROUTING_SCHEMA, "shot_kinds": {"x": {"ranked": ["nope"]}}, "tools": {}}
    p = tmp_path / "r.json"
    p.write_text(json.dumps(bad))
    with pytest.raises(o.OrchestraError, match="not under tools"):
        o.load_routing(p)


@pytest.mark.parametrize("shot,kind", [
    ({"characters": ["a", "b"], "prompt": "they argue"}, "two_character"),
    ({"characters": ["a"], "prompt": "holds out a plate of coins in both hands"}, "hands_prop"),
    ({"characters": ["a"], "prompt": "close up, brows draw together in regret"}, "acting_face"),
    ({"characters": [], "prompt": "wide establishing shot of the courtyard"}, "environment_wide"),
    ({"characters": [], "prompt": "a plate of coins on a table"}, "insert_object"),
    ({"characters": ["a"], "prompt": "he runs down the lane, pigeons scatter"}, "action_motion"),
    ({"kind": "hands_prop", "characters": ["a", "b"]}, "hands_prop"),
])
def test_kind_of(shot, kind):
    assert o.kind_of(shot) == kind


def test_route_prefers_best_and_honours_availability(routing):
    s = {"shot": 6, "characters": ["a"], "prompt": "hands hold the box"}
    assert o.route(s, routing)[0] == "kling-4"
    assert o.route(s, routing, available={"seedance-2.5", "veo-3.1-lite"})[0] == "seedance-2.5"
    assert "kling-4" not in o.route(s, routing, exclude=("kling-4",))
    with pytest.raises(o.OrchestraError, match="no available tool"):
        o.route(s, routing, available={"wan-2.2-local"})


def test_plan_needs_a_repaired_still_on_disk(routing, tmp_path):
    with pytest.raises(o.OrchestraError, match="identity anchor"):
        o.plan([{"shot": 3, "still": str(tmp_path / "missing.png"), "characters": ["a"]}], routing)


def test_plan_prices_per_currency_and_enforces_caps(routing, tmp_path):
    shots = [
        {"shot": 5, "still": _still(tmp_path, "a.png"), "characters": ["a"], "prompt": "holds the plate of coins"},
        {"shot": 7, "still": _still(tmp_path, "b.png", b"other"), "characters": ["a"], "prompt": "close up face regret"},
    ]
    p = o.plan(shots, routing)
    assert [r["tool"] for r in p["shots"]] == ["kling-4", "veo-3.1-lite"]
    assert p["totals"] == {"elevenlabs credits": 7120, "vidiq credits": 60}
    assert p["shots"][0]["still_sha256"] != p["shots"][1]["still_sha256"]
    with pytest.raises(o.OrchestraError, match="over the cap"):
        o.plan(shots, routing, caps={"elevenlabs credits": 7000})


def test_provenance_records_hashes(routing, tmp_path):
    row = o.plan([{"shot": 7, "still": _still(tmp_path), "characters": ["a"], "prompt": "face regret"}], routing)["shots"][0]
    clip = tmp_path / "c.mp4"
    clip.write_bytes(b"clip")
    rec = o.provenance(row, clip, "job_x")
    assert rec["start_still_sha256"] == row["still_sha256"] and rec["file_sha256"] == o.sha256_file(clip)
    assert rec["verdict"] == "pending"


def test_grade_filter_moves_toward_reference_and_refuses_far_clips():
    ref = {"yavg": 0.50, "uavg": 0.48, "vavg": 0.52}
    f = o.grade_filter({"yavg": 0.45, "uavg": 0.48, "vavg": 0.50}, ref)
    assert "brightness=0.0425" in f
    with pytest.raises(o.OrchestraError, match="retake"):
        o.grade_filter({"yavg": 0.2, "uavg": 0.48, "vavg": 0.5}, ref)


def test_conform_and_stitch_commands(tmp_path):
    cmd = o.conform_cmd("a.mp4", "b.mp4", seconds=5.2)
    vf = cmd[cmd.index("-vf") + 1]
    assert "scale=1280:720" in vf and "fps=24" in vf and "trim=duration=5.2" in vf and "-an" in cmd
    lst = o.concat_list([tmp_path / "x.mp4"], tmp_path / "l.txt")
    assert lst.read_text().startswith("file '")
    assert "-map" in o.stitch_cmd(lst, "mix.wav", "out.mp4")
