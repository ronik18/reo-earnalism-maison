"""retention: cold open, re-hook spacing, chapter cards, loop reuse and the next-episode end line."""
import contextlib
import io
import json

import pytest

from eav import cli, retention


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def scene(sid, seconds, shots):
    """A stored shot plan's shape: shots [(start, end, motion, subject)] on the scene's own clock."""
    return {"scene_id": sid, "seconds": seconds,
            "shots": [{"n": i, "start": a, "end": b, "motion": m, "subject": s} for i, (a, b, m, s) in enumerate(shots, 1)]}


def plans(n_scenes=6, seconds=120.0, deer=1):
    out = []
    for k in range(n_scenes):
        shots = [(0.0, 4.0, "glide", "lane"), (4.0, 8.0, "wan" if k < deer else "glide", "a deer drinks"),
                 (8.0, seconds, "static", "river")]
        out.append(scene(f"f01s{k + 1:03d}", seconds, shots))
    return out


def good_input(**kw):
    d = {"schema": retention.INPUT_SCHEMA, "film": "film-01", "language": "en",
         "cold_open": {"at_s": 2.0, "line": "The wall went up in one night."},
         "promise": {"at_s": 40.0, "line": "By the end you will know why."},
         "beats": [{"at_s": 170.0, "kind": "rehook", "line": "But the snow stayed."},
                   {"at_s": 340.0, "kind": "question", "line": "Where did the children go?"},
                   {"at_s": 520.0, "kind": "reveal", "line": "The little boy came back."},
                   {"at_s": 650.0, "kind": "rehook", "line": "And then the wall fell."}],
         "chapters": [{"at_s": 240.0, "title": "Winter"}, {"at_s": 480.0, "title": "Spring"}],
         "concepts": [{"name": "the wall", "device": "analogy"}],
         "end_line": {"line": "Next time, in Episode 2: the boy returns.", "next": "Episode 2"}}
    d.update(kw)
    return d


def rules(doc):
    return {f["rule"]: f["status"] for f in doc["findings"]}


def test_timeline_lays_scenes_end_to_end():
    t = retention.timeline(plans(2))
    assert [(s["scene"], s["start"], s["end"]) for s in t][3] == ("f01s002", 120.0, 124.0)
    assert t[1]["asset"] == "wan:a deer drinks" and t[0]["asset"] is None


def test_a_good_plan_passes_every_rule():
    doc = retention.plan(good_input(), plans())
    assert doc["schema"] == retention.SCHEMA and doc["duration_s"] == 720.0
    assert rules(doc) == {r: "pass" for r in retention.RULES}
    assert retention.plan(good_input(), plans()) == doc   # deterministic


def test_long_stretch_is_flagged():
    doc = retention.plan(good_input(beats=[]), plans())
    f = next(x for x in doc["findings"] if x["rule"] == "rehook_spacing")
    assert f["status"] == "fail" and "2-240 s" in f["detail"]
    assert retention.stretches(doc) and retention.longest_gap(doc) == 240.0


def test_cold_open_must_land_in_30s():
    assert rules(retention.plan(good_input(cold_open={"at_s": 45.0, "line": "late"}), plans()))["cold_open"] == "fail"


def test_chapter_cards_every_3_to_6_minutes():
    assert rules(retention.plan(good_input(chapters=[]), plans()))["chapter_cards"] == "fail"
    dense = good_input(chapters=[{"at_s": 200.0, "title": "a"}, {"at_s": 260.0, "title": "b"}])
    assert rules(retention.plan(dense, plans()))["chapter_cards"] == "fail"
    short = retention.plan(good_input(chapters=[], beats=[{"at_s": 150.0, "kind": "rehook", "line": "x"}]), plans(2, 150.0))
    assert rules(short)["chapter_cards"] == "pass"   # a 5-minute film needs no card


def test_loop_reuse_limit():
    doc = retention.plan(good_input(), plans(deer=3))
    assert rules(doc)["loop_reuse"] == "fail"
    assert rules(retention.plan(good_input(), plans(deer=3), loop_reuse_max=3))["loop_reuse"] == "pass"
    named = plans(2)
    named[1]["shots"][0]["asset"] = named[0]["shots"][0]["asset"] = named[0]["shots"][2]["asset"] = "clip-7"
    assert "clip-7 x3" in next(f["detail"] for f in retention.plan(good_input(), named)["findings"] if f["rule"] == "loop_reuse")


def test_end_line_must_name_the_next_episode():
    doc = retention.plan(good_input(end_line={"line": "Thank you for listening.", "next": "Episode 2"}), plans())
    assert rules(doc)["end_line"] == "fail"


def test_check_is_pure_and_takes_thresholds():
    doc = retention.plan(good_input(beats=[]), plans())
    assert {f["rule"]: f["status"] for f in retention.check(doc, rehook_max_s=300.0)}["rehook_spacing"] == "pass"


def test_input_validation():
    with pytest.raises(ValueError, match="cold_open"):
        retention.plan(good_input(cold_open=None), plans())
    with pytest.raises(ValueError, match="kind"):
        retention.plan(good_input(beats=[{"at_s": 1.0, "kind": "cliff", "line": "x"}]), plans())
    with pytest.raises(ValueError, match="length is unknown"):
        retention.plan(good_input(), [])
    assert retention.plan(good_input(duration_s=600.0), [])["duration_s"] == 600.0


def test_cli_smoke(tmp_path):
    root = tmp_path / "root"
    shots = root / "film" / "film-01" / "shots"
    shots.mkdir(parents=True)
    for sp in plans():
        (shots / f"{sp['scene_id']}.json").write_text(json.dumps(sp))
        (shots / f"{sp['scene_id']}.input.json").write_text("{}")   # planner inputs are not plans
    inp = tmp_path / "ret.json"
    inp.write_text(json.dumps(good_input()))
    code, out = run("retention", "--root", root, "--film", "1", "--input", inp)
    assert code == 0, out
    assert "pass  rehook_spacing" in out
    doc = retention.read(root, "film-01")
    assert doc and doc["duration_s"] == 720.0
    inp.write_text(json.dumps(good_input(film="film-02")))
    code, out = run("retention", "--root", root, "--film", "1", "--input", inp)
    assert code == 2 and "film-02" in out


def test_motif_chain_needs_an_earlier_scenes_motif():
    mk = lambda sid, *m: {"scene_id": sid, "motifs": list(m)}
    ok = retention.motif_chain([mk("a", "the empty bed"), mk("b", "The  empty bed", "slats"), mk("c", "slats")])
    assert ok["ok"] and ok["scenes_checked"] == 2 and not ok["unchained"] and not ok["undeclared"]
    bad = retention.motif_chain([mk("a", "the empty bed"), mk("b", "a kite"), mk("c"), mk("d", "a kite")])
    assert not bad["ok"] and bad["unchained"] == ["b"] and bad["undeclared"] == ["c"]   # d reuses b's kite: chained
    assert retention.motif_chain([mk("a", "x")])["ok"]   # one scene: nothing to reuse yet
    assert retention.motif_chain([])["ok"]


def test_hook_window_is_advice_on_the_cold_open_time():
    mk = lambda at: {"beats": [{"at_s": at, "kind": "cold_open", "line": "x"}, {"at_s": 90.0, "kind": "rehook", "line": "y"}]}
    assert retention.hook_window(mk(4.0))["ok"] and retention.hook_window(mk(10.0))["ok"]
    late = retention.hook_window(mk(10.5))
    assert not late["ok"] and late["at_s"] == 10.5 and late["window_s"] == 10.0
    assert not retention.hook_window({"beats": []})["ok"] and retention.hook_window({"beats": []})["at_s"] is None
    assert retention.hook_window(mk(20.0), window_s=30.0)["ok"]
