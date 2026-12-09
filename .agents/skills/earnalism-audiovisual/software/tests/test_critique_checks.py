"""critique_checks: every measurable check passes, fails and is not_run on synthetic fixtures (a temp root, never
production/audiovisual)."""
import json

import pytest

from eav import critique_checks as cc
from eav import retention, rubric

T = "film-01"
SHOT = {"motion": "static", "subject": "x"}


def _write(root, rel, data):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return p


def plan(scene, secs, assets=None):
    """A shot plan of one scene: shots of the given lengths laid end to end."""
    shots, t = [], 0.0
    for i, d in enumerate(secs, 1):
        s = {"n": i, "start": t, "end": t + d, **SHOT}
        if assets:
            s["asset"] = assets[i - 1]
        shots.append(s)
        t += d
    return {"scene_id": scene, "seconds": t, "shots": shots}


def put_plans(root, plans):
    for p in plans:
        _write(root, f"film/{T}/shots/{p['scene_id']}.json", p)


def put_retention(root, *, cold=5.0, end="Next: the tide", nxt="the tide", dur=100.0, beats=((50.0, "rehook"),)):
    inp = {"schema": retention.INPUT_SCHEMA, "film": T, "language": "en", "duration_s": dur,
           "cold_open": {"at_s": cold, "line": "A door opens."},
           "beats": [{"at_s": a, "kind": k, "line": "again"} for a, k in beats],
           "chapters": [], "end_line": {"line": end, "next": nxt}}
    retention.write(root, retention.plan(inp))


def put_qc(root, margin=None, zero=None):
    gates = {}
    if margin is not None:
        gates["margin"] = margin
    if zero is not None:
        gates["digital_zero"] = zero
    _write(root, "qc/report.json", {"items": {T: {"gates": gates}}})


def mrow(music=17.0, res=20.0):
    return {"music_db": music, "residual_db": res}


def run(root, cid):
    return cc.CHECKS[cid](cc.load_facts(root, 1))


GOOD_VTT = "WEBVTT\n\n00:00:01.000 --> 00:00:04.000\nA quiet garden wakes.\n"
FAST_VTT = GOOD_VTT + "\n00:00:05.000 --> 00:00:06.000\n" + "x" * 40 + "\n"


def test_shape_and_required_ids():
    assert set(cc.CHECKS) >= {"shot_length_band", "loop_reuse", "voice_music_margin", "transition_gaps", "caption_cps",
                              "hook_first_30s", "ending_line", "rubric_report", "retention_plan", "benchmark_targets"}


def test_empty_root_every_check_not_run(tmp_path):
    out = cc.run_all(tmp_path, 1)
    assert [c["id"] for c in out] == list(cc.CHECKS)
    for c in out:
        assert c["status"] == "not_run", c
        assert set(c) == {"id", "dimension", "status", "measured", "threshold", "evidence", "note"}


def test_load_facts_leaves_missing_absent(tmp_path):
    f = cc.load_facts(tmp_path, 1)
    assert f["film"] == T and not {"shot_plans", "retention", "qc", "mixes", "vtt", "rubric", "benchmark"} & set(f)


def test_shot_length_band(tmp_path):
    assert run(tmp_path, "shot_length_band")["status"] == "not_run"
    put_plans(tmp_path, [plan("s1", [3, 4, 5])])
    c = run(tmp_path, "shot_length_band")
    assert c["status"] == "pass" and c["threshold"] == [2, 6] and c["evidence"] == [f"film/{T}/shots"]
    put_plans(tmp_path, [plan("s1", [8, 9, 10])])
    assert run(tmp_path, "shot_length_band")["status"] == "fail"


def test_loop_reuse(tmp_path):
    assert run(tmp_path, "loop_reuse")["status"] == "not_run"
    put_plans(tmp_path, [plan("s1", [3, 3, 3], ["a", "b", "a"])])
    assert run(tmp_path, "loop_reuse")["status"] == "pass"
    over = retention.LOOP_REUSE_MAX + 1
    put_plans(tmp_path, [plan("s1", [3] * over, ["a"] * over)])
    c = run(tmp_path, "loop_reuse")
    assert c["status"] == "fail" and f"a x{over}" in c["measured"]


def test_voice_music_margin(tmp_path):
    assert run(tmp_path, "voice_music_margin")["status"] == "not_run"
    put_qc(tmp_path, margin={"s1": mrow(), "s2": mrow(16.5, 18.0)})
    assert run(tmp_path, "voice_music_margin")["status"] == "pass"
    put_qc(tmp_path, margin={"s1": mrow(), "s2": mrow(12.0)})
    c = run(tmp_path, "voice_music_margin")
    assert c["status"] == "fail" and "s2" in c["measured"]
    put_qc(tmp_path, margin={"s1": mrow(res=5.0)})          # music in range, residual under the minimum
    assert run(tmp_path, "voice_music_margin")["status"] == "fail"


def test_voice_music_margin_from_cue_records_only_never_passes(tmp_path):
    _write(tmp_path, f"film/{T}/audio/s1.mix.json", {"voice_over_music_db": 17.0})
    c = run(tmp_path, "voice_music_margin")
    assert c["status"] == "not_run" and "residual" in c["measured"]
    _write(tmp_path, f"film/{T}/audio/s1.mix.json", {"voice_over_music_db": 9.0})
    assert run(tmp_path, "voice_music_margin")["status"] == "fail"


def test_transition_gaps(tmp_path):
    put_plans(tmp_path, [plan("s1", [5, 5]), plan("s2", [5, 5])])        # boundary at 10 s
    assert run(tmp_path, "transition_gaps")["status"] == "not_run"       # plans but no qc gate
    put_qc(tmp_path, zero=[])
    assert run(tmp_path, "transition_gaps")["status"] == "pass"
    put_qc(tmp_path, zero=[[9.8, 10.2]])
    c = run(tmp_path, "transition_gaps")
    assert c["status"] == "fail" and "s1" in c["measured"]
    put_qc(tmp_path, zero=[[40.0, 41.0]])                                # silence elsewhere is not a boundary gap
    assert run(tmp_path, "transition_gaps")["status"] == "pass"
    put_qc(tmp_path, zero=[], margin={"s1": mrow(res=25.0), "s2": mrow(res=17.0)})
    assert run(tmp_path, "transition_gaps")["status"] == "fail"          # an 8 dB bed step across the boundary
    put_qc(tmp_path, zero=[], margin={"s1": mrow(res=20.0), "s2": mrow(res=19.0)})
    assert run(tmp_path, "transition_gaps")["status"] == "pass"


def test_caption_cps(tmp_path):
    assert run(tmp_path, "caption_cps")["status"] == "not_run"
    p = _write(tmp_path, f"film/{T}/{T}.vtt", GOOD_VTT)
    assert run(tmp_path, "caption_cps")["status"] == "pass"
    p.write_text(FAST_VTT, encoding="utf-8")
    c = run(tmp_path, "caption_cps")
    assert c["status"] == "fail" and c["evidence"] == [f"film/{T}/{T}.vtt"]


def test_hook_first_30s(tmp_path):
    assert run(tmp_path, "hook_first_30s")["status"] == "not_run"
    put_retention(tmp_path, cold=5.0)
    assert run(tmp_path, "hook_first_30s")["status"] == "pass"
    put_retention(tmp_path, cold=retention.COLD_OPEN_MAX_S + 10)
    assert run(tmp_path, "hook_first_30s")["status"] == "fail"


def test_ending_line(tmp_path):
    assert run(tmp_path, "ending_line")["status"] == "not_run"
    put_retention(tmp_path)
    assert run(tmp_path, "ending_line")["status"] == "pass"
    put_retention(tmp_path, end="The end.", nxt="the tide")
    assert run(tmp_path, "ending_line")["status"] == "fail"


def test_retention_plan_wrapper(tmp_path):
    assert run(tmp_path, "retention_plan")["status"] == "not_run"
    put_retention(tmp_path)
    assert run(tmp_path, "retention_plan")["status"] == "pass"
    put_retention(tmp_path, end="The end.")
    c = run(tmp_path, "retention_plan")
    assert c["status"] == "fail" and "end_line" in c["measured"]


def test_rubric_report_wrapper(tmp_path):
    assert run(tmp_path, "rubric_report")["status"] == "not_run"
    rep = {"target": T, "verdict": "ready_for_owner", "blocking_fails": [], "lang": "en"}
    rubric.write(tmp_path, rep)
    assert run(tmp_path, "rubric_report")["status"] == "pass"
    rubric.write(tmp_path, {**rep, "verdict": "blocked", "blocking_fails": ["picture.x"]})
    c = run(tmp_path, "rubric_report")
    assert c["status"] == "fail" and "picture.x" in c["measured"]
    rubric.sidecar_path(tmp_path, T).write_text("0" * 64 + "\n", encoding="utf-8")      # sidecar no longer matches
    assert run(tmp_path, "rubric_report")["status"] == "not_run"


def test_benchmark_targets_wrapper(tmp_path):
    assert run(tmp_path, "benchmark_targets")["status"] == "not_run"
    put_plans(tmp_path, [plan("s1", [3, 3])])
    put_retention(tmp_path, dur=6.0, beats=())       # plan present, most targets unmeasured: never a pass
    c = run(tmp_path, "benchmark_targets")
    assert c["status"] in ("fail", "not_run")


def test_run_all_only_and_unknown(tmp_path):
    out = cc.run_all(tmp_path, 1, only=["ending_line", "loop_reuse"])
    assert [c["id"] for c in out] == ["loop_reuse", "ending_line"]
    with pytest.raises(ValueError):
        cc.run_all(tmp_path, 1, only=["nope"])


def test_run_all_deterministic_and_pure(tmp_path):
    put_plans(tmp_path, [plan("s1", [3, 4])])
    put_retention(tmp_path, dur=7.0, beats=())
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    assert cc.run_all(tmp_path, 1) == cc.run_all(tmp_path, 1)
    assert sorted(str(p) for p in tmp_path.rglob("*")) == before


def test_malformed_input_is_not_run_not_a_pass(tmp_path):
    _write(tmp_path, f"film/{T}/shots/s1.json", "{not json")
    assert all(c["status"] == "not_run" for c in cc.run_all(tmp_path, 1, only=["shot_length_band", "loop_reuse"]))


def _arc_facts(tonics_cue, tonics_arc=None):
    facts = {"paths": {"cue_tonics": "specs", "score_arc": "make/inputs/score-arc.json"},
             "cue_tonics": {f"s{i}": t for i, t in enumerate(tonics_cue)}}
    if tonics_arc is not None:
        facts["score_arc"] = {"scenes": {f"s{i}": {"palette": {"tonic": t}} for i, t in enumerate(tonics_arc)}}
    return facts


def test_score_variety_fails_one_key_under_scenes_with_different_arc_moods():
    c = cc.score_variety(_arc_facts(["E"] * 28, ["D"] * 19 + ["E"] * 3 + ["C"] * 4 + ["A"] * 2))
    assert c["status"] == "fail" and "25 of 28" in c["measured"]          # the Thakurda cut


def test_score_variety_passes_when_each_scene_is_in_its_palette():
    arc = ["D", "D", "E", "C", "A", "D", "D", "D"]
    assert cc.score_variety(_arc_facts(arc, arc))["status"] == "pass"


def test_score_variety_without_an_arc_fails_only_a_long_one_key_film():
    assert cc.score_variety(_arc_facts(["E"] * 8))["status"] == "fail"
    assert cc.score_variety(_arc_facts(["E"] * 7))["status"] == "pass"
    assert cc.score_variety(_arc_facts(["E"] * 7 + ["D"]))["status"] == "pass"


def test_score_variety_is_not_run_without_cue_specs():
    assert cc.score_variety({"paths": {}})["status"] == "not_run"
