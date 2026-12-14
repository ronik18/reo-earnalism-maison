import copy
import hashlib
import re
import zipfile
import json
import math
from pathlib import Path
from unittest import mock

import pytest

from eav import cli, colab_jobs, shotplan

FIX = json.loads((Path(__file__).parent / "fixtures" / "scene14.json").read_text(encoding="utf-8"))


def _scene():
    return {**FIX["scene"], **copy.deepcopy(FIX["input"])}


def _plan():
    return shotplan.plan(_scene(), FIX["timing"], FIX["bible"])


def _shot(n, start, end, motion="glide", **kw):
    return {"n": n, "start": start, "end": end, "framing": "wide", "camera": {"move": "push", "zoom": 0.1, "pan_x": 0, "ease": "both"},
            "motion": motion, "wan_res": "1280x704" if motion == "wan" else None, "subject": "s", "bible_refs": [],
            "sound": {"vo": "", "sfx": [], "music": None}, "layer": "present", "transition_in": "cut", **kw}


def _hand(shots, peak, seconds):
    return {"scene_id": "x", "spine": "s", "seconds": seconds, "shots": shots, "peak": peak,
            "compute": {"stills": len(shots), "wan_clips": 0, "cu": 0.0}}


def test_beats_follow_measured_timing():
    b = shotplan.beats(FIX["scene"]["text"], FIX["timing"])
    assert len(b) == len(FIX["timing"]) == 12
    assert b[0]["start"] == 0.0 and b[-1]["end"] == FIX["duration"]
    assert b[1]["pause_after"] == pytest.approx(1.0)


def _t(*rows):
    return [{"start": a, "end": b, "text": t} for a, b, t in rows]


def test_beats_kinds_punct_and_breath():
    timing = _t((0.0, 1.0, "মনে হইতে লাগিল,"), (1.5, 2.5, "ঘরে ঘরে"), (2.9, 4.0, "সবাই ঘুমে।"))
    b = shotplan.beats("মনে হইতে লাগিল, ঘরে ঘরে সবাই ঘুমে।", timing)
    assert [x["kind"] for x in b] == ["punct", "breath", "end"]  # 0.4 s unpunctuated gap is a legal breath cut
    assert len(b) == 3


def test_beats_merge_an_unpunctuated_gap_under_015s():
    timing = _t((0.0, 1.0, "মনে হইতে লাগিল,"), (1.5, 2.5, "ঘরে ঘরে"), (2.6, 4.0, "সবাই ঘুমে।"))
    b = shotplan.beats("মনে হইতে লাগিল, ঘরে ঘরে সবাই ঘুমে।", timing)
    assert [x["kind"] for x in b] == ["punct", "end"]
    assert b[1]["text"] == "ঘরে ঘরে সবাই ঘুমে।" and (b[1]["start"], b[1]["end"]) == (1.5, 4.0)
    assert [x["n"] for x in b] == [0, 1]


def test_beats_punctuated_gap_is_punct_even_when_tiny():
    b = shotplan.beats("এক, দুই।", _t((0.0, 1.0, "এক,"), (1.05, 2.0, "দুই।")))
    assert [x["kind"] for x in b] == ["punct", "end"] and len(b) == 2


def test_beats_refuse_timing_that_changes_the_words():
    bad = copy.deepcopy(FIX["timing"])
    bad[3]["text"] += " extra"
    with pytest.raises(ValueError, match="words"):
        shotplan.beats(FIX["scene"]["text"], bad)


def test_shot_count_at_least_seconds_over_6():
    p = _plan()
    assert len(p["shots"]) >= math.ceil(p["seconds"] / 6)
    assert [s["n"] for s in p["shots"]] == list(range(1, len(p["shots"]) + 1))
    assert p["shots"][0]["start"] == 0.0 and p["shots"][-1]["end"] == FIX["duration"]
    for a, b in zip(p["shots"], p["shots"][1:]):
        assert a["end"] == b["start"]
    assert shotplan.validate(p) == []
    assert p["compute"]["stills"] == 11 and p["compute"]["wan_clips"] == 4 and p["compute"]["cu"] > 0  # 2 chains of 2
    assert p["shots"][8]["sound"]["vo"] == FIX["timing"][9]["text"]


def test_plan_does_not_invent_content():
    s = _scene()
    del s["shots"][0]["subject"]
    with pytest.raises(ValueError, match="subject"):
        shotplan.plan(s, FIX["timing"], FIX["bible"])
    s = _scene()
    s["shots"][0]["bible_refs"] = ["nobody"]
    with pytest.raises(ValueError, match="bible"):
        shotplan.plan(s, FIX["timing"], FIX["bible"])
    s = _scene()
    s["shots"][1]["beats"] = [3, 3]  # leaves a hole in the narration
    with pytest.raises(ValueError, match="beats"):
        shotplan.plan(s, FIX["timing"], FIX["bible"])


def test_a_shot_may_ask_for_top_captions_and_nothing_else():
    s = _scene()
    s["shots"][-1]["caption"] = "top"
    s["shots"][0]["caption"] = "bottom"      # the default is not stored
    sp = shotplan.plan(s, FIX["timing"], FIX["bible"])
    assert sp["shots"][-1]["caption"] == "top"
    assert "caption" not in sp["shots"][0]
    assert "Captions: top" in shotplan.av_markdown(sp)
    assert [x["sound"]["vo"] for x in sp["shots"]] == [x["sound"]["vo"] for x in _plan()["shots"]]   # text untouched
    s["shots"][0]["caption"] = "middle"
    with pytest.raises(ValueError, match="caption"):
        shotplan.plan(s, FIX["timing"], FIX["bible"])


def test_validate_flags_r1_gap():
    p = _hand([_shot(1, 0.0, 7.0)] + [_shot(i, 7.0 + (i - 2) * 5.0, 12.0 + (i - 2) * 5.0) for i in range(2, 4)], None, 17.0)
    assert "R1" in shotplan.validate(p)
    wan = _hand([_shot(1, 0.0, 7.0, "wan", actions=["she turns", "she blinks"])], None, 7.0)
    assert "R1" not in shotplan.validate(wan)


def test_a_long_wan_shot_needs_one_action_per_6_s():
    """I3/F8: plan-shots no longer counts a Wan shot as new information whatever its length; qc new_info fails a
    9.5 s take whose frame stays the same, so the plan asks for a second action (a continuation) past 6 s."""
    one = _hand([_shot(1, 0.0, 7.0, "wan")], None, 7.0)
    found = shotplan.check(one)
    assert any(c == "R1" and "declared action" in m for c, m in found)
    two = _hand([_shot(1, 0.0, 9.5, "wan", actions=["sweeps", "turns to the door"])], None, 9.5)
    assert not [c for c, _ in shotplan.check(two) if c == "R1"]
    short = _hand([_shot(1, 0.0, 5.5, "wan")], None, 5.5)
    assert not [c for c, _ in shotplan.check(short) if c == "R1"]


def test_planning_compute_counts_the_continuations_a_wan_shot_needs():
    """F15/M4: a 9.5 s Wan shot renders more than one 5.04 s clip, so its chain is two clips (or more)."""
    assert shotplan.chain_frames(1) == 121 and shotplan.chain_frames(2) == 241
    # N1: a chain covers its shot with a 1-frame margin, so plan and assembly rounding never leave it short
    assert shotplan.CHAIN_MARGIN == 1
    assert shotplan.clips_for(120) == 1 and shotplan.clips_for(121) == 2 and shotplan.clips_for(240) == 2
    assert shotplan.chain_covers(2, 240) and not shotplan.chain_covers(2, 241)
    p = _plan()
    need = shotplan.wan_clips_needed(p)
    assert need == {3: 2, 9: 2}
    assert p["compute"]["wan_clips"] == 4
    from eav import colab_jobs, film
    assert (shotplan.CLIP_FRAMES, shotplan.FPS) == (colab_jobs.FILM_FRAMES, colab_jobs.FILM_FPS)
    assert shotplan.DISSOLVE_S == film.DISSOLVE_S


def test_validate_flags_r2():
    p = _plan()
    p["shots"][1]["end"] += 0  # untouched baseline
    assert "R2" not in shotplan.validate(p)
    few = _hand([_shot(1, 0.0, 5.0), _shot(2, 5.0, 10.0)], None, 13.0)
    few["shots"][1]["end"] = 13.0
    assert "R2" in shotplan.validate(few)  # 13 s needs 3 shots; and 8 s non-wan
    long = _hand([_shot(1, 0.0, 13.0, "wan")], None, 13.0)
    assert "R2" in shotplan.validate(long)  # over 12 s even with wan


def test_validate_flags_r3_peak_without_plant():
    p = _plan()
    p["shots"][8].pop("plants")
    assert "R3" in shotplan.validate(p)
    p = _plan()
    p["peak"]["at"] = 20.0  # 39 %
    assert "R3" in shotplan.validate(p)
    p = _plan()
    p["peak"] = None
    assert "R3" in shotplan.validate(p)
    p = _plan()
    p["peak"] = {"shot": 10, "at": 44.5}  # 10 is 4.15 s long, 85.7 %
    assert "R3" in shotplan.validate(p)
    p = _plan()
    p["shots"][8]["plants"] = [10]  # a plant after the peak is no plant
    assert "R3" in shotplan.validate(p)


def test_soft_warnings_are_marked_with_a_question_mark():
    s = _scene()
    s["motifs"] = []
    p = shotplan.plan(s, FIX["timing"], FIX["bible"])
    w = shotplan.validate(p)
    assert "R8?" in w and not [c for c in w if not c.endswith("?")]
    assert "R11" not in shotplan.validate(_plan()) and "R11" in shotplan.validate(_plan(), for_job=True)


def test_av_markdown_has_two_columns_per_shot():
    p = _plan()
    md = shotplan.av_markdown(p)
    rows = [l for l in md.splitlines() if l.startswith("| ") and not l.startswith("| Time") and not l.startswith("| ---")]
    assert len(rows) == len(p["shots"])
    for r, s in zip(rows, p["shots"]):
        cells = [c.strip() for c in r.strip("|").split("|")]
        assert len(cells) == 3  # time | audio | visual
        assert s["subject"] in cells[2] and s["sound"]["vo"] in cells[1]
    assert "| Time | Audio | Visual |" in md and "PEAK" in md


def test_approve_needs_two_distinct_people_and_a_valid_plan():
    p = _plan()
    with pytest.raises(ValueError, match="independent"):
        shotplan.approve(p, "claude", "claude")
    bad = _plan()
    bad["peak"] = None
    with pytest.raises(ValueError, match="R3"):
        shotplan.approve(bad, "claude", "reviewer")
    a = shotplan.approve(p, "claude", "reviewer", at="2026-11-27T10:00:00+00:00")
    assert a["approved"] == {"by": "claude", "at": "2026-11-27T10:00:00+00:00", "reviewer": "reviewer",
                             "plan_sha256": shotplan.plan_sha256(p)}
    assert "approved" not in p  # the input plan is not mutated


def _approved_film(tmp_path):
    film = tmp_path / "film-01"
    inp = shotplan.paths(film, "f01s014")["input"]
    inp.parent.mkdir(parents=True)
    inp.write_text(json.dumps({**FIX["input"], "timing": FIX["timing"]}), encoding="utf-8")
    sha = shotplan.input_sha256(inp)
    shotplan.write(film, shotplan.approve(_plan(), "claude", "reviewer", input_sha256=sha))
    return film, inp


def test_job_refuses_unapproved_scene(tmp_path):
    film = tmp_path / "film-01"
    with pytest.raises(shotplan.NotApproved, match="plan-shots"):
        shotplan.require_approved(film, "f01s014")
    shotplan.write(film, _plan())
    with pytest.raises(shotplan.NotApproved, match="approved"):
        shotplan.require_approved(film, "f01s014")
    film2, _ = _approved_film(tmp_path / "ok")
    shotplan.require_approved(film2, "f01s014")  # no raise
    assert (film2 / "shots" / "f01s014.av.md").is_file()


def test_approval_binds_to_the_input_content(tmp_path):
    film, inp = _approved_film(tmp_path)
    assert shotplan.require_approved(film, "f01s014")["approved"]["input_sha256"]
    inp.write_text(inp.read_text(encoding="utf-8") + " ", encoding="utf-8")  # input edited after approval
    with pytest.raises(shotplan.NotApproved, match="changed since approval"):
        shotplan.require_approved(film, "f01s014")


def test_approval_without_hash_or_input_is_refused(tmp_path):
    film = tmp_path / "film-01"
    shotplan.write(film, shotplan.approve(_plan(), "claude", "reviewer"))  # no hash
    with pytest.raises(shotplan.NotApproved, match="re-approve"):
        shotplan.require_approved(film, "f01s014")


def test_approved_plan_that_was_hand_edited_to_break_a_rule_is_refused(tmp_path):
    film, _ = _approved_film(tmp_path)
    f = shotplan.paths(film, "f01s014")["plan"]
    sp = json.loads(f.read_text(encoding="utf-8"))
    sp["shots"] = sp["shots"][:3]  # fewer shots than ceil(seconds / 6)
    f.write_text(json.dumps(sp), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match="R2"):
        shotplan.require_approved(film, "f01s014")


def test_stills_job_refused_after_input_edit(tmp_path):
    root, run = _title(tmp_path)
    for extra in ([], ["--approve", "--by", "claude", "--reviewer", "rev"]):
        assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", *extra)[0] == 0
    inp = root / "film" / "film-01" / "shots" / "f01s014.input.json"
    d = json.loads(inp.read_text(encoding="utf-8"))
    d["spine"] += " Changed."
    inp.write_text(json.dumps(d), encoding="utf-8")
    spec = tmp_path / "stills.json"
    spec.write_text(json.dumps({"scene": "f01s014", "items": [{"key": "a", "prompt": "a lamp", "seed": 1}]}), encoding="utf-8")
    rates = tmp_path / "r.json"
    rates.write_text(json.dumps({"stills": {"s_per_step": 10.0, "units_per_hour": 5.0, "steps": 4, "decode_s": 10, "export_s": 10}}))
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec)
    assert code == 2 and "changed since approval" in out


# ----------------------------------------------------------------------------- CLI
def _title(tmp_path, wan_limit=2):
    """A title root with scene 14 (the reference scene: two wan shots, 3 and 9). `wan_limit` is the rates.json
    film_max_wan_shots_per_scene the title's orchestrate.json names (the owner-set limit; a title's own
    max_wan_shots_per_scene may only lower it, I-C). None: no orchestrate.json, so the default of 1 applies."""
    from tests.test_cli import SOURCE, run  # the shared CLI runner and source
    src = tmp_path / "src.json"
    src.write_text(json.dumps(SOURCE), encoding="utf-8")
    root = tmp_path / "t"
    assert run("init", "--pipeline", "legacy", src, "--root", root)[0] == 0
    (root / "specs").mkdir(parents=True)
    (root / "specs" / "world-bible.json").write_text(json.dumps(FIX["bible"]), encoding="utf-8")
    plan = {"language": "bn", "wpm": 130, "voice": {}, "plan": {"series": False, "films": [{"scenes": [
        {"scene_id": "f01s014", "text": FIX["scene"]["text"], "seconds": 44.5}]}]}}
    (root / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    inp = root / "film" / "film-01" / "shots"
    inp.mkdir(parents=True)
    (inp / "f01s014.input.json").write_text(json.dumps({**FIX["input"], "timing": FIX["timing"]}), encoding="utf-8")
    if wan_limit is not None:
        (root / "title-rates.json").write_text(json.dumps({**USD_RATES, "film_max_wan_shots_per_scene": wan_limit}),
                                               encoding="utf-8")
        (root / "orchestrate.json").write_text(json.dumps({"rates": "title-rates.json"}), encoding="utf-8")
    return root, run


def test_plan_shots_cli_writes_plan_and_av_then_approves(tmp_path):
    root, run = _title(tmp_path)
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    shots = root / "film" / "film-01" / "shots"
    assert code == 0, out
    plan = json.loads((shots / "f01s014.json").read_text(encoding="utf-8"))
    assert "approved" not in plan and (shots / "f01s014.av.md").is_file()
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude")
    assert code == 2 and "--reviewer" in out
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "x", "--reviewer", "x")
    assert code == 2 and "independent" in out
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude", "--reviewer", "rev")
    assert code == 0, out
    ap = json.loads((shots / "f01s014.json").read_text(encoding="utf-8"))["approved"]
    assert ap["by"] == "claude" and ap["reviewer"] == "rev" and ap["at"]


def test_plan_shots_cli_refuses_to_approve_a_failing_plan(tmp_path):
    root, run = _title(tmp_path)
    f = root / "film" / "film-01" / "shots" / "f01s014.input.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["peak"]["at"] = 10.0
    f.write_text(json.dumps(d), encoding="utf-8")
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    assert code == 1 and "R3" in out
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude", "--reviewer", "rev")
    assert code == 2 and "R3" in out
    assert "approved" not in json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))


def test_stills_job_with_scene_key_needs_approval_but_legacy_spec_does_not(tmp_path):
    root, run = _title(tmp_path)
    rates = tmp_path / "r.json"
    rates.write_text(json.dumps({"stills": {"s_per_step": 10.0, "units_per_hour": 5.0, "steps": 4,
                                            "decode_s": 10, "export_s": 10}}), encoding="utf-8")
    items = [{"key": "f01s014-1", "prompt": "a lamp", "seed": 1}]
    spec = tmp_path / "stills.json"
    spec.write_text(json.dumps({"scene": "f01s014", "items": items}), encoding="utf-8")
    args = ("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec)
    code, out = run(*args)
    assert code == 2 and "plan-shots" in out and "no shot plan" in out
    assert not (root / "jobs").exists() or not list((root / "jobs").iterdir())
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")[0] == 0
    code, out = run(*args)  # planned but not approved: still refused
    assert code == 2 and "not approved" in out
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude", "--reviewer", "rev")[0] == 0
    code, out = run(*args)
    assert code == 0 and "Built stills job" in out, out
    spec.write_text(json.dumps({"items": items}), encoding="utf-8")  # legacy: no scene key, never asked for approval
    (root / "film" / "film-01" / "shots" / "f01s014.json").unlink()
    code, out = run(*args)
    assert code == 0 and "Built stills job" in out, out


def _wan_item(key, shot, w=1280, h=704):
    return {"key": key, "shot": shot, "image": "s.png", "width": w, "height": h, "seed": 1,
            "prompt": "A girl turns her face, static locked-off camera.", "continue_from": None}


def _chain(key, shot, w=1280, h=704):
    """A take and its continuation: the fixture's Wan shots (8 s and 9.5 s) need two chained clips (I3)."""
    return [_wan_item(key, shot, w, h), {**_wan_item(key + "-x", shot, w, h), "image": None, "continue_from": key}]


def test_film_clips_job_with_scene_key_needs_approval_but_a_pilot_spec_does_not(tmp_path):
    root, run = _title(tmp_path)
    art = tmp_path / "art"
    art.mkdir()
    (art / "s.png").write_bytes(b"png")
    rates = tmp_path / "r.json"
    rates.write_text(json.dumps({"film_clips": {"clip_s_hd": 900, "clip_s_hd_a100": 215, "clip_s_sd": 435,
                                                "units_per_hour_l4": 2.4, "units_per_hour_a100": 4.5,
                                                "decode_s": 900, "export_s": 120}}), encoding="utf-8")
    items = _chain("f01s014-03", 3) + _chain("f01s014-09", 9)
    spec = tmp_path / "clips.json"
    spec.write_text(json.dumps({"scene": "f01s014", "art_dir": str(art), "items": items}), encoding="utf-8")
    args = ("job", "film_clips", "--root", root, "--film", 1, "--rates", rates, "--spec", spec)
    code, out = run(*args)
    assert code == 2 and "no shot plan" in out and "plan-shots" in out
    assert not (root / "jobs").exists() or not list((root / "jobs").iterdir())
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")[0] == 0
    code, out = run(*args)
    assert code == 2 and "not approved" in out
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude", "--reviewer", "rev")[0] == 0
    code, out = run(*args)
    assert code == 0 and "Built film_clips job" in out, out
    pilot = [{k: v for k, v in _wan_item("pilot", 1).items() if k != "shot"}]
    spec.write_text(json.dumps({"art_dir": str(art), "items": pilot}), encoding="utf-8")  # pilot: no scene key
    code, out = run(*args, "--job-id", "film-clips-pilot")
    assert code == 0 and "Built film_clips job" in out, out


def test_film_clips_job_is_bound_to_the_approved_wan_shots(tmp_path):
    root, run = _title(tmp_path)
    art = tmp_path / "art"
    art.mkdir()
    (art / "s.png").write_bytes(b"png")
    rates = tmp_path / "r.json"
    rates.write_text(json.dumps({"film_clips": {"clip_s_hd": 900, "clip_s_hd_a100": 215, "clip_s_sd": 435,
                                                "units_per_hour_l4": 2.4, "units_per_hour_a100": 4.5,
                                                "decode_s": 900, "export_s": 120}}), encoding="utf-8")
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")[0] == 0
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude", "--reviewer", "rev")[0] == 0
    spec = tmp_path / "clips.json"

    def attempt(items, *extra):
        spec.write_text(json.dumps({"scene": "f01s014", "art_dir": str(art), "items": items}), encoding="utf-8")
        return run("job", "film_clips", "--root", root, "--film", 1, "--rates", rates, "--spec", spec, *extra)

    code, out = attempt(_chain("a", 3) + [_wan_item("b", 4)])              # shot 4 is a glide shot
    assert code == 2 and "shot 4" in out and "wan" in out
    code, out = attempt(_chain("a", 3) + _chain("b", 9, 896, 512))         # wrong resolution
    assert code == 2 and "1280x704" in out
    code, out = attempt(_chain("a", 3))                                    # wan shot 9 has no item
    assert code == 2 and "shot 9" in out
    code, out = attempt([{k: v for k, v in _wan_item("a", 3).items() if k != "shot"}] + _chain("b", 9))
    assert code == 2 and "shot" in out
    code, out = attempt([_wan_item("a", 3)] + _chain("b", 9))              # I3: one 5.04 s clip for an 8 s shot
    assert code == 2 and "continuation" in out and "shot 3" in out
    assert not (root / "jobs").exists() or not list((root / "jobs").iterdir())
    code, out = attempt(_chain("a", 3) + _chain("a2", 3) + _chain("b", 9))  # two takes of shot 3
    assert code == 0 and "Built film_clips job" in out, out
    assert "Split into 3 film_clips jobs" in out                           # I5: one Colab session each
    jobs = [j for j in cli._jobs(cli.Record.load(root)) if j["kind"] == "film_clips"]
    for j in jobs:
        with zipfile.ZipFile(j["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        keys = [i["key"] for i in job["items"]]
        assert all((k + "-x" in keys) == (k in keys) for k in ("a", "a2", "b"))   # a chain stays in one job
        assert json.loads(j["manifest"].read_text())["deadline_seconds"] <= colab_jobs.FILM_SESSION_S


def test_camera_carries_glide_extras_type_checked():
    scene = _scene()
    g = next(i for i in scene["shots"] if i["motion"] == "glide")
    g["camera"] = {**g["camera"], "zoom": -0.12, "zoom0": 1.17, "flat": True, "sweep": "down-left",
                   "drain": True, "pan_y": 4, "near_gain": 1.1}
    sp = shotplan.plan(scene, FIX["timing"], FIX["bible"])
    cam = next(s for s in sp["shots"] if s["camera"].get("zoom0"))["camera"]
    assert cam["zoom0"] == 1.17 and cam["flat"] is True and cam["sweep"] == "down-left"
    assert cam["drain"] is True and cam["pan_y"] == 4 and cam["near_gain"] == 1.1
    # a plain glide keeps exactly its four fields
    assert any(set(s["camera"]) == {"move", "zoom", "pan_x", "ease"} for s in sp["shots"] if s["motion"] == "glide")


@pytest.mark.parametrize("bad", [{"zoom0": "1.2"}, {"zoom0": 0}, {"flat": "yes"}, {"sweep": "up"},
                                 {"drain": 1}, {"pan_y": "x"}, {"near_gain": True}])
def test_camera_extras_are_type_checked(bad):
    scene = _scene()
    g = next(i for i in scene["shots"] if i["motion"] == "glide")
    g["camera"] = {**g["camera"], **bad}
    with pytest.raises(ValueError, match="camera"):
        shotplan.plan(scene, FIX["timing"], FIX["bible"])


def test_approved_plan_pull_back_renders_only_with_enough_zoom0(tmp_path):
    from unittest import mock
    from eav import film
    from PIL import Image
    scene = _scene()
    g = next(i for i in scene["shots"] if i["motion"] == "glide")
    g["camera"] = {**g["camera"], "zoom": -0.12, "zoom0": 1.17}
    sp = shotplan.plan(scene, FIX["timing"], FIX["bible"])
    shot = next(s for s in sp["shots"] if s["motion"] == "glide" and s["camera"]["zoom"] == -0.12)
    img = tmp_path / "i.png"
    Image.new("RGB", (64, 36)).save(img)

    def fake(image, depth, out, seconds, **kw):
        out.write_bytes(b"x")
        assert kw["zoom0"] == 1.17
        return {"frames": round(seconds * 24), "base_overscan": 1.03}
    with mock.patch("eav.glide.render", side_effect=fake):
        film.render_shot({**shot, "seconds": 2.0}, {"image": img, "depth": img}, tmp_path / "c")
        with pytest.raises(ValueError, match="edge band"):
            film.render_shot({**shot, "camera": {**shot["camera"], "zoom0": 1.16}, "seconds": 2.0},
                             {"image": img, "depth": img}, tmp_path / "c")


# ----------------------------------------------------------------------------- R12: the cheap-film limit (owner, 29 Nov 2026)
# R1-R11 are all taken (R4 sound, R5 captions): the Wan limit is R12. Scene 14's input has two wan shots (3 and 9).
RATES_FILE = Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json"
USD_RATES = {
    "stills": {"s_per_step": 3.0, "units_per_hour": 1.94, "steps": 4, "decode_s": 900, "export_s": 120,
               "gate_setup_s": 300, "gate_s_per_still": 6},
    "film_clips": {"clip_s_hd": 900, "clip_s_hd_a100": 215, "clip_s_sd": 435, "units_per_hour_l4": 2.4,
                   "units_per_hour_a100": 4.5, "decode_s": 900, "export_s": 120},
    "modal_usd_per_hour": {
        "L4": {"usd_per_hour": 0.8, "source": "t"}, "A100-40GB": {"usd_per_hour": 2.1, "source": "t"},
        "A100-80GB": {"usd_per_hour": 2.5, "source": "t"}, "cpu_core": {"usd_per_hour": 0.047, "source": "t"},
        "memory_gib_hour": {"usd_per_hour": 0.012, "source": "t"},
        "start_overhead": {"seconds": 600, "source": "t"}}}


def _args(root, *extra):
    return ["plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", *extra]


def _config(root, cfg):
    (root / "orchestrate.json").write_text(json.dumps(cfg), encoding="utf-8")


def _rates(tmp_path, **extra):
    p = tmp_path / "rates.json"
    p.write_text(json.dumps({**USD_RATES, "film_max_wan_shots_per_scene": 2, **extra}), encoding="utf-8")
    return p


def test_the_default_limit_is_one_and_the_owners_decision_is_in_rates_json():
    assert shotplan.WAN_LIMIT_DEFAULT == 1
    rates = json.loads(RATES_FILE.read_text(encoding="utf-8"))
    assert rates["film_max_wan_shots_per_scene"] == 1


def test_limit_is_rates_then_default_and_the_title_may_only_lower_it():
    """I-C: the limit is min(orchestrate.json, rates.json or 1 when rates is absent); a title value above it is
    refused and points at the owner's override."""
    assert shotplan.wan_limit({}, {}) == (1, "the default")
    assert shotplan.wan_limit({}, {"film_max_wan_shots_per_scene": 2}) == (2, "rates.json film_max_wan_shots_per_scene")
    assert shotplan.wan_limit({"max_wan_shots_per_scene": 0}, {"film_max_wan_shots_per_scene": 2}) == \
        (0, "orchestrate.json max_wan_shots_per_scene")
    assert shotplan.wan_limit({"max_wan_shots_per_scene": 1}, {"film_max_wan_shots_per_scene": 2}) == \
        (1, "orchestrate.json max_wan_shots_per_scene")
    assert shotplan.wan_limit({"max_wan_shots_per_scene": 2}, {"film_max_wan_shots_per_scene": 2})[0] == 2
    assert shotplan.wan_limit({"max_wan_shots_per_scene": 0}, {}) == (0, "orchestrate.json max_wan_shots_per_scene")
    for title, rates in (({"max_wan_shots_per_scene": 2}, {}), ({"max_wan_shots_per_scene": 4},
                                                                 {"film_max_wan_shots_per_scene": 1})):
        with pytest.raises(ValueError, match=r"may only lower.*--allow-wan-over"):
            shotplan.wan_limit(title, rates)
    for bad in (-1, 1.5, True, "1", None):
        with pytest.raises(ValueError, match="max_wan_shots_per_scene"):
            shotplan.wan_limit({"max_wan_shots_per_scene": bad}, {})
        with pytest.raises(ValueError, match="film_max_wan_shots_per_scene"):
            shotplan.wan_limit({}, {"film_max_wan_shots_per_scene": bad})


def test_r12_names_the_wan_shots_and_the_limit_and_only_when_a_limit_is_given():
    p = _plan()
    assert [c for c, _ in shotplan.check(p) if c == "R12"] == []             # an approved plan is never re-judged
    assert "R12" not in shotplan.validate(p)
    got = [m for c, m in shotplan.check(p, wan_limit=1) if c == "R12"]
    assert len(got) == 1 and "shots 3, 9" in got[0] and "limit of 1" in got[0] and "2 wan shots" in got[0]
    assert "R12" in shotplan.validate(p, wan_limit=1) and "R12" not in shotplan.validate(p, wan_limit=2)
    assert not [c for c, _ in shotplan.check(p, wan_limit=2) if c == "R12"]


def test_r1_to_r3_are_untouched_by_the_limit():
    p = _plan()
    p["peak"] = None
    codes = [c for c, _ in shotplan.check(p, wan_limit=5)]
    assert "R3" in codes and "R12" not in codes
    both = shotplan.validate(p, wan_limit=1)
    assert both.index("R3") < both.index("R12")                              # rule order


def test_approve_refuses_an_over_limit_plan_unless_the_owner_override_is_complete():
    p = _plan()
    with pytest.raises(ValueError, match=r"R12.*shots 3, 9.*limit of 1"):
        shotplan.approve(p, "claude", "rev", wan_limit=1)
    with pytest.raises(ValueError, match="--reason"):
        shotplan.approve(p, "claude", "rev", wan_limit=1, allow_wan_over=2)
    with pytest.raises(ValueError, match="--reason"):
        shotplan.approve(p, "claude", "rev", wan_limit=1, allow_wan_over=2, reason="  ")
    with pytest.raises(ValueError, match="R12"):                              # allows 1 more than the limit, plan has 2 over
        shotplan.approve(p, "claude", "rev", wan_limit=0, allow_wan_over=1, reason="owner")
    a = shotplan.approve(p, "claude", "rev", at="t", wan_limit=1, allow_wan_over=2, reason="owner: the key beat has two")
    assert a["approved"]["wan_over"] == {"limit": 1, "allowed": 2, "wan_shots": 2, "by": "claude",
                                         "reason": "owner: the key beat has two"}
    assert "owner: the key beat has two" in shotplan.av_markdown(a)
    ok = shotplan.approve(p, "claude", "rev", at="t", wan_limit=2)           # within the limit: nothing recorded
    assert "wan_over" not in ok["approved"]
    with pytest.raises(ValueError, match="within the limit"):                # no override is needed: refused, not ignored
        shotplan.approve(p, "claude", "rev", at="t", wan_limit=2, allow_wan_over=2, reason="r")
    with pytest.raises(ValueError, match="equal"):                           # the ceiling is the plan's own count
        shotplan.approve(p, "claude", "rev", at="t", wan_limit=1, allow_wan_over=99, reason="r")


def test_an_already_approved_over_limit_plan_still_passes_require_approved(tmp_path):
    film, _ = _approved_film(tmp_path)                                       # approved with no limit, two wan shots
    assert shotplan.require_approved(film, "f01s014")["approved"]


def test_plan_shots_cli_refuses_an_over_limit_plan_at_the_default(tmp_path):
    root, run = _title(tmp_path, wan_limit=None)
    code, out = run(*_args(root))
    assert code == 1 and "R12" in out and "shots 3, 9" in out and "limit of 1" in out, out
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev"))
    assert code == 2 and "R12" in out and "--allow-wan-over" in out, out
    plan = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    assert "approved" not in plan


def test_plan_shots_cli_title_limit_only_lowers_the_rates_limit(tmp_path):
    root, run = _title(tmp_path, wan_limit=None)
    rates = _rates(tmp_path, film_max_wan_shots_per_scene=1)
    assert run(*_args(root, "--rates", rates))[0] == 1                      # rates.json: 1
    _config(root, {"max_wan_shots_per_scene": 2})
    code, out = run(*_args(root, "--rates", rates))                         # I-C: a title value cannot raise it
    assert code == 2 and "may only lower" in out and "--allow-wan-over" in out, out
    assert not (root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8").count('"approved"')
    _config(root, {"max_wan_shots_per_scene": 1})
    code, out = run(*_args(root, "--rates", _rates(tmp_path, film_max_wan_shots_per_scene=2)))
    assert code == 1 and "limit of 1" in out and "orchestrate.json max_wan_shots_per_scene" in out, out   # lower: used
    _config(root, {})
    assert run(*_args(root, "--rates", _rates(tmp_path, film_max_wan_shots_per_scene=2)))[0] == 0
    _config(root, {"max_wan_shots_per_scene": "two"})
    code, out = run(*_args(root))
    assert code == 2 and "max_wan_shots_per_scene" in out, out


def test_plan_shots_cli_override_is_recorded_in_the_approval(tmp_path):
    root, run = _title(tmp_path, wan_limit=None)
    code, out = run(*_args(root, "--allow-wan-over", 2, "--by", "claude", "--reason", "owner"))
    assert code == 2 and "--approve" in out, out                             # the override belongs to an approval
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev", "--allow-wan-over", 2))
    assert code == 2 and "--reason" in out, out
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev", "--allow-wan-over", 1,
                           "--reason", "owner"))
    assert code == 2 and "R12" in out, out                                   # 1 is below the plan's 2 wan shots
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev", "--allow-wan-over", 2,
                           "--reason", "owner, 29 Nov: scene 14 keeps both beats"))
    assert code == 0, out
    ap = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))["approved"]
    assert ap["wan_over"] == {"limit": 1, "allowed": 2, "wan_shots": 2, "by": "claude",
                              "reason": "owner, 29 Nov: scene 14 keeps both beats"}


def test_plan_shots_cli_estimate_shows_us_dollars_per_scene_from_the_modal_rates(tmp_path):
    from eav import budget, modal_run
    root, run = _title(tmp_path)
    rates = _rates(tmp_path)
    code, out = run(*_args(root, "--rates", rates))
    assert code == 0, out
    sp = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    r = json.loads(rates.read_text(encoding="utf-8"))
    stills = colab_jobs.derive_compute("stills", {}, r, 3 * len(sp["shots"]))
    usd = modal_run.usd_estimate(budget.gpu_seconds(stills, r), ["L4"], r)
    assert f"US${usd:.2f}" not in out                                        # the scene total is more than its stills
    m = re.search(r"cost per scene: US\$(\d+\.\d\d) ", out)
    assert m, out
    assert float(m.group(1)) > usd
    # the same plan with one wan shot (shot 9 a glide) and with none costs less, each step
    one, none = copy.deepcopy(sp), copy.deepcopy(sp)
    for plan_, ns in ((one, [9]), (none, [3, 9])):
        for shot in plan_["shots"]:
            if shot["n"] in ns:
                shot["motion"], shot["wan_res"] = "glide", None
    usd2, usd1, usd0 = (cli._scene_usd(x, r) for x in (sp, one, none))
    assert usd0 < usd1 < usd2 and abs(usd2 - float(m.group(1))) < 0.01


def test_plan_shots_cli_without_rates_still_plans_and_says_the_cost_is_not_estimated(tmp_path):
    root, run = _title(tmp_path)
    _config(root, {})                                                        # no rates: the limit is 1, so R12 fails
    code, out = run(*_args(root))
    assert code == 1 and "US$" not in out and "not estimated" in out, out
    assert (root / "film" / "film-01" / "shots" / "f01s014.json").is_file()


# ----------------------------------------------------------------------------- fix round 1
def _long_chain_plan():
    """Scene 14 with shot 9 stretched so its Wan chain is longer (more continuation clips)."""
    sp = _plan()
    base = shotplan.wan_clips_needed(sp)
    longer = copy.deepcopy(sp)
    for s in longer["shots"]:
        if s["n"] == 9:
            s["end"] += 4.5
            s["actions"] = s["actions"] + ["a third action", "a fourth action"]
    return sp, longer, base, shotplan.wan_clips_needed(longer)


def test_estimate_prices_every_clip_of_a_chain():
    r = USD_RATES
    sp, longer, before, after = _long_chain_plan()
    assert sum(after.values()) > sum(before.values())
    assert sum(before.values()) == sp["compute"]["wan_clips"] == 4
    assert cli._scene_usd(longer, r) > cli._scene_usd(sp, r)


def test_estimate_line_is_labelled_plainly(tmp_path):
    root, run = _title(tmp_path)
    code, out = run(*_args(root, "--rates", _rates(tmp_path)))
    assert code == 0 and re.search(
        r"estimated Modal cost per scene: US\$\d+\.\d\d \(estimate, each job priced alone; batching lowers it\)", out), out
    assert "upper bound" not in out


def test_a_missing_rates_file_is_a_clear_refusal(tmp_path):
    root, run = _title(tmp_path)
    code, out = run(*_args(root, "--rates", tmp_path / "nope.json"))
    assert code == 2 and "nope.json" in out and "cannot be read" in out, out
    _config(root, {"rates": "gone/rates.json"})                              # relative to orchestrate.json
    code, out = run(*_args(root))
    assert code == 2 and "gone" in out and "rates.json" in out, out


def test_override_is_refused_when_the_plan_is_within_the_limit_or_the_ceiling_is_higher(tmp_path):
    root, run = _title(tmp_path, wan_limit=2)
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev", "--allow-wan-over", 2,
                           "--reason", "owner"))
    assert code == 2 and "within the limit" in out, out
    (tmp_path / "b").mkdir()
    root, run = _title(tmp_path / "b", wan_limit=None)
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev", "--allow-wan-over", 3,
                           "--reason", "owner"))
    assert code == 2 and "equal" in out, out


def test_a_stale_override_is_dropped_when_the_input_changes_and_the_plan_is_replanned(tmp_path):
    root, run = _title(tmp_path, wan_limit=None)
    ok = _args(root, "--approve", "--by", "claude", "--reviewer", "rev", "--allow-wan-over", 2, "--reason", "owner")
    assert run(*ok)[0] == 0
    film = root / "film" / "film-01"
    shotplan.require_approved(film, "f01s014")
    inp = film / "shots" / "f01s014.input.json"
    d = json.loads(inp.read_text(encoding="utf-8"))
    d["spine"] += " Changed."
    inp.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match="changed since approval"):
        shotplan.require_approved(film, "f01s014")
    code, out = run(*_args(root))                                            # re-plan: over the limit again, and no approval
    assert code == 1 and "R12" in out
    plan = json.loads((film / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    assert "approved" not in plan
    code, out = run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev"))
    assert code == 2 and "R12" in out                                        # the old override does not carry over


def test_approval_binds_the_wan_shots_it_approved(tmp_path):
    root, run = _title(tmp_path, wan_limit=2)
    assert run(*_args(root, "--approve", "--by", "claude", "--reviewer", "rev"))[0] == 0
    film = root / "film" / "film-01"
    f = shotplan.paths(film, "f01s014")["plan"]
    sp = json.loads(f.read_text(encoding="utf-8"))
    assert sp["approved"]["wan_shots"] == [3, 9]
    shotplan.require_approved(film, "f01s014")
    for s in sp["shots"]:                                                    # a hand edit: shot 1 becomes a Wan shot
        if s["n"] == 1:
            s["motion"], s["wan_res"] = "wan", "1280x704"
    f.write_text(json.dumps(sp), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match=r"Wan shots \[1, 3, 9\].*covers \[3, 9\]"):
        shotplan.require_approved(film, "f01s014")
    sp["shots"][0]["motion"], sp["shots"][0]["wan_res"] = "glide", None
    for s in sp["shots"]:                                                    # or a Wan shot turned into a glide
        if s["n"] == 3:
            s["motion"], s["wan_res"] = "glide", None
    f.write_text(json.dumps(sp), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match="Wan shots"):
        shotplan.require_approved(film, "f01s014")


def test_a_plan_approved_before_r12_still_passes_unchanged(tmp_path):
    film, _ = _approved_film(tmp_path)                                       # no wan_shots record: scene 14 as approved
    assert "wan_shots" not in shotplan.require_approved(film, "f01s014")["approved"]


# ----------------------------------------------------------------------------- final fix wave
def test_estimate_prices_three_stills_candidates_per_shot():
    """Minor 1: the real stills job renders 3 candidates per shot (the runbook), so the estimate prices 3 per shot."""
    sp = _plan()
    seen = []
    real = colab_jobs.derive_compute

    def spy(kind, spec, rates, items):
        seen.append((kind, items))
        return real(kind, spec, rates, items)
    with mock.patch.object(colab_jobs, "derive_compute", spy):
        cli._scene_usd(sp, USD_RATES)
    assert ("stills", 3 * len(sp["shots"])) in seen
    assert cli.STILLS_CANDIDATES_PER_SHOT == 3


def test_approval_records_the_plan_hash_and_require_approved_refuses_a_mismatch(tmp_path):
    """Minor 2: the approval records the sha256 of the canonical JSON of the shots; a longer Wan shot under the same
    shot numbers no longer passes require_approved."""
    film, _ = _approved_film(tmp_path)
    f = shotplan.paths(film, "f01s014")["plan"]
    sp = json.loads(f.read_text(encoding="utf-8"))
    assert sp["approved"]["plan_sha256"] == shotplan.plan_sha256(sp) == hashlib.sha256(
        json.dumps(sp["shots"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    shotplan.require_approved(film, "f01s014")
    for s in sp["shots"]:
        if s["n"] == 9:
            s["actions"] = s["actions"] + ["one more action"]                 # same Wan shot numbers, edited shot
    f.write_text(json.dumps(sp), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match="shot list of scene f01s014 changed since approval"):
        shotplan.require_approved(film, "f01s014")


def test_an_approval_without_a_plan_hash_passes_unchanged(tmp_path):
    """Minor 2: approvals from before the hash (scene 14's) carry none and pass as before."""
    film, _ = _approved_film(tmp_path)
    f = shotplan.paths(film, "f01s014")["plan"]
    sp = json.loads(f.read_text(encoding="utf-8"))
    del sp["approved"]["plan_sha256"]
    f.write_text(json.dumps(sp), encoding="utf-8")
    assert "plan_sha256" not in shotplan.require_approved(film, "f01s014")["approved"]


# ------------------------------------------------------------------ Task 7: R1 at Parler pace (owner decision C)
def _tail_scene(last_len=6.8):
    """Two beats; the second runs to speech_end, and the scene's R4 tail would make its stretch last_len s."""
    timing = [{"start": 0.85, "end": 4.6, "text": "এক দুই তিন।"}, {"start": 5.0, "end": 9.5, "text": "চার পাঁচ ছয়।"}]
    base = {"subject": "s", "framing": "wide", "motion": "glide", "layer": "present", "transition_in": "cut",
            "bible_refs": [], "sound": {"sfx": [], "music": None},
            "camera": {"move": "push", "zoom": 0.05, "pan_x": 0, "ease": "both"}}
    shots = [dict(base, beats=[0, 0]), dict(base, beats=[1, 1], plants=[1]), dict(base, beats="tail")]
    length = 4.8 + last_len   # the cut between beats is at 4.8 s
    scene = {"scene_id": "f01s001", "text": "এক দুই তিন। চার পাঁচ ছয়।", "shots": shots, "length_s": length,
             "peak": {"shot": 2, "at": 0.75 * length}, "fidelity": "f", "motifs": ["m"]}
    return scene, timing, length


def test_tail_shot_layout():
    scene, timing, length = _tail_scene()
    sp = shotplan.plan(scene, timing, {"characters": {}})
    s1, s2, tail = sp["shots"]
    assert s2["end"] == pytest.approx(9.5 + shotplan.TAIL_CUT_S)
    assert tail["start"] == pytest.approx(9.5 + shotplan.TAIL_CUT_S) and tail["end"] == pytest.approx(length)
    assert tail["sound"]["vo"] == "" and s2["sound"]["vo"] == "চার পাঁচ ছয়।"
    assert sp["speech_end"] == 9.5
    assert not [m for c, m in shotplan.check(sp) if c == "R1"]
    no_tail = dict(scene, shots=scene["shots"][:2])
    assert [c for c, _ in shotplan.check(shotplan.plan(no_tail, timing, {"characters": {}}))].count("R1") == 1
    assert shotplan.long_stretches(shotplan.plan(no_tail, timing, {"characters": {}})) == [(4.8, length)]
    assert shotplan.long_stretches(sp) == []


def test_tail_shot_must_be_last():
    scene, timing, _ = _tail_scene()
    shots = scene["shots"]
    with pytest.raises(ValueError, match="tail"):
        shotplan.plan(dict(scene, shots=[shots[0], shots[2], shots[1]]), timing, {"characters": {}})
    with pytest.raises(ValueError, match="tail"):   # a tail needs the scene's length past its words
        shotplan.plan({k: v for k, v in scene.items() if k != "length_s"}, timing, {"characters": {}})


def test_r1_wording_unchanged():
    assert shotplan.GAP_S == 6.0 and shotplan.WAN_LIMIT_DEFAULT == 1
    assert (shotplan.PEAK_LO, shotplan.PEAK_HI, shotplan.PEAK_MIN_S) == (0.70, 0.85, 4.0)
    assert shotplan.TAIL_CUT_S == 0.3


def test_plan_shots_prints_forced_stretch(tmp_path):
    root, run = _title(tmp_path, wan_limit=None)
    f = root / "film" / "film-01" / "shots" / "f01s014.input.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    timing = [dict(t) for t in d["timing"]]
    timing[2]["end"] = round(timing[2]["start"] + 7.0, 3)   # a 7.0 s beat with no pause inside
    base = {k: v for k, v in d["shots"][0].items() if k != "beats"}
    d["shots"] = [dict(base, beats=[i, i]) for i in range(len(timing))]
    d["timing"] = timing
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014")
    assert code == 1, out
    assert "no legal cut" in out and "the scene's Wan shot (2 actions)" in out, out


def test_job_stills_candidates_flag_sets_every_item(tmp_path):
    """Task 8b: `job stills --candidates N` (orchestrate passes the title's count) sets every item's candidates, so
    the forecast falls with the count."""
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    rates = tmp_path / "r.json"
    rates.write_text(json.dumps({"stills": {"s_per_step": 10.0, "units_per_hour": 5.0, "steps": 4,
                                            "decode_s": 10, "export_s": 10}}), encoding="utf-8")
    items = [{"key": "f01s014-1", "prompt": "a lamp", "seed": 1, "candidates": 3},
             {"key": "f01s014-2", "prompt": "a door", "seed": 2}]
    spec = tmp_path / "stills.json"
    spec.write_text(json.dumps({"scene": "f01s014", "items": items}), encoding="utf-8")
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec,
                    "--candidates", 1, "--job-id", "s-one")
    # batch lesson 16: an item's own count that differs is refused, never overwritten in silence
    assert code == 2 and "f01s014-1 asks 3" in out and "Nothing" not in out, out
    assert not (root / "jobs" / "s-one").exists()
    items[0].pop("candidates")
    spec.write_text(json.dumps({"scene": "f01s014", "items": items}), encoding="utf-8")
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec,
                    "--candidates", 1, "--job-id", "s-one")
    assert code == 0, out
    with zipfile.ZipFile(root / "jobs" / "s-one" / "inputs.zip") as z:
        job = json.loads(z.read("job.json"))
    assert [it["key"] for it in job["items"]] == ["f01s014-1--c1", "f01s014-2--c1"]   # still picked, one each
    code, out = run("job", "film_clips", "--root", root, "--film", 1, "--rates", rates, "--spec", spec,
                    "--candidates", 1)
    assert code == 2 and "--candidates" in out


def _parler(root):
    """A Parler film's marker: another scene's scene-voice manifest (stills_candidates then defaults to 1)."""
    v = root / "film" / "film-01" / "voice"
    v.mkdir(parents=True, exist_ok=True)
    (v / "f01s099.scene-voice.json").write_text("{}", encoding="utf-8")


def _stills_spec(tmp_path, items):
    rates = tmp_path / "r.json"
    rates.write_text(json.dumps({"stills": {"s_per_step": 10.0, "units_per_hour": 5.0, "steps": 4,
                                            "decode_s": 10, "export_s": 10}}), encoding="utf-8")
    spec = tmp_path / "stills.json"
    spec.write_text(json.dumps({"scene": "f01s014", "items": items}), encoding="utf-8")
    return rates, spec


def _job_keys(root, job_id):
    with zipfile.ZipFile(root / "jobs" / job_id / "inputs.zip") as z:
        return [it["key"] for it in json.loads(z.read("job.json"))["items"]]


def test_status_and_a_manual_job_stills_of_a_parler_title_stay_pickable(tmp_path):
    """Fix round 3 (review I3): a Parler title's 1-candidate stills are named <key>--c1 by every route: the status
    text names --candidates 1, and job stills without --candidates applies the title's count to a scene's spec."""
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    _parler(root)
    (root / "film" / "film-01" / "voice" / "f01s014.wav").write_bytes(b"RIFF")
    state, text = cli.scene_state(cli.Record.load(root), root, 1, "f01s014")
    assert state == "stills_build" and '"candidates": 1' in text and "--candidates 1" in text, text
    rates, spec = _stills_spec(tmp_path, [{"key": "f01s014-1", "prompt": "a lamp", "seed": 1},
                                          {"key": "f01s014-2", "prompt": "a door", "seed": 2, "candidates": 3}])
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec, "--job-id", "s-man")
    # batch lesson 16: the item's own 3 is no longer cut to the title's 1 in silence; the operator makes them agree
    assert code == 2 and "f01s014-2 asks 3" in out and "stills_candidates" in out, out
    rates, spec = _stills_spec(tmp_path, [{"key": "f01s014-1", "prompt": "a lamp", "seed": 1},
                                          {"key": "f01s014-2", "prompt": "a door", "seed": 2}])
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec, "--job-id", "s-man")
    assert code == 0, out
    assert _job_keys(root, "s-man") == ["f01s014-1--c1", "f01s014-2--c1"]


def test_job_stills_of_an_earlier_title_is_unchanged(tmp_path):
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    rates, spec = _stills_spec(tmp_path, [{"key": "f01s014-1", "prompt": "a lamp", "seed": 1},
                                          {"key": "f01s014-2", "prompt": "a door", "seed": 2, "candidates": 2}])
    assert run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec, "--job-id", "s-old")[0] == 0
    assert _job_keys(root, "s-old") == ["f01s014-1", "f01s014-2--c1", "f01s014-2--c2"]


def test_a_failed_one_candidate_shot_is_redrawn_alone_as_a_recorded_fix_and_picked(tmp_path):
    """Owner decision 2 (30 Nov 2026): a shot whose single candidate fails is redrawn on its own as a recorded -rN fix
    job of one candidate, and pick takes it."""
    from PIL import Image
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    _parler(root)
    rates, spec = _stills_spec(tmp_path, [{"key": "f01s014-1", "prompt": "a lamp", "seed": 1},
                                          {"key": "f01s014-2", "prompt": "a door", "seed": 2}])
    assert run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", spec, "--job-id", "s-one")[0] == 0
    fix = tmp_path / "fix.json"   # only the failed shot, a new seed
    fix.write_text(json.dumps({"scene": "f01s014", "items": [{"key": "f01s014-2", "prompt": "a door", "seed": 7}]}),
                   encoding="utf-8")
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", fix, "--job-id", "s-one-r1")
    assert code == 0, out
    assert _job_keys(root, "s-one-r1") == ["f01s014-2--c1"]
    code, out = run("job", "stills", "--root", root, "--film", 1, "--rates", rates, "--spec", fix, "--job-id", "s-two-r1")
    assert code == 2 and "no earlier job" in out   # a fix names its earlier job
    out_dir = root / "stills" / "s-one-r1"   # the import as the record sees it (no Colab here)
    out_dir.mkdir(parents=True)
    Image.new("RGB", (64, 36), (0, 120, 0)).save(out_dir / "f01s014-2--c1.png")
    rec = cli.Record.load(root)
    rec.event("import", "accepted", {"job_id": "s-one-r1"})
    choices = tmp_path / "choices.json"
    choices.write_text(json.dumps({"f01s014-2": 1}), encoding="utf-8")
    code, out = run("pick", "--root", root, "--job", "s-one-r1", "--choices", choices)
    assert code == 0, out
    pick = [a for a in cli.Record.load(root).data["artifacts"] if a["kind"] == "stills_pick"][-1]
    assert pick["meta"]["choices"]["f01s014-2"]["candidate"] == 1


def test_status_names_a_bad_stills_candidates_value(tmp_path):
    """Fix round 3 (review minor 4): status never shows 3 quietly for a bad stills_candidates."""
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    (root / "film" / "film-01" / "voice").mkdir(parents=True, exist_ok=True)
    (root / "film" / "film-01" / "voice" / "f01s014.wav").write_bytes(b"RIFF")
    cfg = json.loads((root / "orchestrate.json").read_text())
    (root / "orchestrate.json").write_text(json.dumps({**cfg, "stills_candidates": 9}), encoding="utf-8")
    state, text = cli.scene_state(cli.Record.load(root), root, 1, "f01s014")
    assert state == "stills_build" and "stills_candidates" in text and "not 9" in text, text


# R13 (Task 9): a derived language's media coverage check; absent unless `shared` is given
def test_check_without_shared_is_what_it_was():
    sp = _plan()
    assert shotplan.check(sp, shared=None) == shotplan.check(sp)
    assert shotplan.check(sp, for_job=True, wan_limit=1, shared=None) == shotplan.check(sp, for_job=True, wan_limit=1)
    assert all(c != "R13" for c, _ in shotplan.check(sp))
    assert "R13" not in shotplan.validate(sp)


def test_plan_shots_passes_shared_only_in_a_derived_root(tmp_path, monkeypatch):
    import types
    from eav import langedit
    rec = types.SimpleNamespace(root=tmp_path / "title" / "langs" / "en")
    rec.root.mkdir(parents=True)
    assert cli._shared_media(rec, 1, "s1") is None                       # no source.json: a source root
    (rec.root / "source.json").write_text(json.dumps({"edition_id": "e"}), encoding="utf-8")
    assert cli._shared_media(rec, 1, "s1") is None                       # a source root's export names no parent
    (rec.root / "source.json").write_text(json.dumps({"derived_from": {"root": "../.."}}), encoding="utf-8")
    seen = []
    monkeypatch.setattr(cli, "_record", lambda root: seen.append(Path(root)) or types.SimpleNamespace(root=Path(root)))
    monkeypatch.setattr(langedit, "parent_media", lambda r, film, sid: {"film": film, "sid": sid, "root": r.root})
    got = cli._shared_media(rec, 2, "s1")
    assert got == {"film": 2, "sid": "s1", "root": (tmp_path / "title").resolve()}
    monkeypatch.setattr(langedit, "parent_media", lambda *a: (_ for _ in ()).throw(langedit.MissingMedia("no still")))
    with pytest.raises(cli.Stop, match="R13 cannot be checked"):
        cli._shared_media(rec, 2, "s1")


def test_plan_shots_cli_in_a_derived_root_refuses_to_approve_uncovered_shots(tmp_path, monkeypatch):
    root, run = _title(tmp_path)
    sp = _plan()
    need = shotplan.render_frames(sp["shots"])
    wans = shotplan.wan_shots(sp)
    media = lambda frames: {s["n"]: {"motion": s["motion"], "still": None if s["motion"] == "wan" else {"sha256": "1" * 64},
                                     "depth": {"sha256": "2" * 64}, "clip": {"frames": frames(s["n"])} if s["motion"] == "wan" else None}
                            for s in sp["shots"]}
    monkeypatch.setattr(cli, "_shared_media", lambda rec, film, sid: media(lambda n: need[n] - 24))   # one second short
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
                    "--reviewer", "rev")
    assert code != 0 and "R13" in out and f"wan shot {wans[0]}" in out, out
    assert "approved" not in json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8")) \
        if (root / "film" / "film-01" / "shots" / "f01s014.json").is_file() else True
    monkeypatch.setattr(cli, "_shared_media", lambda rec, film, sid: media(lambda n: need[n] + shotplan.CHAIN_MARGIN))
    code, out = run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
                    "--reviewer", "rev")
    assert code == 0 and "R13" not in out, out
    assert "approved" in json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))

def test_a_shot_may_cut_off_the_pause_middle_but_only_inside_the_pause():
    base = _plan()
    s = _scene()
    first = base["shots"][1]   # shot 2 starts at the midpoint of the pause before its first beat
    bt = shotplan.beats(" ".join(r["text"] for r in FIX["timing"]), FIX["timing"])
    b0 = s["shots"][1]["beats"][0]
    lo, hi = bt[b0 - 1]["end"], bt[b0]["start"]
    assert lo < first["start"] < hi
    at = round(lo + (first["start"] - lo) / 2, 3)   # earlier in the same pause
    s["shots"][1]["cut_at"] = at
    p = shotplan.plan(s, FIX["timing"], FIX["bible"])
    assert p["shots"][1]["start"] == at and p["shots"][0]["end"] == at   # both sides of the cut agree
    assert [x["start"] for x in p["shots"][2:]] == [x["start"] for x in base["shots"][2:]]
    for bad in (lo - 0.01, hi + 0.01, "x"):
        s["shots"][1]["cut_at"] = bad
        with pytest.raises(ValueError, match="cut_at"):
            shotplan.plan(s, FIX["timing"], FIX["bible"])


# ----------------------------------------------------------------------------- hosted motion (owner, 7 Dec 2026)
def _hosted_scene(res="1344x768", shot_idx=0):
    sc = _scene()
    s = sc["shots"][shot_idx]
    s["motion"], s["hosted_res"] = "hosted", res
    s.pop("camera", None)
    s.pop("wan_res", None)
    return sc


def test_hosted_is_a_plan_motion_with_its_own_resolution_and_never_a_wan_shot():
    assert "hosted" in shotplan.MOTIONS and shotplan.WAN_RES == ("1280x704", "896x512")
    assert shotplan.HOSTED_RES == ("1344x768", "1280x720", "1920x1080")
    base = shotplan.plan(_scene(), FIX["timing"], FIX["bible"])
    sp = shotplan.plan(_hosted_scene(), FIX["timing"], FIX["bible"])
    assert sp["shots"][0]["motion"] == "hosted" and sp["shots"][0]["hosted_res"] == "1344x768"
    assert shotplan.hosted_shots(sp) == [1] and shotplan.wan_shots(sp) == shotplan.wan_shots(base)
    assert sp["compute"]["wan_clips"] == base["compute"]["wan_clips"] and sp["compute"]["cu"] == base["compute"]["cu"]
    assert sp["compute"]["hosted_shots"] == 1 and "hosted_shots" not in base["compute"]
    assert "hosted_res" not in base["shots"][0]                      # existing plans keep their exact shape
    assert shotplan.wan_clips_needed(sp) == shotplan.wan_clips_needed(base)


def test_a_hosted_shot_keeps_its_motion_tool_and_role_and_a_glide_may_not_name_them():
    """reference-v1 (motionplan.check) judges motion_tool and motion_role on the derived plan, so plan() carries them."""
    sc = _hosted_scene()
    sc["shots"][0].update(motion_tool="minimax-h3", motion_role="insert_object")
    sp = shotplan.plan(sc, FIX["timing"], FIX["bible"])
    assert (sp["shots"][0]["motion_tool"], sp["shots"][0]["motion_role"]) == ("minimax-h3", "insert_object")
    assert "motion_tool" not in shotplan.plan(_hosted_scene(), FIX["timing"], FIX["bible"])["shots"][0]
    sc = _scene()
    sc["shots"][0]["motion_tool"] = "kling-4"
    with pytest.raises(ValueError, match="motion_tool"):
        shotplan.plan(sc, FIX["timing"], FIX["bible"])


@pytest.mark.parametrize("res", [None, "1920x1088", "1280x704", "1024x768", "2560x1440"])
def test_a_hosted_shot_needs_a_hosted_res_of_an_allowed_aspect(res):
    sc = _hosted_scene()
    sc["shots"][0]["hosted_res"] = res
    with pytest.raises(ValueError, match="hosted_res"):
        shotplan.plan(sc, FIX["timing"], FIX["bible"])


@pytest.mark.parametrize("res", ["1344x768", "1280x720", "1920x1080"])
def test_a_hosted_shot_may_name_every_accepted_tool_size(res):
    sp = shotplan.plan(_hosted_scene(res), FIX["timing"], FIX["bible"])
    assert sp["shots"][0]["hosted_res"] == res and shotplan.hosted_shots(sp) == [1]


def test_hosted_res_and_wan_res_belong_to_their_own_motion():
    sc = _scene()
    sc["shots"][0]["hosted_res"] = "1344x768"                       # a glide with a hosted_res
    with pytest.raises(ValueError, match="hosted_res must be absent"):
        shotplan.plan(sc, FIX["timing"], FIX["bible"])
    sc = _hosted_scene()
    sc["shots"][0]["wan_res"] = "1280x704"                          # a hosted shot with a wan_res
    with pytest.raises(ValueError, match="wan_res must be absent"):
        shotplan.plan(sc, FIX["timing"], FIX["bible"])


def test_hosted_shot_obeys_the_ordinary_non_wan_limits_and_is_not_counted_by_r12():
    sp = shotplan.plan(_hosted_scene(), FIX["timing"], FIX["bible"])
    assert shotplan.long_stretches(sp) == shotplan.long_stretches(shotplan.plan(_scene(), FIX["timing"], FIX["bible"]))
    assert not [c for c, _ in shotplan.check(sp, wan_limit=2) if c == "R12"]
    sp["shots"][0]["end"] = sp["shots"][0]["start"] + 7.0           # a hosted shot is held to R1 like a glide
    assert "R1" in [c for c, _ in shotplan.check(sp)]


def _hosted_film(tmp_path):
    film = tmp_path / "film-01"
    inp = shotplan.paths(film, "f01s014")["input"]
    inp.parent.mkdir(parents=True)
    inp.write_text(json.dumps({**_hosted_scene(), "timing": FIX["timing"]}), encoding="utf-8")
    sp = shotplan.plan(_hosted_scene(), FIX["timing"], FIX["bible"])
    shotplan.write(film, shotplan.approve(sp, "claude", "reviewer", input_sha256=shotplan.input_sha256(inp)))
    return film


def test_hosted_is_approved_only_through_the_plan_approval(tmp_path):
    film = _hosted_film(tmp_path)
    sp = shotplan.require_approved(film, "f01s014")
    assert sp["approved"]["hosted_shots"] == [1]
    f = shotplan.paths(film, "f01s014")["plan"]
    # a stored plan with a glide edited into a hosted shot, after approval, is refused
    film2, _ = _approved_film(tmp_path / "plain")
    g = shotplan.paths(film2, "f01s014")["plan"]
    plain = json.loads(g.read_text(encoding="utf-8"))
    plain["shots"][1]["motion"], plain["shots"][1]["hosted_res"] = "hosted", "1280x720"
    plain["shots"][1].pop("camera", None)
    g.write_text(json.dumps(plain), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match="hosted"):
        shotplan.require_approved(film2, "f01s014")
    # and so is a hosted shot of an approval that records no plan hash / no hosted list
    approved = json.loads(f.read_text(encoding="utf-8"))
    approved["approved"].pop("hosted_shots")
    f.write_text(json.dumps(approved), encoding="utf-8")
    with pytest.raises(shotplan.NotApproved, match="hosted"):
        shotplan.require_approved(film, "f01s014")


def test_unapproved_hosted_plan_is_refused_for_any_job(tmp_path):
    film = tmp_path / "film-01"
    shotplan.write(film, shotplan.plan(_hosted_scene(), FIX["timing"], FIX["bible"]))
    with pytest.raises(shotplan.NotApproved, match="not approved"):
        shotplan.require_approved(film, "f01s014")


def test_hosted_shot_is_not_a_wan_clip_job_item(tmp_path):
    """colab_jobs builds Colab/Modal film_clips jobs for wan shots only: an item naming a hosted shot is refused and a
    hosted shot never needs an item (hosted clips are imported by `import-hosted`, never generated by a job)."""
    sp = shotplan.plan(_hosted_scene(), FIX["timing"], FIX["bible"])
    items = [{"key": "f01s014-1", "shot": 1, "image": "a.png", "seed": 1, "prompt": "x", "width": 1280, "height": 704}]
    with pytest.raises(ValueError, match="not a motion"):
        colab_jobs.check_film_plan({"items": items}, sp)
    with pytest.raises(ValueError, match=r"wan shots: 3, 9"):       # the wan shots it lists never include hosted shot 1
        colab_jobs.check_film_plan({"items": items}, sp)
