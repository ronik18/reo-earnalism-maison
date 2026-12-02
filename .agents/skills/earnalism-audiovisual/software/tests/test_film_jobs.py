"""Episodic films plan Task 2: the film-wide job shape. ONE stills job and ONE film_clips job per film
(<slug>-<kind>-fNN) bind every scene they hold ("scenes"); every scene finds its shots in them by membership. No test
spends anything: jobs are built (inert) and imported by fakes."""
import json
from pathlib import Path
from unittest import mock

import pytest
from PIL import Image

from eav import cli
from eav.record import Record

from tests.test_cli import run
from tests.test_orchestrate import RATES as BASE_RATES, Title

FILM_RATES = {"film_clips": {"clip_s_hd": 900, "clip_s_hd_a100": 215, "clip_s_sd": 435, "units_per_hour_l4": 2.4,
                             "units_per_hour_a100": 4.5, "decode_s": 300, "export_s": 60}}
JOB = "the-garden-stills-f01"
CLIPS = "the-garden-film-clips-f01"


@pytest.fixture
def title(tmp_path):
    return Title(tmp_path, rates={**BASE_RATES, **FILM_RATES})


def _ready(t, sids=None, specs=True):
    """Each scene through voice, timing and an approved paper edit, with its stills spec."""
    for sid in sids or t.sids:
        for f in (t.voice, t.timing, t.paper_edit, t.approve):
            f(sid)
        if specs:
            _stills_spec(t, sid)


def _stills_spec(t, sid):
    (t.root / "specs").mkdir(exist_ok=True)
    (t.root / "specs" / f"{sid}.stills.json").write_text(json.dumps({"scene": sid, "items": [
        {"key": f"{sid}-1", "prompt": "a quiet room at dusk", "seed": 7, "candidates": 2}]}), encoding="utf-8")


def _job(t, kind="stills", job_id=JOB, *extra):
    return run("job", kind, "--root", t.root, "--film", 1, "--rates", t.rates, "--job-id", job_id, *extra)


def _row(t, job_id):
    return next(j for j in cli._jobs(t.rec()) if j["job_id"] == job_id)


def test_film_wide_spec_binds_every_scene_and_checks_r11(title):
    """`--film-wide` composes one stills spec from every scene; a scene without an approved paper edit (R11) refuses
    the whole job (exit 2, naming it, nothing built); with all approved it builds ONE job whose row lists every scene
    and has no "scene". Fails if the job is built per scene, skips R11 for a listed scene, or keeps `scene`."""
    a, b = title.sids[:2]
    assert len(title.sids) == 2
    _ready(title, [a])
    _stills_spec(title, b)
    code, out = _job(title, "stills", JOB, "--film-wide")
    assert code == 2 and b in out and "stills" in out and not cli._jobs(title.rec()), out   # b is not ready: refused whole
    spec = title.root / "jobs" / "x.json"
    spec.parent.mkdir(exist_ok=True)
    spec.write_text(json.dumps({"scenes": [a, b], "items": [
        {"key": f"{k}-1", "prompt": "a quiet room at dusk", "seed": 7, "candidates": 2} for k in (a, b)]}))
    code, out = _job(title, "stills", JOB, "--spec", spec)   # the same two scenes by --spec: b has no approved plan
    assert code == 2 and f"--scene {b}" in out and not cli._jobs(title.rec()), out
    _ready(title, [b], specs=False)
    code, out = _job(title, "stills", JOB, "--film-wide")
    assert code == 0, out
    row = _row(title, JOB)
    assert row["scenes"] == [a, b] and row["scene"] is None and cli._job_scenes(row) == [a, b]
    built = json.loads((title.root / "jobs" / f"{JOB}.spec.json").read_text())
    assert built["scenes"] == [a, b] and [i["key"] for i in built["items"]] == [f"{a}-1", f"{b}-1"]
    assert [j["job_id"] for j in cli._jobs(title.rec())] == [JOB]


def test_film_wide_refuses_naming_the_scenes_whose_spec_is_missing(title):
    a, b = title.sids[:2]
    _ready(title)
    (title.root / "specs" / f"{b}.stills.json").unlink()
    code, out = _job(title, "stills", JOB, "--film-wide")
    assert code == 2 and b in out and f"{a}.stills.json" not in out and "no specs/" in out, out
    assert not cli._jobs(title.rec())


def test_film_wide_needs_a_job_id_and_a_kind_that_can_be_film_wide(title):
    _ready(title)
    code, out = run("job", "stills", "--root", title.root, "--film", 1, "--rates", title.rates, "--film-wide")
    assert code == 2 and "--job-id" in out
    code, out = _job(title, "music", JOB, "--film-wide")
    assert code == 2 and "stills and film_clips" in out


def test_film_wide_refuses_specs_that_disagree_beyond_their_items(title):
    a, b = title.sids[:2]
    _ready(title)
    doc = json.loads((title.root / "specs" / f"{b}.stills.json").read_text())
    (title.root / "specs" / f"{b}.stills.json").write_text(json.dumps({**doc, "min_vram_gib": 24}))
    code, out = _job(title, "stills", JOB, "--film-wide")
    assert code == 2 and "min_vram_gib" in out and not cli._jobs(title.rec()), out


def test_scene_state_finds_its_shots_in_a_film_wide_job(title):
    """A built film-wide stills job is every scene's pending job (stills_run); once imported each scene is at
    stills_pick, and a pick of the film-wide job's keys moves each scene on. Fails if scene_state/_scene_picks still
    match on j["scene"] == sid."""
    a, b = title.sids
    _ready(title)
    assert [title.state(s)[0] for s in (a, b)] == ["stills_build"] * 2
    assert _job(title, "stills", JOB, "--film-wide")[0] == 0
    assert [title.state(s)[0] for s in (a, b)] == ["stills_run"] * 2
    assert [j["job_id"] for sid in (a, b) for j in cli._pending_scene_jobs(title.rec(), "film-01", sid, "stills")] \
        == [JOB, JOB]
    out = title.root / "stills" / JOB
    out.mkdir(parents=True)
    for sid in (a, b):
        for c in (1, 2):
            Image.new("RGB", (64, 64), (c * 40, 10, 10)).save(out / f"{sid}-1--c{c}.png")
    title.imported(JOB)
    assert [title.state(s)[0] for s in (a, b)] == ["stills_pick"] * 2
    assert JOB in title.state(a)[1] and JOB in title.state(b)[1]
    choices = title.d / "choices.json"
    choices.write_text(json.dumps({f"{a}-1": 2, f"{b}-1": 1}))
    code, text = run("pick", "--root", title.root, "--job", JOB, "--choices", choices)
    assert code == 0, text
    picks = {sid: cli._scene_picks(title.rec(), "film-01", sid) for sid in (a, b)}
    assert list(picks[a]) == [f"{a}-1"] and list(picks[b]) == [f"{b}-1"]   # each scene sees only its own pick
    assert [title.state(s)[0] for s in (a, b)] == ["clips_build"] * 2


def test_per_scene_jobs_keep_their_scene_row(title):
    """Older films: a per-scene job (the form before this task) still carries "scene" and no "scenes"."""
    a, b = title.sids
    _ready(title)
    assert run("job", "stills", "--root", title.root, "--film", 1, "--rates", title.rates, "--spec",
               title.root / "specs" / f"{a}.stills.json", "--job-id", "old-a")[0] == 0
    row = _row(title, "old-a")
    assert row["scene"] == a and not row["scenes"] and cli._job_scenes(row) == [a]
    assert title.state(a)[0] == "stills_run" and title.state(b)[0] == "stills_build"
    assert cli._job_scenes({"scene": None, "scenes": None}) == []


def _clips_ready(t):
    """Every scene picked (a fake imported per-scene stills job, as the Title helper makes) and a clips spec."""
    _ready(t)
    art = t.d / "art"
    art.mkdir(exist_ok=True)
    Image.new("RGB", (1280, 704), (40, 80, 120)).save(art / "wan-start.png")
    for sid in t.sids:
        t.pick(sid, t.stills(sid))
        item = {"shot": 2, "width": 1280, "height": 704, "prompt": "The giant turns; static locked-off camera."}
        (t.root / "specs" / f"{sid}.film_clips.json").write_text(json.dumps({
            "scene": sid, "art_dir": "../../art" if False else str(art), "items": [
                {**item, "key": f"{sid}-2a", "image": "wan-start.png", "seed": 1, "continue_from": None},
                {**item, "key": f"{sid}-2b", "image": None, "seed": 2, "continue_from": f"{sid}-2a"}]}))


def test_film_wide_film_clips_checks_every_scenes_plan(title):
    """One film_clips job holds every scene's clips; each scene's wan shot is checked against its own approved plan
    (a scene with no item for its wan shot refuses the job). Fails if only the first scene is checked."""
    a, b = title.sids
    _clips_ready(title)
    assert [title.state(s)[0] for s in (a, b)] == ["clips_build"] * 2
    good = (title.root / "specs" / f"{b}.film_clips.json").read_text()
    doc = json.loads(good)
    (title.root / "specs" / f"{b}.film_clips.json").write_text(json.dumps({**doc, "items": [
        dict(doc["items"][0], shot=1, key=f"{b}-1a")]}))   # shot 1 is not a wan shot of scene b
    code, out = _job(title, "film_clips", CLIPS, "--film-wide")
    assert code == 2 and "job not built" in out and b in out and not [
        j for j in cli._jobs(title.rec()) if j["job_id"].startswith(CLIPS)], out
    (title.root / "specs" / f"{b}.film_clips.json").write_text(good)
    code, out = _job(title, "film_clips", CLIPS, "--film-wide")
    assert code == 0, out
    rows = [j for j in cli._jobs(title.rec()) if j["job_id"].startswith(CLIPS)]
    # two 70-minute sessions (<id>-<k>, the ids the estimate names); every one binds the film's scenes
    assert [r["job_id"] for r in rows] == [f"{CLIPS}-1", f"{CLIPS}-2"]
    assert all(r["scenes"] == [a, b] and r["scene"] is None and r["kind"] == "film_clips" for r in rows)
    keys = [i["key"] for r in rows for i in cli._job_json(r)["items"]]
    assert sorted(keys) == [f"{a}-2a", f"{a}-2b", f"{b}-2a", f"{b}-2b"]
    assert all(cli._job_json(r)["scenes"] == [a, b] for r in rows)
    assert [title.state(s)[0] for s in (a, b)] == ["clips_run"] * 2   # the film's jobs are every scene's


def test_film_wide_film_clips_covered_shots_count_per_scene(title):
    """The wan shots another active job holds count as covered for a scene by membership and key prefix: each scene
    sees shot 2 as covered by the film-wide job. Fails if `covered` still reads only the job's single "scene"."""
    a, b = title.sids
    _clips_ready(title)
    assert _job(title, "film_clips", CLIPS, "--film-wide")[0] == 0
    seen = {}
    real = cli.colab_jobs.check_film_plan

    def spy(spec, plan, covered=()):
        seen[plan["scene_id"]] = set(covered)
        return real(spec, plan, covered)
    rec = title.rec()
    for sid in (a, b):
        spec = {"scene": sid, "art_dir": str(title.d / "art"), "items": [
            {"key": f"{sid}-2c", "shot": 2, "width": 1280, "height": 704, "prompt": "p", "seed": 3,
             "image": "wan-start.png", "continue_from": None}]}
        with mock.patch.object(cli.colab_jobs, "check_film_plan", side_effect=spy):
            try:
                cli._film_clips_scene_spec(rec, None, spec, "film-01", cli.shotplan.require_approved(title.fdir, sid))
            except cli.Stop:
                pass   # the one-clip chain may not cover the shot: only what was read as covered matters
    assert seen == {a: {2}, b: {2}}


def test_a_spec_with_scenes_for_a_scene_outside_the_film_is_refused(title):
    _ready(title)
    spec = title.root / "jobs" / "x.json"
    spec.parent.mkdir(exist_ok=True)
    spec.write_text(json.dumps({"scenes": ["f09s009"], "items": [{"key": "f09s009-1", "prompt": "a room", "seed": 1}]}))
    code, out = _job(title, "stills", JOB, "--spec", spec)
    assert code == 2 and "f09s009" in out and "not scenes of this film" in out


def test_a_film_wide_job_is_picked_scene_by_scene_and_keeps_the_other_scenes_picks(title):
    """A pick replaces the job's earlier pick (per-scene jobs); a film-wide job is picked a scene at a time, so each
    pick keeps the picks of the other scenes. Fails if the second scene's pick drops the first's."""
    a, b = title.sids
    _ready(title)
    assert _job(title, "stills", JOB, "--film-wide")[0] == 0
    out = title.root / "stills" / JOB
    out.mkdir(parents=True)
    for sid in (a, b):
        for c in (1, 2):
            Image.new("RGB", (64, 64), (c * 40, 10, 10)).save(out / f"{sid}-1--c{c}.png")
    title.imported(JOB)
    for sid, n in ((a, 2), (b, 1)):
        choices = title.d / f"choices-{sid}.json"
        choices.write_text(json.dumps({f"{sid}-1": n}))
        code, text = run("pick", "--root", title.root, "--job", JOB, "--choices", choices)
        assert code == 0, text
    assert {k: v["candidate"] for k, v in cli._latest_pick(title.rec(), JOB).items()} == {f"{a}-1": 2, f"{b}-1": 1}
    assert "kept the earlier picks of" in text and a in text
    assert [title.state(s)[0] for s in (a, b)] == ["clips_build"] * 2
    # a per-scene job keeps its rule: the later pick replaces the earlier one
    single = title.stills(a, imported=True)
    (title.root / "stills" / single / f"{a}-2--c1.png").write_bytes(b"x")
    for key in ("1", "2"):
        ch = title.d / f"single{key}.json"
        ch.write_text(json.dumps({f"{a}-{key}": 1 if key == "2" else 2}))
        assert run("pick", "--root", title.root, "--job", single, "--choices", ch)[0] == 0
    assert list(cli._latest_pick(title.rec(), single)) == [f"{a}-2"]
