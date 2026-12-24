"""eav orchestrate: the title coordinator (scene states, owner gates, routing within every cap, journal, outputs).

No test here uses the network or spends anything: the runner is faked, or it runs the real CLI's local commands
(modal-request only writes a request file and the ledger's pending row)."""
import fcntl
import json
import re
import subprocess
import sys
import threading
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

import pytest

from eav import budget, cli, modal_requests, orchestrate, shotplan
from eav.record import Record, sha256_file

from tests.test_cli import SOURCE, run

NOW = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)
DAY, MONTH = "2026-11-29", "2026-11"
GATE_WORDS = ("pick", "review", "--approve", "--accept", "--override-fail", "close", "supersede", "bundle-audio",
              "exchange-stage", "import", "--void-keeps", "modal-run")
RATES = {"stills": {"s_per_step": 3.0, "units_per_hour": 1.94, "steps": 4, "decode_s": 60, "export_s": 30},
         "music": {"s_per_step": 3.0, "units_per_hour": 1.94, "steps": 4, "decode_s": 60, "export_s": 30},
         "modal_month_cap_usd": 42.5, "modal_title_cap_usd": 6}


def _wav(path, seconds=11.5, freq=300):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=f={freq}:d={seconds}:r=24000",
                    "-ac", "1", str(path)], check=True)


class Title:
    """A title root inside a fake checkout (production/audiovisual/<slug>, a .git beside), walked stage by stage
    with the record events and files each real command leaves (no Colab, no Modal)."""

    def __init__(self, d: Path, slug="the-garden", rates=None):
        self.d = Path(d)
        (self.d / ".git").mkdir(parents=True, exist_ok=True)
        self.av = self.d / "production" / "audiovisual"
        self.av.mkdir(parents=True, exist_ok=True)
        self.slug = slug
        self.root = self.av / slug
        self.ledger = self.av / "allowance-ledger.json"
        self.rates = self.av / "rates.json"
        if not self.rates.is_file() or rates is not None:
            self.rates.write_text(json.dumps(rates or RATES), encoding="utf-8")
        src = self.d / f"{slug}.json"
        src.write_text(json.dumps({**SOURCE, "edition_id": f"e-{slug}"}), encoding="utf-8")
        assert run("init", "--pipeline", "legacy", src, "--root", self.root, "--ledger", self.ledger, "--slug", slug)[0] == 0
        assert run("plan", "--root", self.root)[0] == 0
        (self.root / "voice.json").write_text(json.dumps({"model_id": "eleven_v4"}), encoding="utf-8")
        self.fdir = self.root / "film" / "film-01"
        plan = json.loads((self.root / "plan.json").read_text())
        self.scenes = {sc["scene_id"]: sc for sc in plan["plan"]["films"][0]["scenes"]}
        self.sids = list(self.scenes)
        self.n = 0

    def rec(self):
        return Record.load(self.root)

    def state(self, sid):
        return cli.scene_state(self.rec(), self.root, 1, sid)

    def config(self, **kw):
        logo, end = self.d / "logo.png", self.d / "end.png"
        logo.write_bytes(b"png")
        end.write_bytes(b"png")
        cfg = {"rates": "../rates.json", "title": "The Garden", "author": "An Author", "logo": str(logo),
               "end_card": str(end), "burn": False, "parallel": 2, **kw}
        (self.root / "orchestrate.json").write_text(json.dumps(cfg), encoding="utf-8")
        return orchestrate.load_config(self.root)

    # --- stages ---------------------------------------------------------------------------------------------
    def voice(self, sid):
        _wav(self.fdir / "voice" / f"{sid}.wav")

    def timing(self, sid):
        p = cli._timing_path(self.fdir, sid)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"timing": self._clauses(sid), "length_s": 11.5}), encoding="utf-8")

    def _clauses(self, sid):
        text = self.scenes[sid]["text"]
        clauses = [c.strip() for c in re.split(r"(?<=[.])\s+|\n\n", text) if c.strip()]
        k = len(clauses)
        spans = [(i * 5.5 / (k - 1) + (0.3 if i else 0.0), (i + 1) * 5.5 / (k - 1)) for i in range(k - 1)]
        spans += [(6.2, 11.5)]
        return [{"start": round(a, 3), "end": round(b, 3), "text": t} for (a, b), t in zip(spans, clauses)]

    def paper_edit(self, sid, wan=True):
        timing = self._clauses(sid)
        k = len(timing)

        def shot(b, tr, **kw):
            return {"beats": b, "subject": "a room", "framing": "wide", "motion": "static", "layer": "present",
                    "transition_in": tr, "bible_refs": [], "sound": {"sfx": [], "music": None}, **kw}
        inp = {"spine": "s", "fidelity": "f", "motifs": ["m"], "timing": timing, "peak": {"shot": 2, "at": 9.0},
               "shots": [shot([0, k - 2], "cut"), shot([k - 1, k - 1], "dissolve", plants=[1])]}
        if wan:
            inp["shots"][1].update(motion="wan", wan_res="1280x704")
        paths = shotplan.paths(self.fdir, sid)
        paths["dir"].mkdir(parents=True, exist_ok=True)
        paths["input"].write_text(json.dumps(inp), encoding="utf-8")
        self._inp = inp

    def approve(self, sid):
        paths = shotplan.paths(self.fdir, sid)
        inp = json.loads(paths["input"].read_text())
        sp = shotplan.plan({**inp, "scene_id": sid, "text": self.scenes[sid]["text"]}, inp["timing"],
                           {"characters": {}})
        shotplan.write(self.fdir, shotplan.approve(sp, "claude", "reviewer",
                                                   input_sha256=shotplan.input_sha256(paths["input"])))

    def job(self, kind, sid, job_id=None, imported=False, items=None, files=None, orchestrated=True, scenes=None):
        """A built job as the record sees it (and its open reservation on the ledger); imported if asked. By default
        built by orchestrate (its journal holds the `job ... --job-id <id>` step, exit 0); orchestrated=False is a job
        the operator built by hand (I-A: never routed). `scenes` makes it a film-wide job: its row lists those scenes
        and has no "scene" (Task 2)."""
        rec = self.rec()
        self.n += 1
        job_id = job_id or f"{self.slug}-{kind.replace('_', '-')}-{sid}"   # orchestrate's own id form (I1)
        jdir = self.root / "jobs" / job_id
        jdir.mkdir(parents=True)
        with zipfile.ZipFile(jdir / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps({"kind": kind, "job_id": job_id, "items": items or []}))
        (jdir / "build-manifest.json").write_text(json.dumps({
            "job_id": job_id, "kind": kind, "inputs_sha256": sha256_file(jdir / "inputs.zip"),
            "drive_dir": f"/content/drive/MyDrive/earnalism-audiovisual/{self.slug}/{job_id}",
            "deadline_seconds": 1200, "gpu": {"preferred": "a100" if kind == "film_clips" else "l4",
                                              "fallback": "l4" if kind == "film_clips" else None}}))
        (jdir / f"{kind}.ipynb").write_text("{}")
        rec.add_artifact("colab_job", jdir / f"{kind}.ipynb", {
            "job_id": job_id, "job_kind": kind, "forecast_units": 0.5, "month": MONTH,
            "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
        rec.event("cli", "job_target", {"job_id": job_id, "target": "film-01", "kind": kind,
                                        **({"scenes": list(scenes)} if scenes else {"scene": sid})})
        budget.Ledger(self.ledger).reserve(self.slug, MONTH, 0.5, job_id, edition_id=f"e-{self.slug}")
        if orchestrated:
            rec.event("orchestrate", "step_finished", {
                "run_id": "builder", "scene": None if scenes else sid, "state": f"{kind}_build", "exit": 0, "month": MONTH,
                "argv": ["job", kind, "--root", str(self.root), "--film", "1", "--job-id", job_id]})
        out = self.root / kind / job_id
        out.mkdir(parents=True)
        if files:
            files(out)
        if imported:
            self.imported(job_id)
        return job_id

    def imported(self, job_id):
        self.rec().event("import", "accepted", {"job_id": job_id})

    def stills(self, sid, imported=True):
        def files(out):
            for c in (1, 2):
                (out / f"{sid}-1--c{c}.png").write_bytes(b"still%d" % c)
        return self.job("stills", sid, imported=imported, files=files)

    def pick(self, sid, job_id):
        choices = self.d / f"choices-{sid}.json"
        choices.write_text(json.dumps({f"{sid}-1": 2}))
        code, out = run("pick", "--root", self.root, "--job", job_id, "--choices", choices)
        assert code == 0, out

    def clips(self, sid):
        return self.job("film_clips", sid, imported=True, items=[{"key": f"{sid}-2a", "shot": 2}])

    def music(self, sid, imported=True):
        return self.job("music", sid, imported=imported)

    def mix(self, sid, keep=None):
        audio = self.fdir / "audio"
        _wav(audio / f"{sid}.mix.wav", freq=440 + self.n)
        self.n += 1
        (audio / f"{sid}.mix.json").write_text(json.dumps({"scene": sid, "stems_job": f"music-{sid}",
                                                           "keep": keep or []}))

    def scene_film(self, sid, payload=b"film"):
        out = self.fdir / f"film-01-{sid}.mp4"
        out.write_bytes(payload + str(time.time()).encode())
        rec = self.rec()
        rec.add_artifact("scene_film", out, {"target": "film-01", "scene": sid, "mode": "shots", "scenes": [sid]})
        rec.event("film", "scene_assembled", {"target": "film-01", "scene": sid, "duration": 11.5, "mode": "shots"})
        return out

    def qc(self, failed=()):
        self.rec().event("qc", "fail" if failed else "pass", {"failed": list(failed)})

    def to_owner_review(self, sid):
        self.voice(sid)
        self.timing(sid)
        self.paper_edit(sid)
        self.approve(sid)
        self.pick(sid, self.stills(sid))
        self.clips(sid)
        self.music(sid)
        self.mix(sid)
        film = self.scene_film(sid)
        self.qc()
        return film


@pytest.fixture
def title(tmp_path):
    return Title(tmp_path)


REAL_ESTIMATE = {"test_film_hold_fails_closed", "test_film_fitting_at_start_is_not_held_after_its_own_spend",
                 "test_incomplete_film_is_an_operator_wait_not_a_cap", "test_estimate_uses_orchestrate_config_candidates",
                 "test_estimate_jobs_equal_built_ids"}


@pytest.fixture(autouse=True)
def _priced_film(request):
    """The film-estimate hold fails closed (fix round 3): a film it cannot price builds nothing. Tests of other flow
    give the film a priced, in-cap estimate; the tests named in REAL_ESTIMATE see the real one."""
    if request.node.name in REAL_ESTIMATE:
        yield
        return
    with mock.patch.object(cli, "_film_estimate",   # an estimate of the real shape at US$0.00
                           side_effect=lambda rec, i, rates, *a, **k: {
                               **cli.filmestimate.estimate({}, rates, 3), "film": i, "scenes": 0, "infeasible": [],
                               "wan_limit": 1}):
        yield


class FakeRunner:
    """Records every argv; returns the code `codes` gives for its command (default 0)."""

    def __init__(self, codes=None, effect=None):
        self.calls, self.codes, self.effect = [], codes or {}, effect
        self.lock = threading.Lock()

    def __call__(self, argv):
        with self.lock:
            self.calls.append(list(argv))
        if self.effect:
            self.effect(argv)
        return self.codes.get(argv[0], 0), ""


# ------------------------------------------------------------------------------------------------- states
def test_states_follow_the_flow_and_scene_next_text_is_unchanged(title):
    sid = title.sids[0]
    seen = []

    def check(expected):
        state, text = title.state(sid)
        assert state == expected, (state, text)
        nxt = cli._scene_next(title.rec(), title.root, 1, sid)
        assert nxt == (text if state in cli.PRE_MIX_STATES else "")
        seen.append(state)

    check("voice")
    title.voice(sid)
    check("timing")
    title.timing(sid)
    check("paper_edit")
    title.paper_edit(sid)
    check("plan_review")
    title.approve(sid)
    check("stills_build")
    job = title.stills(sid, imported=False)
    check("stills_run")
    title.imported(job)
    check("stills_pick")
    title.pick(sid, job)
    check("clips_build")
    clips = title.job("film_clips", sid, items=[{"key": f"{sid}-2a", "shot": 2}])
    check("clips_run")
    title.imported(clips)
    check("music_build")
    music = title.music(sid, imported=False)
    check("music_run")
    title.imported(music)
    check("cue")
    title.mix(sid)
    check("scene_film")
    title.scene_film(sid)
    check("qc")
    title.qc()
    check("owner_review")
    code, out = run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "accept",
                    "--by", "owner", "--notes", "good")
    assert code == 0, out
    check("accepted")
    assert seen[0] == "voice" and seen[-1] == "accepted"


def test_qc_failure_of_the_scene_is_qc_fix(title):
    sid = title.sids[0]
    title.to_owner_review(sid)
    title.qc(failed=[f"film-01/{sid}:identity"])
    state, text = title.state(sid)
    assert state == "qc_fix" and "identity" in text
    title.qc()
    assert title.state(sid)[0] == "owner_review"


def test_review_binds_film_sha(title):
    sid = title.sids[0]
    film = title.to_owner_review(sid)
    code, out = run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "accept",
                    "--by", "owner", "--notes", "ok")
    assert code == 0, out
    ev = [e for e in title.rec().data["events"] if e["stage"] == "review"][-1]
    assert ev["result"] == "scene_reviewed"
    assert ev["detail"]["film_sha256"] == sha256_file(film)
    assert ev["detail"]["verdict"] == "accept" and ev["detail"]["by"] == "owner"
    assert title.state(sid)[0] == "accepted"
    title.scene_film(sid, payload=b"refilmed")       # re-filmed: the earlier verdict is of another cut
    assert title.state(sid)[0] == "qc"
    title.qc()
    assert title.state(sid)[0] == "owner_review"


def test_review_refuses_without_by_or_changes_without_notes(title):
    sid = title.sids[0]
    title.to_owner_review(sid)
    code, out = run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "changes",
                    "--by", "owner", "--notes", " ")
    assert code == 2 and "notes" in out
    code, out = run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "accept",
                    "--by", " ", "--notes", "x")
    assert code == 2
    assert not [e for e in title.rec().data["events"] if e["stage"] == "review"]


def test_changes_verdict_routes_to_operator_then_cue_remix_then_refilm(title):
    sid = title.sids[0]
    title.to_owner_review(sid)
    code, out = run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "changes",
                    "--by", "owner", "--notes", "the music is too loud at the door")
    assert code == 0, out
    state, text = title.state(sid)
    assert state == "owner_changes" and "the music is too loud at the door" in text
    mix_sha = sha256_file(title.fdir / "audio" / f"{sid}.mix.wav")
    title.rec().event("cue", "feedback_recorded", {"scene": sid, "candidate_sha256": mix_sha})
    assert title.state(sid)[0] == "cue"
    title.mix(sid)                                   # the re-mix applied the feedback
    assert title.state(sid)[0] == "scene_film"
    title.scene_film(sid, payload=b"second cut")
    assert title.state(sid)[0] == "qc"


def test_scene_route_reads_the_review(title):
    sid = title.sids[0]
    title.to_owner_review(sid)
    assert f"review --root {title.root} --film 1 --scene {sid}" in cli._scene_route(title.rec(), title.root, sid)
    run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "accept", "--by", "owner",
        "--notes", "fine")
    assert f"Scene {sid} accepted by owner" in cli._scene_route(title.rec(), title.root, sid)


def test_title_rights_gate(title):
    for sid in title.sids:
        title.to_owner_review(sid)
        assert run("review", "--root", title.root, "--film", 1, "--scene", sid, "--verdict", "accept", "--by",
                   "owner", "--notes", "fine")[0] == 0
    cfg = title.config()
    steps = orchestrate.scan(title.root, cfg, now=NOW)
    top = [s for s in steps if s.scene is None]
    assert [(s.state, s.waiting_on) for s in top] == [("bundle", "operator")]
    assert top[0].argv is None
    draft = title.root / "maison" / cli.EVIDENCE_DRAFT
    draft.parent.mkdir(parents=True)
    draft.write_text("{}")
    title.rec().add_artifact("evidence_draft", draft, {})
    top = [s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.scene is None]
    assert [(s.state, s.waiting_on) for s in top] == [("rights_clearance", "owner")]


# ------------------------------------------------------------------------------------------- gates, allowlist
def _owner_states_title(title):
    """Scene 1 at stills_pick, scene 2 at owner_review; plus a plan_review state is covered elsewhere."""
    s1, s2 = title.sids
    title.voice(s1)
    title.timing(s1)
    title.paper_edit(s1)
    title.approve(s1)
    title.stills(s1)
    title.to_owner_review(s2)
    return s1, s2


def test_run_never_calls_a_gate_command(title):
    s1, s2 = _owner_states_title(title)
    cfg = title.config()
    runner = FakeRunner()
    res = orchestrate.run(title.root, cfg, 2, runner=runner, now=lambda: NOW)
    states = {s["scene"]: s["state"] for s in res["waiting"]}
    assert states[s1] == "stills_pick" and states[s2] == "owner_review"
    for argv in runner.calls:
        assert argv[0] in orchestrate.ALLOWED
        assert not set(argv) & set(GATE_WORDS), argv


def test_runner_refuses_non_allowlisted_command():
    started = []
    for argv in (["pick", "--root", "x"], ["review", "--root", "x"], ["plan-shots", "--root", "x", "--approve"],
                 ["plan-shots", "--root", "x", "--allow-wan-over", "2"], ["plan-shots", "--root", "x", "--allow-wan-over=2"],
                 ["cue", "--root", "x", "--void-keeps"], ["modal-run", "j", "--root", "x"],
                 ["modal-request", "j", "--root", "x", "--abandon"], ["qc", "--root", "x", "--accept-film-score", "1"],
                 ["bundle-audio", "--root", "x"], ["import", "j", "--root", "x"]):
        with pytest.raises(ValueError):
            orchestrate._call(argv, lambda a: started.append(a) or (0, ""))
    assert started == []


def test_plan_shots_without_approve_only(title):
    sid = title.sids[0]
    title.voice(sid)
    title.timing(sid)
    title.paper_edit(sid)
    step = next(s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.scene == sid)
    assert step.state == "plan_review" and step.waiting_on == "reviewer"
    assert step.argv[0] == "plan-shots" and "--approve" not in step.argv


def test_build_step_needs_the_operator_spec(title):
    """Every scene is ready but one has no stills spec: ONE operator step (scene None) names it; with every spec the
    film's one job is built (--film-wide, the film's id)."""
    _ready_scenes(title, spec=None)
    first, last = title.sids[0], title.sids[-1]
    for sid in title.sids[:-1]:
        (title.root / "specs").mkdir(exist_ok=True)
        (title.root / "specs" / f"{sid}.stills.json").write_text("{}")
    [step] = [s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.state == "stills_build"]
    assert (step.scene, step.waiting_on, step.argv) == (None, "operator", None)
    assert f"specs/<scene>.stills.json for scene(s) {last}" in step.text and first not in step.text.split(". ")[0]
    spec = title.root / "specs" / f"{last}.stills.json"
    spec.write_text("{}")
    [step] = [s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.state == "stills_build"]
    assert step.scene is None and step.job_id == "the-garden-stills-f01"
    assert step.argv == ["job", "stills", "--root", str(title.root), "--film", "1", "--rates",
                         str(title.rates.resolve()), "--film-wide", "--job-id", "the-garden-stills-f01"]


def test_used_job_id_is_held_never_rN(title):
    """The film's id is used once any attempt of it exists, closed or superseded included: held for the owner."""
    _ready_scenes(title)
    job = title.job("stills", None, job_id="the-garden-stills-f01", scenes=title.sids)
    assert run("supersede", job, "--root", title.root, "--reason", "wrong prompts")[0] == 0
    [step] = [s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.state == "held"]
    assert (step.scene, step.waiting_on, step.argv) == (None, "owner", None)
    assert "a fix id needs the owner" in step.text
    runner = FakeRunner()
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    assert not any(re.search(r"-r\d", a) for argv in runner.calls for a in argv)
    assert not any(argv[0] == "job" for argv in runner.calls)


def test_film_ids_do_not_clash_with_per_scene_ids(title):
    """thakurda-stills-f01s001 (a per-scene job of an older film) does not use the film's id thakurda-stills-f01 (the
    id check is exact, plus -c/-r/-<k> suffixes), and a film-wide id is shaped <slug>-<kind>-fNN."""
    assert orchestrate._film_job_id("thakurda", "stills", 1) == "thakurda-stills-f01"
    assert orchestrate._film_job_id("thakurda", "film_clips", 1) == "thakurda-film-clips-f01"
    assert orchestrate._film_job_id("thakurda", "film_clips", 12) == "thakurda-film-clips-f12"
    assert modal_requests.valid_job_id(orchestrate._film_job_id("thakurda", "film_clips", 1))
    sid = title.sids[0]
    title.job("stills", sid, job_id=f"{title.slug}-stills-{sid}")
    rec, ledger = title.rec(), budget.Ledger(title.ledger)
    film = orchestrate._film_job_id(title.slug, "stills", 1)
    assert not orchestrate._id_used(rec, ledger, film) and orchestrate._id_used(rec, ledger, f"{title.slug}-stills-{sid}")
    for k, suffix in enumerate(("-c1of2", "-r1", "-3")):   # a chunk, a fix and a session of the film's own job
        other = Title(title.d / f"t{k}", slug="the-garden")
        other.job("stills", None, job_id=film + suffix, scenes=[sid])
        assert orchestrate._id_used(other.rec(), budget.Ledger(other.ledger), film), suffix


def test_cue_steps_pick_then_mix_and_stop_at_void_keeps(title):
    sid = title.sids[0]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(sid)
    title.pick(sid, title.stills(sid))
    title.clips(sid)
    music = title.music(sid)
    cfg = title.config()
    step = next(s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.scene == sid)
    assert (step.state, step.waiting_on, step.argv) == ("cue", "operator", None)
    (title.root / "specs").mkdir(exist_ok=True)
    (title.root / "specs" / f"{sid}.cue.json").write_text(json.dumps({"tonic": "D", "fx": f"specs/{sid}.fx.json"}))
    step = next(s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.scene == sid)
    assert step.argv[:8] == ["cue", "--root", str(title.root), "--film", "1", "--scene", sid, "--stems"]
    assert step.argv[8:] == [music, "--pick", "--tonic", "D"]
    (title.root / "music" / music / "cue-pick.json").write_text(json.dumps({"drone": "d", "solo": "s", "phrase": "p"}))
    step = next(s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.scene == sid)
    assert step.argv[8:] == [music, "--fx", str(title.root / "specs" / f"{sid}.fx.json")]
    # an earlier mix carries a KEEP of another narration: the owner decides; --void-keeps is never passed
    title.mix(sid, keep=[{"start_ms": 0, "end_ms": 1000, "bed_sha256": "b" * 64, "voice_sha256": "a" * 64}])
    (title.fdir / "audio" / f"{sid}.mix.wav").unlink()
    step = next(s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.scene == sid)
    assert (step.state, step.waiting_on, step.argv) == ("keeps_decision", "owner", None)
    assert "owner" in step.text


# ---------------------------------------------------------------------------------------------- routing, caps
def _ledger_with_spend(tmp_path, usd):
    """A ledger whose month already holds `usd` of another title's Modal spend."""
    Path(tmp_path).mkdir(parents=True, exist_ok=True)
    led = budget.Ledger(tmp_path / "ledger.json")
    if usd:
        led.record_modal_spend(MONTH, "other-title-job", usd, 100.0, "ok", "2026-11-28T00:00:00+00:00")
    return led


def test_route_modal_when_configured_and_under_cap(tmp_path):
    led = _ledger_with_spend(tmp_path, 10.0)
    compute = {"worst_usd": 5.0, "title": "t", "edition_id": "e"}
    route, why = orchestrate.choose_route("stills", compute, RATES, led, {"modal": True}, MONTH)
    assert route == "modal", why


def test_route_colab_when_unconfigured_or_over_cap(tmp_path):
    compute = {"worst_usd": 3.0, "title": "t", "edition_id": "e"}
    led = _ledger_with_spend(tmp_path, 0)
    assert orchestrate.choose_route("stills", compute, RATES, led, {}, MONTH) == \
        ("colab", orchestrate.NOT_CONFIGURED)
    led = _ledger_with_spend(tmp_path / "a", 40.0)
    route, why = orchestrate.choose_route("stills", compute, RATES, led, {"modal": True}, MONTH)
    assert route == "colab" and "Modal month cap US$42.50" in why
    rates = {k: v for k, v in RATES.items() if k != "modal_month_cap_usd"}
    route, why = orchestrate.choose_route("stills", compute, rates, _ledger_with_spend(tmp_path, 0),
                                          {"modal": True}, MONTH)
    assert route == "colab" and "modal_month_cap_usd" in why
    led = _ledger_with_spend(tmp_path / "b", 0)
    led.bills_path.write_text("not json")
    route, why = orchestrate.choose_route("stills", compute, RATES, led, {"modal": True}, MONTH)
    assert route == "colab" and "bills" in why
    route, why = orchestrate.choose_route("sfx", compute, RATES, _ledger_with_spend(tmp_path, 0), {"modal": True},
                                          MONTH)
    assert route == "colab" and "sfx" in why
    over = {"worst_usd": 6.5, "title": "t", "edition_id": "e"}     # past the US$6 title cap
    route, why = orchestrate.choose_route("stills", over, RATES, _ledger_with_spend(tmp_path, 0), {"modal": True},
                                          MONTH)
    assert route == "colab" and "Modal title cap US$6.00" in why


def _pending_title(title, n_scenes=None):
    """Every scene with a built, unimported stills job."""
    jobs = []
    for sid in title.sids[:n_scenes]:
        for f in (title.voice, title.timing, title.paper_edit, title.approve):
            f(sid)
        jobs.append(title.stills(sid, imported=False))
    return jobs


def test_modal_route_files_a_request_and_never_pushes(title):
    jobs = _pending_title(title)
    runner = FakeRunner()
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        res = orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert sorted(a[1] for a in runner.calls if a[0] == "modal-request") == sorted(jobs)
    for argv in runner.calls:
        assert argv[argv.index("--colab-units") + 1] == "0"
        assert not {"git", "push", "commit"} & set(argv)
    assert res["cap"] is False


def test_job_exit_3_becomes_cap_state(title):
    _ready_scenes(title)
    runner = FakeRunner(codes={"job": 3})
    res = orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    assert res["cap"] is True
    st = next(s for s in res["waiting"] if s["state"] == "cap")
    assert (st["state"], st["waiting_on"], st["scene"]) == ("cap", "owner", None)
    assert sum(1 for a in runner.calls if a[0] == "job") == 1
    # the next run the same month holds it too: never retried past a cap
    runner2 = FakeRunner(codes={"job": 3})
    orchestrate.run(title.root, title.config(), 2, runner=runner2, now=lambda: NOW)
    assert not [a for a in runner2.calls if a[0] == "job"]
    with mock.patch.object(orchestrate, "run", return_value={"ran": [], "waiting": [], "cap": True,
                                                              "summary": None, "colab_prompt": None}):
        code, out = run("orchestrate", "--root", title.root, "--run")
    assert code == 3, out


# modal-request stores each job's inputs.zip in the private R2 media store first (12 Dec 2026, a627115). orchestrate's
# default runner starts `python3 -m eav.cli` in a subprocess, which a mock.patch of this process never reaches: there
# the real opener ran, so this test reached the real private bucket wherever a proxy adds the R2 credential, and
# failed with no row where none does (CI, 15 Dec 2026: "could not be stored in R2"). This runner is the same CLI
# subprocess with tests.test_modal_requests.FakeR2 bound inside it, its objects kept in a folder every CLI process of
# the test shares (a file per key, written atomically), so the two titles still race through real processes and the
# real ledger lock, and nothing leaves the machine.
_FAKE_R2_CLI = """
import os, sys
from collections.abc import MutableMapping
from pathlib import Path
from urllib.parse import quote, unquote
from eav import cli, modal_requests
from tests.test_modal_requests import FakeR2

class DirStore(MutableMapping):
    def __init__(self, d):
        self.d = Path(d)
        self.d.mkdir(parents=True, exist_ok=True)
    def _p(self, key):
        return self.d / quote(key, safe="")
    def __getitem__(self, key):
        try:
            return self._p(key).read_bytes()
        except FileNotFoundError:
            raise KeyError(key) from None
    def __setitem__(self, key, data):
        tmp = self.d / f".{os.getpid()}.tmp"
        tmp.write_bytes(data)
        os.replace(tmp, self._p(key))
    def __delitem__(self, key):
        try:
            self._p(key).unlink()
        except FileNotFoundError:
            raise KeyError(key) from None
    def __iter__(self):
        return iter(sorted(unquote(p.name) for p in self.d.iterdir() if not p.name.startswith(".")))
    def __len__(self):
        return sum(1 for _ in self)

r2 = FakeR2()
r2.store = DirStore(sys.argv[1])
modal_requests.default_opener = lambda: r2
cli._detach_stdin()
sys.exit(cli.main(sys.argv[2:]))
"""


def _cli_with_fake_r2(store):
    """orchestrate.subprocess_runner's CLI subprocess, with the shared on-disk FakeR2 bound in it."""
    def runner(argv):
        p = subprocess.run([sys.executable, "-c", _FAKE_R2_CLI, str(store), *argv], cwd=orchestrate.SOFTWARE_DIR,
                           capture_output=True, text=True)
        return p.returncode, "\n".join((p.stdout + p.stderr).splitlines()[-40:])
    return runner


def test_two_titles_share_ledger_under_cap(tmp_path):
    """Two titles on one ledger, run in two threads through the real CLI (modal-request writes the request and the
    pending row under the ledger lock). The caps allow one job's worst case only: exactly one is requested."""
    spec = lambda sid: json.dumps({"scene": sid, "items": [
        {"key": f"{sid}-1", "prompt": "a quiet room with a lamp", "seed": 1, "candidates": 2}]})
    probe = Title(tmp_path / "probe", "probe")      # the same film-wide build elsewhere: its worst case sets the caps
    _ready_scenes(probe, spec=spec)
    assert run("job", "stills", "--root", probe.root, "--film", 1, "--rates", probe.rates, "--film-wide",
               "--job-id", "probe-stills-f01")[0] == 0
    pjob = cli._jobs(probe.rec())[0]
    worst = cli.modal_run.plan(pjob["notebook"], pjob["inputs_zip"])["worst_usd"]
    a = Title(tmp_path, "garden-a")
    b = Title(tmp_path, "garden-b")
    rates = {**RATES, "modal_month_cap_usd": round(worst * 1.5, 4), "modal_title_cap_usd": round(worst * 1.2, 4)}
    a.rates.write_text(json.dumps(rates))
    for t in (a, b):   # orchestrate builds each title's job itself, with its own <slug>-<kind>-fNN id (Task 2)
        _ready_scenes(t, spec=spec)
    results = {}

    store = tmp_path / "fake-r2"
    runner = _cli_with_fake_r2(store)

    def go(t):
        results[t.slug] = orchestrate.run(t.root, t.config(modal=True), 2, runner=runner, now=lambda: NOW)
    threads = [threading.Thread(target=go, args=(t,)) for t in (a, b)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    led = json.loads(a.ledger.read_text())             # valid JSON
    rows = [r for rec in led if "modal_spend" in rec for r in rec["rows"]]
    assert len(rows) == 1 and rows[0]["status"] == "pending"
    assert sum(r["usd"] for r in rows) <= rates["modal_month_cap_usd"]
    job = next(j for t in (a, b) for j in cli._jobs(t.rec()) if j["job_id"] == rows[0]["job_id"])
    assert rows[0]["usd"] == pytest.approx(orchestrate.forecast_usd(job, rates))   # the route's forecast is the
    # worst case modal-request reserves (modal_run.plan of the built job)
    requested = sorted(p.stem for p in modal_requests.requests_dir(a.root).glob("*.json"))
    assert len(requested) == 1
    stored = [unquote(p.name) for p in store.iterdir() if not p.name.startswith(".")]
    req = modal_requests.read_request(modal_requests.request_path(a.root, requested[0]))
    assert req["inputs"]["key"] in stored, (req["inputs"], stored)   # its inputs.zip went to the fake, not to R2
    built = sorted(j["job_id"] for t in (a, b) for j in cli._jobs(t.rec()))
    assert built == ["garden-a-stills-f01", "garden-b-stills-f01"]   # no collision across titles
    loser = b if rows[0]["job_id"] == f"{a.slug}-stills-f01" else a
    summary = (loser.root / "orchestrate" / f"summary-{DAY}.md").read_text()
    owner = summary.split("## Caps")[0]
    assert f"cap title {loser.slug}-stills-f01" in owner, summary


# ------------------------------------------------------------------------------- parallel, locks, journal, outputs
def test_parallel_limit(title):
    jobs = _pending_title(title)    # five pending jobs: one per scene, and three more of scene 1
    for k in range(3):
        jobs.append(title.job("stills", title.sids[0], job_id=f"{title.slug}-stills-{title.sids[0]}-x{k}"))
    live, peak = [0], [0]
    lock = threading.Lock()

    def effect(argv):
        if argv[0] != "modal-request":
            return
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        time.sleep(0.2)
        with lock:
            live[0] -= 1
    runner = FakeRunner(effect=effect)
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert peak[0] == 2
    assert sum(1 for a in runner.calls if a[0] == "modal-request") == 5
    for bad in ("0", "5"):
        code, out = run("orchestrate", "--root", title.root, "--parallel", bad)
        assert code == 2, out


def test_parallel_limit_counts_open_requests(title):
    """At most N Modal jobs in flight: a request already open counts against N."""
    jobs = _pending_title(title)
    jobs.append(title.job("stills", title.sids[0], job_id=f"{title.slug}-stills-{title.sids[0]}-x1"))

    def effect(argv):   # what modal-request leaves: an open request file
        if argv[0] == "modal-request":
            modal_requests.write_request(modal_requests.request_path(title.root, argv[1]), {
                "schema": modal_requests.SCHEMA, "job_id": argv[1], "status": "requested",
                "title_root": f"production/audiovisual/{title.slug}"})
    runner = FakeRunner(effect=effect)
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        res = orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert sum(1 for a in runner.calls if a[0] == "modal-request") == 2
    summary = Path(res["summary"]).read_text()
    assert "commit and push these on the integration line to run them" in summary


def test_second_orchestrator_on_same_root_refused(title):
    with open(title.root / orchestrate.LOCK_NAME, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        code, out = run("orchestrate", "--root", title.root, "--run")
    assert code == 2, out
    assert "another orchestrate holds" in out


def test_interrupted_step_is_rerun_once_with_same_argv(title):
    jobs = _pending_title(title, 1)
    argv = ["modal-request", jobs[0], "--root", str(title.root), "--colab-units", "0", "--rates",
            str(title.rates.resolve())]
    title.rec().event("orchestrate", "step_started", {"run_id": "dead", "scene": title.sids[0], "state": "stills_run",
                                                      "argv": argv})
    runner = FakeRunner(effect=_writes_request(title))
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert runner.calls == [argv]
    started = [e["detail"] for e in title.rec().data["events"] if e["result"] == "step_started"]
    assert started[-1]["rerun_of"] == "dead"
    runner2 = FakeRunner()
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner2, now=lambda: NOW)
    assert runner2.calls == []                       # the request is open now: nothing to rerun


def _writes_request(title):
    def effect(argv):   # what modal-request leaves: an open request file
        if argv[0] == "modal-request":
            modal_requests.write_request(modal_requests.request_path(title.root, argv[1]), {
                "schema": modal_requests.SCHEMA, "job_id": argv[1], "status": "requested",
                "title_root": f"production/audiovisual/{title.slug}"})
    return effect


def _crash(title, argv, run_id, scene=None, state="x"):
    title.rec().event("orchestrate", "step_started", {"run_id": run_id, "scene": scene or title.sids[0],
                                                      "state": state, "argv": argv,
                                                      **({"rerun_of": "dead"} if run_id != "dead" else {})})


def test_interrupted_rerun_that_crashes_again_is_an_error_for_the_owner(title):
    """I2: rerun at most once in total, keyed on the step (scene + argv): a crashed rerun is never run a third time."""
    jobs = _pending_title(title, 1)
    argv = ["modal-request", jobs[0], "--root", str(title.root), "--colab-units", "0", "--rates",
            str(title.rates.resolve())]
    _crash(title, argv, "dead", state="stills_run")
    _crash(title, argv, "rerun-1", state="stills_run")     # its rerun was interrupted too
    runner = FakeRunner()
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        res = orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert runner.calls == []
    st = next(s for s in res["waiting"] if s["scene"] == title.sids[0])
    assert (st["state"], st["waiting_on"]) == ("error", "owner") and "interrupted twice" in st["text"]


def test_interrupted_step_is_revalidated_against_the_current_scan(title):
    """I2: a crashed step is rerun only when the scan still yields it: a cap hold, an owner gate or a changed state
    drops it."""
    sid = title.sids[0]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(sid)
    (title.root / "specs").mkdir(exist_ok=True)
    (title.root / "specs" / f"{sid}.stills.json").write_text("{}")
    job = ["job", "stills", "--root", str(title.root), "--film", "1", "--rates", str(title.rates.resolve()),
           "--spec", str(title.root / "specs" / f"{sid}.stills.json"), "--job-id", f"the-garden-stills-{sid}"]
    title.rec().event("orchestrate", "step_finished", {"run_id": "old", "scene": sid, "state": "stills_build",
                                                       "argv": job, "exit": 3, "month": MONTH})   # a cap hold
    _crash(title, job, "dead", state="stills_build")
    runner = FakeRunner()
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    assert job not in runner.calls
    # a film over a scene the owner reviewed is never rerun
    s2 = title.sids[1]
    title.to_owner_review(s2)
    assert run("review", "--root", title.root, "--film", 1, "--scene", s2, "--verdict", "accept", "--by", "owner",
               "--notes", "fine")[0] == 0
    cfg = title.config()
    film = ["film", "--root", str(title.root), "--film", "1", "--scene", s2, "--shots", "--logo", cfg["logo"],
            "--end-card", cfg["end_card"], "--title", "The Garden", "--author", "An Author"]
    _crash(title, film, "dead2", scene=s2, state="scene_film")
    runner = FakeRunner()
    orchestrate.run(title.root, cfg, 2, runner=runner, now=lambda: NOW)
    assert not [a for a in runner.calls if a[0] == "film"]


def test_rerun_respects_the_parallel_limit(title):
    """I2: interrupted modal-requests go through the same slot accounting as any other."""
    jobs = _pending_title(title)
    jobs.append(title.job("stills", title.sids[0], job_id=f"{title.slug}-stills-{title.sids[0]}-x1"))
    for j in jobs:
        _crash(title, ["modal-request", j, "--root", str(title.root), "--colab-units", "0", "--rates",
                       str(title.rates.resolve())], "dead-" + j, state="stills_run")
    runner = FakeRunner(effect=_writes_request(title))
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert len(runner.calls) == 2


def test_journal_events(title):
    sid = title.sids[0]
    title.voice(sid)
    runner = FakeRunner(codes={"scene-timing": 2})
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    ev = [e for e in title.rec().data["events"] if e["stage"] == "orchestrate"]
    assert ev[0]["result"] == "run_started" and ev[-1]["result"] == "run_finished"
    run_id = ev[0]["detail"]["run_id"]
    assert ev[0]["detail"]["parallel"] == 2 and len(ev[0]["detail"]["config_sha256"]) == 64
    started = [e["detail"] for e in ev if e["result"] == "step_started"]
    finished = [e["detail"] for e in ev if e["result"] == "step_finished"]
    assert [d["argv"] for d in started] == [d["argv"] for d in finished] == runner.calls
    assert all(d["run_id"] == run_id for d in started + finished)
    assert finished[0]["exit"] == 2
    assert started[0]["argv"][0] == "scene-timing"


def test_colab_batch_prompt_one_file_per_batch(tmp_path):
    """N1: each run that queues jobs writes its own new prompt file (named by its batch id, holding that batch's
    jobs only); a later run never rewrites it."""
    a, b = Title(tmp_path, "garden-a"), Title(tmp_path, "garden-b")
    ja, jb = _pending_title(a, 1), _pending_title(b, 1)
    exchange = a.root / "jobs" / ja[0] / "exchange.json"
    exchange.write_text(json.dumps({"put": "https://r2.example/x?X-Amz-Signature=abc&Signature=def"}))
    for t in (a, b):
        orchestrate.run(t.root, t.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    (qa,), (qb,) = _queued(a), _queued(b)
    assert qa[2] != qb[2] and qa[2].parent == a.av / "codex-prompts"
    assert re.fullmatch(r"owner-colab-batch-2026-11-29-100000-garden-a-\d+\.md", qa[2].name)
    text = qa[2].read_text()
    heads = lambda t: [ln for ln in t.splitlines() if ln.startswith("## ")]
    assert heads(text) == ["## garden-a"] and jb[0] not in text
    assert ja[0] in text and qa[1] in text and "RUN = True" in text
    assert "X-Amz-" not in text and "Signature=" not in text and "exchange.json\" contents" not in text
    assert "r2.example" not in text
    assert set(re.findall(r"https://[^/\s)`]+", text)) <= {"https://colab.research.google.com"}
    assert "A100" in text or "L4" in text
    before = {p.name: p.read_bytes() for p in (a.av / "codex-prompts").glob("*.md")}
    orchestrate.run(a.root, a.config(), 2, runner=FakeRunner(), now=lambda: NOW)   # nothing new to queue
    assert {p.name: p.read_bytes() for p in (a.av / "codex-prompts").glob("*.md")} == before
    ev = [e for e in a.rec().data["events"] if e["result"] == "colab_queued"]
    assert [e["detail"]["job_id"] for e in ev] == ja       # queued once; a Colab job never moves to Modal after
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        runner = FakeRunner()
        orchestrate.run(a.root, a.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert not [x for x in runner.calls if x[0] == "modal-request"]


def test_daily_summary_lists_owner_waits_and_caps(title):
    s1, s2 = _owner_states_title(title)
    runner = FakeRunner()
    res = orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    path = title.root / "orchestrate" / f"summary-{DAY}.md"
    assert Path(res["summary"]) == path
    text = path.read_text()
    assert len(text.splitlines()) <= 30
    assert "Waiting on the owner" in text
    job = cli._jobs(title.rec())[0]["job_id"]
    assert f"stills/{job}" in text
    assert f"film/film-01/film-01-{s2}.mp4" in text
    assert re.search(r"Colab CU this month: [\d.]+ of 100", text)
    assert re.search(r"title CU: [\d.]+ of 60", text)
    assert re.search(r"Modal US\$: [\d.]+ of 42\.50", text)


def test_status_mode_runs_nothing(title):
    s1, s2 = _owner_states_title(title)
    title.config()
    with mock.patch.object(orchestrate, "subprocess_runner", side_effect=AssertionError("ran")) as r:
        code, out = run("orchestrate", "--root", title.root)
    assert code == 0, out
    assert r.call_count == 0
    lines = [ln for ln in out.splitlines() if ln.startswith(("f01s", "title"))]
    assert [ln.split()[0] for ln in lines[:2]] == [s1, s2]
    assert list((title.root / "orchestrate").glob("summary-*.md"))
    assert not [e for e in title.rec().data["events"] if e["stage"] == "orchestrate"
                and e["detail"].get("run_id") != "builder"]   # only the fixture's own build journal


def test_modal_needs_a_workflow_title_root(title, tmp_path):
    """"modal": true alone is not enough: the workflow accepts only production/audiovisual/<slug> of the checkout."""
    assert orchestrate._workflow_root(title.root)
    assert not orchestrate._workflow_root(tmp_path / "elsewhere")
    _pending_title(title, 1)
    with mock.patch.object(orchestrate, "_workflow_root", return_value=False):
        steps = orchestrate.scan(title.root, title.config(modal=True), now=NOW)
    step = next(s for s in steps if s.scene == title.sids[0])
    assert (step.route, step.why) == ("colab", orchestrate.NOT_CONFIGURED)


def test_a_colab_job_is_in_one_batch_prompt_only_across_days(title):
    """C1: two days of runs: the job is in the first batch's prompt only; the second day's summary points at it."""
    jobs = _pending_title(title, 1)
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    ((jid, batch, first),) = _queued(title)
    assert jobs[0] in first.read_text()
    later = datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: later)
    assert [p for p in (title.av / "codex-prompts").glob("*.md")] == [first]   # no second prompt
    summary = Path(res["summary"]).read_text()
    assert f"Colab batch {first.relative_to(title.d).as_posix()} handed over" in summary
    step = next(s for s in res["steps"] if s.job_id == jobs[0])
    assert "Do not hand it over again" in step.text
    ev = [e["detail"] for e in title.rec().data["events"] if e["result"] == "colab_queued"]
    assert [(d["job_id"], d["day"]) for d in ev] == [(jobs[0], DAY)]


def test_a_second_run_the_same_day_writes_a_new_prompt_and_leaves_the_first(title):
    """N1: run 1 queues job A; run 2 the same day queues job B: B lands in a new file, A's file stays byte-identical
    and never names B (so A is never handed over twice)."""
    a = _pending_title(title, 1)[0]
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    ((_, _, first),) = _queued(title)
    snapshot = first.read_bytes()
    s2 = title.sids[1]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(s2)
    b = title.stills(s2, imported=False)
    later = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: later)
    q = _queued(title)
    assert [x[0] for x in q] == [a, b] and q[0][2] == first and q[1][2] != first
    assert first.read_bytes() == snapshot
    second = q[1][2].read_text()
    assert b in second and a not in second


def test_a_missing_prompt_is_rewritten_under_its_batch_on_a_later_day(title):
    """N2: a crash between colab_queued and the prompt write, repaired on a later day: the file comes back under
    the recorded name with the recorded batch's jobs only; an existing file is left alone."""
    a = _pending_title(title, 1)[0]
    with mock.patch.object(orchestrate, "write_colab_prompt", side_effect=OSError("disk full")):
        with pytest.raises(OSError):
            orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    ((_, batch, path),) = _queued(title)
    assert not path.exists()
    s2 = title.sids[1]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(s2)
    b = title.stills(s2, imported=False)
    later = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: later)
    text = path.read_text()
    assert a in text and b not in text and batch in text
    snapshot = path.read_bytes()
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: later)
    assert path.read_bytes() == snapshot


def test_colab_queued_is_journalled_before_the_prompt(title):
    """I3: a crash between the journal and the prompt leaves the job Colab-only; the next run writes the prompt."""
    jobs = _pending_title(title, 1)
    with mock.patch.object(orchestrate, "write_colab_prompt", side_effect=OSError("disk full")):
        with pytest.raises(OSError):
            orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    assert [e["detail"]["job_id"] for e in title.rec().data["events"] if e["result"] == "colab_queued"] == jobs
    runner = FakeRunner()
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert not [a for a in runner.calls if a[0] == "modal-request"]
    assert jobs[0] in _queued(title)[0][2].read_text()


def test_summary_says_what_to_copy_to_drive(title):
    """I4: the operator line names the notebook, the inputs.zip and the Drive folder of each queued job."""
    jobs = _pending_title(title, 1)
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    text = Path(res["summary"]).read_text()
    op = text.split("## Waiting on the operator")[1].split("## Caps")[0]
    assert f"jobs/{jobs[0]}/stills.ipynb" in op and f"jobs/{jobs[0]}/inputs.zip" in op
    assert f"earnalism-audiovisual/{title.slug}/{jobs[0]}/" in op
    prompt = _queued(title)[0][2].read_text()
    assert "stop and report" in prompt


def test_slug_ids_keep_the_fix_rule_and_the_rerun_guard(title):
    """I1: <slug>-<kind>-<scene> is a first attempt ("-r1 means a fix"), and the re-run guard refuses it once used."""
    jid = orchestrate._job_id(title.slug, "film_clips", "f01s001")
    assert jid == "the-garden-film-clips-f01s001" and modal_requests.valid_job_id(jid)
    assert budget.fix_lineage(jid) is None
    cli._require_fix_base(title.rec(), budget.Ledger(title.ledger), jid)    # no earlier attempt is needed
    with pytest.raises(cli.Stop):
        cli._require_fix_base(title.rec(), budget.Ledger(title.ledger), jid + "-r1")   # a fix needs its base
    sid = title.sids[0]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(sid)
    (title.root / "specs").mkdir(exist_ok=True)
    (title.root / "specs" / f"{sid}.stills.json").write_text("{}")
    job = title.stills(sid, imported=False)
    title.imported(job)
    with pytest.raises(cli.Stop):
        cli._refuse_done(title.rec(), budget.Ledger(title.ledger), job, "stills")


def test_cap_hold_in_a_later_run_still_exits_3(title):
    """Minor: a run that only shows a held cap still reports cap (exit 3)."""
    _ready_scenes(title)
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(codes={"job": 3}), now=lambda: NOW)
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    assert res["cap"] is True


def _queued(title):
    """[(job_id, batch, the prompt file)] from the title's colab_queued events."""
    return [(e["detail"]["job_id"], e["detail"]["batch"], title.d / e["detail"]["prompt"])
            for e in title.rec().data["events"] if e["result"] == "colab_queued"]


def test_a_closed_legacy_id_holds_the_scene_for_the_owner(title):
    """N3: a legacy bare id (stills-f01s001) closed by the owner holds the scene: the owner names the fix id; no
    fresh <slug> build skips that decision. A legacy -rN id holds it too."""
    sid = title.sids[0]
    _ready_scenes(title)
    legacy = title.job("stills", sid, job_id=f"stills-{sid}")
    assert run("close", legacy, "--root", title.root, "--units", 0.2, "--reason", "lost download")[0] == 0
    step = next(s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.scene == sid)
    assert (step.state, step.waiting_on, step.argv) == ("held", "owner", None)
    assert f"stills-{sid}" in step.text
    runner = FakeRunner()
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    assert not [a for a in runner.calls if a[0] == "job"]
    assert orchestrate._legacy_ids_used(title.rec(), budget.Ledger(title.ledger), title.slug, "stills", sid)
    assert not orchestrate._legacy_ids_used(title.rec(), budget.Ledger(title.ledger), title.slug, "music", sid)
    other = title.sids[1]
    title.job("music", other, job_id=f"music-{other}-r2")      # a legacy fix id, ledger and record
    assert orchestrate._legacy_ids_used(title.rec(), budget.Ledger(title.ledger), title.slug, "music", other)


# ------------------------------------------------------------------------------------------------ final fix wave
def test_a_hand_built_fix_job_is_never_routed(title):
    """I-A: only a job whose `job` build orchestrate journalled is routed. A hand-built -rN job of the scene (it may
    already be in a manual Colab batch) is the operator's: no modal-request, no Colab prompt."""
    sid = title.sids[0]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(sid)
    fix = title.job("stills", sid, job_id=f"{title.slug}-stills-{sid}-r1", orchestrated=False)
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        steps = [s for s in orchestrate.scan(title.root, title.config(modal=True), now=NOW) if s.scene == sid]
        assert [(s.state, s.waiting_on, s.argv, s.route) for s in steps] == [("held", "operator", None, None)]
        assert steps[0].job_id == fix
        assert f"held: job {fix} was built outside orchestrate; import, close or supersede it yourself" in steps[0].text
        runner = FakeRunner()
        res = orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert not [a for a in runner.calls if a[0] == "modal-request"]
    assert not [e for e in title.rec().data["events"] if e["result"] == "colab_queued"]
    assert res["colab_prompt"] is None and not (title.av / "codex-prompts").exists()
    op = Path(res["summary"]).read_text().split("## Waiting on the operator")[1]
    assert fix in op and "built outside orchestrate" in op


def test_an_orchestrated_build_beside_a_hand_built_job_is_still_routed(title):
    """I-A: the hand-built job is held; the job orchestrate built in the same scene is routed as before."""
    sid = title.sids[0]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(sid)
    own = title.stills(sid, imported=False)
    hand = title.job("stills", sid, job_id=f"{title.slug}-stills-{sid}-x1", orchestrated=False)
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        runner = FakeRunner()
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert [a[1] for a in runner.calls if a[0] == "modal-request"] == [own]
    assert hand not in json.dumps(runner.calls)


def test_run_reminds_to_push_the_ledger_after_reserving_colab_cu(title):
    """I-B: Colab bookings through orchestrate happen in one checkout at a time; a run that reserved Colab CU (a
    `job` build that exited 0) says so in one line."""
    sid = title.sids[0]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(sid)
    (title.root / "specs").mkdir(exist_ok=True)
    (title.root / "specs" / f"{sid}.stills.json").write_text("{}")
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(codes={"job": 3}), now=lambda: NOW)
    assert res["colab_reserved"] is False                                    # a cap stopped it: nothing reserved
    s2 = title.sids[1]
    for f in (title.voice, title.timing, title.paper_edit, title.approve):
        f(s2)
    (title.root / "specs" / f"{s2}.stills.json").write_text("{}")
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    assert res["colab_reserved"] is True
    for reserved in (True, False):
        with mock.patch.object(orchestrate, "run", return_value={"ran": [], "waiting": [], "cap": False,
                                                                  "summary": "s.md", "colab_prompt": None,
                                                                  "colab_reserved": reserved}):
            code, out = run("orchestrate", "--root", title.root, "--run")
        assert code == 0, out
        assert (orchestrate.LEDGER_REMINDER in out) is reserved, out
    assert "commit and push" in orchestrate.LEDGER_REMINDER and "git pull" in orchestrate.LEDGER_REMINDER
    assert "one checkout at a time" in orchestrate.LEDGER_REMINDER


def test_a_used_prompt_that_was_deleted_is_not_written_again(title):
    """I-D: colab_prompt_written is journalled once the batch file exists; a later run never rewrites that file,
    even when the owner deleted or moved it after the Codex run. The waiting line invites no second hand-over."""
    jobs = _pending_title(title, 1)
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    ((_, batch, path),) = _queued(title)
    written = [e["detail"] for e in title.rec().data["events"] if e["result"] == "colab_prompt_written"]
    assert [(d["batch"], d["prompt"]) for d in written] == [(batch, path.relative_to(title.d).as_posix())]
    path.unlink()
    later = datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: later)
    assert not path.exists() and not list((title.av / "codex-prompts").glob("*.md"))
    rel = path.relative_to(title.d).as_posix()
    want = f"Colab batch {rel} handed over; import its results when the Codex run reports back. Do not hand it over again."
    step = next(s for s in res["steps"] if s.job_id == jobs[0])
    assert want in step.text and "waiting for the Codex run" not in step.text
    summary = Path(res["summary"]).read_text()
    assert want in summary and "waiting for the Codex run" not in summary


def test_a_crash_between_the_prompt_and_its_event_still_repairs(title):
    """I-D: the file was written but colab_prompt_written was not journalled: the next run leaves the file as it is
    and journals the event."""
    _pending_title(title, 1)
    real = orchestrate._Journal.event

    def crash(self, result, detail):
        if result == "colab_prompt_written":
            raise OSError("killed")
        return real(self, result, detail)
    with mock.patch.object(orchestrate._Journal, "event", crash):
        with pytest.raises(OSError):
            orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    ((_, batch, path),) = _queued(title)
    snapshot = path.read_bytes()
    assert not [e for e in title.rec().data["events"] if e["result"] == "colab_prompt_written"]
    orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    assert path.read_bytes() == snapshot
    written = [e["detail"]["batch"] for e in title.rec().data["events"] if e["result"] == "colab_prompt_written"]
    assert written == [batch]


def test_abbreviated_refused_flags_are_refused():
    """Minor 3: argparse accepts a unique prefix of a flag, so a prefix of a refused flag is refused too."""
    for bad in ("--allow-wan", "--appro", "--void-k", "--feedb", "--acc", "--overr", "--allow-wan=2"):
        with pytest.raises(ValueError):
            orchestrate.check_argv(["plan-shots", "--root", "r", bad])
    orchestrate.check_argv(["cue", "--root", "r", "--film", "1", "--scene", "s", "--stems", "m", "--fx", "f",
                            "--pick", "--tonic", "D"])
    orchestrate.check_argv(["job", "stills", "--root", "r", "--rates", "x", "--spec", "s", "--job-id", "j"])


def test_a_refused_modal_request_shows_its_error(title):
    """Minor 6: a request the workflow refused shows why."""
    jobs = _pending_title(title, 1)
    modal_requests.write_request(modal_requests.request_path(title.root, jobs[0]), {
        "schema": modal_requests.SCHEMA, "job_id": jobs[0], "status": modal_requests.REFUSED,
        "error": "probe failed: pip install timed out", "title_root": f"production/audiovisual/{title.slug}"})
    step = next(s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.job_id == jobs[0])
    assert step.state == "cap" and "probe failed: pip install timed out" in step.text


def test_summary_says_to_commit_the_prompt_with_the_record(title):
    """Minor 7: Codex reads a prompt only once it is pushed."""
    _pending_title(title, 1)
    res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    ((_, _, path),) = _queued(title)
    op = Path(res["summary"]).read_text().split("## Waiting on the operator")[1].split("## Caps")[0]
    assert f"commit {path.relative_to(title.d).as_posix()} with record.json" in op


# ------------------------------------------------------------------------- the Parler scene voice (owner decision C)
from tests import test_scene_voice_cli as _svc   # noqa: E402  (helpers only; its classes are collected there)


class _SceneVoiceTitle(_svc.unittest.TestCase):
    __test__ = False
    for _n in ("setUp", "init_and_plan", "cast_doc", "write_cast", "job_json", "build", "fake_outputs", "imported",
               "scored", "approve", "scenes", "plan"):
        locals()[_n] = getattr(_svc.SceneVoiceTests, _n)
    del _n

    def runTest(self):
        pass


def test_orchestrate_runs_scene_voice():
    t = _SceneVoiceTitle()
    t.setUp()
    try:
        t.imported()
        t.approve()
        rec = Record.load(t.root)
        sid = t.scenes()[0]["scene_id"]
        [step] = orchestrate._scene_steps(rec, t.root, {}, 1, "film-01", sid, None, None, None, set())
        assert step.state == "voice"
        assert step.argv == ["scene-voice", "narration-x1", "--root", str(t.root), "--film", "1"]
        assert step.waiting_on == ""
        orchestrate.check_argv(step.argv)
        assert "scene-voice" in orchestrate.ALLOWED
    finally:
        t.doCleanups()


# ------------------------------------------------------------------------- Task 8 and 8b (owner, 30 Nov 2026)
def _ready_scenes(title, only=None, spec="{}"):
    """Scenes through voice, timing and an approved paper edit, each with its stills spec (`{}`: orchestrate only
    checks the file exists; `job` reads it). The film's stills job waits until EVERY scene is ready (Task 2)."""
    for sid in only or title.sids:
        for f in (title.voice, title.timing, title.paper_edit, title.approve):
            f(sid)
        if spec is not None:
            path = title.root / "specs" / f"{sid}.stills.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(spec(sid) if callable(spec) else spec)


def _build(steps, kind="stills"):
    """The film's one build step of `kind` (scene None)."""
    [step] = [s for s in steps if s.argv and s.argv[:2] == ["job", kind]]
    assert step.scene is None
    return step


def _stills_ready(title, only_first=False):
    _ready_scenes(title, title.sids[:1] if only_first else None)
    return title.sids[0]


def _est(usd=7.2, cu=6.72, takes=2, **kw):
    """A film estimate of the real shape: the first pass (usd, cu) and the figure with its 25 % reserve (US$9.00 /
    8.40 CU by default)."""
    reserve = {"share": 0.25, "usd": round(0.25 * usd, 4), "cu": round(0.25 * cu, 3)}
    return {"usd": usd, "cu": cu, "reserve": reserve, "figure_usd": round(usd + reserve["usd"], 4),
            "figure_cu": round(cu + reserve["cu"], 3), "takes": takes, "candidates": 3, "film": 1, **kw}


def _decide(title, est, **kw):
    title.rec().event("film_estimate", "owner_decided", {
        "film": 1, "usd": est["usd"], "cu": est["cu"], "figure_usd": est["figure_usd"], "figure_cu": est["figure_cu"],
        "takes": est["takes"], "candidates": est["candidates"], "wan_res": est.get("wan_res"),
        "estimate_sha256": cli.filmestimate.sha256(est), "by": "owner", "quote": "Keep the caps; rest on Colab", **kw})


def test_orchestrate_holds_over_cap_film(title):
    """The film's figure (first pass + the reserve), not its first pass alone, is what passes the cap and what the
    owner decides. Fails if the hold still compares est["usd"]."""
    _stills_ready(title)
    cfg = title.config()
    est = _est(usd=4.4, cu=4.0)   # first pass US$4.40 fits the US$5.34 left; the figure US$5.50 does not
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.66, 5.34)), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        steps = orchestrate.scan(title.root, cfg, now=NOW)
        caps = [s for s in steps if s.state == "cap"]
        assert len(caps) == 1 and caps[0].waiting_on == "owner" and "US$5.50" in caps[0].text, caps
        assert "US$5.34" in caps[0].text and "--record --by" in caps[0].text and "passes the title's remaining" in caps[0].text
        assert "CU of room" in caps[0].text   # the figure's CU against the title's room
        assert not [s for s in steps if s.argv and s.argv[0] == "job"]
        _decide(title, est, estimate_sha256="0" * 64)
        assert [s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.state == "cap"]   # another estimate's sha
        _decide(title, est)
        steps = orchestrate.scan(title.root, cfg, now=NOW)
        assert not [s for s in steps if s.state == "cap"]
        step = _build(steps)
        assert step.state == "stills_build" and step.argv[0] == "job"



def _held(steps):
    return [s for s in steps if s.state in ("cap", "estimate_hold") and s.scene is None]


def test_film_hold_fails_closed(title):
    """Fix round 3 (review I1): any error while estimating or reading the decision holds the film's GPU jobs and
    names the error; a scene without timing leaves the estimate incomplete and holds them too."""
    _stills_ready(title)
    cfg = title.config()
    gone = cli._timing_path(title.fdir, title.sids[-1])   # a scene ready to build whose timing file is gone
    gone.unlink()
    steps = orchestrate.scan(title.root, cfg, now=NOW)
    [hold] = _held(steps)
    assert hold.waiting_on == "operator" and "timing" in hold.text and "incomplete" in hold.text
    assert not [s for s in steps if s.argv and s.argv[0] == "job"]
    # every scene timed, but this fixture's rates.json has no film_clips rate: held, the cause named
    title.timing(title.sids[-1])
    steps = orchestrate.scan(title.root, cfg, now=NOW)
    [hold] = _held(steps)
    assert "film_clips" in hold.text and "could not" in hold.text, hold.text
    assert not [s for s in steps if s.argv and s.argv[0] == "job"]
    # a malformed owner decision is never a pass
    title.rec().event("film_estimate", "owner_decided", {"film": 1, "usd": "lots", "candidates": 3})
    est = _est(usd=7.2, cu=6.72)
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.66, 5.34)), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        [hold] = _held(orchestrate.scan(title.root, cfg, now=NOW))
        assert hold.state == "cap" and "US$9.00" in hold.text   # a malformed decision binds no estimate: held
        assert not [s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.argv and s.argv[0] == "job"]
    # an estimate without a figure (a stale shape) is held too, never read as zero
    with mock.patch.object(cli, "_film_estimate", return_value={"usd": 1.0, "cu": 1.0, "candidates": 3, "film": 1}), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.0, 6.0)):
        [hold] = _held(orchestrate.scan(title.root, cfg, now=NOW))
        assert hold.state == "estimate_hold" and "figure_usd" in hold.text


def test_stills_candidates_from_orchestrate_json(title):
    sid = _stills_ready(title)
    step = _build(orchestrate.scan(title.root, title.config(), now=NOW))
    assert "--candidates" not in step.argv   # the default 3: বিচারক and earlier titles unchanged
    step = _build(orchestrate.scan(title.root, title.config(stills_candidates=2), now=NOW))
    assert step.argv[-2:] == ["--candidates", "2"]
    orchestrate.check_argv(step.argv)


def test_parler_title_defaults_to_one_candidate(title):
    sid = _stills_ready(title)
    assert len(title.sids) > 1
    other = title.root / "film" / "film-02" / "voice"   # a scene-voice manifest (of any film) marks a Parler title
    other.mkdir(parents=True, exist_ok=True)
    (other / "f02s001.scene-voice.json").write_text("{}", encoding="utf-8")
    assert cli.stills_candidates(title.root) == 1
    step = _build(orchestrate.scan(title.root, title.config(), now=NOW))
    assert step.argv[-2:] == ["--candidates", "1"]
    step = _build(orchestrate.scan(title.root, title.config(stills_candidates=3), now=NOW))
    assert step.argv[-2:] == ["--candidates", "3"]   # the title's own key wins


def test_bad_stills_candidates_refused(title):
    title.config()
    path = title.root / "orchestrate.json"
    for bad in (0, 4, True, "1", 1.0):
        path.write_text(json.dumps({**json.loads(path.read_text()), "stills_candidates": bad}), encoding="utf-8")
        code, out = run("orchestrate", "--root", title.root)
        assert code == 2 and "stills_candidates" in out, (bad, out)


def test_film_fitting_at_start_is_not_held_after_its_own_spend(title):
    """Fix round 3 (review I2): the film's figure is compared net of its own spend. An older film with a figure of
    US$5 and US$6 of cap fits at the start; after US$2 of its own stills settle on Modal (film-wide job, imported
    and picked), only US$3 remains to spend against US$4 left, so the film_clips build is still not held. Another
    title's spend does count against what is left."""
    _stills_ready(title)
    cfg = title.config()
    est = _est(usd=4.0, cu=3.2)   # figure US$5.00 / 4.00 CU
    assert est["figure_usd"] == 5.0
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        assert not _held(orchestrate.scan(title.root, cfg, now=NOW))
        film = orchestrate._film_job_id(title.slug, "stills", 1)

        def files(out):
            for sid in title.sids:
                (out / f"{sid}-1--c2.png").write_bytes(b"still2")
        job = title.job("stills", None, job_id=film, scenes=title.sids, imported=True, files=files)
        for sid in title.sids:
            choices = title.d / f"choices-{sid}.json"
            choices.write_text(json.dumps({f"{sid}-1": 2}))
            assert run("pick", "--root", title.root, "--job", job, "--choices", choices)[0] == 0
            (title.root / "specs" / f"{sid}.film_clips.json").write_text("{}")
        led = budget.Ledger(title.ledger)
        led.record_modal_spend(MONTH, job, 2.0, 100.0, "ok", "2026-11-28T00:00:00+00:00")
        assert cli._film_modal_usd(title.rec(), budget.Ledger(title.ledger), "film-01") == 2.0
        steps = orchestrate.scan(title.root, cfg, now=NOW)
        assert not _held(steps), [s.text for s in _held(steps)]
        assert _build(steps, "film_clips").job_id == "the-garden-film-clips-f01"
        led.record_modal_spend(MONTH, "other-title-job", 1.5, 100.0, "ok", "2026-11-28T00:00:00+00:00")
        with mock.patch.object(cli, "_modal_left", return_value=(6.0, 4.5, 1.5)):
            [hold] = _held(orchestrate.scan(title.root, cfg, now=NOW))
            assert hold.waiting_on == "owner" and "US$3.00 still to spend" in hold.text


def _summary(res):
    text = Path(res["summary"]).read_text(encoding="utf-8")
    owner = text.split("## Waiting on the owner")[1].split("## ")[0]
    operator = text.split("## Waiting on the operator")[1].split("## ")[0]
    return owner, operator


def test_incomplete_film_is_an_operator_wait_not_a_cap(title):
    """Final review I1: a film not yet fully timed (or one the estimate cannot price) is the operator's wait: state
    estimate_hold, listed only under the operator, and orchestrate does not report a cap (no exit 3). Only a priced
    figure past the cap without the owner's decision is the owner's cap (exit 3)."""
    _stills_ready(title)
    cli._timing_path(title.fdir, title.sids[-1]).unlink()   # ready to build, but the estimate has no timing for it
    cfg = title.config()
    res = orchestrate.run(title.root, cfg, 2, runner=FakeRunner(), now=lambda: NOW)
    assert res["cap"] is False
    owner, operator = _summary(res)
    assert "no timing" in operator and "no timing" not in owner and "estimate_hold" in operator
    [hold] = _held(orchestrate.scan(title.root, cfg, now=NOW))
    assert (hold.state, hold.waiting_on) == ("estimate_hold", "operator") and "film-estimate" in hold.text
    code, out = run("orchestrate", "--root", title.root)
    assert code == 0, out
    title.timing(title.sids[-1])
    est = _est(usd=7.2, cu=6.72)
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.66, 5.34)), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        res = orchestrate.run(title.root, cfg, 2, runner=FakeRunner(), now=lambda: NOW)
    assert res["cap"] is True
    owner, operator = _summary(res)
    assert "US$9.00" in owner and "US$9.00" not in operator


def test_estimate_uses_orchestrate_config_candidates(title):
    """Final review minor 3: the hold prices the film at the candidate count the build uses, from orchestrate's
    --config file too: a Parler title (default 1) whose config says 3 is priced at 3."""
    sid = _stills_ready(title)
    (title.root / "film" / "film-02" / "voice").mkdir(parents=True)
    (title.root / "film" / "film-02" / "voice" / "f02s001.scene-voice.json").write_text("{}", encoding="utf-8")
    assert cli.stills_candidates(title.root) == 1
    other_cfg = title.d / "other-orchestrate.json"
    title.config()
    cfg_doc = json.loads((title.root / "orchestrate.json").read_text())
    cfg_doc["rates"] = str(title.rates.resolve())
    other_cfg.write_text(json.dumps({**cfg_doc, "stills_candidates": 3}), encoding="utf-8")
    cfg = orchestrate.load_config(title.root, other_cfg)
    seen = []

    def fake(plans, rates, candidates, wan_res, **film):   # film= and slug= (Task 1)
        seen.append(candidates)
        return {**_est(usd=0.0, cu=0.0, candidates=candidates), "jobs": []}
    with mock.patch.object(cli.filmestimate, "estimate", side_effect=fake), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.0, 6.0)):
        steps = orchestrate.scan(title.root, cfg, now=NOW)
    assert seen and set(seen) == {3}, seen
    step = _build(steps)
    assert step.argv[-2:] == ["--candidates", "3"]


def test_hold_reads_the_real_per_title_modal_cap_overrides(tmp_path):
    """PR #91 review M4: the hold against a real modal_title_cap_usd_overrides (rates.json, not mocked; only the film's
    figure is the autouse US$0.00, every scene timed). With US$6.50 of other Modal spend each: atithi (cap US$7, its
    override) is not held; thakurda (cap US$6, the default) is held for the owner."""
    rates = {**RATES, "modal_title_cap_usd": 6.0, "modal_title_cap_usd_overrides": {"atithi": 7.0}}
    titles = {slug: Title(tmp_path, slug=slug, rates=rates) for slug in ("atithi", "thakurda")}
    for slug, t in titles.items():
        _stills_ready(t)
        for other in t.sids[1:]:
            t.timing(other)
        job = t.job("narration", t.sids[0], job_id=f"{slug}-narration")   # spend outside the film's GPU jobs
        budget.Ledger(t.ledger).record_modal_spend(MONTH, job, 6.5, 100.0, "ok", "2026-11-28T00:00:00+00:00")
    left = {}
    for slug, t in titles.items():
        cfg = t.config()
        cap, spent, left[slug] = cli._modal_left(t.rec(), orchestrate._rates(cfg), orchestrate._ledger(t.rec()))
        assert (slug, cap, spent) == (slug, 7.0 if slug == "atithi" else 6.0, 6.5)
        steps = orchestrate.scan(t.root, cfg, now=NOW)
        held = _held(steps)
        if slug == "atithi":
            assert not held and [s for s in steps if s.argv and s.argv[0] == "job"]
        else:
            assert len(held) == 1 and held[0].state == "cap" and held[0].waiting_on == "owner", held[0].text
            assert "US$6.00" in held[0].text, held[0].text


# ------------------------------------------------------------------------------ Task 2: the film-wide shape
def test_orchestrate_builds_one_stills_job_per_film(title):
    """Every scene at stills_build: ONE step (scene None) builds the film's one stills job; no per-scene job step. Fails
    if orchestrate still emits <slug>-stills-<scene> per scene."""
    _ready_scenes(title)
    assert len(title.sids) > 1
    steps = orchestrate.scan(title.root, title.config(), now=NOW)
    builds = [s for s in steps if s.state == "stills_build" and s.argv]
    assert [s.job_id for s in builds] == ["the-garden-stills-f01"] and builds[0].scene is None
    assert not [s for s in steps if s.argv and any(sid in a for sid in title.sids for a in s.argv)]   # no scene id in argv
    runner = FakeRunner()
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    assert [a for a in runner.calls if a[0] == "job"] == [builds[0].argv]   # and it is run once


def test_waits_until_every_scene_is_ready_to_build(title):
    """One scene ready, the other still at its voice: nothing is built, and the ready scene says it waits for the
    film's other scenes. Fails if a build is emitted for the ready scene alone."""
    first = title.sids[0]
    _ready_scenes(title, [first])
    steps = orchestrate.scan(title.root, title.config(), now=NOW)
    assert not [s for s in steps if s.argv and s.argv[0] == "job"]
    [wait] = [s for s in steps if s.scene == first]
    assert wait.state == "stills_build" and wait.argv is None and wait.waiting_on == ""
    assert "waiting for the film's other scenes" in wait.text and title.sids[1] in wait.text
    runner = FakeRunner()
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    assert not [a for a in runner.calls if a[0] == "job"]
    _ready_scenes(title, title.sids[1:])
    assert _build(orchestrate.scan(title.root, title.config(), now=NOW)).job_id == "the-garden-stills-f01"


def test_film_clips_wait_for_every_scenes_picks_then_build_once(title):
    """The film's film_clips job waits while a scene's stills are unpicked and is then built once (<slug>-film-clips-fNN)."""
    a, b = title.sids
    _ready_scenes(title)
    for sid in title.sids:
        (title.root / "specs" / f"{sid}.film_clips.json").write_text("{}")
    title.pick(a, title.stills(a))   # only scene a is picked: scene b is at stills_build
    steps = orchestrate.scan(title.root, title.config(), now=NOW)
    assert not [s for s in steps if s.argv and s.argv[:2] == ["job", "film_clips"]]
    [wait] = [s for s in steps if s.scene == a]
    assert wait.state == "clips_build" and "waiting for the film's other scenes" in wait.text
    title.pick(b, title.stills(b))
    step = _build(orchestrate.scan(title.root, title.config(), now=NOW), "film_clips")
    assert step.job_id == "the-garden-film-clips-f01" and step.state == "clips_build"
    assert step.argv[-3:] == ["--film-wide", "--job-id", "the-garden-film-clips-f01"] and "--candidates" not in step.argv


def test_a_scene_with_nothing_to_build_does_not_hold_the_film(title):
    """A scene that needs no stills job (its stills are picked already) is past the stills stage: the film's stills job
    is still built for the scenes that need it (the film waits only for scenes still AHEAD of the stage)."""
    a, b = title.sids
    _ready_scenes(title)
    title.pick(a, title.stills(a))   # scene a has its picks: it is at clips_build, not stills_build
    assert title.state(a)[0] == "clips_build" and title.state(b)[0] == "stills_build"
    step = _build(orchestrate.scan(title.root, title.config(), now=NOW))
    assert step.job_id == "the-garden-stills-f01" and b in step.text and a not in step.text.split(": ", 1)[1]


def test_no_build_without_owner_decision_even_when_modal_fits(title):
    """D2: an episodic film (film/film-01/episodes.plan.json) builds nothing before the owner's decision on the figure,
    whatever the Modal room; the cap step names the film-estimate command. An older film that fits still builds. Fails
    if the fits-the-cap shortcut also applies to an episodic film."""
    _ready_scenes(title)
    cfg = title.config()
    est = _est(usd=1.0, cu=1.0)   # US$1.25 figure: fits the US$6 title cap
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.0, 6.0)), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        assert _build(orchestrate.scan(title.root, cfg, now=NOW)).job_id   # an older film that fits: built
        (title.fdir / "episodes.plan.json").write_text("{}", encoding="utf-8")
        steps = orchestrate.scan(title.root, cfg, now=NOW)
        assert not [s for s in steps if s.state in orchestrate.BUILD and s.argv]
        cap = next(s for s in steps if s.state == "cap")
        assert cap.waiting_on == "owner" and "film-estimate" in cap.text and "--record --by" in cap.text
        assert "US$1.25" in cap.text and "fits the title's remaining Modal cap" in cap.text
        assert "before the owner's decision" in cap.text
        runner = FakeRunner()
        orchestrate.run(title.root, cfg, 2, runner=runner, now=lambda: NOW)
        assert not [a for a in runner.calls if a[0] == "job"]
        _decide(title, _est(usd=2.0, cu=1.0))   # the owner's decision on another figure binds nothing here
        assert [s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.state == "cap"]
        _decide(title, est)
        steps = orchestrate.scan(title.root, cfg, now=NOW)
        assert not [s for s in steps if s.state == "cap"] and _build(steps).job_id == "the-garden-stills-f01"


def test_the_figure_with_its_reserve_is_what_the_modal_room_is_compared_with(title):
    """An older film whose first pass fits the Modal room but whose figure (with the 25 % reserve) does not is held:
    est["usd"] US$4.80 fits US$5.34, the figure US$6.00 does not. Fails if the hold compares the first pass."""
    _ready_scenes(title)
    cfg = title.config()
    est = _est(usd=4.8, cu=4.0)
    assert est["figure_usd"] == 6.0
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.66, 5.34)), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        steps = orchestrate.scan(title.root, cfg, now=NOW)
    cap = next(s for s in steps if s.state == "cap")
    assert "US$6.00" in cap.text and "passes the title's remaining" in cap.text
    assert not [s for s in steps if s.argv and s.argv[0] == "job"]


def test_estimate_jobs_equal_built_ids(tmp_path):
    """D1: the figure prices exactly what orchestrate builds. The real estimate's job ids (chunk and session suffixes
    stripped) are the ids of the stills and film_clips steps orchestrate emits for the same film, and the chunk /
    session ids the estimate names are the ones `job` builds from them. Fails if either side names another shape."""
    import copy
    rates = copy.deepcopy(json.loads((Path(__file__).resolve().parents[4] / "production" / "audiovisual"
                                      / "rates.json").read_text(encoding="utf-8")))
    rates.pop("modal_title_cap_usd_overrides", None)   # they name titles that have no folder here
    title = Title(tmp_path, rates=rates)
    _ready_scenes(title)
    cfg = title.config()
    est = cli._film_estimate(title.rec(), 1, orchestrate._rates(cfg), cfg=cfg)
    assert est is not None and est["shape"] == "film"
    bases = {re.sub(r"(-c\d+of\d+|-\d+)$", "", j["job"]) for j in est["jobs"]}
    built = {_build(orchestrate.scan(title.root, cfg, now=NOW), "stills").job_id}
    assert built == {b for b in bases if "-stills-" in b}
    for sid in title.sids:   # scene by scene the stills are picked: then the film's clips are the next build
        title.pick(sid, title.stills(sid))
        (title.root / "specs" / f"{sid}.film_clips.json").write_text("{}")
    built |= {_build(orchestrate.scan(title.root, cfg, now=NOW), "film_clips").job_id}
    assert built == bases == {"the-garden-stills-f01", "the-garden-film-clips-f01"}
    assert all(j["scenes"] == sorted(title.sids) for j in est["jobs"])   # one job binds every scene


def test_a_built_film_wide_job_waits_on_compute_once_not_once_per_scene(title):
    """The film's built stills job is every scene's pending job: ONE run step (scene None), not one per scene."""
    _ready_scenes(title)
    job = title.job("stills", None, job_id="the-garden-stills-f01", scenes=title.sids)
    steps = orchestrate.scan(title.root, title.config(modal=True), now=NOW)
    runs = [s for s in steps if s.state == "stills_run"]
    assert [(s.scene, s.job_id) for s in runs] == [(None, job)] and runs[0].waiting_on == "owner"
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        runner = FakeRunner()
        orchestrate.run(title.root, title.config(modal=True), 2, runner=runner, now=lambda: NOW)
    assert [a[1] for a in runner.calls if a[0] == "modal-request"] == [job]   # one request for the one job


def test_sessions_of_a_split_film_clips_job_are_routed_not_held(title):
    """`job film_clips` splits a film's clips into sessions <id>-<k>; orchestrate journalled only the unsplit id, but a
    session of a job it built is its own (routed), not "built outside orchestrate". A look-alike id of another job is."""
    _ready_scenes(title)
    base = "the-garden-film-clips-f01"
    for sid in title.sids:
        (title.root / "specs" / f"{sid}.film_clips.json").write_text("{}")
    for sid in title.sids:
        title.pick(sid, title.stills(sid))
    sessions = [title.job("film_clips", None, job_id=f"{base}-{k}", scenes=title.sids, orchestrated=False)
                for k in (1, 2)]
    title.rec().event("orchestrate", "step_finished", {
        "run_id": "builder", "scene": None, "state": "clips_build", "exit": 0, "month": MONTH,
        "argv": ["job", "film_clips", "--root", str(title.root), "--film", "1", "--job-id", base, "--film-wide"]})
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")):
        steps = [s for s in orchestrate.scan(title.root, title.config(modal=True), now=NOW) if s.state == "clips_run"]
    assert sorted(s.job_id for s in steps) == sorted(sessions) and all(s.scene is None for s in steps)
    assert not [s for s in steps if s.state == "held"] and all(s.argv[0] == "modal-request" for s in steps)
    assert orchestrate._built_by_us({"job_id": "the-garden-film-clips-f01s001-1", "kind": "film_clips"}, {base}) is False
    assert orchestrate._built_by_us({"job_id": f"{base}-1", "kind": "stills"}, {base}) is False


def test_summary_names_a_film_wide_step_as_the_title_not_none(title):
    """A film-wide step has no scene: the summary says "title", never "None"."""
    _ready_scenes(title)
    est = _est(usd=7.2, cu=6.72)
    with mock.patch.object(cli, "_film_estimate", return_value=est), \
            mock.patch.object(cli, "_modal_left", return_value=(6.0, 0.66, 5.34)), \
            mock.patch.object(cli, "_film_estimate_text", return_value="(the figure)"):
        res = orchestrate.run(title.root, title.config(), 2, runner=FakeRunner(), now=lambda: NOW)
    text = Path(res["summary"]).read_text(encoding="utf-8")
    assert "None" not in text and "- cap title" in text


# ------------------------------------------------------------------------------------------------- Task 7: one approval per title
def _episodic(title, sids=None):
    """film/film-01/episodes.plan.json for the title's scenes: one episode (the plan's lengths do not matter here)."""
    sids = sids or title.sids
    plan = {"schema": "eav.episodes-plan/1", "film": 1, "head_s": 4.0, "tail_s": 8.0, "acts": [],
            "episodes": [{"n": 1, "act": None, "scenes": list(sids), "seconds": 160.0}],
            "scenes": {s: {"episode": 1, "episode_end": s == sids[-1]} for s in sids}}
    title.fdir.mkdir(parents=True, exist_ok=True)
    (title.fdir / "episodes.plan.json").write_text(json.dumps(plan), encoding="utf-8")


def _ready_title(title):
    for sid in title.sids:
        title.to_owner_review(sid)
    _episodic(title)


def _top(title, cfg=None):
    return [s for s in orchestrate.scan(title.root, cfg or title.config(), now=NOW) if s.scene is None]


def _whole_film(title, payload=b"the whole film"):
    out = title.fdir / "film-01.mp4"
    out.write_bytes(payload)
    rec = title.rec()
    rec.add_artifact("film", out, {"target": "film-01", "mode": "shots", "scenes": title.sids})
    rec.event("film", "assembled", {"target": "film-01", "duration": 23.0, "mode": "shots"})
    cue = title.fdir / "film.episodes.json"
    cue.write_text("{}", encoding="utf-8")
    rec.add_artifact("film_episodes", cue, {"target": "film-01", "mp4_sha256": sha256_file(out)})
    return out


def test_episodic_scene_needs_no_owner_scene_review(title):
    sid = title.sids[0]
    title.to_owner_review(sid)
    assert title.state(sid)[0] == "owner_review"            # before the film has an episode plan
    _episodic(title)
    state, text = title.state(sid)
    assert state == "scene_ready" and "--approve" in text and "episodes" in text
    step = next(s for s in orchestrate.scan(title.root, title.config(), now=NOW) if s.scene == sid)
    assert step.state == "scene_ready" and step.waiting_on == "" and step.argv is None
    assert orchestrate.WAITS["scene_ready"] == ""


def test_a_failing_qc_still_stops_an_episodic_scene(title):
    sid = title.sids[0]
    title.to_owner_review(sid)
    _episodic(title)
    title.qc(failed=[f"film-01/{sid}:loudness"])
    assert title.state(sid)[0] == "qc_fix"


def test_legacy_film_keeps_scene_review(title):
    for sid in title.sids:
        title.to_owner_review(sid)
    assert not (title.fdir / "episodes.plan.json").exists()
    cfg = title.config()
    steps = orchestrate.scan(title.root, cfg, now=NOW)
    assert {(s.scene, s.state, s.waiting_on) for s in steps} == {(sid, "owner_review", "reviewer") for sid in title.sids}
    assert not any(s.state.startswith("title_") or s.state == "episodes_approve" for s in steps)


def test_title_steps_wait_for_every_scene(title):
    title.to_owner_review(title.sids[0])
    _episodic(title)
    cfg = title.config()
    steps = orchestrate.scan(title.root, cfg, now=NOW)
    assert [s.scene for s in steps if s.scene is None] == []     # the second scene is still being made


def test_title_steps_in_order(title):
    from tests.test_episodes import HEAD, TAIL                      # noqa: F401  (the contract's constants)
    _ready_title(title)
    cfg = title.config()
    r = str(title.root)
    # 1. every scene is scene_ready: the whole film is cut
    (s,) = _top(title, cfg)
    assert s.state == "title_film" and s.waiting_on == ""
    assert s.argv[:6] == ["film", "--root", r, "--film", "1", "--shots"] and "--scene" not in s.argv
    assert s.argv[s.argv.index("--logo") + 1] == cfg["logo"]
    # 2. qc of the whole film
    out = _whole_film(title)
    (s,) = _top(title, cfg)
    assert (s.state, s.argv) == ("title_qc", ["qc", "--root", r])
    title.qc()
    # 3. film-score
    (s,) = _top(title, cfg)
    assert (s.state, s.argv) == ("title_film_score", ["film-score", "film-01", "--root", r])
    sha = sha256_file(out)
    title.rec().event("quality", "film_scored", {"target": "film-01", "score": 91.0, "film_sha256": sha, "passed": True})
    # 4. episodes --score
    (s,) = _top(title, cfg)
    assert (s.state, s.argv) == ("title_episodes_score", ["episodes", "--root", r, "--film", "1", "--score"])
    assert run("episodes", "--root", title.root, "--film", 1, "--score")[0] == 0
    # 5. the owner's one approval, with what he looks at, and no command orchestrate could run
    (s,) = _top(title, cfg)
    assert (s.state, s.waiting_on, s.argv) == ("episodes_approve", "reviewer", None)
    assert s.paths[:3] == ["film/film-01/film-01.mp4", "film/film-01/film.episodes.json", "quality/episodes-01.json"]
    assert "quality/film-01.json" in s.paths
    assert "episodes --root" in s.text and "--approve --independent-review" in s.text and "--quote" not in s.text
    # the same scan again changes nothing: the whole run never reaches --approve
    assert [x.argv for x in orchestrate.scan(title.root, cfg, now=NOW) if x.argv] == []


def test_a_scene_recut_after_the_whole_film_asks_for_the_whole_film_again(title):
    _ready_title(title)
    cfg = title.config()
    _whole_film(title)
    title.qc()
    assert _top(title, cfg)[0].state == "title_film_score"
    title.scene_film(title.sids[0])                 # a scene was filmed again after the whole film
    assert _top(title, cfg) == []                   # and its own qc comes first
    title.qc()
    (s,) = _top(title, cfg)
    assert s.state == "title_film" and s.argv[0] == "film"


def test_a_failing_whole_film_qc_waits_on_the_operator(title):
    _ready_title(title)
    cfg = title.config()
    _whole_film(title)
    title.qc(failed=["film-01:loudness", "film-01:faces"])
    (s,) = _top(title, cfg)
    assert s.state == "title_qc_fix" and s.waiting_on == "operator" and s.argv is None and "loudness" in s.text


def test_a_low_film_score_waits_on_the_owner_and_runs_nothing(title):
    _ready_title(title)
    cfg = title.config()
    out = _whole_film(title)
    title.qc()
    title.rec().event("quality", "film_scored", {"target": "film-01", "score": 70.0, "film_sha256": sha256_file(out),
                                                 "passed": False})
    (s,) = _top(title, cfg)
    assert s.state == "title_film_score_low" and s.waiting_on == "owner" and s.argv is None and "70" in s.text


def test_an_approved_title_is_accepted_and_goes_on_to_rights(title):
    _ready_title(title)
    cfg = title.config()
    out = _whole_film(title)
    sha = sha256_file(out)
    cue = title.fdir / "film.episodes.json"
    rec = title.rec()
    rec.event("episodes", "owner_approved", {"target": "film-01", "film": 1, "by": "owner", "quote": "yes",
                                             "mp4_sha256": sha, "episodes_sha256": sha256_file(cue)})
    assert {title.state(sid)[0] for sid in title.sids} == {"accepted"}
    steps = orchestrate.scan(title.root, cfg, now=NOW)
    assert [(s.state, s.waiting_on) for s in steps if s.scene is None] == [("bundle", "operator")]
    cue.write_text('{"changed": true}')              # film --shots wrote another cue list after the approval
    title.rec().add_artifact("film_episodes", cue, {"target": "film-01", "mp4_sha256": sha})
    assert {title.state(sid)[0] for sid in title.sids} == {"scene_ready"}


def test_orchestrate_never_approves(title):
    _ready_title(title)
    cfg = title.config()
    out = _whole_film(title)
    title.qc()
    title.rec().event("quality", "film_scored", {"target": "film-01", "score": 91.0, "film_sha256": sha256_file(out),
                                                 "passed": True})
    assert run("episodes", "--root", title.root, "--film", 1, "--score")[0] == 0
    fake = FakeRunner()
    res = orchestrate.run(title.root, cfg, 2, runner=fake, now=lambda: NOW)
    assert not any(a in ("--approve", "--by", "--quote", "--accept-episode-score", "--supersede")
                   for argv in fake.calls for a in argv)
    assert res["waiting"] and [w["state"] for w in res["waiting"] if w["scene"] is None] == ["episodes_approve"]
    for argv in (["episodes", "--root", "r", "--film", "1", "--approve", "--by", "o", "--quote", "q"],
                 ["episodes", "--root", "r", "--film", "1", "--by", "o"],
                 ["episodes", "--root", "r", "--film", "1", "--accept-episode-score", "70"]):
        with pytest.raises(ValueError):
            orchestrate.check_argv(argv)
    orchestrate.check_argv(["episodes", "--root", "r", "--film", "1", "--score"])
    assert {"episodes", "film-score"} <= set(orchestrate.ALLOWED)
