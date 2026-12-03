"""langedit (Task 9): a derived language's shot input re-beated onto its own timing, and R13, the proof that the
source language's picked media cover it. Fixtures are synthetic scenes; the adoption test uses a real record."""
import copy
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from eav import adopt, cli, langedit, shotplan
from eav.record import Record
from tests import test_adopt
from tests.test_shotplan import FIX, _hand, _shot

SID = "s1"
PARENT_TEXT = "One two, three. Four five. Six seven."
PARENT_TIMING = [{"start": 0.0, "end": 1.0, "text": "One two,"}, {"start": 1.5, "end": 2.5, "text": "three."},
                 {"start": 3.0, "end": 4.5, "text": "Four five."}, {"start": 5.0, "end": 6.5, "text": "Six seven."}]
CHILD_TEXT = "Alpha beta, gamma, delta. Epsilon zeta eta. Theta iota kappa lambda."
CHILD_TIMING = [{"start": 0.0, "end": 1.2, "text": "Alpha beta,"}, {"start": 1.6, "end": 2.6, "text": "gamma,"},
                {"start": 3.0, "end": 4.0, "text": "delta."}, {"start": 4.6, "end": 7.0, "text": "Epsilon zeta eta."},
                {"start": 7.6, "end": 10.5, "text": "Theta iota kappa lambda."}]


def _src_input():
    shot = lambda beats, **kw: {"beats": beats, "subject": "a room", "framing": "wide", "layer": "present",
                                "transition_in": "cut", "bible_refs": ["rani"], "sound": {"sfx": ["wind"], "music": "m"},
                                "motion": "glide", "camera": {"move": "push", "zoom": 0.1, "pan_x": 0, "ease": "both"},
                                "caption": "top", **kw}
    return {"scene_id": SID, "spine": "s", "fidelity": "f", "motifs": ["m"], "length_s": 7.0, "timing": PARENT_TIMING,
            "shots": [shot([0, 1], subject="door"), shot([2, 2], subject="lamp", motion="wan", wan_res="896x512",
                                                         actions=["she turns"]), shot([3, 3], subject="bed")],
            "peak": {"shot": 2, "at": 3.75}}


def _derive(**over):
    args = {"parent_input": _src_input(), "parent_text": PARENT_TEXT, "parent_timing": PARENT_TIMING,
            "child_text": CHILD_TEXT, "child_timing": CHILD_TIMING, **over}
    return langedit.derive_input(args["parent_input"], args["parent_text"], args["parent_timing"], args["child_text"],
                                 args["child_timing"], scene_id=SID)


# --------------------------------------------------------------------------------------- derive_input
def test_derived_input_keeps_shots_and_subjects():
    src = _src_input()
    out, why = _derive()
    assert why == [] and len(out["shots"]) == len(src["shots"])
    for a, b in zip(src["shots"], out["shots"]):
        assert {k: v for k, v in a.items() if k != "beats"} == {k: v for k, v in b.items() if k != "beats"}
    assert {k: out[k] for k in ("spine", "fidelity", "motifs")} == {k: src[k] for k in ("spine", "fidelity", "motifs")}
    assert out["peak"]["shot"] == src["peak"]["shot"]
    assert "timing" not in out and "length_s" not in out      # measured on the derived language's own timing


def test_beats_follow_sentences():
    out, _ = _derive()
    # sentence 1 is two beats in the source and three in the derived text; sentences 2 and 3 are one beat each in
    # the source, and one and one in the derived text
    assert [s["beats"] for s in out["shots"]] == [[0, 2], [3, 3], [4, 4]]
    # the derived plan tiles the derived beats and keeps the source's three shots
    sp = shotplan.plan({**out, "scene_id": SID, "text": CHILD_TEXT, "length_s": 10.5}, CHILD_TIMING, {"characters": {"rani": {}}})
    assert [s["n"] for s in sp["shots"]] == [1, 2, 3]
    vo = [s["sound"]["vo"] for s in sp["shots"]]
    assert vo[0].startswith("Alpha") and vo[1] == "Epsilon zeta eta." and vo[2].startswith("Theta")


def test_peak_moves_to_the_derived_beat():
    out, _ = _derive()
    # the peak sat in the middle of source beat 2 (3.0-4.5, at 3.75): the same place of its derived beat (4.6-7.0)
    assert out["peak"]["at"] == pytest.approx(4.6 + 0.5 * 2.4, abs=1e-3)


def test_a_cut_inside_a_sentence_keeps_its_relative_place():
    inp = _src_input()
    inp["shots"] = [inp["shots"][0] | {"beats": [0, 0]}, inp["shots"][0] | {"beats": [1, 2], "subject": "x"},
                    inp["shots"][2]]
    out, why = _derive(parent_input=inp)
    assert why == [] and [s["beats"] for s in out["shots"]] == [[0, 1], [2, 3], [4, 4]]


def test_unequal_sentences_returns_reasons():
    out, why = _derive(child_text="Alpha beta, gamma, delta. Epsilon zeta eta theta iota.",
                       child_timing=CHILD_TIMING[:3] + [{"start": 4.6, "end": 9.0, "text": "Epsilon zeta eta theta iota."}])
    assert out is None and len(why) == 1
    assert SID in why[0] and "3 sentence" in why[0] and "2" in why[0]


def test_a_shot_that_would_get_no_beat_is_refused_naming_it():
    inp = _src_input()
    inp["shots"] = [inp["shots"][0] | {"beats": [0, 0]}, inp["shots"][0] | {"beats": [1, 2]}, inp["shots"][2]]
    # the derived first sentence is one beat: the cut inside it cannot be made, so shot 1 would get no beat
    out, why = _derive(parent_input=inp, child_text="Alpha beta gamma delta. Epsilon zeta eta. Theta iota kappa lambda.",
                       child_timing=[{"start": 0.0, "end": 4.0, "text": "Alpha beta gamma delta."}] + CHILD_TIMING[3:])
    assert out is None and "shot 1" in why[0] and SID in why[0]


def test_two_cuts_that_collapse_onto_one_beat_are_refused():
    ptiming = [{"start": 0.0, "end": 1.0, "text": "A,"}, {"start": 1.5, "end": 2.5, "text": "b,"},
               {"start": 3.0, "end": 4.0, "text": "c."}, {"start": 4.5, "end": 5.5, "text": "D."}]
    ctiming = [{"start": 0.0, "end": 1.0, "text": "Alpha,"}, {"start": 1.5, "end": 2.5, "text": "beta."},
               {"start": 3.0, "end": 4.0, "text": "Delta."}]
    shot = {**_src_input()["shots"][0]}
    inp = {**_src_input(), "shots": [shot | {"beats": [0, 0]}, shot | {"beats": [1, 1]}, shot | {"beats": [2, 3]}]}
    out, why = _derive(parent_input=inp, parent_text="A, b, c. D.", parent_timing=ptiming,
                       child_text="Alpha, beta. Delta.", child_timing=ctiming)
    assert out is None and "shot 2 would get no beat" in why[0] and SID in why[0]


def test_derived_input_never_adds_or_removes_a_shot():
    out, _ = _derive()
    assert len(out["shots"]) == len(_src_input()["shots"])


def test_a_tail_shot_stays_the_tail():
    inp = _src_input()
    inp["shots"].append({**inp["shots"][2], "beats": "tail", "subject": "dark"})
    out, why = _derive(parent_input=inp)
    assert why == [] and out["shots"][-1]["beats"] == "tail" and [s["beats"] for s in out["shots"][:3]] == [[0, 2], [3, 3], [4, 4]]


# --------------------------------------------------------------------------------------- write_input
def test_derived_input_never_approved(tmp_path):
    out, _ = _derive()
    out = {**out, "approved": {"by": "x", "reviewer": "y", "at": "now"}}      # even if a caller passes one
    p = langedit.write_input(tmp_path / "film-01", SID, out)
    assert p == shotplan.paths(tmp_path / "film-01", SID)["input"]
    assert "approved" not in json.loads(p.read_text(encoding="utf-8"))
    with pytest.raises(shotplan.NotApproved):                                   # nothing planned yet
        shotplan.require_approved(tmp_path / "film-01", SID)
    inp = json.loads(p.read_text(encoding="utf-8"))
    sp = shotplan.plan({**inp, "scene_id": SID, "text": CHILD_TEXT, "length_s": 10.5}, CHILD_TIMING, {"characters": {"rani": {}}})
    shotplan.write(tmp_path / "film-01", sp)
    with pytest.raises(shotplan.NotApproved, match="not approved"):             # planned, still never approved
        shotplan.require_approved(tmp_path / "film-01", SID)


def test_write_input_never_overwrites_the_reviewers_file(tmp_path):
    out, _ = _derive()
    p = langedit.write_input(tmp_path, SID, out)
    p.write_text('{"edited": true}', encoding="utf-8")
    assert langedit.write_input(tmp_path, SID, out) is None
    assert json.loads(p.read_text(encoding="utf-8")) == {"edited": True}


# --------------------------------------------------------------------------------------- R13
def _shared_for(sp, over=None):
    """The source media that exactly cover `sp`: a chain just long enough for each Wan shot, a still (and depth) for the rest."""
    need = shotplan.render_frames(sp["shots"])
    out = {}
    for s in sp["shots"]:
        n = s["n"]
        m = {"motion": s["motion"], "still": None, "clip": None, "depth": None}
        if s["motion"] == "wan":
            m["clip"] = {"job_id": "j", "key": f"x-{n}", "sha256": "0" * 64,
                         "frames": shotplan.chain_frames(shotplan.clips_for(need[n]))}
        else:
            m["still"] = {"job_id": "j", "key": f"x-{n}", "sha256": "1" * 64}
            if s["motion"] == "glide":
                m["depth"] = {"job_id": "j", "key": f"x-{n}", "sha256": "2" * 64}
        out[n] = m
    return {**out, **(over or {})}


def _r13(found):
    return [m for c, m in found if c == "R13"]


def _three(wan_end=4.0, glide_end=10.0):
    return _hand([_shot(1, 0.0, 2.0), _shot(2, 2.0, wan_end, "wan"), _shot(3, wan_end, glide_end)],
                 {"shot": 3, "at": 8.0, "plants": [1]}, glide_end)


def test_r13_passes_when_the_media_cover_the_timing():
    sp = _three()
    assert _r13(shotplan.check(sp, shared=_shared_for(sp))) == []


def test_r13_refuses_wan_shot_longer_than_its_chain():
    src = _three(wan_end=4.0)
    shared = _shared_for(src)                      # one 121-frame clip (5.04 s) covers the 2 s Wan shot
    derived = _three(wan_end=8.1, glide_end=12.0)  # the derived timing runs the Wan shot 6.1 s
    msgs = _r13(shotplan.check(derived, shared=shared))
    assert len(msgs) == 1 and "wan shot 2" in msgs[0]
    need = shotplan.render_frames(derived["shots"])[2]
    assert f"renders {need} frames ({need / 24:.2f} s)" in msgs[0] and "plays 121 frames (5.04 s)" in msgs[0]
    ok = _three(wan_end=6.0, glide_end=12.0)       # 4 s of Wan fits the same chain
    assert _r13(shotplan.check(ok, shared=shared)) == []


def test_r13_margin_matches_adoption():
    sp = _three(wan_end=4.0)
    need = shotplan.render_frames(sp["shots"])[2]
    exact = _shared_for(sp, {2: {"motion": "wan", "still": None, "depth": None, "clip": {"frames": need + shotplan.CHAIN_MARGIN}}})
    short = _shared_for(sp, {2: {"motion": "wan", "still": None, "depth": None, "clip": {"frames": need}}})
    assert _r13(shotplan.check(sp, shared=exact)) == [] and len(_r13(shotplan.check(sp, shared=short))) == 1


def test_r13_refuses_missing_still_or_new_shot():
    sp = _three()
    shared = _shared_for(sp)
    no_still = {**shared, 1: {**shared[1], "still": None}}
    assert any("shot 1 has no picked still" in m for m in _r13(shotplan.check(sp, shared=no_still)))
    no_depth = {**shared, 3: {**shared[3], "depth": None}}
    assert any("glide shot 3 has no depth map" in m for m in _r13(shotplan.check(sp, shared=no_depth)))
    flat = copy.deepcopy(sp)
    flat["shots"][2]["camera"]["flat"] = True      # a flat glide needs no depth map
    assert _r13(shotplan.check(flat, shared=no_depth)) == []
    fewer = {k: v for k, v in shared.items() if k != 3}
    assert any("shot 3 is not a shot of the source" in m for m in _r13(shotplan.check(sp, shared=fewer)))
    more = {**shared, 4: shared[1]}
    assert any("source language's shot 4 is missing" in m for m in _r13(shotplan.check(sp, shared=more)))
    other = {**shared, 1: {**shared[1], "motion": "static"}}
    assert any("shot 1 is glide but the source" in m for m in _r13(shotplan.check(sp, shared=other)))
    gone = {**shared, 2: {**shared[2], "clip": None}}
    assert any("wan shot 2 has no adopted clip" in m for m in _r13(shotplan.check(sp, shared=gone)))


def test_r13_absent_without_shared():
    for scene in (FIX, ):
        sp = shotplan.plan({**scene["scene"], **copy.deepcopy(scene["input"])}, scene["timing"], scene["bible"])
        base = shotplan.check(sp)
        assert shotplan.check(sp, shared=None) == base and all(c != "R13" for c, _ in base)
        assert shotplan.check(sp, wan_limit=1, shared=None) == shotplan.check(sp, wan_limit=1)
        assert shotplan.check(sp, shared=_shared_for(sp)) == base          # covering media add nothing
    sp = _three()
    assert shotplan.check(sp, for_job=True, shared=None) == shotplan.check(sp, for_job=True)


def test_glide_shot_may_lengthen():
    src = _three(glide_end=10.0)
    shared = _shared_for(src)
    longer = _three(glide_end=14.0)                # the glide shot runs 4 s longer (10 s) on the derived timing
    found = shotplan.check(longer, shared=shared)
    assert _r13(found) == []                       # rendered locally: no R13
    assert [c for c, m in found if c == "R1" and "shot 3 holds 10.0 s" in m]   # but R1 and R2 still bind it
    assert any(c == "R2" for c, _ in found)


def test_approve_refuses_what_r13_refuses():
    src = _hand([_shot(1, 0.0, 3.0), _shot(2, 3.0, 5.0, "wan", plants=[1]), _shot(3, 5.0, 12.0)], {"shot": 3, "at": 9.0}, 12.0)
    derived = _hand([_shot(1, 0.0, 3.0), _shot(2, 3.0, 9.0, "wan", plants=[1], actions=["a"]), _shot(3, 9.0, 12.0)],
                    {"shot": 2, "at": 8.6}, 12.0)
    assert [c for c, _ in shotplan.check(derived) if not c.endswith("?")] == []
    shotplan.approve(derived, "claude", "reviewer")            # without shared nothing is judged
    with pytest.raises(ValueError, match="R13.*wan shot 2"):
        shotplan.approve(derived, "claude", "reviewer", shared=_shared_for(src))


# --------------------------------------------------------------------------------------- adoption
class _Parent:
    """A real source record: an approved scene (shot 1 a layered glide, shot 2 a two-clip Wan shot) whose stills job
    was imported and picked, with its depth map and its Wan takes imported by jobs of the record."""

    def __init__(self):
        self.t = test_adopt.AdoptTests("test_readoption_is_a_no_op")
        self.t.setUp()
        t = self.t
        self.sid, self.root = t.sid, t.root
        s = self.sid
        self.still = test_adopt.png_bytes((10, 120, 200))
        self.still_job = self.imported("stills", {f"{s}-1--c1.png": self.still}, {"items": []}, {"repo": test_adopt.FLUX})
        rec = Record.load(self.root)
        ppath = self.root / "picks" / f"{self.still_job}.pick-1.json"
        ppath.parent.mkdir(parents=True, exist_ok=True)
        choices = {f"{s}-1": {"candidate": 1, "file": f"stills/{self.still_job}/{s}-1--c1.png",
                              "sha256": hashlib.sha256(self.still).hexdigest()}}
        ppath.write_text(json.dumps({"job_id": self.still_job, "choices": choices}), encoding="utf-8")
        rec.add_artifact("stills_pick", ppath, {"job_id": self.still_job, "choices": choices, "version": 1})
        rec.event("pick", "recorded", {"job_id": self.still_job, "version": 1})
        depth = self.root / "tmp-depth.png"
        test_adopt.depth_png(depth)
        clips = {}
        for k in ("2a", "2b"):
            p = self.root / f"tmp-{k}.mp4"
            test_adopt.clip(p)
            clips[f"clips/{s}-{k}.mp4"] = p.read_bytes()
        items = [{"key": f"{s}-2a", "shot": 2, "image": "a.png", "width": 896, "height": 512, "seed": 1},
                 {"key": f"{s}-2b", "shot": 2, "image": None, "width": 896, "height": 512, "seed": 2,
                  "continue_from": f"{s}-2a"}]
        self.clip_job = self.imported("film_clips", {**clips, f"depth/{s}-1.depth.png": depth.read_bytes()},
                                      {"items": items, "depth_stills": {f"{s}-1.png": hashlib.sha256(self.still).hexdigest()}},
                                      {"repo": test_adopt.WAN, "depth_repo": test_adopt.DEPTH})
        self.rec = Record.load(self.root)

    def imported(self, kind, files, job, model):
        rec = Record.load(self.root)
        job_id = f"{kind.replace('_', '-')}-{len(rec.data['artifacts']):04d}"
        jdir = self.root / "jobs" / job_id
        jdir.mkdir(parents=True)
        with zipfile.ZipFile(jdir / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps({"job_id": job_id, "kind": kind, **job}))
        (jdir / "build-manifest.json").write_text("{}")
        (jdir / "nb.ipynb").write_text("{}")
        rec.add_artifact("colab_job", jdir / "nb.ipynb", {
            "job_id": job_id, "job_kind": kind, "forecast_units": 0.0, "month": "2026-11",
            "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
        rec.event("cli", "job_target", {"job_id": job_id, "target": "film-01", "kind": kind, "scene": self.sid})
        for name, data in files.items():
            p = self.root / kind / job_id / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            rec.add_artifact(kind, p, {"job_id": job_id, "job_kind": kind, "model": model, "packages": {"x": "1"}})
        rec.event("import", "accepted", {"job_id": job_id, "kind": kind, "actual_units": 0.5})
        return job_id


@pytest.fixture()
def parent():
    p = _Parent()
    yield p
    p.t.doCleanups()


def test_parent_media_reads_the_picks_and_chains(parent):
    media = langedit.parent_media(parent.rec, 1, parent.sid)
    s = parent.sid
    assert set(media) == {1, 2} and media[1]["motion"] == "glide" and media[2]["motion"] == "wan"
    sha = hashlib.sha256(parent.still).hexdigest()
    assert media[1]["still"]["sha256"] == sha and media[1]["still"]["job_id"] == parent.still_job
    assert media[1]["depth"]["still_sha256"] == sha and media[1]["depth"]["file"] == f"{s}-1.depth.png"
    assert media[2]["clip"]["frames"] == shotplan.chain_frames(2) == 241 and media[2]["still"] is None
    assert [t["key"] for t in media[2]["clip"]["takes"]] == [f"{s}-2a", f"{s}-2b"]


def test_parent_media_raises_when_nothing_is_picked(parent):
    rec = parent.rec
    rec.data["artifacts"] = [a for a in rec.data["artifacts"] if a["kind"] != "stills_pick"]
    with pytest.raises(langedit.MissingMedia, match="no picked still"):
        langedit.parent_media(rec, 1, parent.sid)


def test_adopt_spec_binds_picked_sha(parent, tmp_path):
    media = langedit.parent_media(parent.rec, 1, parent.sid)
    sp = shotplan.require_approved(parent.root / "film" / "film-01", parent.sid)
    spec = langedit.adopt_spec(parent.root, sp, media)
    s = parent.sid
    picks = cli._scene_picks(parent.rec, "film-01", s)
    assert spec["stills"][f"{s}-1"]["sha256"] == picks[f"{s}-1"]["sha256"]
    assert spec["stills"][f"{s}-1"]["job"] == picks[f"{s}-1"]["job_id"]
    assert spec["clips"]["2"]["takes"] == [f"{s}-2a", f"{s}-2b"] and "reason" not in json.dumps(spec)
    assert all("reason" not in e for part in ("stills", "clips", "depth") for e in spec[part].values())
    # adopt.py verifies each binding against the source record (a tmp copy of it): every name and sha is on record there
    import shutil
    copy_root = tmp_path / "src"
    shutil.copytree(parent.root, copy_root)
    rec = Record.load(copy_root)
    rows = {j["job_id"]: j for j in cli._jobs(rec)}
    for jid in spec["sources"]:
        src = adopt.record_source(copy_root, rows[jid], rec.data["artifacts"], cli._job_json(rows[jid]), "source")
        for part in ("stills", "depth"):
            for e in spec[part].values():
                if e["job"] == jid:
                    assert src.file(e["file"])[1] == e["sha256"]
        for e in spec["clips"].values():
            if e["job"] == jid:
                assert [src.file(f"{k}.mp4")[1] for k in e["takes"]] == e["sha256"]
    (copy_root / "stills" / parent.still_job / f"{s}-1--c1.png").write_bytes(b"changed")   # a changed source file
    src = adopt.record_source(copy_root, rows[parent.still_job], rec.data["artifacts"], cli._job_json(rows[parent.still_job]), "source")
    with pytest.raises(adopt.Refused):
        src.file(spec["stills"][f"{s}-1"]["file"])


def test_adopt_spec_refuses_a_shot_without_media(parent):
    media = langedit.parent_media(parent.rec, 1, parent.sid)
    sp = shotplan.require_approved(parent.root / "film" / "film-01", parent.sid)
    with pytest.raises(ValueError, match="no source media"):
        langedit.adopt_spec(parent.root, sp, {k: v for k, v in media.items() if k != 2})
    with pytest.raises(ValueError, match="no depth map"):
        langedit.adopt_spec(parent.root, sp, {**media, 1: {**media[1], "depth": None}})
