"""Film-wide Colab notebook shapes: what the owner runs for ONE stills job and ONE film_clips job of a whole film.

The notebooks are key-agnostic (a key is just a file stem), so these tests prove the parts that are not: the chunks
and sessions a film-wide spec is cut into keep binding every scene, every key lands in exactly one chunk, a
replacement chunk stays the film's job, the pick hint names the chunk that holds a scene's shots, and a notebook built
from a film-wide spec runs, stops, resumes and imports with the scenes' keys. Nothing is spent: jobs are built inert,
the Colab session is faked, no network."""
import hashlib
import json
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from eav import cli, colab_jobs, orchestrate
from eav.budget import Ledger
from eav.record import Record

from tests.test_cli import run
from tests.test_film_jobs import CLIPS, FILM_RATES, JOB, _clips_ready, _job, _ready
from tests.test_media_resume import GENERATED, RATES, _Base
from tests.test_orchestrate import RATES as BASE_RATES, Title

# 150 s per step: 4 images (4 x 4 x 150 + 90) x 1.15 + 324 gate s = 3188 s fit one chunk, 5 images do not
HEAVY = {**BASE_RATES, "stills": {**BASE_RATES["stills"], "s_per_step": 150.0}, **FILM_RATES}
SHOTS = {0: 3, 1: 4}   # shots of the first and second scene: 7 images, so the chunks are 4 + 3 and cut scene 2


@pytest.fixture
def title(tmp_path):
    return Title(tmp_path, rates=HEAVY)


def _specs(t):
    for n, sid in enumerate(t.sids):
        (t.root / "specs").mkdir(exist_ok=True)
        (t.root / "specs" / f"{sid}.stills.json").write_text(json.dumps({"scene": sid, "items": [
            {"key": f"{sid}-{k}", "prompt": "a quiet room at dusk", "seed": 10 * n + k}
            for k in range(1, SHOTS[n] + 1)]}), encoding="utf-8")


def _chunked(t):
    """Both scenes ready, the film-wide stills job built as chunks (one candidate per shot, named <key>--c1)."""
    _ready(t, specs=False)
    _specs(t)
    code, out = _job(t, "stills", JOB, "--film-wide", "--candidates", 1)
    assert code == 0, out
    return [j for j in cli._jobs(t.rec()) if j["kind"] == "stills"]


def _items(row):
    return [i["key"] for i in cli._job_json(row)["items"]]


def _fill(t, row):
    """What an import leaves for a chunk: its images under stills/<job>/, then the import event."""
    out = t.root / "stills" / row["job_id"]
    out.mkdir(parents=True, exist_ok=True)
    for key in _items(row):
        Image.new("RGB", (64, 64), (len(key) * 9, 10, 10)).save(out / f"{key}.png")
    t.imported(row["job_id"])


def test_a_film_wide_stills_job_is_cut_into_chunks_that_cover_every_key_once(title):
    """345 shots cannot run in one Colab session: `job stills --film-wide` cuts the one spec into chunks of at most
    3600 forecast seconds. Every chunk row binds every scene (no "scene"), the chunks' keys are the film's keys once
    each in order, and each chunk's own job.json says which chunk it is."""
    a, b = title.sids
    rows = _chunked(title)
    ids = [r["job_id"] for r in rows]
    assert ids == [f"{JOB}-c1of2", f"{JOB}-c2of2"], ids
    assert all(r["scenes"] == [a, b] and r["scene"] is None for r in rows)
    keys = [k for r in rows for k in _items(r)]
    want = [f"{sid}-{k}--c1" for n, sid in enumerate(title.sids) for k in range(1, SHOTS[n] + 1)]
    assert keys == want and len(set(keys)) == 7
    assert [len(_items(r)) for r in rows] == [4, 3]
    for r in rows:
        job = cli._job_json(r)
        assert job["scenes"] == [a, b] and job["chunk"]["group"] == JOB and job["kind"] == "stills"
        assert (job["chunk"]["index"], job["chunk"]["of"]) == (rows.index(r) + 1, 2)
    # a chunk is run on its own: its hard stop is its own forecast (inside one 70-minute session), L4, no A100 asked
    for r in rows:
        build = json.loads(r["manifest"].read_text())
        assert build["deadline_seconds"] <= colab_jobs.MAX_CHUNK_SECONDS and build["min_vram_gib"] == 0
        assert build["gpu"]["preferred"] == "l4" and build["gpu"]["fallback"] is None


def test_a_replacement_chunk_stays_bound_to_the_films_scenes(title):
    """A chunk that ran but cannot be imported is closed and rebuilt alone (`--replace-chunk`). The replacement
    is the film's job like the chunk it replaces: without its scenes no scene would see its pictures, and the
    film would wait for stills nobody can pick. Fails if the replacement's row loses `scenes`."""
    a, b = title.sids
    rows = _chunked(title)
    first, second = rows
    _fill(title, first)
    code, out = run("close", second["job_id"], "--root", title.root, "--units", 1.0, "--reason", "hard stop")
    assert code == 0, out
    code, out = run("job", "stills", "--root", title.root, "--rates", title.rates, "--replace-chunk",
                    second["job_id"])
    assert code == 0, out
    new = next(j for j in cli._jobs(title.rec()) if j["job_id"] == f"{second['job_id']}-r1")
    assert new["scenes"] == [a, b] and new["scene"] is None and cli._job_scenes(new) == [a, b]
    assert _items(new) == _items(second)
    assert [title.state(s)[0] for s in (a, b)] == ["stills_run"] * 2   # the replacement is pending for both
    _fill(title, new)
    assert [title.state(s)[0] for s in (a, b)] == ["stills_pick"] * 2


def test_the_pick_hint_names_the_chunk_that_holds_the_scenes_shots(title):
    """The plan's still shots of a scene sit in whichever chunk they fell in, which is not always the last one
    imported. The state text and orchestrate's owner step name the chunk (and its contact sheets) holding the
    unpicked shot, and a pick on that chunk works. Fails if only the last imported job is named."""
    a, b = title.sids
    first, second = _chunked(title)
    for r in (first, second):
        _fill(title, r)
    c1, c2 = first["job_id"], second["job_id"]
    assert f"{a}-1--c1" in _items(first) and f"{b}-1--c1" in _items(first)   # both scenes' shot 1 is in chunk 1
    from unittest import mock
    from eav import orchestrate
    cfg = title.config()
    # the shot score and the fix round (Tasks 3 and 5) hold the owner's pick until they are done; this test is
    # about the step that opens after them
    with mock.patch.object(orchestrate, "_score_steps", return_value=([], False)), \
            mock.patch.object(orchestrate, "_fix_scan", return_value=([], False)):
        steps = orchestrate.scan(title.root, cfg)
    for sid in (a, b):
        state, text = title.state(sid)
        assert state == "stills_pick" and f"--job {c1} " in text and c2 not in text, text
        step = next(s for s in steps if s.scene == sid and s.state == "stills_pick")
        assert step.paths == [f"stills/{c1}/"], step.paths
    # a pick on the chunk the text names is accepted, scene by scene, and moves the scene on
    for sid in (a, b):
        ch = title.d / f"ch-{sid}.json"
        ch.write_text(json.dumps({f"{sid}-1": 1}))
        code, out = run("pick", "--root", title.root, "--job", c1, "--choices", ch)
        assert code == 0, out
    assert [title.state(s)[0] for s in (a, b)] == ["clips_build"] * 2


def test_a_scene_whose_shots_span_two_chunks_is_told_to_pick_in_each(title):
    """With two still shots in scene b (the plan fixture has one), shot 1 is in chunk 1 and shot 2 in chunk 2: the
    text names each chunk with its own keys, in job order, and the owner step lists both contact-sheet folders."""
    a, b = title.sids
    first, second = _chunked(title)
    for r in (first, second):
        _fill(title, r)
    c1, c2 = first["job_id"], second["job_id"]
    rec = title.rec()
    two = lambda sp: [{"n": 1, "motion": "static"}, {"n": 4, "motion": "static"}]   # b-1 in chunk 1, b-4 in chunk 2
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(cli, "_still_shots", two)
        state, text = cli.scene_state(rec, title.root, 1, b)
        held = cli.stills_pick_jobs(rec, title.root, 1, b)
    assert state == "stills_pick"
    assert [(j["job_id"], keys) for j, keys in held] == [(c1, [f"{b}-1"]), (c2, [f"{b}-4"])]
    assert f"--job {c1} " in text and f"--job {c2} " in text and text.index(c1) < text.index(c2), text
    assert f"for {b}-1; then {cli.PROG} pick" in text
    assert text.endswith(f"for {b}-4"), text


class _FakeColab(_Base):
    """_Base's fake Colab session around a job that is already built (here by the real `job` command)."""

    def __init__(self, row, folder):
        self.weights = folder / "weights"
        self.weights.mkdir(parents=True)
        (self.weights / "w.safetensors").write_bytes(b"w")
        self.drive = folder / "drive"
        self.drive.mkdir()
        shutil.copy(row["inputs_zip"], self.drive / "inputs.zip")
        nb = json.loads(Path(row["notebook"]).read_text())
        self.cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
        GENERATED.clear()


def test_a_chunk_of_a_film_wide_stills_job_runs_imports_and_is_picked_by_the_real_commands(title):
    """The whole owner path on a small film: `job stills --film-wide` -> run chunk 1 in a (fake) Colab session ->
    `eav import <chunk> --from <downloaded folder>` -> each scene is waiting for the other chunk (stills_run) until
    it is imported too -> `pick --job <chunk>` for the scene's keys. Fails if import or pick refuse a film-wide chunk or
    a scene ignores a chunk that does not hold its shots."""
    a, b = title.sids
    first, second = _chunked(title)
    fake = _FakeColab(first, title.d / "colab1")
    g = fake.session()
    assert json.loads((fake.drive / "manifest.json").read_text())["status"] == "COMPLETE"
    assert sorted(p.name for p in fake.drive.glob("*.png")) == sorted(k + ".png" for k in _items(first))
    code, out = run("import", first["job_id"], "--root", title.root, "--from", fake.drive, "--units", 0.5)
    assert code == 0, out
    assert [title.state(s)[0] for s in (a, b)] == ["stills_run"] * 2          # chunk 2 is still to run
    fake2 = _FakeColab(second, title.d / "colab2")
    fake2.session()
    code, out = run("import", second["job_id"], "--root", title.root, "--from", fake2.drive, "--units", 0.5)
    assert code == 0, out
    assert [title.state(s)[0] for s in (a, b)] == ["stills_pick"] * 2
    for sid in (a, b):
        ch = title.d / f"c-{sid}.json"
        ch.write_text(json.dumps({f"{sid}-1": 1}))
        code, out = run("pick", "--root", title.root, "--job", first["job_id"], "--choices", ch)
        assert code == 0, out
    assert [title.state(s)[0] for s in (a, b)] == ["clips_build"] * 2


def test_a_prompt_over_the_t5_limit_in_any_scene_refuses_the_whole_film_job(title):
    """The T5 estimate, the negative-word and style checks run over every scene's items of the film-wide spec, so one
    long prompt in the second scene stops the job naming its key, before anything is reserved."""
    a, b = title.sids
    _ready(title, specs=False)
    _specs(title)
    spec = json.loads((title.root / "specs" / f"{b}.stills.json").read_text())
    spec["items"][1]["prompt"] = "the old judge walks slowly through the long corridor " * 12
    (title.root / "specs" / f"{b}.stills.json").write_text(json.dumps(spec))
    code, out = _job(title, "stills", JOB, "--film-wide", "--candidates", 1)
    assert code == 2 and f"{b}-2" in out and "tokens" in out, out
    assert not cli._jobs(title.rec())
    assert not (title.ledger.is_file() and json.loads(title.ledger.read_text() or "[]")), "nothing was reserved"
    spec["items"][1]["prompt"] = "a quiet room without a lamp"
    (title.root / "specs" / f"{b}.stills.json").write_text(json.dumps(spec))
    code, out = _job(title, "stills", JOB, "--film-wide", "--candidates", 1)
    assert code == 2 and f"{b}-2" in out and "negative word" in out, out


# ---------------------------------------------------------------------------------------- film_clips sessions
def _sessions(t, **spec_extra):
    _clips_ready(t)
    for sid in t.sids:
        f = t.root / "specs" / f"{sid}.film_clips.json"
        f.write_text(json.dumps({**json.loads(f.read_text()), **spec_extra}))
    code, out = _job(t, "film_clips", CLIPS, "--film-wide")
    assert code == 0, out
    return [j for j in cli._jobs(t.rec()) if j["kind"] == "film_clips"]


def _notebook_source(row):
    cells = json.loads(row["notebook"].read_text())["cells"]
    return "\n".join("".join(c["source"]) for c in cells)


def test_film_wide_film_clips_sessions_are_self_contained(title):
    """Each film_clips session of a film-wide job is a notebook that can run alone in one 70-minute Colab session:
    every item has its start image in its own inputs.zip, a continuation's head is in the same session, keys keep
    the scene prefix, the hard stop is the session's forecast (at most 4200 s), and every session binds the
    scenes. Fails if a chain were split from its head or a session's zip lacked a start image."""
    a, b = title.sids
    rows = _sessions(title)
    assert [r["job_id"] for r in rows] == [f"{CLIPS}-1", f"{CLIPS}-2"]
    for r in rows:
        job = cli._job_json(r)
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            names = set(z.namelist())
        keys = [i["key"] for i in job["items"]]
        assert job["scenes"] == [a, b] and "scene" not in job and job["kind"] == "film_clips"
        assert all(i["image"] in names for i in job["items"] if i["image"])
        assert all(i["continue_from"] in keys[:n] for n, i in enumerate(job["items"]) if i["continue_from"])
        assert all(k.startswith((a + "-", b + "-")) for k in keys)
        build = json.loads(r["manifest"].read_text())
        assert build["deadline_seconds"] <= 4200 and f"DEADLINE_SECONDS = {build['deadline_seconds']}" in _notebook_source(r)
    assert sorted(k for r in rows for k in [i["key"] for i in cli._job_json(r)["items"]]) \
        == [f"{a}-2a", f"{a}-2b", f"{b}-2a", f"{b}-2b"]


def test_film_wide_film_clips_that_prefer_an_a100_fall_back_to_an_l4_stop(title):
    """"min_vram_gib": 30 in the scene specs makes the film's sessions A100 jobs with an L4 fallback: the notebook
    carries both hard stops, the L4's within one session, and the Codex prompt asks for the A100 else the L4."""
    rows = _sessions(title, min_vram_gib=30)
    assert rows
    for r in rows:
        build = json.loads(r["manifest"].read_text())
        assert build["min_vram_gib"] == 30 and build["gpu"]["preferred"] == "a100" and build["gpu"]["fallback"] == "l4"
        src = _notebook_source(r)
        stop = {k: int(re.search(rf"^{k} = (\d+)$", src, re.M).group(1)) for k in ("DEADLINE_SECONDS", "FALLBACK_DEADLINE_SECONDS")}
        assert stop["DEADLINE_SECONDS"] == build["deadline_seconds"] and stop["FALLBACK_DEADLINE_SECONDS"] <= 4200
        assert "A100" in src and "L4 fallback" in src
    step = [orchestrate.Step(None, "clips_run", orchestrate.OWNER, "x", None, r["job_id"], "colab") for r in rows]
    jobs = orchestrate._colab_jobs(title.rec(), step)
    text = orchestrate.write_colab_prompt(title.d / "p.md", title.slug, "b1", jobs).read_text()
    assert text.count("**A100 GPU** if it is offered, otherwise **L4 GPU**") == len(rows)


def test_a_film_wide_film_clips_session_is_resumed_with_only_its_missing_clips(title):
    """A session cut short by the hard stop (or an L4 fallback) is continued by `job film_clips --resume <session>
    --from <partial download>`: the resume reserves the rest first and its notebook may make only the missing keys
    of THAT session."""
    rows = _sessions(title)
    first = rows[0]
    keys = [i["key"] for i in cli._job_json(first)["items"]]
    part = title.d / "partial"
    part.mkdir()
    (part / f"{keys[0]}.mp4").write_bytes(b"clip-one")
    (part / "done.json").write_text(json.dumps({keys[0]: hashlib.sha256(b"clip-one").hexdigest()}))
    code, out = run("job", "film_clips", "--root", title.root, "--rates", title.rates, "--resume", first["job_id"],
                    "--from", part)
    assert code == 0, out
    ev = [e for e in title.rec().data["events"] if e["result"] == "resume_reserved"][-1]["detail"]
    assert ev["job_id"] == first["job_id"] and ev["keys"] == keys[1:]
    assert (first["notebook"].parent / "film_clips.resume-1.ipynb").is_file()


def _clips_folder(t, row, folder, skip=()):
    """What a finished film_clips session leaves on Drive for `row`: every clip's three files, every depth map, and the
    manifest the notebook's last cell writes (sha256 of every output, bound to the job's inputs.zip)."""
    folder.mkdir(parents=True)
    job = cli._job_json(row)
    files = {}
    for i in job["items"]:
        for suffix in (".mp4", ".last.png", ".last-depth.png"):
            files[i["key"] + suffix] = (i["key"] + suffix).encode()
    for name in job.get("depth_stills") or {}:
        files[name.rsplit(".", 1)[0] + ".depth.png"] = b"depth"
    for name in skip:
        files.pop(name)
    for name, data in files.items():
        (folder / name).write_bytes(data)
    (folder / "manifest.json").write_text(json.dumps({
        "schema": "earnalism.audiovisual-outputs.v1", "job_id": row["job_id"], "kind": "film_clips",
        "input_zip_sha256": hashlib.sha256(row["inputs_zip"].read_bytes()).hexdigest(), "status": "COMPLETE",
        "model": {"repo": colab_jobs.FILM_REPO}, "packages": {"diffusers": "0.37.0"},
        "outputs": {n: hashlib.sha256(d).hexdigest() for n, d in files.items()}}))
    return folder


def test_every_session_of_a_film_wide_film_clips_job_imports_and_the_scenes_move_on(title):
    """`eav import <session>` of each session of the film's one film_clips job: a folder missing a clip is held
    (exit 4, nothing imported), the complete one files its clips under clips/, and each scene moves to its music once the session
    holding its clips is imported."""
    a, b = title.sids
    first, second = _sessions(title)
    code, out = run("import", first["job_id"], "--root", title.root, "--from",
                    _clips_folder(title, first, title.d / "dl-bad", skip=(f"{a}-2a.mp4",)), "--units", 1.0)
    assert code == 4 and "Import held" in out, out
    assert not (title.root / "film_clips" / first["job_id"]).exists()
    code, out = run("import", first["job_id"], "--root", title.root, "--from",
                    _clips_folder(title, first, title.d / "dl-1"), "--units", 1.0)
    assert code == 0, out
    assert [title.state(s)[0] for s in (a, b)] == ["music_build", "clips_run"]   # a's clips are in; b waits for its session
    code, out = run("import", second["job_id"], "--root", title.root, "--from",
                    _clips_folder(title, second, title.d / "dl-2"), "--units", 1.0)
    assert code == 0, out
    assert [title.state(s)[0] for s in (a, b)] == ["music_build"] * 2
    for r in (first, second):
        for i in cli._job_json(r)["items"]:
            assert (title.root / "film_clips" / r["job_id"] / "clips" / (i["key"] + ".mp4")).is_file()


def test_a_film_clips_fix_job_is_built_after_a_first_pass_split_into_sessions(title):
    """Task 5's fix spec clones a Wan shot's best chain under new keys (<key>r1); the REAL `job film_clips` builds it
    as `<film job>-r1` even when the first pass was cut into sessions `-1`, `-2` (so no job of that exact id exists),
    binds the scenes, and keeps every chain whole in one session. Fails if the fix base is looked for as one job."""
    from eav import shotscore
    a, b = title.sids
    rows = _sessions(title)
    assert len(rows) == 2
    shotscore.write_scene(title.root, a, {f"{a}-2": {
        "key": f"{a}-2", "kind": "film_clips", "job_id": f"{CLIPS}-1", "total": 40, "status": "fail", "verdict": "regenerate",
        "notes": "the giant stands still", "take": f"{a}-2b"}}, film=1)
    path = shotscore.fix_spec(title.root, 1, "film_clips", 1, slug=title.slug)
    assert path.name == "f01.film_clips-r1.json"
    code, out = _job(title, "film_clips", f"{CLIPS}-r1", "--spec", path)
    assert code == 0, out
    fix = [j for j in cli._jobs(title.rec()) if j["job_id"].startswith(f"{CLIPS}-r1")]
    assert len(fix) == 1 and fix[0]["scenes"] == [a] and fix[0]["scene"] is None
    items = cli._job_json(fix[0])["items"]
    assert [i["key"] for i in items] == [f"{a}-2ar1", f"{a}-2br1"] and items[1]["continue_from"] == items[0]["key"]


def test_the_codex_prompt_lists_each_chunk_once_and_never_an_exchange_url(title):
    """The batched Codex prompt of a chunked film-wide stills job holds one section per chunk (its own Drive folder,
    notebook and stop), never copies or names the content of a job folder's exchange.json, and the run-once rule
    stays in. A planted signed URL in a job folder cannot reach the prompt: the writer reads no file of it."""
    rows = _chunked(title)
    secret = "https://acct.r2.cloudflarestorage.com/b/k?X-Amz-Signature=SECRETSIG123"
    for r in rows:
        (r["notebook"].parent / "exchange.json").write_text(json.dumps({"outputs": {"url": secret, "headers": {}}}))
    steps = [orchestrate.Step(None, "stills_run", orchestrate.OWNER, "x", None, r["job_id"], "colab") for r in rows]
    path = orchestrate.write_colab_prompt(title.d / "p.md", title.slug, "b1", orchestrate._colab_jobs(title.rec(), steps))
    text = path.read_text()
    assert "SECRETSIG123" not in text and "X-Amz" not in text and "r2.cloudflarestorage" not in text
    for r in rows:
        assert text.count(f"### {r['job_id']} (stills)") == 1
        assert f"{r['notebook'].parent.name}/" in text
    assert "Run every Colab notebook once only" in text and "`exchange.json`" in text
    assert "**L4 GPU**" in text and "A100" not in text.split("## ")[1]


# ---------------------------------------------------------------------------------------- the notebook itself
class FilmWideStillsNotebook(_Base, unittest.TestCase):
    """The stills notebook of a film-wide job (keys <scene>-<n>--c1, `scenes` in job.json) under a fake Colab
    session: a hard stop leaves an INCOMPLETE manifest that import refuses, a second run makes only the missing
    stills, a tampered or unrecorded file is redone, and the finished folder imports. The notebook never reads a
    scene: it works from the keys, so every scene's stills are made, resumed and imported together."""
    kind, ext = "stills", ".png"
    items = [{"key": f"f01s00{s}-{n}--c1", "prompt": f"a lamp {s}{n}", "seed": 10 * s + n, "width": 64, "height": 64}
             for s in (1, 2) for n in (1, 2)]

    def setUp(self):   # _Base builds from {"items": ...}; a film-wide spec also names the scenes it binds
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.weights = self.root / "weights"
        self.weights.mkdir()
        (self.weights / "w.safetensors").write_bytes(b"w")
        self.record = Record.create(self.root / "rec", "garden-book", {"x": 1})
        self.ledger = Ledger(self.root / "ledger.json")
        out = self.root / "rec" / "jobs"
        out.mkdir()
        spec = {"scenes": ["f01s001", "f01s002"], "items": [
            {"key": i["key"][:-len("--c1")], "prompt": i["prompt"], "seed": i["seed"], "width": 64, "height": 64,
             "candidates": 1, "candidate_files": True} for i in self.items]}
        self.job = colab_jobs.build_job("stills", self.record, spec, self.ledger, RATES, out, month="2026-11")
        self.drive = self.root / "drive"
        self.drive.mkdir()
        shutil.copy(self.job["inputs_zip"], self.drive / "inputs.zip")
        nb = json.loads(Path(self.job["notebook"]).read_text())
        self.cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
        GENERATED.clear()

    def test_the_inputs_name_every_scene_and_every_key(self):
        with zipfile.ZipFile(self.job["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        self.assertEqual(job["scenes"], ["f01s001", "f01s002"])
        self.assertNotIn("scene", job)
        self.assertEqual([i["key"] for i in job["items"]], [i["key"] for i in self.items])
