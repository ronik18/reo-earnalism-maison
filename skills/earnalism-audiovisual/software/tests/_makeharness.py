"""The no-spend dry-run harness for `eav make`: stub providers, scripted actors, a no-network guard.

Everything here lives under tests/ so no stub path exists in the shipped CLI. A stub never acts as the owner: the
scripted actors write only what the test scripts, through the same commands and files the real people use, and `make`
never calls an actor. A dry-run root carries make/DRY_RUN (written before init), every event a stub leaves has
detail["stub"] == True, and make.run refuses to mix stubs with real mode (make.check_mode)."""
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import itertools
import threading
import uuid
import urllib.request
from contextlib import contextmanager, nullcontext, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

import numpy as np

from eav import (cli, eleven, episodes as episodes_mod, film as film_mod, indreview, langtext, make, makestate, modal_requests,
                 narration_bundle, narrorder, orchestrate, quality, retime, rubric, scenevoice, shotplan, shotscore,
                 sourcerights)
from eav.record import Record, sha256_file

from tests._media import sine_wav
from tests._shotflow import noise_png, write_review, tiny_clip
from tests.test_cli import SOURCE
from tests._shotflow import FILM_RATES
from tests.test_orchestrate import RATES

REPO = Path(__file__).resolve().parents[4]
REPO_AV = REPO / "production" / "audiovisual"   # read-only here: real_caps copies three caps out of its rates.json
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "make"
NETWORK_MSG = "network in a no-spend test"
FORBIDDEN_PROGRAMS = ("modal", "gh", "curl")
OWNER = "the-owner"
ADAPTER_RIGHTS = {"text": ("rights.json", "rights.json"), "series": ("signoff.json", "signoff.json")}   # (fixture, file)
FRAMES = {"title": "The Selfish Giant", "author": "Oscar Wilde"}
_REAL_EVALUATE = rubric.evaluate   # the harness patches rubric.evaluate for a P5 drive; this is the real one
# the deliberately weak title's media (P5 Task 12, `Harness(p5_faults=WEAK)`): one shot scored 60, the film 2.5 LU too
# quiet, and no recap on its second episode. Each is fixed by the actor the rubric names (Actors.fixes_rubric).
WEAK = ("shot", "lufs", "recap")


# ------------------------------------------------------------------------------------------------ no network, no spend
def _refuse(*a, **k):
    raise AssertionError(NETWORK_MSG)


def _argv_of(args, kwargs):
    argv = args[0] if args else kwargs.get("args")
    if isinstance(argv, (str, bytes, os.PathLike)):
        argv = shlex.split(os.fspath(argv)) if not isinstance(argv, bytes) else [argv.decode()]
    return [str(a) for a in (argv or [])]


@contextmanager
def network_blocked():
    """Sockets cannot connect, urlopen raises, and a subprocess of modal, gh, curl or `git push` raises."""
    real_init = subprocess.Popen.__init__

    def guarded(self, *args, **kwargs):
        argv = _argv_of(args, kwargs)
        prog = os.path.basename(argv[0]) if argv else ""
        if prog in FORBIDDEN_PROGRAMS or (prog == "git" and "push" in argv):
            raise AssertionError(f"{NETWORK_MSG}: {' '.join(argv[:3])}")
        return real_init(self, *args, **kwargs)

    with mock.patch.object(socket.socket, "connect", _refuse), \
            mock.patch.object(socket.socket, "connect_ex", _refuse), \
            mock.patch.object(socket, "create_connection", _refuse), \
            mock.patch.object(urllib.request, "urlopen", _refuse), \
            mock.patch.object(subprocess.Popen, "__init__", guarded):
        yield


@pytest.fixture
def no_network():
    """The guard as a fixture; tests/conftest.py applies it to every test_make* module."""
    with network_blocked():
        yield


_CLI_LOCK = threading.RLock()


_R2 = []


def fake_r2():
    """The R2 object API, in memory (tests.test_modal_requests.FakeR2), shared by every walk in this process.
    modal-request stores a job's inputs.zip in the private R2 media store before it reserves anything (12 Dec 2026,
    a627115); a walk never reaches the real bucket (or the network: make tests run under network_blocked)."""
    if not _R2:
        from tests.test_modal_requests import FakeR2
        _R2.append(FakeR2())
    return _R2[0]


def _in_process(argv):
    """The real cli.main in this process: (exit code, its output). One at a time: stdout and stderr are redirected
    process-wide, and orchestrate may run two steps on threads."""
    with _CLI_LOCK:
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out), \
                mock.patch.object(modal_requests, "default_opener", fake_r2):
            code = cli.main([str(a) for a in argv])
        return code, out.getvalue()


def _stub_event(rec, stage, result, detail=None):
    rec.event(stage, result, {**(detail or {}), "stub": True})


# ------------------------------------------------------------------------------------------------ the stub runner
class StubRunner:
    """The runner `make.run(mode="dry_run")` takes. `stub = True` is what real mode refuses. A command with an entry in
    `effects` writes only the files and events the real command leaves (each event detail says "stub": true) and
    never starts a process; the others (init, plan, scene-timing, plan-shots, episodes --plan, shot-score) run the real
    in-process cli.main on the tmp root."""
    stub = True

    def __init__(self, harness=None, effects=None):
        self.h = harness
        self.calls = []
        self.effects = {"cue": self._cue, "film": self._film, "qc": self._qc, "film-score": self._film_score,
                        "scene-voice": self._scene_voice, "score": self._score}
        self.effects.update(effects or {})

    def __call__(self, argv):
        argv = [str(a) for a in argv]
        self.calls.append(argv)
        effect = self.effects.get(argv[0])
        if effect is None or (argv[0] == "episodes" and "--approve" in argv):
            return _in_process(argv)
        effect(argv)
        return 0, f"stub {argv[0]}: ok"

    # -- effects: files and events only, never a provider --------------------------------------------------------
    def _opt(self, argv, flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default

    def _root(self, argv):
        return Path(self._opt(argv, "--root"))

    def _cue(self, argv):
        """cue --scene S --stems J --pick --tonic T | cue --scene S --stems J [--fx F]: the pick file of the stems job,
        then the scene's mix and its note, as the real cue leaves them (a tone for the mix: no stem is measured)."""
        root, sid, stems = self._root(argv), self._opt(argv, "--scene"), self._opt(argv, "--stems")
        rec = Record.load(root)
        if "--pick" in argv:
            pick = root / "music" / stems / "cue-pick.json"
            pick.write_text(json.dumps({role: f"{sid}-{role}-1" for role in ("drone", "solo", "phrase")}), encoding="utf-8")
            _stub_event(rec, "cue", "stub_picked", {"scene": sid, "stems_job": stems})
            return
        audio = root / "film" / cli._film_target(int(self._opt(argv, "--film", 1))) / "audio"
        audio.mkdir(parents=True, exist_ok=True)
        length = json.loads(cli._timing_path(audio.parent, sid).read_text(encoding="utf-8"))["length_s"]
        sine_wav(audio / f"{sid}.mix.wav", round(length, 2), freq=330)
        (audio / f"{sid}.mix.json").write_text(json.dumps({"scene": sid, "stems_job": stems, "keep": [], "stub": True}),
                                               encoding="utf-8")
        _stub_event(rec, "cue", "stub_mixed", {"scene": sid, "stems_job": stems})

    def _film(self, argv):
        """film --shots [--scene S]: the cut as a tiny video of the right length, its artifacts and event, as the real
        assembly leaves them; a whole film also gets its film.episodes.json from the real cue-list writer."""
        root, only = self._root(argv), self._opt(argv, "--scene")
        n = int(self._opt(argv, "--film", 1))
        rec = Record.load(root)
        t = cli._film_target(n)
        fdir = root / "film" / t
        scs = cli._plan(rec)["plan"]["films"][n - 1]["scenes"]
        scenes = [(sc["scene_id"], shotplan.require_approved(fdir, sc["scene_id"]), fdir / "audio" / f"{sc['scene_id']}.mix.wav")
                  for sc in scs if only in (None, sc["scene_id"])]
        if only:
            out = fdir / f"{t}-{only}.mp4"
            tiny_video(out, scenes[0][1]["seconds"])
            rec.add_artifact("scene_film", out, {
                "target": t, "scene": only, "mode": "shots", "scenes": [only], "stub": True,
                "mix_sha256": sha256_file(scenes[0][2])})
            rec.event("film", "scene_assembled", {"target": t, "scene": only, "duration": scenes[0][1]["seconds"],
                                                  "mode": "shots", "stub": True})
            return
        frames = film_mod.scene_frames([sp["seconds"] for _, sp, _ in scenes])
        starts = [sum(frames[:k]) / film_mod.SHOT_FPS for k in range(len(scenes))]
        timing, units = [], []
        for (sid, _, _), at in zip(scenes, starts):
            for i, c in enumerate(cli._scene_clauses(fdir, sid), 1):
                timing.append({"unit_key": f"{sid}-{i:03d}", "start": round(at + c["start"], 3), "end": round(at + c["end"], 3)})
                units.append({"unit_key": f"{sid}-{i:03d}", "text": c["text"]})
        plan = episodes_mod.read_plan(fdir)
        out = fdir / f"{t}.mp4"
        p5 = getattr(self.h, "p5", False)
        faults = getattr(self.h, "p5_faults", set())
        sound = None
        if p5:   # the film's sound: the scene mixes on the frame-aligned scene starts, after the title card
            sound = fdir / "audio" / "film.mix.wav"
            film_mod.join_scene_mixes([m for _, _, m in scenes], frames, sound)
            pad = fdir / "audio" / "film.stub-sound.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(sound), "-af",
                            f"adelay={int(plan['head_s'] * 1000)}:all=1", str(pad)], check=True)
            sound = pad
        tiny_video(out, plan["head_s"] + sum(frames) / film_mod.SHOT_FPS + plan["tail_s"],
                   disclosed=p5 and "disclosure" not in faults, sound=sound)
        meta = {"target": t, "mode": "shots", "lufs": -18.5 if "lufs" in faults else -16.0, "true_peak": -3.0,
                "stub": True, "scenes": [sid for sid, _, _ in scenes]}
        if p5:
            meta.update(self._p5_evidence(root, rec, t, fdir, units, timing, faults))
            meta["shot_spans"] = [{"scene_id": sid, "n": shot["n"], "motion": shot["motion"],
                                   "start": round(film_mod.TITLE_S + at + shot["start"], 3),
                                   "end": round(film_mod.TITLE_S + at + shot["end"], 3)}
                                  for (sid, sp, _), at in zip(scenes, starts) for shot in sp["shots"]]
        rec.add_artifact("film", out, meta)
        rec.event("film", "assembled", {"target": t, "duration": plan["head_s"] + sum(frames) / film_mod.SHOT_FPS
                                        + plan["tail_s"], "mode": "shots", "stub": True})
        # the "recap" fault: the cue list is written with no recap span on any episode after the first (as the real
        # writer leaves it when no span fits: recap null)
        with mock.patch.object(episodes_mod, "snap_recaps", lambda *a, **k: {}) if p5 and "recap" in faults \
                else nullcontext():
            verdict = cli._write_film_episodes(rec, t, n, fdir, out, scenes, starts, timing)
        assert verdict == "written", f"the cue list of the stub film: {verdict}"

    def _p5_evidence(self, root, rec, t, fdir, units, timing, faults) -> dict:
        """What a real film leaves that the quality rubric reads, for a P5 drive: its captions (the real caption writer on
        the stub timing), its cards (the title and author, and a derived language's label line), a shot score lowered
        by a fault. Returns the artifact meta it adds (the cards' sha256). Faults ("shot", "lufs", "disclosure",
        "label") are the harness's scripted weak media; a drive without them leaves a film the rubric accepts."""
        lang = cli._plan(rec)["language"]
        (fdir / f"{t}.vtt").write_text(film_mod.captions(timing, units, lang, offset=film_mod.TITLE_S), encoding="utf-8")
        (fdir / "timing.json").write_text(json.dumps({"units": [   # the clause timing on the film's timeline, as assembled
            {"unit_key": c["unit_key"], "start": round(film_mod.TITLE_S + c["start"], 3),
             "end": round(film_mod.TITLE_S + c["end"], 3)} for c in timing]}), encoding="utf-8")
        label = None if "label" in faults else cli._film_label(rec)
        cards = fdir / "cards" / "cards.json"
        cards.parent.mkdir(parents=True, exist_ok=True)
        cards.write_text(json.dumps({"title": FRAMES["title"], "author": FRAMES["author"], "stub": True,
                                     **({"label": film_mod.label_line(label, lang)} if label else {})}), encoding="utf-8")
        if "shot" in faults:
            first = shotscore.film_scenes(root, int(t.split("-")[1]))[0]
            doc = shotscore.read_scene(root, first)
            key = sorted(doc["shots"])[0]
            doc["shots"][key]["total"] = 60.0
            shotscore.scene_path(root, first).write_text(json.dumps(doc), encoding="utf-8")
        return {"cards_sha256": sha256_file(cards)}

    def _qc(self, argv):
        root = self._root(argv)
        rec = Record.load(root)
        _stub_event(rec, "qc", "pass", {"failed": []})
        if getattr(self.h, "p5", False):   # the report the rubric reads: the whole film's mix margin, scene by scene
            for a in [a for a in rec.data["artifacts"] if a["kind"] == "film"][-1:]:
                t = a["meta"]["target"]
                (root / "qc").mkdir(exist_ok=True)
                (root / "qc" / "report.json").write_text(json.dumps({"items": {t: {
                    "sha256": a["sha256"], "lufs": a["meta"]["lufs"], "true_peak": a["meta"]["true_peak"],
                    "gates": {"margin": {s: {"music_db": 17.0, "residual_db": 20.0, "music_ok": True, "residual_ok": True}
                                         for s in a["meta"]["scenes"]}}, "not_run": {}}}, "stub": True}), encoding="utf-8")

    def _score(self, argv):
        """make's `score <job> --root R`: the real command, its measurement scripted (StubProviders.scripted_score: a
        truncation on the takes the providers' `faults` name, on the rounds they name, else a clean score)."""
        assert argv[0] == "score" and [a for a in argv if a.startswith("--")] == ["--root"], argv
        root = self._root(argv)
        score = lambda *a, **k: self.h.providers.scripted_score(root, *a, **k)   # noqa: E731
        with mock.patch.object(quality, "score_narration", score), mock.patch.object(eleven, "ROSTER", self.h.roster):
            code, out = _in_process(argv)
        assert code == 0, out

    def _film_score(self, argv):
        """film-score film-NN: the quality score event of the whole film, bound to the cut's sha256."""
        root = self._root(argv)
        rec = Record.load(root)
        t = argv[1]
        art = cli._shots_film_art(rec, t)
        extra = {}
        if getattr(self.h, "p5", False):   # the score file the rubric reads for the cue sync: every cue on its unit
            (root / "quality").mkdir(exist_ok=True)
            (root / "quality" / f"{t}.json").write_text(json.dumps({"checks": {"sync": {"cues": {
                "loss": 0.0, "value": {"cues": 1, "units": 1, "off": 0}}}}, "stub": True}), encoding="utf-8")
            extra = {"path": f"quality/{t}.json", "json_sha256": sha256_file(root / "quality" / f"{t}.json"),
                     "categories": {"picture": 22.0}}
        _stub_event(rec, "quality", "film_scored", {"target": t, "film_sha256": art["sha256"], "score": 91.0, **extra})

    def _scene_voice(self, argv):
        """scene-voice <job> --film N: the scene voices and their manifests as the real command leaves them (the unit
        edges, the takes digest the owner approved), from stand-in speech with a pause at every clause and breath: the
        real scene-timing then times each scene from the manifest, as it does a title's own. The takes themselves
        are the stub narration's; the owner's approval is what the manifest binds, never written here."""
        root = self._root(argv)
        film = int(self._opt(argv, "--film", 1))
        rec = Record.load(root)
        plan, t = cli._plan(rec), cli._film_target(film)
        pv = cli._approved_voice(rec, root, t)
        assert pv and pv["ok"], "scene-voice runs only on the narration the owner approved"
        job = cli._find(rec, pv["job_id"])
        style = job.get("style")
        fdir = root / "film" / t
        (fdir / "voice").mkdir(parents=True, exist_ok=True)
        for sc in plan["plan"]["films"][film - 1]["scenes"]:
            wav = fdir / "voice" / f"{sc['scene_id']}.wav"
            _, offs = stand_in_scene_voice(sc, plan["language"], style, wav)
            (fdir / "voice" / f"{sc['scene_id']}.scene-voice.json").write_text(json.dumps({
                "schema": cli.SCENE_VOICE_SCHEMA, "scene": sc["scene_id"], "job_id": pv["job_id"],
                "takes_set_sha256": pv["current"], "wav_sha256": sha256_file(wav), "units": offs, "stub": True}),
                encoding="utf-8")
        _stub_event(rec, "scene_voice", "built", {"target": t, "job_id": pv["job_id"], "takes_set_sha256": pv["current"],
                                                  "scenes": [sc["scene_id"] for sc in plan["plan"]["films"][film - 1]["scenes"]]})


SCENE_LEAD_S, SCENE_TAIL_S = 0.85, 2.0   # the real scene voice's room-tone lead-in and tail


def stand_in_scene_voice(sc, lang, style, wav) -> tuple:
    """(units, offs): one plan scene's stand-in scene voice written to `wav` (speech_samples per voice unit, a clause
    gap between units, the real lead-in and tail) and its unit edges as the scene-voice manifest records them. The
    stub scene-voice command writes every scene with this; the pilot fixture tests time a scene with it too."""
    units = scenevoice.scene_units(sc, cli.voice_units(sc, {"description": ""}, None, lang,
                                                       *([style] if style is not None else [])))
    z = lambda sec: np.zeros(int(sec * retime.SR), np.float32)   # noqa: E731
    parts, at, offs = [z(SCENE_LEAD_S)], SCENE_LEAD_S, []
    for i, u in enumerate(units):
        y = speech_samples(u["text"], lead=0.0, tail=0.0)
        offs.append({"unit_key": u["unit_key"], "start": round(at, 3), "end": round(at + len(y) / retime.SR, 3),
                     "text_sha256": cli._text_sha(u["text"])})
        parts.append(y)
        at += len(y) / retime.SR
        if i < len(units) - 1:
            parts.append(z(CLAUSE_GAP_S))
            at += CLAUSE_GAP_S
    parts.append(z(SCENE_TAIL_S))
    Path(wav).parent.mkdir(parents=True, exist_ok=True)
    retime.write(wav, np.concatenate(parts))
    return units, offs

CHUNK_CHARS = 30   # a stand-in narrator draws a breath inside a clause longer than this
SPEECH_S_PER_CHAR, BREATH_S, CLAUSE_GAP_S = 0.15, 0.35, 0.6


def imported_take(path, item):
    """A Wan take as the real import leaves it: CLIP_FRAMES frames at the item's width and height (a test pattern)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"testsrc2=s={item['width']}x{item['height']}:r=24:d={shotplan.CLIP_FRAMES / 24}",
                    "-frames:v", str(shotplan.CLIP_FRAMES), "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(path)],
                   check=True)
    return Path(path)


def chunk_words(clause, limit=CHUNK_CHARS) -> list:
    """The clause cut at word boundaries into pieces of about equal length, none over `limit` characters: where the
    stand-in narrator breathes, and where the operator's paper edit may cut."""
    words, out = clause.split(), []
    while words:
        rest = len(" ".join(words))
        target = rest / -(-rest // limit)   # the pieces still to come share what is left evenly
        cur = words.pop(0)
        while words and len(cur) < target and len(cur) + 1 + len(words[0]) <= limit:
            cur += " " + words.pop(0)
        out.append(cur)
    return out


def tiny_video(path, seconds, disclosed=False, sound=None):
    """A tiny real mp4 of that length (2 fps, 64x36): what a stub assembly leaves in place of a film. `disclosed` puts the
    AI disclosure in its container metadata, as the real assembly does (P5 drives only: the quality rubric reads it).
    `sound` (P5 drives only) is the film's mix wav: the film then runs at the film's own frame rate with that sound, as
    a finished film the promo drafts are cut from does."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if sound is None:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=64x36:r=2:d={seconds}",
                        "-pix_fmt", "yuv420p", *(film_mod.disclosure_metadata() if disclosed else []), str(path)],
                       check=True)
        return
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"testsrc2=s=64x36:r={film_mod.SHOT_FPS}:d={seconds}", "-i", str(sound), "-af",
                    f"apad=whole_dur={seconds}", "-t", f"{seconds}", "-threads", "1", "-c:v", "libx264", "-preset",
                    "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                    *(film_mod.disclosure_metadata() if disclosed else []), str(path)], check=True)


def speech_samples(text, lead=0.5, tail=0.5):
    """Deterministic stand-in speech: a tone per piece of every clause of `text` (retime.clauses, then chunk_words),
    a breath's silence between the pieces of a clause, a clause gap at every clause boundary, `lead` and `tail` of
    silence around it. Slow (SPEECH_S_PER_CHAR) so a two-scene film runs past the 150 s an episode needs."""
    clauses = retime.clauses(text)
    z = lambda s: np.zeros(int(s * retime.SR), np.float32)   # noqa: E731
    parts, n = [z(lead)], 0
    for i, (c, _) in enumerate(clauses):
        pieces = chunk_words(c)
        for j, piece in enumerate(pieces):
            t = np.arange(int(SPEECH_S_PER_CHAR * len(piece) * retime.SR)) / retime.SR
            parts.append((0.3 * np.sin(2 * np.pi * (180 + 7 * n) * t)).astype(np.float32))
            n += 1
            if j < len(pieces) - 1:
                parts.append(z(BREATH_S))
        if i < len(clauses) - 1:
            parts.append(z(CLAUSE_GAP_S))
    parts.append(z(tail))
    return np.concatenate(parts)


# ------------------------------------------------------------------------------------------------ the stub providers
CLEAN_SCORE, FAULTY_SCORE = 92.0, 62.0   # the scripted measurement: above and below quality.QUALITY_MIN


class StubProviders:
    """What root's lanes do at a provider wait, as files and events only: no network, no credit, no real ledger.
    `faults` ({take_id: rounds}) makes the scripted score flag a truncation on that take while the take's current
    round (its generated ledger rows) is one of `rounds` (an int n means rounds 1..n, "truncate" round 1)."""

    def __init__(self, harness):
        self.h = harness
        self.faults = {}
        self.used = {}     # ledger path -> credits settled so far (the usage_after root reports)
        self.orders = []   # (root, order n, kind) of every order root voiced

    # -- root's ElevenLabs step on make's order (P4) ----------------------------------------------------------------
    def eleven_order(self, order_path=None, faults=None, root=None):
        """Acts as root on an `await` row: the open order make wrote under `root` (the title root, or a derived
        language's child root), with the real eleven.reserve(order=), issue and settle on that root's tmp ElevenLabs
        ledger (credits = the billed characters, zero real credits), tiny take audio, and the real in-process
        `import-take --manifest` (with --redo-of for a redo order). Returns the order number."""
        from tests.test_eleven_import import CPS, RATE, _floor, _voiced, write_wav
        h = self.h
        if faults is not None:
            self.faults.update(faults)
        root = Path(root or h.root)
        rec = Record.load(root)
        ledger = make._eleven_ledger(rec)
        op = narrorder.open_order(root, eleven._load(ledger)["rows"], rec)
        assert op is not None, "root acts only on an open order make wrote"
        if order_path is not None:
            assert Path(order_path).resolve() == Path(op["order_path"]).resolve(), (order_path, op["order_path"])
        h.log.append({"after_run": h.runs, "actor": "root", "what": f"order {op['lang']} {op['n']}"})
        plan_path = root / op["takes_plan"]["path"]
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        batch = h.d / f"scripts-{op['lang']}-{op['n']:03d}"   # the order's takes only: reserve --order refuses others
        for t in op["takes"]:
            rel = f"frames/{t['take_id'][6:]}.txt" if t["take_id"].startswith("frame-") else f"{t['take_id']}.txt"
            (batch / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(plan_path.parent / rel, batch / rel)
        used = self.used.get(str(ledger), 0)
        with mock.patch.object(eleven, "ROSTER", h.roster):
            r = eleven.reserve(ledger, plan_path, batch, eleven.MONTHLY_CREDITS - used, order=Path(op["order_path"]), monthly_credits=eleven.MONTHLY_CREDITS)
        for tid, sha in r["new"]:
            row = next(x for x in eleven._load(ledger)["rows"] if x["take_id"] == tid and x["script_sha256"] == sha
                       and x["status"] == "reserved")
            eleven.issue(ledger, tid, sha=sha)
            used += row["chars"]
            eleven.settle(ledger, tid, f"gen-{tid}-{row['round']}", "flow-1", "session-1", row["chars"], used, sha=sha)
        self.used[str(ledger)] = used
        audio = h.d / f"eleven-audio-{op['lang']}"
        audio.mkdir(exist_ok=True)
        lang_plan = json.loads((root / "plan.json").read_text(encoding="utf-8"))
        entries = {e["take_id"]: e for e in list(plan["takes"]) + list(plan["frames"])}
        seed = 7 * op["n"]
        for t in op["takes"]:   # one voiced tone per piece with breaths between (a frame: one tone)
            e = entries[t["take_id"]]
            if e["take_id"].startswith("frame-"):
                parts = [_voiced(max(len(e["text"]) / CPS, 0.6), 190.0, seed + 4)]
            else:
                sc = next(x for f in lang_plan["plan"]["films"] for x in f["scenes"] if x["scene_id"] == e["scene"])
                text, ps = eleven._pieces(sc, lang_plan["language"], {})
                at = {(p["unit_key"], p["segment"]): text[p["start"]:p["end"]] for p in ps}
                parts = []
                for i, sp in enumerate(e["spans"]):
                    if i:
                        parts.append(_floor(int(0.35 * RATE), seed + 10 + i))
                    parts.append(_voiced(len(at[(sp["unit_key"], sp["segment"])].strip()) / CPS, 190.0,
                                         seed + 20 + i))
            x = np.concatenate([_floor(int(0.12 * RATE), seed + 1), *parts, _floor(int(0.12 * RATE), seed + 2)])
            write_wav(audio / f"{e['take_id']}.wav", x)
        extra = ["--redo-of", op["redo_of"]] if op.get("redo_of") else []
        h.actors._cli("import-take", op["target"], "--root", root, "--manifest", plan_path, "--scripts",
                      plan_path.parent, "--audio", audio, "--engine", "elevenlabs", "--model", "eleven_v3",
                      "--eleven-ledger", ledger, *extra)
        self.orders.append((str(root), op["n"], op["kind"]))
        return op["n"]

    def _rounds(self, take_id):
        f = self.faults.get(take_id)
        if f is None:
            return set()
        if f == "truncate":
            return {1}
        return set(range(1, f + 1)) if isinstance(f, int) else set(f)

    def scripted_score(self, root, units, wav_dir, voices, expressive, engine="parler", pause_units=()):
        """quality.score_narration's result shape for the takes of `root`: a truncation on every unit of a faulty take
        in a faulty round (the take's generated rows in that root's ledger), else clean."""
        rows = eleven._load(make._eleven_ledger(Record.load(root)))["rows"]

        def made(tid):
            return sum(r["take_id"] == tid and r["status"] == "generated" for r in rows)
        bad = [u for u in units if any(made(sg.get("take_id")) in self._rounds(sg.get("take_id"))
                                       for sg in u.get("segments") or [])]
        return {"schema": quality.SCHEMA, "score": FAULTY_SCORE if bad else CLEAN_SCORE,
                "categories": {c: float(w) for c, w in quality.WEIGHTS.items()}, "flagged_per_category": {},
                "lines": len(units), "minutes": 1.0, "expressive": bool(expressive),
                "quality_min": quality.QUALITY_MIN, "voice_medians": {}, "flagged": [
                    {"unit_key": u["unit_key"], "voice": u.get("voice"), "chars": len(u.get("text") or ""),
                     "rate": 20.0, "flags": [{"category": "truncation", "detail": "speech 1.9x the voice's median "
                                                                                    "(scripted fault)"}],
                     "action": "redo"} for u in bad]}

    def eleven(self, h=None):
        """Acts as root on a narration wait: tiny takes, the narration job's import events, zero credits."""
        h = h or self.h
        rec = Record.load(h.root)
        target = cli._film_target(1)
        if cli._latest_job(rec, "narration", target) is not None:
            return None
        h.log.append({"after_run": h.runs, "actor": "root", "what": "narration"})
        job_id = f"narration-{h.slug}-stub"
        out = h.root / "narration" / job_id
        out.mkdir(parents=True, exist_ok=True)
        keys = list(cli._unit_texts(rec, target))
        assert keys, "the plan has no voice units to narrate"
        for n, key in enumerate(keys):
            sine_wav(out / f"{key}.wav", 0.3, freq=200 + 10 * n)
        jdir = h.root / "jobs" / job_id
        jdir.mkdir(parents=True, exist_ok=True)
        import zipfile
        with zipfile.ZipFile(jdir / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps({"kind": "narration", "job_id": job_id, "stub": True,
                                              "units": [{"unit_key": k} for k in keys], "cast": {"gated": True}}))
        manifest = jdir / "build-manifest.json"
        manifest.write_text(json.dumps({"job_id": job_id, "kind": "narration", "stub": True}), encoding="utf-8")
        notebook = jdir / "narration.ipynb"
        notebook.write_text("{}", encoding="utf-8")
        rec.add_artifact("colab_job", notebook, {
            "job_id": job_id, "job_kind": "narration", "forecast_units": 0, "month": "2026-12", "stub": True,
            "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
        _stub_event(rec, "cli", "job_target", {"job_id": job_id, "target": target, "kind": "narration",
                                               "engine": "elevenlabs"})
        for p in sorted(out.iterdir()):
            rec.add_artifact("narration", p, {"job_id": job_id, "stub": True})
        _stub_event(rec, "import", "accepted", {"job_id": job_id, "credits": 0})
        return job_id

    def compute(self, h=None):
        """Fulfils every open modal request the way the workflow, the fetch and the import leave a finished job: the
        request done, the job's media under its kind's folder, and the import event; or, for a job in no request
        (a Colab job), the same media and event. Tiny deterministic files; no network, no credit."""
        h = h or self.h
        done = []
        rec = Record.load(h.root)
        imported = {e["detail"].get("job_id") for e in rec.data["events"] if (e["stage"], e["result"]) == ("import", "accepted")}
        for j in cli._jobs(rec):
            if j["imported"] or j["job_id"] in imported or j["kind"] not in ("stills", "film_clips", "music"):
                continue
            path = modal_requests.request_path(h.root, j["job_id"])
            req = modal_requests.read_request(path) if path.is_file() else None
            if req is not None and req["status"] not in modal_requests.OPEN:
                continue
            self._media(rec, j)
            if req is not None:
                modal_requests.write_request(path, {**req, "status": "done", "finished_at": modal_requests.now(),
                                                    "stub": True})
            _stub_event(rec, "import", "accepted", {"job_id": j["job_id"]})
            done.append(j["job_id"])
            h.log.append({"after_run": h.runs, "actor": "compute", "what": j["job_id"]})
        return done

    def _media(self, rec, job):
        """What an imported job of that kind holds, per scene of the job, from the scenes' approved shot plans."""
        root, jid, kind = self.h.root, job["job_id"], job["kind"]
        fdir = root / "film" / job["target"]
        for n, sid in enumerate(cli._job_scenes(job)):
            sp = shotplan.require_approved(fdir, sid)
            if kind == "stills":
                for s in cli._still_shots(sp):
                    noise_png(root / "stills" / jid / f"{sid}-{s['n']}--c1.png", seed=10 * n + s["n"], size=(64, 36))
                    (root / "stills" / jid / f"{sid}-{s['n']}--c1.gate.json").write_text(json.dumps(
                        {"eyes": 0, "hands_detached": False, "anachronisms": [], "anchor_similarity": None, "pass": True,
                         "needs_review": False, "notes": [], "stub": True}), encoding="utf-8")
            elif kind == "film_clips":
                # a P6-aware title (Harness(p6=True)) gets each take in the form the real import leaves it
                # (imported_take), so the source's shot-score scores the very picture a derived language adopts; the
                # other walks keep the tiny clip, as every committed golden pins them
                items = {i["key"]: i for i in cli._job_json(job).get("items") or []} if self.h.p6 else {}
                for n, clips in shotplan.wan_clips_needed(sp).items():
                    for c in range(clips):
                        clip = root / "film_clips" / jid / "clips" / f"{sid}-{n}{'abcdefgh'[c]}.mp4"
                        imported_take(clip, items[clip.stem]) if self.h.p6 else tiny_clip(clip)
            elif kind == "music":
                (root / "music" / jid).mkdir(parents=True, exist_ok=True)
                for role in ("drone", "solo", "phrase"):
                    for seed in (1, 2, 3):
                        sine_wav(root / "music" / jid / f"{sid}-{role}-{seed}.wav", 1.0, freq=110 + 10 * seed)


# ------------------------------------------------------------------------------------------------ the scripted actors
class _Role:
    """An actor that is called for its main act and carries named acts as attributes: `actors.owner("G2")`,
    `actors.owner.write_rights()`, `actors.reviewer("f01s001")`, `actors.reviewer.write_factcheck()`."""

    def __init__(self, call, **acts):
        self._call = call
        self.__dict__.update(acts)

    def __call__(self, *a, **k):
        return self._call(*a, **k)


class Actors:
    """Each actor writes only the record events and files its role writes today, through the real public writers
    (cli.main, the owner's approval files). `make` never calls one; only the test script does. The rights evidence,
    the reviewer's fact-check and the owner's sign-off are written only here, by copying the fixture the owner or the
    reviewer would have written (nothing outside tests/ ever writes one)."""

    def __init__(self, harness):
        self.h = harness
        self.owner = _Role(self._owner, write_rights=self.write_rights)
        self.reviewer = _Role(self._reviewer, write_factcheck=self.write_factcheck,
                              accepts_narration=self.reviewer_accepts_narration, accepts_film=self.reviewer_accepts_film,
                              confirms_input=self.reviewer_confirms_input, picks=self.reviewer_picks,
                              reviews_promo=self.reviewer_reviews_promo)

    # the independent reviewer's creative acts (24 December 2026: no person is asked) --------------------------------
    def _record_review(self, root, kind, sha, language=None):
        """A stub eav.independent-review/1 record accepting exactly `sha`. A narration names a validated hearer of its
        language when the review policy holds one (with a stub result file), else says nobody listened."""
        listening = "nobody"
        heard_by = indreview.hearers(language) if language else []
        if heard_by:
            result = root / "review" / "listening" / f"{sha[:12]}.json"
            result.parent.mkdir(parents=True, exist_ok=True)
            result.write_text(json.dumps({"stub": True, "audio_sha256": sha}), encoding="utf-8")
            listening = {"model": heard_by[0], "result": result.relative_to(root).as_posix(),
                         "sha256": sha256_file(result)}
        path = root / indreview.DIR / f"{kind}-{sha[:12]}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": indreview.SCHEMA, "reviewer": "stub-reviewer-agent", "reviewer_kind": "agent",
            "maker": "scripted-make", "at": "2026-12-24T00:00:00+00:00", "verdict": "accept",
            "subjects": [{"kind": kind, "sha256": sha}], "checked": ["stub: the dry run's synthetic media"],
            "findings": [], "listening": listening}), encoding="utf-8")

    def reviewer_accepts_narration(self, lang=None):
        """G3: the reviewer accepts exactly the current takes (of `lang`'s root); no approval file, no owner record."""
        h = self.h
        root = h.root_of(lang)
        rec = Record.load(root)
        job = cli._latest_job(rec, "narration", cli._film_target(1))
        rows, _ = cli._job_units(rec, job)
        digest = cli._takes_digest(cli._takes_sha256(rec, job, list(rows)))
        other = lang is not None and lang != h.langs[0]
        self._note("reviewer", f"G3 {lang}" if other else "G3")
        self._record_review(root, "narration_takes", digest, cli._narration_language(root))
        return digest

    def reviewer_accepts_film(self, lang=None):
        """G5: the reviewer accepts exactly this cut, and `episodes --approve --independent-review` records it."""
        h = self.h
        root = h.root_of(lang)
        other = lang is not None and lang != h.langs[0]
        self._note("reviewer", f"G5 {lang}" if other else "G5")
        self._record_review(root, "film_master", sha256_file(root / "film" / "film-01" / "film-01.mp4"))
        return self._cli("episodes", "--root", root, "--film", 1, "--approve", "--independent-review")

    def reviewer_confirms_input(self, text, choose=None):
        m = re.search(r"--slot (\S+) --record --sha ([0-9a-f]{64}) ", text)
        assert m, f"no make-confirm command in {text!r}"
        slot, sha = m.groups()
        self._note("reviewer", f"confirm {slot}")
        extra = []
        hint = re.search(r"--choose <([^>]+)>", text)
        if choose is not None:
            extra = ["--choose", choose]
        elif hint and slot.startswith("treatment"):
            extra = ["--choose", hint.group(1).split("|")[0]]
        self._record_review(self.h.root, "make_input", sha)
        return self._cli("make-confirm", "--root", self.h.root, "--slot", slot, "--record", "--sha", sha,
                         "--independent-review", *extra)

    def reviewer_picks(self, text):
        return self.owner_picks(text, actor="reviewer")

    def reviewer_reviews_promo(self, text):
        m = re.search(r"make-review --root (\S+) --slot promo --lang (\S+) --record --sha ([0-9a-f]{64}) ", text)
        assert m, f"no make-review promo command in {text!r}"
        root, code, sha = m.groups()
        self._note("reviewer", f"promo {code}")
        self._record_review(Path(root), "promo_manifest", sha)
        return self._cli("make-review", "--root", root, "--slot", "promo", "--lang", code, "--record", "--sha", sha,
                         "--independent-review")

    def _put(self, name, dest):
        """Copy the fixture evidence file `name` to `dest` in the owner's folder, with the evidence files it names
        (alongside it, as the owner would keep them)."""
        h = self.h
        src = FIXTURES / h.slug / name
        doc = json.loads(src.read_text(encoding="utf-8"))
        shutil.copyfile(src, dest)
        for e in [*(doc.get("evidence") or []), doc.get("licence")]:
            if isinstance(e, dict) and e.get("path"):
                shutil.copyfile(src.parent / e["path"], dest.parent / e["path"])
        return dest

    def write_rights(self):
        """The owner's act at G1: the rights evidence (text) or the script sign-off (series), written for this input."""
        h = self.h
        self._note("owner", "G1")
        assert h.kind != "maison_export", "a Maison export has no G1 evidence to write"
        return self._put(h.rights_fixture, h.rights_file)

    def write_factcheck(self):
        """The reviewer's act at G1 (series): the fact-check of every cited claim, beside the outline."""
        h = self.h
        self._note("reviewer", "factcheck")
        assert h.kind == "series", "only a series has a reviewer fact-check"
        return self._put("factcheck.json", h.source.parent / "factcheck.json")

    def _cli(self, *argv):
        with mock.patch.object(eleven, "ROSTER", self.h.roster):   # the fixture roster: the real one has no rights notes
            code, out = _in_process(argv)
        assert code == 0, f"{argv[0]} exited {code}: {out}"
        return out

    def _note(self, actor, what):
        """The actor log: who acted after which run. A test reads it to prove an owner wait was met by the owner."""
        self.h.log.append({"after_run": self.h.runs, "actor": actor, "what": what})

    # owner ----------------------------------------------------------------------------------------------------
    def _owner(self, gate, lang=None):
        """The owner's act at `gate`; `lang` a derived language: its own G3 or G5, in its child root (a G3 and a G5
        per language: the source's approvals never stand for it)."""
        h = self.h
        if lang is not None and lang != h.langs[0]:
            self._note("owner", f"{gate} {lang}")
            if gate == "G3":
                return self.owner_approves_narration(lang)
            if gate == "G5":
                return self._cli("episodes", "--root", h.root_of(lang), "--film", 1, "--approve", "--by", OWNER,
                                 "--quote", "watched, approved (scripted)")
            raise AssertionError(f"the scripted owner has no script for {gate} of {lang}")
        if gate == "G1":
            return self.write_rights()
        self._note("owner", gate)
        if gate == "G2":
            q = json.loads((h.root / "make" / "quote.json").read_text(encoding="utf-8"))
            extra = [] if q.get("complete") else ["--accept-incomplete"]
            return self._cli("make-quote", "--root", h.root, "--rates", h.rates, "--langs", ",".join(h.langs),
                             "--record", "--sha", q["sha256"], "--by", OWNER, "--quote", "go (scripted)", *extra)
        if gate == "G3":
            return self.owner_approves_narration()
        if gate == "G5":   # the owner watches the whole film and approves the title once
            return self._cli("episodes", "--root", h.root, "--film", 1, "--approve", "--by", OWNER, "--quote",
                             "watched, approved (scripted)")
        if gate == "ESTIMATE":   # the film-estimate hold: the owner's decision on the film's own figure
            return self._cli("film-estimate", "--root", h.root, "--film", 1, "--rates", h.rates, "--record", "--by",
                             OWNER, "--quote", "go (scripted)")
        raise AssertionError(f"the scripted owner has no script for {gate}")

    def owner_confirms_input(self, text, choose=None):
        """The owner's `make-confirm --record` of the proposal a wait names, on exactly the sha the wait prints. A
        treatment that proposes no pack needs --choose (`choose` or the first pack the wait lists)."""
        m = re.search(r"--slot (\S+) --record --sha ([0-9a-f]{64}) ", text)
        assert m, f"no make-confirm command in {text!r}"
        slot, sha = m.groups()
        self._note("owner", f"confirm {slot}")
        extra = []
        hint = re.search(r"--choose <([^>]+)>", text)
        if choose is not None:
            extra = ["--choose", choose]
        elif hint and slot.startswith("treatment"):
            extra = ["--choose", hint.group(1).split("|")[0]]
        return self._cli("make-confirm", "--root", self.h.root, "--slot", slot, "--record", "--sha", sha, "--by", OWNER,
                         "--quote", "confirmed (scripted)", *extra)

    def owner_picks(self, text, actor="owner"):
        """The `pick` of candidate 1 for every still of the job a `stills_pick` wait names (the scripted reviewer's
        when `actor` says so)."""
        job_id = re.search(r"pick --root \S+ --job (\S+)", text).group(1)
        self._note(actor, f"pick {job_id}")
        rec = Record.load(self.h.root)
        job = next(j for j in cli._jobs(rec) if j["job_id"] == job_id)
        choices = {}
        for sid in cli._job_scenes(job):
            sp = shotplan.require_approved(self.h.root / "film" / job["target"], sid)
            choices.update({f"{sid}-{s['n']}": 1 for s in cli._still_shots(sp)})
        path = self.h.d / f"{'' if actor == 'owner' else actor + '-'}choices-{job_id}.json"
        path.write_text(json.dumps(choices), encoding="utf-8")
        return self._cli("pick", "--root", self.h.root, "--job", job_id, "--choices", path)

    def owner_approves_narration(self, lang=None):
        """The owner's approval of exactly the current takes (of `lang`'s root): a line in the owner's record and the v2
        approval file."""
        h = self.h
        root = h.root_of(lang)
        rec = Record.load(root)
        job = cli._latest_job(rec, "narration", cli._film_target(1))
        rows, _ = cli._job_units(rec, job)
        digest = cli._takes_digest(cli._takes_sha256(rec, job, list(rows)))
        owner_file = h.d / cli.OWNER_RECORD
        owner_file.parent.mkdir(parents=True, exist_ok=True)
        with open(owner_file, "a", encoding="utf-8") as f:
            f.write(f"- {OWNER}: approved narration {job['job_id']} takes {digest[:12]}\n")
        (root / "maison").mkdir(exist_ok=True)
        (root / "maison" / narration_bundle.APPROVAL_FILE).write_text(json.dumps({
            "schema": narration_bundle.APPROVAL_SCHEMA_V2, "edition_slug": h.slug,
            "jobs": [{"job_id": job["job_id"], "takes_set_sha256": digest}],
            "owner_listen": {"listened_in_full": True}}), encoding="utf-8")
        return digest

    def owner_reviews_promo(self, lang=None, text=None):
        """The owner's `make-review --record` of the promo drafts of `lang` (None: the source language), on exactly the
        manifest sha the wait `text` prints (or, with no text, the sha `make-review` prints read-only first, as the owner
        reads it). The real command, the harness's --by and --quote; make never runs it."""
        if text is not None:
            m = re.search(r"make-review --root (\S+) --slot promo --lang (\S+) --record --sha ([0-9a-f]{64}) ", text)
            assert m, f"no make-review promo command in {text!r}"
            root, code, sha = m.groups()
        else:
            code = lang or self.h.langs[0]
            root = self.h.root_of(lang)
            read = self._cli("make-review", "--root", root, "--slot", "promo", "--lang", code)
            sha = re.search(r"manifest sha256 ([0-9a-f]{64})", read).group(1)
        self._note("owner", f"promo {code}")
        return self._cli("make-review", "--root", root, "--slot", "promo", "--lang", code, "--record", "--sha", sha,
                         "--by", OWNER, "--quote", "watched the drafts (scripted)")

    def owner_waives(self, items, target="film-01", lang=None):
        """The owner's `make-review --slot rubric --record --waive` of `items` on the report make-review prints for
        `target` in `lang`'s root: the real command, which refuses a label or licence item (AssertionError here, as
        any refused owner command). Only a test that scripts a waiver calls this; `make` and `drive` never do. The
        stub marker is in the reason (the note) only."""
        root = self.h.root_of(lang)
        read = self._cli("make-review", "--root", root, "--slot", "rubric", "--target", target)
        sha = re.search(r"the report of \S+ \(\S+\) sha256 ([0-9a-f]{64})", read).group(1)
        items = [items] if isinstance(items, str) else list(items)
        out = self._cli("make-review", "--root", root, "--slot", "rubric", "--target", target, "--record", "--sha", sha,
                        "--waive", ",".join(items), "--by", OWNER, "--quote", "waived (scripted)",
                        "--reason", "stub: true")
        self._note("owner", f"waive {','.join(items)}")   # logged once recorded: a refused waiver is no owner act
        return out

    # the rubric's fixes (P5 drives): who the report names fixes each open item, through the real commands -----------
    def fixes_rubric(self, text, lang=None) -> bool:
        """At a rubric hold, each open blocking item the harness's weak media caused is fixed by the actor its fix names:
        the operator plans the episodes again (story.hook_recap), root scores the shots again (picture.shot_scores) and
        re-assembles the film (sound.loudness, and the cue list with the recap). Each lifts its scripted fault first.
        False when the hold names an item no script covers (the drive stops there)."""
        h = self.h
        items = set(re.findall(r"\[([a-z_]+\.[a-z_]+)\] ", text))
        covered = {"story.hook_recap", "picture.shot_scores", "sound.loudness"}
        if not items or not items <= covered:
            return False
        root = h.root_of(lang)
        refilm = False
        if "story.hook_recap" in items:
            self._note("operator", "fix story.hook_recap")
            h.p5_faults.discard("recap")
            self._cli("episodes", "--root", root, "--film", 1, "--plan")
            refilm = True
        if "picture.shot_scores" in items:
            self._note("root", "fix picture.shot_scores")
            h.p5_faults.discard("shot")
            self._cli("shot-score", "--root", root, "--film", 1)
        if "sound.loudness" in items:
            self._note("root", "fix sound.loudness")
            h.p5_faults.discard("lufs")
            refilm = True
        if refilm:   # root assembles the whole film again (the command the fix names), with the stub assembly
            self._note("root", "film")
            argv = [c for c in h.runner.calls if c[0] == "film" and "--scene" not in c
                    and Path(c[c.index("--root") + 1]) == root][-1]
            h.runner(argv)
        return True

    # reviewer / root / operator: the scripts the film stages need (see Harness.drive for which are used) ---------
    def _reviewer(self, scene, reviewer="reviewer", lang=None):
        """The reviewer's approval of a scene's shot plan (G4), in `lang`'s root (a derived language's scenes too)."""
        self._note("reviewer", f"approve {scene}" if lang in (None, self.h.langs[0]) else f"approve {lang} {scene}")
        return self._cli("plan-shots", "--root", self.h.root_of(lang), "--film", 1, "--scene", scene, "--approve",
                         "--by", "claude", "--reviewer", reviewer)

    def root_reviews(self, text) -> bool:
        """Root's adherence review of the batches an `adherence_review` wait names (the request's own hashes copied, as
        root's session writes them): `root reviews N batch(es) of <family> (<k>, ...; ...)`."""
        m = re.search(r"root reviews \d+ batch\(es\) of (\S+) \(([\d, ]+);", text)
        if not m:
            return False
        self._note("root", f"review {m.group(1)}")
        hooks = {"f01s001-1": {"hook": True}}   # the opening shot of the film is marked a hook (E1)
        plan = episodes_mod.read_plan(self.h.root / "film" / "film-01") if self.h.p5 else None
        if plan is not None:   # P5 drives: the opening shot of every episode (a film of two or more episodes)
            hooks.update({f"{e['scenes'][0]}-1": {"hook": True} for e in plan["episodes"]})
        for k in [int(x) for x in m.group(2).split(",")]:
            write_review(self.h.root, m.group(1), k, per_key=hooks)
        self._episode_review()
        return True

    def _episode_review(self, root=None):
        """root's turn review of the episodes (E3): written once the episodes are planned, from the approved shot plans
        (the request asks only what the plans show: the shots after each peak, the last line)."""
        root = Path(root or self.h.root)
        path = episodes_mod.review_path(root, 1)
        plan = episodes_mod.read_plan(root / "film" / "film-01")
        if plan is None or path.is_file():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": episodes_mod.REVIEW_SCHEMA, "reviewer": episodes_mod.REVIEWER, "film": 1, "stub": True,
            "episodes": {str(e["n"]): {"no_shot_after_peak_resolves_turn": True, "ends_on_last_line": True}
                         for e in plan["episodes"]}}), encoding="utf-8")

    def operator(self, scene):
        """The operator's paper edit of a scene (the planner input without "timing": plan-shots reads the measured one):
        one shot per beat of the scene voice's timing, except one Wan shot over the beat or two
        that hold the peak (R3: 70 to 85 % of the scene; a Wan shot over 6 s declares an action per 6 s, R1)."""
        h = self.h
        fdir = h.root / "film" / "film-01"
        plan = json.loads((h.root / "plan.json").read_text(encoding="utf-8"))
        sc = next(x for x in plan["plan"]["films"][0]["scenes"] if x["scene_id"] == scene)
        measured = json.loads(cli._timing_path(fdir, scene).read_text(encoding="utf-8"))
        beats = shotplan.beats(sc["text"], measured["timing"])
        k, length = len(beats), measured["length_s"]
        lo, hi = 0.71 * length, 0.84 * length
        peak = next(((j, size) for size in (1, 2) for j in range(1, k - size + 1)
                     if 4.2 <= beats[j + size - 1]["end"] - beats[j]["start"] <= 5.9
                     and beats[j]["start"] < hi and beats[j + size - 1]["end"] > lo), None)
        assert peak, f"scene {scene}: no beat holds the peak (R3); the stand-in voice or the fixture needs a change"
        j, size = peak
        start, end = beats[j]["start"], beats[j + size - 1]["end"]
        peak_at = round((max(start, lo) + min(end, hi)) / 2, 3)
        # one short beat is the scene's Wan shot: a single clip's chain covers it, so the film's clips fit one session
        wan = next((i for i in range(k) if not j <= i < j + size and 2.0 <= beats[i]["end"] - beats[i]["start"] <= 4.2), None)
        assert wan is not None, f"scene {scene}: no beat of 2 to 4.2 s for the Wan shot"

        def shot(b, tr, **kw):
            return {"beats": b, "subject": "a room", "framing": "wide", "motion": "static", "layer": "present",
                    "transition_in": tr, "bible_refs": [], "sound": {"sfx": [], "music": None}, **kw}
        shots, at_shot = [], None
        i = 0
        while i < k:
            if i == j:
                shots.append(shot([j, j + size - 1], "dissolve", plants=[1]))
                at_shot = len(shots)
                i += size
                continue
            kw = {"motion": "wan", "wan_res": "1280x704"} if i == wan else {}
            shots.append(shot([i, i], "cut", **kw))
            i += 1
        shots.append(shot("tail", "cut"))   # the scene's 2 s tail after the last word is its own short shot (R4)
        inp = {"spine": "s", "fidelity": "f", "motifs": ["m"],
               "peak": {"shot": at_shot, "at": peak_at}, "shots": shots}
        paths = shotplan.paths(fdir, scene)
        paths["dir"].mkdir(parents=True, exist_ok=True)
        paths["input"].write_text(json.dumps(inp), encoding="utf-8")
        bible = h.root / "specs" / "world-bible.json"
        bible.parent.mkdir(exist_ok=True)
        if not bible.exists():
            bible.write_text(json.dumps({"characters": {}}), encoding="utf-8")


    # -- the operator's creative inputs for the film stages (specs/<scene>.<kind>.json) -----------------------------
    def _approved_plan(self, scene):
        return shotplan.require_approved(self.h.root / "film" / "film-01", scene)

    def write_specs(self, kind, scenes):
        """specs/<scene>.<kind>.json for each scene, from its approved shot plan: stills for the glide and static
        shots, clips for the Wan shot (its reference image is the operator's own file), the music stems."""
        h = self.h
        specs = h.root / "specs"
        specs.mkdir(exist_ok=True)
        for sid in scenes:
            sp = self._approved_plan(sid)
            if kind == "stills":
                doc = {"scene": sid, "items": [
                    {"key": f"{sid}-{s['n']}", "prompt": f"a quiet room, shot {s['n']}, soft evening light", "seed": 100 + s["n"],
                     "candidates": 1} for s in cli._still_shots(sp)]}
            elif kind == "film_clips":
                art = specs / "art"
                art.mkdir(exist_ok=True)
                items = []
                for n, clips in shotplan.wan_clips_needed(sp).items():   # a take's chain must cover its shot
                    noise_png(art / f"{sid}-{n}.png", seed=900 + n, size=(64, 36))
                    for c in range(clips):
                        key = f"{sid}-{n}" + "abcdefgh"[c]
                        items.append({"key": key, "shot": n, "prompt": "a figure turns, static locked-off camera",
                                      "seed": 7 + c, "width": 1280, "height": 704,
                                      **({"image": f"{sid}-{n}.png"} if c == 0 else {"continue_from": items[-1]["key"]})})
                doc = {"scene": sid, "art_dir": "art", "items": items}
            elif kind == "music":
                length = json.loads(cli._timing_path(h.root / "film" / "film-01", sid).read_text(encoding="utf-8"))["length_s"]
                doc = {"scene": sid, "items": [
                    {"key": f"{sid}-{role}-{seed}", "role": role, "prompt": f"a low {role}, no percussion, no voices",
                     "seed": seed, "duration_s": round(length + 2.0, 1)}
                    for role in ("drone", "solo", "phrase") for seed in (1, 2, 3)]}
            else:
                raise AssertionError(f"the scripted operator has no {kind} spec")
            (specs / f"{sid}.{kind}.json").write_text(json.dumps(doc), encoding="utf-8")

    def write_cue_spec(self, scene):
        (self.h.root / "specs").mkdir(exist_ok=True)
        (self.h.root / "specs" / f"{scene}.cue.json").write_text(json.dumps({"tonic": "D"}), encoding="utf-8")

    def operator_bundles(self, lang=None):
        """The operator's `bundle-audio`, as a record only: the draft evidence file it opens for the owner's rights
        review (status DRAFT_NOT_APPROVED, as the real draft says) and its artifact. No audio is bundled and nothing
        is staged or published."""
        h = self.h
        root = h.root_of(lang)
        rec = Record.load(root)
        draft = root / "maison" / cli.EVIDENCE_DRAFT
        draft.parent.mkdir(exist_ok=True)
        draft.write_text(json.dumps({"schema": cli.EVIDENCE_SCHEMA, "edition_slug": h.slug, "stub": True,
                                     "status": "DRAFT_NOT_APPROVED: dry-run stub; this CLI never marks clearance"}),
                         encoding="utf-8")
        rec.add_artifact("evidence_draft", draft, {"bundle": str(root / "maison" / "bundle"), "stub": True})

    def write_closing(self) -> Path:
        """The operator's act at the frames wait: the spoken closing words, from the fixture's frames.json, written as
        "closing" into the title's orchestrate.json (split-takes never invents them)."""
        h = self.h
        frames = json.loads((FIXTURES / h.slug / "frames.json").read_text(encoding="utf-8"))
        path = h.root / "orchestrate.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["closing"] = frames["closing"]
        path.write_text(json.dumps(doc), encoding="utf-8")
        self._note("operator", "closing")
        return path

    def plan_episodes(self, lang=None):
        """The operator plans the film's episodes (a real command), once, when the film has no plan; and root, who
        names the episodes before the whole film is assembled (film/film-NN/episode-names.json), gives each a
        phrase in the title's language. A derived language's film (`lang`) is planned on its own timing in its child
        root, and root's turn review of its episodes is written there too (as for the source film)."""
        root = self.h.root_of(lang)
        film_dir = root / "film" / "film-01"
        if not (film_dir / "episodes.plan.json").is_file():
            self._cli("episodes", "--root", root, "--film", 1, "--plan")
            plan = json.loads((film_dir / "episodes.plan.json").read_text(encoding="utf-8"))
            word = {"en": "The first part", "bn": "প্রথম পর্ব"}[json.loads((root / "plan.json").read_text(
                encoding="utf-8"))["language"]]
            (film_dir / "episode-names.json").write_text(json.dumps(
                {str(e["n"]): word if e["n"] == 1 else f"{word} {e['n']}" for e in plan["episodes"]},
                ensure_ascii=False), encoding="utf-8")
            if root != self.h.root:
                self._episode_review(root)

    def operator_acts(self, text, lang=None) -> bool:
        """Do what the operator wait `text` asks for, if the script covers it; False when it does not. `lang`: the
        derived language whose wait it is (its child root)."""
        self._note("operator", text[:60])
        if "The operator writes the spoken closing words" in text:
            self.write_closing()
            return True
        if "the operator bundles the audio" in text:
            self.operator_bundles(lang)
            return True
        if lang is not None and f"plans the {lang} film's episodes" in text:
            self.plan_episodes(lang)
            return True
        m = re.search(r"Write the paper edit of scene (\S+)", text)
        if m:
            self.operator(m.group(1))
            return True
        m = re.search(r"Write specs/<scene>\.(\w+)\.json for scene\(s\) ([\w, ]+?) \(", text)
        if m:
            self.plan_episodes()
            self.write_specs(m.group(1), [x.strip() for x in m.group(2).split(",")])
            return True
        m = re.search(r"Write specs/(\S+?)\.(music)\.json", text)
        if m:
            if "The owner confirmed a score arc" in text:   # the operator's own command writes the arc's specs (never over a file)
                self._cli("score-arc", "--root", self.h.root, "--film", 1, "--write-specs", "--rates", self.h.rates)
            else:
                self.write_specs(m.group(2), [m.group(1)])
            return True
        m = re.search(r"was composed locally .*?operator imports it \(.*? import (\S+) --root \S+ --from (\S+)\)", text)
        if m:   # a local job's zero-spend import is the operator's own step, as for any job
            self._cli("import", m.group(1), "--root", self.h.root, "--from", m.group(2))
            return True
        m = re.search(r"Write specs/(\S+?)\.cue\.json", text)
        if m:
            self.write_cue_spec(m.group(1))
            return True
        return False


def fixture_roster(path=None):
    """The ElevenLabs roster the P3 cast is proposed from, patched to the fixture (the real one carries no rights notes)."""
    return mock.patch.object(eleven, "ROSTER", path or FIXTURES.parent / "stylepacks" / "roster.json")


def confirm_inputs(root, langs, roster=None, by=OWNER):
    """The scripted owner's three confirmations (treatment with its style pack, cast, score arc) on proposals written
    in-process, for a test that needs the title past the P3 input waits without driving make. The records are the
    owner's own events, written by makeinputs.record_confirmation exactly as make-confirm --record would."""
    from eav import makeinputs
    roster = roster or FIXTURES.parent / "stylepacks" / "roster.json"
    with mock.patch.object(eleven, "ROSTER", roster):
        for step in makeinputs.STEPS:
            rec = Record.load(root)
            for slot in make.STEP_SLOTS[step]:
                makeinputs.write_proposal(root, slot, make._proposal_for(root, slot, rec, langs))
            choose = None
            if step == "treatment" and makeinputs.read_proposal(root, "treatment")[0]["proposed"]["pack"] is None:
                choose = makeinputs.stylepacks.ids()[0]
            makeinputs.record_confirmation(rec, root, step, makeinputs._step_sha(root, step), by, "confirmed (scripted)",
                                           choose=choose, roster_path=roster)


# ------------------------------------------------------------------------------------------------ the harness

class Harness:
    """A fake checkout under tmp_path (production/audiovisual/<slug>, .git, a tmp rates.json, allowance ledger,
    ElevenLabs ledger and title-caps.json) and a dry-run title root marked make/DRY_RUN before anything else."""

    def __init__(self, tmp_path, golden_slug="the-selfish-giant", langs=("en",), now=None, *,
                 source_kind="maison_export", p4=False, p5=False, p5_faults=(), frames=None, real_caps=False, p6=False):
        self.d = Path(tmp_path)
        # p4=False: the title is walked as one that existed before P4 (its make never wrote make/p4_aware), so its
        # narration waits are root's import and the owner's G3, as every committed golden pins them. p4=True: the
        # P4-aware make marks the title and its narration runs through the loop (tests/test_make_narration_flow.py).
        self.p4 = p4
        # p5=False: the title is walked as one that existed before P5 (its make never wrote make/p5_aware), so its G5 is
        # the owner's alone, as every committed golden pins it. p5=True: the P5-aware make marks the title, its stub films
        # carry the evidence the quality rubric reads, and a clean drive reaches the owner's G5 with the report attached;
        # `p5_faults` ("shot", "lufs", "recap", "disclosure", "label"; WEAK) script weak media, so the rubric holds the
        # film; drive() has the named actors fix "shot", "lufs" and "recap" (Actors.fixes_rubric), never the others.
        self.p5, self.p5_faults = p5, set(p5_faults)
        # p6=False: the title is walked as one that existed before P6 (its make never wrote make/p6_aware), so the
        # operator's frames wait comes after G2, as every committed golden pins it. p6=True: the P6-aware make marks the
        # title and asks for the spoken closing before the owner's first quote decision (tests/test_make_p6_closing.py).
        self.p6 = p6
        self.slug, self.langs = golden_slug, list(langs)
        # frames=None keeps FRAMES (every committed golden); a dict replaces the title/author of orchestrate.json and
        # never writes "closing" (the operator's frames wait). real_caps=True reads the Modal caps and the redo share
        # from production's rates.json (read-only) instead of the pinned fixture values.
        self.frames = dict(frames) if frames is not None else dict(FRAMES)
        self.real_caps = real_caps
        self.setup = []   # {"path": rel to self.d, "role": operator|root|harness, "why": str}: every file placed below
        self.now = now
        self.kind = source_kind
        assert source_kind in makestate.SOURCE_KINDS, source_kind
        (self.d / ".git").mkdir(parents=True, exist_ok=True)
        self.av = self.d / "production" / "audiovisual"
        self.av.mkdir(parents=True, exist_ok=True)
        self.root = self.av / self.slug
        self.rates = self.av / "rates.json"
        self.ledger = self.av / "allowance-ledger.json"
        self.eleven_ledger = self.av / "elevenlabs-ledger.json"
        self.caps = self.av / "title-caps.json"
        self.source = self.d / f"{self.slug}.json"
        self.owner_dir = self.d / "owner"
        self.policy = self.d / "contracts" / "publication-policy.json"
        self.rights_fixture, self.rights_file = ADAPTER_RIGHTS.get(source_kind, (None, None))
        self._write_rates()
        self._placed(self.rates, "root", "the measured rates and caps (a tmp copy; production's is never written)")
        self.ledger.write_text("[]", encoding="utf-8")
        self.eleven_ledger.write_text(json.dumps({"schema": eleven.LEDGER_SCHEMA, "rows": [], "batches": []}),
                                      encoding="utf-8")
        self._placed(self.ledger, "harness", "an empty Modal allowance ledger")
        self._placed(self.eleven_ledger, "harness", "an empty ElevenLabs ledger (zero real credits)")
        self.caps.write_text(json.dumps({self.slug: 60}), encoding="utf-8")
        self._placed(self.caps, "root", "the Colab per-title cap entry (root's config)")
        fixture = FIXTURES / self.slug / "source.json"
        if source_kind != "maison_export":
            self._place_adapter_input()   # the owner's text or outline (never the rights, sign-off or fact-check)
        elif fixture.is_file():
            shutil.copyfile(fixture, self.source)
            self._placed(self.source, "harness", "the Maison export of the title (the export's own clearance is G1)")
        else:
            self.source.write_text(json.dumps({**SOURCE, "edition_id": f"e-{self.slug}"}), encoding="utf-8")
            self._placed(self.source, "harness", "a generic Maison export")
        marker = self.root / make.DRY_SENTINEL   # first: before any record exists in the root
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps({"schema": "eav.make-dry-run/1", "slug": self.slug,
                                      "created_at": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
        self._placed(marker, "harness", "the dry-run marker (written before the record)")
        logo, end = self.d / "logo.png", self.d / "end.png"
        logo.write_bytes(b"png")
        end.write_bytes(b"png")
        self._placed(logo, "operator", "the title's logo (a stand-in image)")
        self._placed(end, "operator", "the title's end card (a stand-in image)")
        (self.root / "orchestrate.json").write_text(json.dumps({
            "rates": "../rates.json", **self.frames, "logo": str(logo), "end_card": str(end), "burn": False,
            "modal": True, "parallel": 2}), encoding="utf-8")
        self._placed(self.root / "orchestrate.json", "operator",
                     "the title's frames, logo, end card, Modal route and parallelism (hand-written per title)")
        self.roster = self.d / "voices-elevenlabs.json"
        shutil.copyfile(FIXTURES.parent / "stylepacks" / "roster.json", self.roster)
        self._placed(self.roster, "root", "the fixture ElevenLabs roster (a copy; the real one is never read)")
        self.runner = StubRunner(self)
        self.providers = StubProviders(self)
        self.actors = Actors(self)
        self.runs = 0
        self.log = []
        self.first_quote = None   # the whole-run quote make first wrote (what the owner first reads at G2)
        drafts = itertools.count(1)
        self._uuid = SimpleNamespace(uuid4=lambda: uuid.UUID(int=next(drafts)))   # eleven's job_draft, deterministic

    def _placed(self, path, role, why):
        """Record a file the constructor placed (self.setup), by its path relative to the fake checkout."""
        self.setup.append({"path": Path(path).relative_to(self.d).as_posix(), "role": role, "why": why})

    @property
    def text_name(self) -> str:
        """The owner's text file in the fixture dir (the one *.md; giant.md for text-giant, outline.md for a series)."""
        names = sorted(p.name for p in (FIXTURES / self.slug).glob("*.md") if p.name.lower() != "readme.md")
        return names[0] if len(names) == 1 else ("giant.md" if self.kind == "text" else "outline.md")

    def _place_adapter_input(self):
        """The fixture input in the owner's folder and the policy in the fake checkout's contracts/."""
        fx = FIXTURES / self.slug
        self.owner_dir.mkdir(parents=True, exist_ok=True)
        if self.kind == "text":
            self.source = self.owner_dir / self.text_name
            shutil.copyfile(fx / self.text_name, self.source)
        else:
            self.source = self.owner_dir / self.text_name
            shutil.copyfile(fx / self.text_name, self.source)
            shutil.copytree(fx / "episodes", self.owner_dir / "episodes")
            for p in sorted((self.owner_dir / "episodes").rglob("*")):
                if p.is_file():
                    self._placed(p, "harness", "an episode script of the owner's outline")
        self._placed(self.source, "harness", "the owner's text or outline (never the rights, sign-off or fact-check)")
        self.rights_file = self.owner_dir / self.rights_file
        self.policy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FIXTURES.parent / "sources" / "policy.json", self.policy)
        self._placed(self.policy, "harness", "a copy of the publication policy in the fake checkout")

    def _spec(self):
        """What `make` is given: the Maison export path as in P1, else the SourceSpec the CLI would build from the
        owner's flags; --rights only once the owner has written a file to point it at."""
        if self.kind == "maison_export":
            return self.source
        return make.source_spec(source=str(self.source), series=self.kind == "series", slug=self.slug,
                                source_lang=self.langs[0],
                                rights=str(self.rights_file) if self.rights_file.is_file() else None)

    def _write_rates(self):
        # a pinned copy of the measured rates (fixtures/make/rates.json): a later production re-measure never moves a golden
        rates = json.loads((FIXTURES / "rates.json").read_text(encoding="utf-8"))
        for k, v in {**RATES, **FILM_RATES}.items():
            rates.setdefault(k, v)
        if self.real_caps:   # read-only from production: the caps are the owner's, never typed here
            prod = json.loads((REPO_AV / "rates.json").read_text(encoding="utf-8"))
            for k in ("modal_month_cap_usd", "modal_title_cap_usd", "eleven_redo_share"):
                if k in prod:
                    rates[k] = prod[k]
            # the overrides name production titles; budget refuses a slug with no title folder, and this fake checkout
            # holds only this title: keep this title's own entry if production has one (it has none), never another's
            if "modal_title_cap_usd_overrides" in prod:
                rates["modal_title_cap_usd_overrides"] = {k: v for k, v in prod["modal_title_cap_usd_overrides"].items()
                                                          if k == self.slug}
        self.rates.write_text(json.dumps(rates), encoding="utf-8")

    # -- one run ---------------------------------------------------------------------------------------------
    def step(self) -> dict:
        """One `make.run(mode="dry_run", runner=StubRunner)`; the transcript row {run, stage, gate, waiting_on, next}."""
        self.runs += 1
        try:   # the fake checkout's policy copy (the real one is never read or written); split-takes' job draft ids
            # numbered per harness, so a transcript is the same on every walk. The scripted titles take the legacy
            # route (`init --pipeline legacy`, references/reference-pipeline.md section 1): their film stages are the
            # FLUX stills / Wan clip jobs orchestrate builds, which a reference-v1 record (init's default since
            # 14 Dec 2026) refuses by policy; make's own init names no pipeline, so the default is pinned here
            with mock.patch.object(cli, "PIPELINE_DEFAULT", "legacy"), \
                    mock.patch.object(modal_requests, "default_opener", fake_r2), \
                    mock.patch.object(eleven, "ROSTER", self.roster), \
                    mock.patch.object(sourcerights, "POLICY", self.policy) if self.kind != "maison_export" \
                    else nullcontext(), \
                    mock.patch.object(make, "_mark_p4_aware", lambda *a, **k: None) if not self.p4 \
                    else nullcontext(), \
                    mock.patch.object(make, "_mark_p5_aware", lambda *a, **k: None) if not self.p5 \
                    else nullcontext(), \
                    mock.patch.object(make, "_mark_p6_aware", lambda *a, **k: None) if not self.p6 \
                    else nullcontext(), \
                    mock.patch.object(rubric, "evaluate", self._scripted_rubric) if self.p5 else nullcontext(), \
                    mock.patch.object(eleven, "uuid", self._uuid):
                res = make.run(self.root, self._spec(), self.langs, rates_path=self.rates, runner=self.runner,
                               mode="dry_run", now=self.now or orchestrate.utcnow)
        except make.Busy as e:   # what the CLI does with it: one Next line, nothing written, the operator waits
            try:
                stage = makestate.load(self.root)["stage"]
            except (OSError, ValueError, KeyError, TypeError):
                stage = "source"
            return {"run": self.runs, "stage": stage, "gate": None, "waiting_on": "operator",
                    "next": f"{e}; wait for it to finish, then run the same make command again"}
        st = res["state"]
        w = st["waiting"]
        if self.first_quote is None and (self.root / "make" / "quote.json").is_file():
            self.first_quote = json.loads((self.root / "make" / "quote.json").read_text(encoding="utf-8"))
        row = {"run": self.runs, "stage": st["stage"], "gate": w.get("gate"), "waiting_on": w["on"],
               "next": make.next_text(st)}
        if w.get("lang"):   # a derived language's wait (P4): the source's own waits carry no lang
            row["lang"] = w["lang"]
        return row

    def _scripted_rubric(self, root, target, **kw):
        """rubric.evaluate with the narration's quality measured as the stub providers would leave it: a fresh clean
        score and a word check run on every take (the stub narration jobs record neither), unless the narration job
        already has a fresh real state. Everything else the rubric reads is the files and events of the root."""
        real = _REAL_EVALUATE
        wanted = {"event": {"path": "quality/stub.json", "json_sha256": "0" * 64, "takes_set_sha256": "0" * 64},
                  "digest": "0" * 64, "fresh": True, "score": 92.0, "result": None, "accepted": False, "passed": True,
                  "voicecheck": {"takes": 3, "failed": [], "ran": ["words"], "words_not_run": []}}
        have = cli._quality_state
        def scripted(rec, job, actual=False):
            got = have(rec, job, actual)
            return got if got and got.get("fresh") else wanted

        with mock.patch.object(cli, "_quality_state", scripted):
            return real(root, target, **kw)

    # -- derived languages (P4) ------------------------------------------------------------------------------
    def root_of(self, lang=None) -> Path:
        """The title root of `lang`: the source language's own root, or a derived language's child root."""
        return self.root if lang in (None, self.langs[0]) else langtext.child_root(self.root, lang)

    def derived(self) -> list:
        """The languages of the run after the source whose text the source.json carries (translations[lang])."""
        try:
            src = json.loads((self.root / "source.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        return [lang for lang in self.langs[1:] if langtext.translation(src, lang) is not None]

    def as_imported(self):
        """The stub compute leaves tiny files and no output artifacts. The real import records each output's sha256,
        its model and each Wan take's motion verdict, and a Wan take is CLIP_FRAMES at the shot's wan_res: that is
        done here for the source's imported stills and film_clips jobs, so its picks can be adopted by a derived
        language as the real ones would be (idempotent). A P6-aware title's takes already have that form from the
        stub compute (before the source's shot-score ran), so here they are only recorded, never re-rendered: the
        picture a derived language adopts is the one the source scored."""
        from eav.colab_jobs import FILM_REPO, STILLS_REPO
        rec = Record.load(self.root)
        have = {a["path"] for a in rec.data["artifacts"]}
        for j in cli._jobs(rec):
            if not j["imported"] or j["adopted"] or j["kind"] not in ("stills", "film_clips"):
                continue
            meta = {"job_id": j["job_id"], "job_kind": j["kind"], "stub": True,
                    "model": {"repo": STILLS_REPO if j["kind"] == "stills" else FILM_REPO}}
            base = self.root / j["kind"] / j["job_id"]
            items = {i["key"]: i for i in cli._job_json(j).get("items") or []}
            for p in sorted(base.rglob("*")):
                rel = p.relative_to(self.root).as_posix()
                if not p.is_file() or rel in have or p.suffix not in (".png", ".json", ".mp4") or p.name.endswith(
                        ".motion.json"):
                    continue
                if p.suffix == ".mp4":
                    if not self.p6:   # a P6-aware title's take is already in its imported form (StubProviders._media)
                        imported_take(p, items[p.stem])
                    mj = p.with_name(f"{p.stem}.motion.json")
                    mj.write_text(json.dumps({"pass": True, "needs_review": False, "notes": [], "stub": True}),
                                  encoding="utf-8")
                    rec.add_artifact("motion_gate", mj, {**meta, "clip": p.name})
                rec.add_artifact(j["kind"], p, meta)

    def models_imported(self):
        """P5 drives: the model record the real import leaves on each still (the job's MODEL_INFO), which the promo
        drafts re-verify against adopt.MODEL_LICENCES; the stub import leaves none (idempotent). The music is composed
        locally (its owned-composition licences.json is the composer's own, re-verified as it stands)."""
        from eav.colab_jobs import STILLS_REPO
        rec = Record.load(self.root)
        have = {a["path"] for a in rec.data["artifacts"]}
        for j in cli._jobs(rec):
            if not j["imported"] or j["adopted"] or j["kind"] != "stills":
                continue
            meta = {"job_id": j["job_id"], "job_kind": j["kind"], "stub": True, "model": {"repo": STILLS_REPO}}
            for p in sorted((self.root / j["kind"] / j["job_id"]).rglob("*.png")):
                if p.relative_to(self.root).as_posix() not in have:
                    rec.add_artifact(j["kind"], p, meta)

    def owner_reviews_promo(self, text, lang=None):
        """The owner's `make-review --record` of the promo drafts a wait names (Actors.owner_reviews_promo)."""
        return self.actors.owner_reviews_promo(lang, text=text)

    def lane_acts(self, row) -> bool:
        """The actor or provider a derived language's wait (`row["lang"]`) names, in its child root; False when no
        script covers it."""
        lang, gate, on, nxt = row["lang"], row["gate"], row["waiting_on"], row["next"]
        if on == "reviewer" and gate is None and "--slot promo" in nxt and "--record" in nxt:
            self.actors.reviewer.reviews_promo(nxt)
        elif row["stage"] == "narration" and on == "root" and "voices order" in nxt:
            self.providers.eleven_order(root=self.root_of(lang))
        elif on == "reviewer" and gate == "G3":
            self.actors.reviewer.accepts_narration(lang)
        elif on == "reviewer" and gate == "G5":
            self.actors.reviewer.accepts_film(lang)
        elif gate == "G4" and on == "reviewer" and "--scene " in nxt:
            self.actors.reviewer(nxt.split("--scene ")[1].split()[0].rstrip(";"), lang=lang)
        elif on == "operator" and self.actors.operator_acts(nxt, lang):
            pass
        elif on == "operator" and ("nobody waits on it" in nxt or "This run stopped after" in nxt):
            pass
        else:
            return False
        return True

    def start_before_p3(self) -> list:
        """A title as it stood before P3: the quote decided by the scripted owner while no proposal file and no input
        confirmation exists (make/inputs is cleared in this tmp root only), so its waits are as P2 froze them and no score
        arc is confirmed. Returns the rows walked on the way (G1 for an adapter source, then the first input wait).
        The owner's act is the same `make-quote --record` the real owner runs, on the sha the read-out prints."""
        rows = []
        for _ in range(6):
            row = self.step()
            rows.append(row)
            if row["gate"] == "G1" and row["waiting_on"] == "owner":
                self.actors.owner("G1")
            elif row["gate"] == "G1" and row["waiting_on"] == "reviewer":
                self.actors.reviewer.write_factcheck()
            else:
                break
        shutil.rmtree(self.root / "make" / "inputs")   # nothing proposed, nothing confirmed: a title from before P3
        self.strip_p3_marker()   # and its record predates the marker a P3-aware make writes
        self.actors._note("owner", "G2")
        read = self.actors._cli("make-quote", "--root", self.root, "--rates", self.rates, "--langs", ",".join(self.langs))
        sha = re.search(r"Quote sha256 ([0-9a-f]{64})", read).group(1)
        self.actors._cli("make-quote", "--root", self.root, "--rates", self.rates, "--langs", ",".join(self.langs),
                         "--record", "--sha", sha, "--by", OWNER, "--quote", "go (scripted)",
                         *(["--accept-incomplete"] if "INCOMPLETE" in read else []))
        return rows

    def strip_p3_marker(self) -> None:
        """Make the record look as one written before P3: drop the `make/p3_aware` events a P3-aware make adds, and the
        "pipeline" key a record written since 14 Dec 2026 carries (a pre-P3 record is legacy)."""
        p = self.root / "record.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc.pop("pipeline", None)
        doc["events"] = [e for e in doc["events"] if (e["stage"], e["result"]) != make.P3_AWARE_EVENT]
        p.write_text(json.dumps(doc), encoding="utf-8")
        j = self.root / "make" / make.JOURNAL_FILE   # the journal replays what the record no longer holds
        if j.is_file():
            keep = [ln for ln in j.read_text(encoding="utf-8").splitlines() if make.P3_AWARE_EVENT[1] not in ln]
            j.write_text("".join(ln + "\n" for ln in keep), encoding="utf-8")

    def walk_before_p3(self) -> list:
        """The transcript of a title with no confirmed score arc, from the first run to the owner's G6: the G1 rows (an
        adapter source), the owner's G2 decision `start_before_p3` makes (row `quote G2 owner`, the wait it answers), then
        every row the walk prints. Nothing is proposed or confirmed in the root."""
        start = self.start_before_p3()
        rows = [r for r in start if r["gate"] == "G1"] + [{"stage": "quote", "gate": "G2", "waiting_on": "owner",
                                                           "next": "(decided by start_before_p3)"}]
        rows += self.drive(until_gate="G6")
        assert rows[-1]["gate"] == "G6" and rows[-1]["waiting_on"] == "owner"
        assert not (self.root / "make" / "inputs").exists()
        return rows

    def drive(self, until_gate="G6", max_runs=40, stop=None) -> list:
        """Alternate step() with the actor or provider the row waits on, until the title waits at `until_gate`
        (or `stop(row)`, or a wait no script covers), or max_runs. A derived language's row (P4, `lang`) is met in
        its child root (lane_acts); the source's G5 first records the source's media as the real import does, so a
        derived language can adopt them (as_imported). Returns the transcript rows."""
        rows = []
        for _ in range(max_runs):
            row = self.step()
            rows.append(row)
            gate, on = row["gate"], row["waiting_on"]
            if gate == until_gate and (on == "owner" or until_gate != "G6"):   # G6: past the operator's bundle step
                break
            if stop is not None and stop(row):
                break
            if not self.act(row):
                break
        return rows

    def act(self, row) -> bool:
        """The actor or provider the wait `row` names (one step of drive); False when no script covers it. A derived
        language's row (P4, `lang`) is met in its child root (lane_acts); the source's G5 first records the source's
        media as the real import does, so a derived language can adopt them (as_imported)."""
        gate, on = row["gate"], row["waiting_on"]
        if row.get("lang"):
            return self.lane_acts(row)
        if gate == "G5" and on == "reviewer" and self.derived():
            self.as_imported()
        if gate == "G5" and on == "reviewer" and self.p5:
            self.models_imported()
        if gate == "G1" and on == "owner":   # the rights evidence or script sign-off, written by the scripted owner
            self.actors.owner("G1")
        elif gate == "G1" and on == "reviewer":   # the series fact-check, by the scripted reviewer
            self.actors.reviewer.write_factcheck()
        elif on == "reviewer" and gate is None and "make-confirm --root" in row["next"] and "--record" in row["next"]:
            self.actors.reviewer.confirms_input(row["next"])
        elif on == "reviewer" and gate is None and "--slot promo" in row["next"] and "--record" in row["next"]:
            self.actors.reviewer.reviews_promo(row["next"])
        elif row["stage"] == "watch" and gate is None and on in ("root", "operator") \
                and row["next"].startswith("The quality rubric holds"):
            if not self.actors.fixes_rubric(row["next"]):
                return False   # an item no script fixes (a label, the disclosure): the drive stops at the hold
        elif on == "owner" and gate == "G2":
            self.actors.owner(gate)
        elif on == "reviewer" and gate == "G3":
            self.actors.reviewer.accepts_narration()
        elif on == "reviewer" and gate == "G5":
            self.actors.reviewer.accepts_film()
        elif on == "owner" and gate is None and "film-estimate --root" in row["next"] and "--record" in row["next"]:
            self.actors.owner("ESTIMATE")
        elif on == "reviewer" and gate is None and "eav.cli pick --root" in row["next"]:
            self.actors.reviewer.picks(row["next"])
        elif row["stage"] == "narration" and on == "root" and "voices order" in row["next"] \
                and "eleven" not in vars(self.providers):   # a P4 source order (a test that binds its own voicing keeps it)
            self.providers.eleven_order()
        elif row["stage"] == "narration" and on == "root":
            self.providers.eleven()
        elif row["stage"] == "voice_listen" and on == "reviewer":
            self.actors.reviewer.accepts_narration()
        elif on == "operator" and self.actors.operator_acts(row["next"]):
            pass
        elif on == "root" and self.actors.root_reviews(row["next"]):
            pass
        elif on == "operator" and "nobody waits on it" in row["next"]:
            pass   # make stops after one hand-over to orchestrate; the next run carries on (no actor needed)
        elif gate == "G4" and on == "reviewer" and "--scene " in row["next"]:
            self.actors.reviewer(row["next"].split("--scene ")[1].split()[0].rstrip(";"))
        elif on == "compute":
            if not self.providers.compute():
                return False
        else:
            return False   # a wait no script covers (film stages are scripted by the test that needs them)
        return True
